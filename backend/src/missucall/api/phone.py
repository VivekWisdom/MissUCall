"""The app on the phone of the person who is called: pairing it, ringing it, and "stop calling me".

What it gets is little: the names, the language of the calls, and whether they have stopped them.
"""

import hashlib
import logging
import re
import secrets
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from .. import push, store
from ..core.language import Language, in_language
from ..core.rules import Person, Refusal, may_ring

logger = logging.getLogger("missucall.phone")
router = APIRouter(prefix="/api/app")

INVITE_LASTS = timedelta(hours=24)
RING_LASTS = timedelta(minutes=1)  # it doesn't ring again before this is over
WRONG_CODES = 20  # from one address
WRONG_CODES_IN = 10 * 60  # seconds
PUSH_TOKENS = {
    push.Platform.IOS: re.compile(r"[0-9a-fA-F]{16,400}"),  # it becomes part of an address
    push.Platform.ANDROID: re.compile(r"[!-~]{16,2000}"),
}


class InviteCode(BaseModel):
    code: str
    expires_at: datetime


class InviteView(BaseModel):
    """What they agree to, and with whom."""

    user_name: str
    person_name: str
    language: Language  # of their calls
    is_adult: bool


class Pair(BaseModel, extra="forbid"):
    code: Annotated[str, Field(max_length=200)]
    platform: push.Platform
    push_token: str
    agreed: Literal[True]


class PairedView(BaseModel):
    device_token: str
    user_name: str
    person_name: str
    language: Language


class NewToken(BaseModel, extra="forbid"):
    push_token: str


class DeviceView(BaseModel):
    user_name: str
    person_name: str
    language: Language
    stopped: bool


def fingerprint(secret: str) -> str:
    """Only this is stored. The secrets are random, so it can't be turned back."""
    return hashlib.sha256(secret.encode()).hexdigest()


def names(paired: store.Paired) -> dict:
    person = paired.person
    return {
        "user_name": in_language(paired.user.name, person.language),
        "person_name": person.name,
        "language": person.language,
    }


# --- the code


async def invite(person: Person) -> InviteCode:
    """For the user to send. It works once, and replaces the one before."""
    if person.stopped_at:
        raise HTTPException(409, Refusal.STOPPED)
    code = secrets.token_urlsafe(32)
    ends = (datetime.now(UTC) + INVITE_LASTS).replace(microsecond=0)
    await store.save_invite(person.id, fingerprint(code), ends)
    return InviteCode(code=code, expires_at=ends)


# When each address sent a wrong code. In memory, so each server counts its own. The codes are far
# too long to guess anyway: this only stops someone from keeping the database busy with it.
_wrong: defaultdict[str, list[float]] = defaultdict(list)


def address_of(request: Request) -> str:
    """Vercel writes this header itself, so a visitor can't make one up there."""
    sent = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return sent or (request.client.host if request.client else "")


async def waiting(request: Request, code: str) -> store.Paired:
    """Whose code it is. Used, expired, unknown and never made all look the same."""
    now, address = time.monotonic(), address_of(request)
    for known in list(_wrong):
        _wrong[known] = [when for when in _wrong[known] if now - when < WRONG_CODES_IN]
        if not _wrong[known]:
            del _wrong[known]
    if len(_wrong.get(address, [])) >= WRONG_CODES:
        raise HTTPException(429, "Too many wrong codes")
    found = await store.find_invite(fingerprint(code))
    if found is None or found.user.expired:
        _wrong[address].append(now)
        raise HTTPException(404, "This code doesn't work any more")
    if found.person.stopped_at:
        raise HTTPException(409, Refusal.STOPPED)
    return found


@router.get("/invite")
async def read_invite(request: Request, code: str = "") -> InviteView:
    found = await waiting(request, code)
    return InviteView(**names(found), is_adult=found.person.is_adult)


@router.post("/pair")
async def pair(request: Request, wanted: Pair) -> PairedView:
    """They press "I agree" on their own phone, and that is their consent to be called.

    Someone under 18 can't give it alone. Their phone is paired, but it rings only once the user
    has noted a parent's yes, as for any other call.
    """
    check(wanted.platform, wanted.push_token)
    found = await waiting(request, wanted.code)
    if not await store.take_invite(fingerprint(wanted.code)):
        raise HTTPException(404, "This code doesn't work any more")
    token = secrets.token_urlsafe(32)
    person = found.person
    await store.pair_device(person.id, fingerprint(token), wanted.platform, wanted.push_token)
    if person.is_adult:
        await store.record_consent(person.id)  # does nothing if they have just said stop
    return PairedView(device_token=token, **names(found))


def check(platform: str, push_token: str) -> None:
    if not PUSH_TOKENS[push.Platform(platform)].fullmatch(push_token):
        raise HTTPException(422, "That isn't a push token")


# --- a paired phone


async def my_device(authorization: Annotated[str, Header()] = "") -> store.Device:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() == "bearer" and token:
        found = await store.find_device(fingerprint(token))
        if found and not found.user.expired:
            return found
    # Not 404: the app forgets its pairing on this answer, and any missing page gives a 404.
    raise HTTPException(401, "This phone isn't paired")


MyDevice = Annotated[store.Device, Depends(my_device)]


@router.get("/device")
async def read_device(device: MyDevice) -> DeviceView:
    return DeviceView(**names(device), stopped=device.person.stopped_at is not None)


@router.put("/device", status_code=204)
async def new_push_token(device: MyDevice, new: NewToken) -> None:
    check(device.platform, new.push_token)
    await store.change_push_token(device.id, new.push_token)


@router.delete("/device", status_code=204)
async def unpair(device: MyDevice) -> None:
    await store.forget_device(device.id)


@router.post("/stop", status_code=204)
async def stop(device: MyDevice) -> None:
    """ "Stop calling me", for good, as if they had said it on a call."""
    await store.stop_calls(device.person.id)


# --- ringing


async def ring(call_id: UUID, user: store.User, person: Person) -> bool:
    """Whether at least one of their phones was sent a ring. Call it only after every other check.

    The link works either way, so nothing that goes wrong here may stop the call.
    """
    now = datetime.now(UTC)
    if not push.services() or not may_ring(person, now):
        return False
    call = push.Ring(
        call_id=call_id,
        user_name=in_language(user.name, person.language),
        language=person.language,
        expires_at=now + RING_LASTS,
    )
    try:
        phones = await store.phones_to_ring(person.id, now - RING_LASTS)
        if not phones:
            return False
        answers = await push.send([(one.platform, one.push_token) for one in phones], call)
        for phone, answer in zip(phones, answers, strict=True):
            if answer is push.Sent.GONE:
                await store.forget_device(phone.id)
    except store.StoreError as error:
        logger.warning("a ring failed (%s)", type(error).__name__)
        return False
    return push.Sent.YES in answers
