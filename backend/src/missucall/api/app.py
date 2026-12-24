"""HTTP API: start a call, let each side in, and show the user what is happening."""

import hashlib
import hmac
import os
import time
from datetime import timedelta
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException
from livekit import api
from pydantic import BaseModel

from ..config import agent_name, demo_call
from ..core.flow import State
from ..rooms import ANSWER_TOPIC, DECLINE, HOST, RELATIVE, CallStatus, room_name
from ..stops import calls_are_stopped

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

CAN_JOIN = {State.CHECKING_ME, State.COMPANION}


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


def host_key(call_id: UUID) -> str:
    """Proves the holder started the call. The relative's link doesn't contain it."""
    secret = os.environ["LIVEKIT_API_SECRET"].encode()
    return hmac.new(secret, f"host:{call_id}".encode(), hashlib.sha256).hexdigest()


def as_host(call_id: UUID, x_host_key: Annotated[str, Header()]) -> UUID:
    if not hmac.compare_digest(x_host_key.encode(), host_key(call_id).encode()):
        raise HTTPException(403, "This call isn't yours")
    return call_id


Host = Annotated[UUID, Depends(as_host)]


def refuse_if_stopped() -> None:
    if calls_are_stopped():
        raise HTTPException(409, "They asked us to stop calling")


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
def start_call() -> NewCall:
    refuse_if_stopped()
    call_id = uuid4()
    return NewCall(id=call_id, host_key=host_key(call_id), person=demo_call().person)


@app.post("/api/calls/{call_id}/answer")
def answer(call_id: UUID) -> Access:
    """The relative picks up. This is what brings the AI into the room."""
    refuse_if_stopped()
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
