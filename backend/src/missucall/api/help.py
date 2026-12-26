"""Someone may need help: the alert during a phone call, and one press to talk to them.

112 always comes first. The AI has already said it when the alert is sent, and nobody can join before
it has been said. Nothing here rings the person: only the user does, with their own phone.
"""

import asyncio
import hmac
import logging
from typing import Annotated, Literal
from uuid import UUID

import aiohttp
from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Header, HTTPException, Request
from livekit import api
from pydantic import BaseModel, Field, ValidationError

from .. import phone_line, store
from ..core import incoming
from ..core.flow import Outcome, State
from ..core.rules import Person
from ..rooms import HOST, RELATIVE, room_name
from ..stores import help as alerts
from ..stores import line as lines

logger = logging.getLogger("missucall.help")
router = APIRouter()


# --- the agent at Sarvam, in the middle of a call


class Needed(BaseModel):
    """Two values that Sarvam fills in. Anything else in the request is never read, because a caller
    could have said it."""

    interaction: Annotated[str, Field(min_length=1, max_length=200)]
    phone: str | None = None  # null for a hidden number
    ring: str | None = None  # on a call that the AI placed: which one, with our own proof


class Alerted(BaseModel):
    ok: bool = True  # only that we heard it. The agent must not promise anything


@router.post("/api/line/help")
async def someone_needs_help(
    request: Request, tasks: BackgroundTasks, authorization: Annotated[str, Header()] = ""
) -> Alerted:
    """The agent has just told a caller to call 112. It waits for our answer, so the notification
    goes out after it. The same call can ask again without a second alert."""
    from .app import body_of, owner_of, the_line

    line = the_line()
    if not hmac.compare_digest(authorization.encode(), f"Bearer {line.hook_secret}".encode()):
        raise HTTPException(403, "Not allowed")
    try:
        needed = Needed.model_validate_json(await body_of(request))
    except ValidationError:
        raise HTTPException(422, "Not a call") from None  # its text would repeat what was sent
    phone, call_id = needed.phone or "", incoming.id_for(needed.interaction)
    if needed.ring:
        await placed_by_us(needed.ring, call_id, line, tasks)
        return Alerted()
    if line.shared:
        tasks.add_task(phone_line.alert_whoever, call_id, phone, line)
        return Alerted()
    user, person = await asyncio.gather(owner_of(line), phone_line.who_rang(phone, line))
    if not await told_nothing_is_kept(user, person, line):
        tasks.add_task(phone_line.alert, call_id, user, person, incoming.ending(phone))
    return Alerted()


async def told_nothing_is_kept(
    user: store.User, person: Person | None, line: phone_line.Settings
) -> bool:
    """A stranger on a line that is only for the user's people. In doubt, alert."""
    if person or not line.closes:
        return False
    try:
        return (await lines.switches(user.id)).only_my_people
    except store.StoreError:
        return False


async def placed_by_us(
    ticket: str, call_id: UUID, line: phone_line.Settings, tasks: BackgroundTasks
) -> None:
    from .ring_out import ring_of, rings

    ring_id = ring_of(ticket, line)
    if ring := await rings.find(ring_id) if ring_id else None:
        ending = ring.person.phone_ending or ""
        tasks.add_task(phone_line.alert, call_id, ring.user, ring.person, ending)


# --- the screen behind the notification


async def my_user(space: Annotated[str | None, Cookie()] = None) -> store.User:
    from . import app

    return await app.my_user(app.user_key(space))


MyUser = Annotated[store.User, Depends(my_user)]


class HelpView(BaseModel):
    # phone: they rang from an ordinary phone, so there is nothing to join.
    # telling: the AI is still telling them to call 112.
    state: Literal["phone", "telling", "open", "together", "gone"]
    name: str | None  # None: a number the user hasn't saved
    phone_ending: str = ""


async def who_is_here(livekit: api.LiveKitAPI, call_id: UUID) -> set[str]:
    wanted = api.ListParticipantsRequest(room=room_name(call_id))
    try:
        found = await livekit.room.list_participants(wanted)
    except api.ServerError:  # the room is gone
        return set()
    return {one.identity for one in found.participants}


async def the_room(call_id: UUID) -> str:
    """If LiveKit doesn't answer, the user is told to ring them, which always works."""
    from .app import read_status

    try:
        async with api.LiveKitAPI() as livekit:
            status = await read_status(livekit, call_id)
            if status is None or status.outcome != Outcome.EMERGENCY:
                return "gone"
            here = await who_is_here(livekit, call_id)
    except (api.ServerError, aiohttp.ClientError, TimeoutError) as error:
        logger.warning("no room to join (%s)", type(error).__name__)
        return "gone"
    if RELATIVE not in here:
        return "gone"
    if HOST in here:
        return "together"
    return "open" if status.state in (State.HELP, State.CONNECTED) else "telling"


async def my_call(call_id: UUID, user: MyUser) -> store.Call:
    call = await store.find_call(call_id)
    if call is None or call.user.id != user.id:
        raise HTTPException(404, "No such alert")
    return call


@router.get("/api/help/{call_id}")
async def read_help(call_id: UUID, user: MyUser) -> HelpView:
    if alert := await alerts.find(user.id, call_id):
        name = alert.person.name if alert.person else None
        return HelpView(state="phone", name=name, phone_ending=alert.phone_ending)
    call = await my_call(call_id, user)
    return HelpView(state=await the_room(call_id), name=call.person.name)


@router.post("/api/help/{call_id}/join")
async def join_them(call_id: UUID, user: MyUser):
    """Only while they are still on the line, and only once they have heard to call 112."""
    from .app import Access, access

    await my_call(call_id, user)
    if await the_room(call_id) not in ("open", "together"):
        raise HTTPException(409, "They are no longer on the line")
    found: Access = access(call_id, HOST)
    return found
