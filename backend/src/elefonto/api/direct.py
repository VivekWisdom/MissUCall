"""Ringing another account, answering, and the AI when nobody answers.

The two talk without any AI, and nothing is recorded. Only the caller and whoever is rung can use a
call: to anyone else it doesn't exist. The phone app answers with its own key (see `who.Anyone`).
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from livekit import api as livekit
from pydantic import BaseModel

from .. import notify, push, rings, store
from ..config import agent_name
from ..core import availability, limits
from ..core.rules import Person, Refusal, may_leave_message, why_not_call
from ..rooms import HOST, RELATIVE
from ..stores import accounts, direct
from ..stores.direct import Direct, Side
from . import help_ring
from .accounts import connected
from .who import Anyone, MyAccount, my_person

router = APIRouter(prefix="/api/direct")

MESSAGE_WITHIN = timedelta(minutes=10)  # after ringing: the offer of the AI doesn't stay open


class Wanted(BaseModel, extra="forbid"):
    person_id: int
    confirmed: bool = False  # they were told that these aren't the person's usual times


class NewDirect(BaseModel):
    id: UUID
    name: str
    silent: bool  # their phone may not ring now


class State(BaseModel):
    state: Literal["ringing", "talking", "ended"]


class Rings(BaseModel):
    id: UUID
    name: str  # what the one who is rung calls them
    person_id: int  # their own row, to ring back


class Incoming(BaseModel):
    connected: bool  # whether anyone could ring at all, so that a page needn't keep asking
    call: Rings | None


class Access(BaseModel):
    url: str
    token: str


async def _my_call(call_id: UUID, user: Anyone) -> tuple[Direct, Side] | store.Call:
    """The call, and which of the two is asking. Phones ring for help too, and answer on the same
    routes: then it is a call with the AI in the user's own space."""
    call = await direct.find(call_id)
    for side in (call.caller, call.rung) if call else ():
        if side.user.id == user.id:
            return call, side
    if call is None and (needs_help := await help_ring.find(call_id, user)):
        return needs_help
    raise HTTPException(404, "No such call")


MyCall = Annotated[tuple[Direct, Side] | store.Call, Depends(_my_call)]


def _only(mine: tuple[Direct, Side] | store.Call, *, caller: bool | None = None) -> Direct:
    """For a call between two accounts, and only the caller or only the one who is rung."""
    if isinstance(mine, store.Call):
        raise HTTPException(404, "No such call")
    call, side = mine
    if caller not in (None, side is call.caller):
        raise HTTPException(404, "No such call")
    return call


def _access(call_id: UUID, identity: str, *, with_ai: bool = False) -> Access:
    from .app import access

    agents = [livekit.RoomAgentDispatch(agent_name=agent_name())] if with_ai else []
    room = livekit.RoomConfiguration(
        max_participants=3 if with_ai else 2,  # with the AI, room for the other one in an emergency
        empty_timeout=60,
        departure_timeout=20,
        agents=agents,
    )
    return Access(**access(call_id, identity, room).model_dump())


async def _room_for_one_more() -> None:
    from .app import active_calls

    async with livekit.LiveKitAPI() as server:
        if await active_calls(server) >= limits.ACTIVE_CALLS:
            raise HTTPException(429, limits.TooMany.BUSY)


async def _ring(call_id: UUID, rung: store.User, caller_as_known: Person) -> None:
    """Their phones and their browsers, at once. Shown is the name they gave the caller."""
    note = notify.Note(notify.Kind.DIRECT, caller_as_known, str(call_id))
    ring = push.Ring(
        call_id=call_id,
        user_name=caller_as_known.name,
        language=rung.language,
        expires_at=datetime.now(UTC) + direct.RINGS_FOR,
        kind="direct",
    )
    await asyncio.gather(rings.ring(rung.id, ring), notify.tell(rung, note))


