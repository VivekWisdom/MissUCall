"""The AI rings an ordinary phone. Only while the server's settings allow it, and only for a press.

We keep numbers as keyed hashes, which can't be turned back, so the user types the number for each
call. It must be the one saved for this person. It goes to Sarvam and nowhere else.
"""

import hashlib
import hmac
import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError

from .. import notify, phone_line, store
from ..core import availability, incoming, limits
from ..core.language import Language, in_language
from ..core.ring_out import NoRing, day_of, opening, why_not_ring
from ..core.rules import Person, Refusal
from ..sarvam import ring_out
from ..stores import ring_out as rings
from .help import MyUser

logger = logging.getLogger("missucall.ring_out")
router = APIRouter()

COUNTRY = "+91"  # calls stay inside India's network
HEARD_WITHIN = timedelta(minutes=10)  # the longest call, and the time Sarvam takes to tell us
WEBHOOK = f"{notify.SITE}/api/line/rang"


class RingView(BaseModel):
    on: bool = False  # off: the screen shows nothing about it
    cannot: Refusal | NoRing | None = None
    # The one try today: null if it is still to come.
    state: Literal["ringing", "connected", "no_answer", "busy", "failed", "unknown"] | None = None


class RingThem(BaseModel, extra="forbid"):
    phone: Annotated[str, Field(max_length=40)]
    confirmed: bool = False  # the user knows it is outside the times that suit them


class Rang(BaseModel):
    """What Sarvam tells us after the attempt."""

    class Webhook(BaseModel):
        metadata: dict | None = None

    class Said(BaseModel):
        role: str
        en_text: str | None = None
        indic_text: str | None = None

    attempt_id: str
    status: Literal["connected", "no_answer", "busy", "failed"]
    interaction_id: str | None = None
    webhook_config: Webhook | None = None
    interaction_transcript: list[Said] | None = None


async def my_person(person_id: int, user: MyUser) -> Person:
    from . import app

    return await app.my_person(person_id, user)


MyPerson = Annotated[Person, Depends(my_person)]


def may_use(user: store.User) -> tuple[ring_out.Settings, phone_line.Settings] | None:
    """Both settings, or None while this is off. Never for a space that ends by itself."""
    using, line = ring_out.settings(), phone_line.settings()
    return (using, line) if using and line and user.expires_at is None else None


# --- the ticket: which ring it was, and proof that it is one of ours. Sarvam doesn't sign these.


def ticket_for(ring_id: UUID, line: phone_line.Settings) -> str:
    proof = hmac.new(line.hook_secret.encode(), f"ring:{ring_id}".encode(), hashlib.sha256)
    return f"{ring_id}.{proof.hexdigest()}"


def ring_of(ticket: object, line: phone_line.Settings) -> UUID | None:
    try:
        ring_id = UUID(str(ticket).partition(".")[0])
    except ValueError:
        return None
    right = hmac.compare_digest(ticket_for(ring_id, line).encode(), str(ticket).encode())
    return ring_id if right else None


# --- the user's side


async def today_with(person: Person, now: datetime) -> RingView:
    last = await rings.latest(person.id)
    state = None
    if last and day_of(person, last.created_at) == day_of(person, now):
        silent = last.state == "ringing" and now - last.created_at > HEARD_WITHIN
        state = "unknown" if silent else last.state
    return RingView(on=True, cannot=why_not_ring(person, now), state=state)


@router.get("/api/people/{person_id}/phone-ring")
async def read_ring(user: MyUser, person: MyPerson) -> RingView:
    return await today_with(person, datetime.now(UTC)) if may_use(user) else RingView()


@router.post("/api/people/{person_id}/phone-ring", status_code=204)
async def ring_their_phone(user: MyUser, person: MyPerson, wanted: RingThem) -> None:
    """One press, one call, one try."""
    from .app import OUTSIDE_THEIR_TIMES

    if not (found := may_use(user)):
        raise HTTPException(404, "The AI doesn't ring phones here")
    using, line = found
    now = datetime.now(UTC)
    if reason := why_not_ring(person, now):
        raise HTTPException(409, reason)
    if availability.suits_now(person, now) is False and not wanted.confirmed:
        raise HTTPException(409, OUTSIDE_THEIR_TIMES)
    phone = await their_number(user, person, wanted.phone, line)
    # First the day's one try, then the limits: whatever fails from here on, nobody is rung twice.
    ring_id = await rings.claim(person.id, day_of(person, now))
    if ring_id is None:
        raise HTTPException(409, "rang_today")
    # `allow` lets the owner through. These calls have a limit for everyone.
    if reason := await store.use(limits.Kind.RING_OUT, user):
        await rings.give_back(ring_id)
        raise HTTPException(429, reason)
    language = Language(person.language)
    name = incoming.first_name(in_language(user.name, language))
    says, ticket = opening(user.name, language), ticket_for(ring_id, line)
    try:
        attempt = await ring_out.place(using, phone, language, says, name, ticket, WEBHOOK)
    except ring_out.NotPlaced as error:
        logger.warning("a phone wasn't rung (%s)", error)
        await rings.end(ring_id, "failed")
        raise HTTPException(502, "It couldn't be rung") from None
    if attempt:
        await rings.placed(ring_id, attempt)


async def their_number(
    user: store.User, person: Person, typed: str, line: phone_line.Settings
) -> str:
    """Only the number saved for this very person, so that a slip can't ring a stranger."""
    try:
        phone = incoming.clean_phone(typed)
    except ValueError:
        raise HTTPException(422, "Not a phone number") from None
    known = await store.find_by_phone(user.id, incoming.phone_key(phone, line.phone_secret))
    if known is None or known.id != person.id:
        raise HTTPException(409, "other_number")
    if not phone.startswith(COUNTRY):
        raise HTTPException(409, "other_country")
    return phone


# --- Sarvam's side


@router.post("/api/line/rang", status_code=204)
async def it_rang(request: Request, tasks: BackgroundTasks) -> None:
    """How it went. Read once, and never logged or kept."""
    from .app import body_of, the_line

    line, body = the_line(), await body_of(request)
    try:
        sent = Rang.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Not a finished call") from None  # its text would repeat the call
    metadata = (sent.webhook_config and sent.webhook_config.metadata) or {}
    ring_id = ring_of(metadata.get("ring"), line)
    ring = await rings.find(ring_id) if ring_id else None
    if ring is None or ring.attempt_id not in (None, sent.attempt_id):
        raise HTTPException(403, "Not allowed")
    turns = [
        (each.role == "user", text)
        for each in sent.interaction_transcript or []
        if (text := (each.indic_text or each.en_text or "").strip())
    ]
    spoke = sent.status == "connected" and any(by_them for by_them, _ in turns)
    if spoke:
        call = incoming.Finished(
            id=incoming.id_for(sent.interaction_id or sent.attempt_id),
            phone=ring.person.phone_ending or "",
            at=ring.created_at,
            turns=turns,
            by_us=True,
        )
        # Before the ring is marked: if this fails, Sarvam's next delivery can still bring it.
        if await rings.they_answered(call.id, ring.person.id, call.at):
            tasks.add_task(phone_line.take, call, ring.user, ring.person)
    await rings.end(ring.id, sent.status)
