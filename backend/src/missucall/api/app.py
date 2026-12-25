"""HTTP API: start a call, let each side in, and show the user what is happening."""

import hashlib
import hmac
import os
import time
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from livekit import api
from pydantic import BaseModel

from .. import store
from ..config import agent_name
from ..core import recap
from ..core.flow import State
from ..core.rules import Person, why_not_call
from ..rooms import ANSWER_TOPIC, DECLINE, HOST, RELATIVE, CallStatus, room_name

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

CAN_JOIN = {State.CHECKING_ME, State.COMPANION, State.SHARING}
LINK_LASTS = timedelta(hours=1)  # a link is for this ring, not a standing way in


class NewCall(BaseModel):
    id: UUID
    host_key: str
    person: str


class Access(BaseModel):
    url: str
    token: str


class Status(BaseModel):
    state: str  # a flow state, or "waiting" before they answer
    outcome: str | None = None
    note: str | None = None
    seconds_left: float | None = None


class SharedNote(BaseModel):
    kind: recap.Kind
    text: str


class RecapView(BaseModel):
    state: str  # none, writing, ready or failed
    mood: recap.Mood | None = None
    mood_reason: str | None = None
    notes: list[SharedNote] = []
    question: str | None = None
    suggested_at: datetime | None = None
    trend: list[recap.Mood] = []  # oldest first, empty until there are three
    call_today: bool = False


@app.exception_handler(store.StoreError)
async def database_down(_request: Request, _error: store.StoreError) -> JSONResponse:
    """Without the database we can't tell who asked us to stop, so nothing goes ahead."""
    return JSONResponse({"detail": "The database didn't answer"}, status_code=503)


def user_key() -> str:
    """One demo user, until there is a login."""
    return "demo"


async def my_person(key: Annotated[str, Depends(user_key)]) -> Person:
    return await store.practice_person(key)


MyPerson = Annotated[Person, Depends(my_person)]


def host_key(call_id: UUID) -> str:
    """Proves the holder started the call. The relative's link doesn't contain it."""
    secret = os.environ["LIVEKIT_API_SECRET"].encode()
    return hmac.new(secret, f"host:{call_id}".encode(), hashlib.sha256).hexdigest()


def as_host(call_id: UUID, x_host_key: Annotated[str, Header()]) -> UUID:
    if not hmac.compare_digest(x_host_key.encode(), host_key(call_id).encode()):
        raise HTTPException(403, "This call isn't yours")
    return call_id


Host = Annotated[UUID, Depends(as_host)]


def refuse_if_not_allowed(person: Person) -> None:
    if reason := why_not_call(person, datetime.now(UTC)):
        raise HTTPException(409, reason)


def access(call_id: UUID, identity: str, room: api.RoomConfiguration | None = None) -> Access:
    token = (
        api.AccessToken(os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"])
        .with_identity(identity)
        .with_ttl(timedelta(minutes=2))
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name(call_id),
                can_publish_sources=["microphone"],
                can_publish_data=False,
            )
        )
    )
    if room:
        token = token.with_room_config(room)
    return Access(url=os.environ["LIVEKIT_URL"], token=token.to_jwt())


async def read_status(livekit: api.LiveKitAPI, call_id: UUID) -> CallStatus | None:
    found = await livekit.room.list_rooms(api.ListRoomsRequest(names=[room_name(call_id)]))
    return CallStatus.load(found.rooms[0].metadata) if found.rooms else None


@app.post("/api/calls")
async def start_call(person: MyPerson) -> NewCall:
    refuse_if_not_allowed(person)
    call_id = await store.new_call(person.id)
    return NewCall(id=call_id, host_key=host_key(call_id), person=person.name)


@app.delete("/api/practice", status_code=204)
async def forget_practice(person: MyPerson) -> None:
    """Start over: deletes the practice person with their calls, moods and memories."""
    await store.forget_person(person.id)


@app.post("/api/calls/{call_id}/answer")
async def answer(call_id: UUID) -> Access:
    """The relative picks up. This is what brings the AI into the room."""
    call = await store.find_call(call_id)
    if call is None or datetime.now(UTC) - call.created_at > LINK_LASTS:
        raise HTTPException(404, "This link has expired")
    refuse_if_not_allowed(call.person)
    room = api.RoomConfiguration(
        max_participants=3,  # the relative, the user and the AI
        empty_timeout=60,
        departure_timeout=60,  # keeps the outcome readable just after the call
        agents=[api.RoomAgentDispatch(agent_name=agent_name())],
    )
    return access(call_id, RELATIVE, room)


@app.get("/api/calls/{call_id}")
async def status(call_id: Host) -> Status:
    async with api.LiveKitAPI() as livekit:
        found = await read_status(livekit, call_id)
    if found is None:
        return Status(state="waiting")
    left = max(0.0, found.join_by - time.time()) if found.join_by else None
    return Status(state=found.state, outcome=found.outcome, note=found.note, seconds_left=left)


@app.post("/api/calls/{call_id}/join")
async def join(call_id: Host) -> Access:
    async with api.LiveKitAPI() as livekit:
        found = await read_status(livekit, call_id)
    if found is None or found.state not in CAN_JOIN:
        raise HTTPException(409, "This call can't be joined now")
    return access(call_id, HOST)


@app.post("/api/calls/{call_id}/decline", status_code=204)
async def decline(call_id: Host) -> None:
    async with api.LiveKitAPI() as livekit:
        await livekit.room.send_data(
            api.SendDataRequest(
                room=room_name(call_id),
                data=DECLINE,
                kind=api.DataPacket.Kind.RELIABLE,
                topic=ANSWER_TOPIC,
            )
        )


@app.get("/api/calls/{call_id}/recap")
async def read_recap(call_id: Host) -> RecapView:
    row = await store.read_recap(call_id)
    if row["recap"] != "ready":
        return RecapView(state=row["recap"])
    moods = await store.recent_moods(row["person_id"], until=row["created_at"])
    return RecapView(
        state="ready",
        notes=row["memories"],
        **{key: row[key] for key in ("mood", "mood_reason", "question", "suggested_at")},
        trend=recap.trend(moods),
        call_today=bool(row["mood"]) and recap.should_call_today(moods),
    )