@router.post("")
async def call(user: MyAccount, wanted: Wanted) -> NewDirect:
    from .app import OUTSIDE_THEIR_TIMES, allow

    person = await my_person(wanted.person_id, user)
    if not connected(person):
        raise HTTPException(409, Refusal.STOPPED if person.stopped_at else Refusal.NO_CONSENT)
    now = datetime.now(UTC)
    reason = why_not_call(person, now)
    if reason not in (None, Refusal.OUTSIDE_HOURS):
        raise HTTPException(409, reason)
    if availability.suits_now(person, now) is False and not wanted.confirmed:
        raise HTTPException(409, OUTSIDE_THEIR_TIMES)
    theirs = await accounts.find_linked(person.linked_user_id, user.id)
    rung = await store.find_user_by_id(person.linked_user_id)
    if theirs is None or rung is None:
        raise HTTPException(409, Refusal.NO_CONSENT)
    await _room_for_one_more()
    await allow(limits.Kind.DIRECT, user)
    silent = reason is Refusal.OUTSIDE_HOURS
    call_id = await direct.new(person.id, theirs.id, silent=silent)
    if not silent:
        await _ring(call_id, rung, theirs)
    return NewDirect(id=call_id, name=person.name, silent=silent)


@router.get("")
async def who_rings(user: Anyone) -> Incoming:
    """For an open page."""
    if not await accounts.has_any(user.id):
        return Incoming(connected=False, call=None)
    found = await direct.ringing_for(user.id)
    ring = found and Rings(id=found.id, name=found.rung.person.name, person_id=found.rung.person.id)
    return Incoming(connected=True, call=ring)


@router.get("/{call_id}")
async def state(mine: MyCall) -> State:
    """Never why it ended: whether they declined is theirs to say."""
    if isinstance(mine, store.Call):
        return State(state=await help_ring.state(mine))
    return State(state=_only(mine).state(datetime.now(UTC)))


@router.post("/{call_id}/answer")
async def answer(mine: MyCall) -> Access:
    if isinstance(mine, store.Call):
        await help_ring.wait_until_open(mine)
        return _access(mine.id, HOST)
    call = _only(mine, caller=False)
    [person] = await accounts.with_their_side(call.rung.user.id, [call.rung.person])
    if not connected(person):
        raise HTTPException(409, Refusal.STOPPED)
    if not await direct.answer(call):
        raise HTTPException(409, "over")
    return _access(call.id, RELATIVE)


@router.post("/{call_id}/decline", status_code=204)
async def decline(mine: MyCall) -> None:
    if isinstance(mine, store.Call):
        return  # nobody waits for the user, and the ring stops on that phone
    call = _only(mine, caller=False)
    if not call.answered:
        await direct.end(call)


@router.post("/{call_id}/join")
async def join(mine: MyCall) -> Access:
    """The caller goes in once someone has answered."""
    call = _only(mine, caller=True)
    if call.state(datetime.now(UTC)) != "talking":
        raise HTTPException(409, "over")
    return _access(call.id, HOST)


@router.post("/{call_id}/end", status_code=204)
async def end(mine: MyCall) -> None:
    """Either of the two hung up, or the caller gave up."""
    await direct.end(_only(mine))


@router.post("/{call_id}/jumbo")
async def leave_a_message(mine: MyCall) -> Access:
    """The AI talks to the caller, in a room of its own. What comes of it goes to the other one's
    space, and the caller gets no way to read it."""
    from .app import allow

    call, now = _only(mine, caller=True), datetime.now(UTC)
    if call.answered or call.state(now) != "ended" or now - call.created_at > MESSAGE_WITHIN:
        raise HTTPException(409, "over")
    [person] = await accounts.with_their_side(call.rung.user.id, [call.rung.person])
    if not may_leave_message(person, now):
        raise HTTPException(409, Refusal.NO_CONSENT)
    await _room_for_one_more()
    await allow(limits.Kind.CALL, call.caller.user)
    message = store.Call(
        call.rung.call_id, call.created_at, person, call.rung.user, call.rung.answers, "direct"
    )
    if not await store.take_answer(message):
        raise HTTPException(409, "over")
    return _access(message.id, RELATIVE, with_ai=True)
