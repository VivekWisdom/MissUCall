"""The user's phone rings because someone on a call with the AI may need help: answering it.

They go into the call where the other one still is, and only after the AI has told them to call 112.
It never rings that person: if they are gone, the user has to ring them.
"""

import asyncio
import time
from uuid import UUID

import aiohttp
from fastapi import HTTPException
from livekit import api as livekit

from .. import store
from ..core.flow import Outcome
from ..rooms import HOST, RELATIVE, room_name
from ..stores import direct

WAITS_SECONDS = 10  # for the words about 112. The phone app gives up after 15
ASKS_EVERY = 1
OPEN = ("help", "connected")  # The AI has said them and gone


async def find(call_id: UUID, user: store.User) -> store.Call | None:
    """Only a call in this user's own space, and only one that the AI was in."""
    call = await store.find_call(call_id)
    if call is None or call.user.id != user.id:
        return None
    if call.kind == "direct" and not await direct.for_message(call_id):
        return None
    return call


async def _who_is_in(server: livekit.LiveKitAPI, call_id: UUID) -> set[str]:
    wanted = livekit.ListParticipantsRequest(room=room_name(call_id))
    try:
        return {one.identity for one in (await server.room.list_participants(wanted)).participants}
    except livekit.ServerError:  # the room is gone
        return set()


async def state(call: store.Call) -> str:
    """The ring ends by itself. Until then it goes on, even when they have hung up: that is no
    reason to say nothing. It stops only once another phone or page of the user's is in the call."""
    try:
        async with livekit.LiveKitAPI() as server:
            return "talking" if HOST in await _who_is_in(server, call.id) else "ringing"
    except (aiohttp.ClientError, TimeoutError):
        return "ringing"


async def _is_open(server: livekit.LiveKitAPI, call_id: UUID) -> bool | None:
    """None: there is nobody to talk to."""
    from .app import read_status

    status = await read_status(server, call_id)
    if status is None or RELATIVE not in await _who_is_in(server, call_id):
        return None
    return status.outcome == Outcome.EMERGENCY and status.state in OPEN


async def wait_until_open(call: store.Call) -> None:
    gives_up = time.monotonic() + WAITS_SECONDS
    try:
        async with livekit.LiveKitAPI() as server:
            while (is_open := await _is_open(server, call.id)) is False:
                if time.monotonic() >= gives_up:
                    break
                await asyncio.sleep(ASKS_EVERY)
    except (livekit.ServerError, aiohttp.ClientError, TimeoutError) as error:
        raise HTTPException(409, "over") from error
    if not is_open:
        raise HTTPException(409, "over")
