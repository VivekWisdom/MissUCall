"""Connecting two accounts, so that each can ring the other.

An invite is made on one person's page and sent by the user. Accepting it is the consent, and either
of the two can end it. Nobody learns anything the other keeps: an answer here holds only the name
the sender gave themselves.
"""

import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, HTTPException
from pydantic import AfterValidator, BaseModel, Field

from .. import store
from ..core import limits
from ..core.language import OFFERED, Language
from ..core.rules import Person, Refusal
from ..stores import accounts, my_hours
from . import phone
from .my_hours import _known as known_zone
from .who import MyAccount, MyPerson, me

router = APIRouter(prefix="/api")
GONE = HTTPException(404, "gone")

Code = Annotated[str, Field(min_length=20, max_length=100)]
Zone = Annotated[str, AfterValidator(known_zone)]


class Sender(BaseModel, extra="forbid"):
    adult: Literal[True]  # an account is for people of 18 and over
    timezone: Zone  # for their own hours, if they haven't chosen any


class Invite(BaseModel):
    code: str


class Looking(BaseModel, extra="forbid"):
    code: Code


class Found(BaseModel):
    name: str  # what the sender calls themselves
    state: Literal["open", "own", "already"]
    knows: bool  # the one looking has a row for them from before


class Accepted(Sender):
    code: Code
    agreed: Literal[True]
    person_id: int | None = None  # someone on their list already
    relation: Annotated[str, Field(min_length=1, max_length=40)] | None = None  # else a new one


class NewlyConnected(BaseModel):
    person_id: int


def connected(person: Person) -> bool:
    side = person.their_side
    return bool(side and side.agreed and person.consent_at and not person.stopped_at)


async def _they_are_adult(user: store.User, sent: Sender) -> None:
    """Kept with the time, like every other consent. Their zone only if they never gave one."""
    values = {"adult_said_at": store._now()}
    if not (await my_hours.read(user.id)).timezone:
        values["timezone"] = sent.timezone
    await store.change_user(user.id, **values)


@router.post("/people/{person_id}/connect")
async def invite(user: MyAccount, person: MyPerson, sent: Sender) -> Invite:
    """A link for this one person. Making it connects nobody, and we send nothing."""
    from .app import allow

    if person.is_practice or not person.is_adult:
        raise HTTPException(409, "adults_only")
    if connected(person):
        raise HTTPException(409, "already")
    # Someone who told us to stop has no account that could say yes again, unless they had one.
    if person.stopped_at and not person.linked_user_id:
        raise HTTPException(409, Refusal.STOPPED)
    if person.stop_heard_at:
        raise HTTPException(409, Refusal.MAY_HAVE_STOPPED)
    await allow(limits.Kind.INVITE, user)
    await _they_are_adult(user, sent)
    code = secrets.token_urlsafe(32)
    await accounts.save_invite(person.id, phone.fingerprint(code))
    return Invite(code=code)


def _still_open(found: store.Paired, user: store.User) -> bool:
    """It was made for one person, who may have got another account or said stop since."""
    person = found.person
    if not person.is_adult:
        return False
    if person.linked_user_id:
        return person.linked_user_id == user.id
    return not person.stopped_at


@router.post("/connect/look")
async def look(sent: Looking, space: Annotated[str | None, Cookie()] = None) -> Found:
    """Who sent it. In the body, so that the code stays out of every log."""
    found = await accounts.find_invite(phone.fingerprint(sent.code))
    if found is None:
        raise GONE
    try:
        user = await me(space)
    except HTTPException:
        return Found(name=found.user.name, state="open", knows=False)  # they sign in next
    if found.user.id == user.id:
        return Found(name=found.user.name, state="own", knows=False)
    if not _still_open(found, user):
        raise GONE
    mine = await accounts.find_linked(user.id, found.user.id)
    state = "already" if mine and connected(mine) else "open"
    return Found(name=found.user.name, state=state, knows=mine is not None)


async def _chosen(user: store.User, sent: Accepted) -> Person | None:
    """The person they picked from their own list, or None for someone new. Changes nothing."""
    if sent.person_id is None:
        if not sent.relation or not sent.relation.strip():
            raise HTTPException(422, "Who are they to you?")
        if user.is_visitor and len(await store.people_of(user.id)) >= limits.PEOPLE:
            raise HTTPException(429, limits.TooMany.YOURS)
        return None
    person = await store.find_person(user.id, sent.person_id)
    if person is None or person.is_practice or person.linked_user_id or not person.is_adult:
        raise HTTPException(404, "No such person")
    if person.stopped_at or person.stop_heard_at:
        raise HTTPException(409, Refusal.STOPPED)
    return person


async def _add(user: store.User, sender: store.User, sent: Accepted) -> Person:
    spoken = {"language": user.language} if Language(user.language) in OFFERED else {}
    return await store.add_person(
        user.id,
        name=sender.name,
        relation=sent.relation.strip(),
        timezone=sent.timezone,  # their own: where the other one is stays with the other one
        is_adult=True,
        **spoken,
    )


@router.post("/connect/accept")
async def accept(user: MyAccount, sent: Accepted) -> NewlyConnected:
    """Their yes, which counts for both ways."""
    code = phone.fingerprint(sent.code)
    found = await accounts.find_invite(code)
    if found is None:
        raise GONE
    if found.user.id == user.id:
        raise HTTPException(409, "own")
    if not _still_open(found, user):
        raise GONE
    mine = await accounts.find_linked(user.id, found.user.id)
    if mine and connected(mine):
        raise HTTPException(409, "already")
    if mine and not mine.is_adult:
        raise HTTPException(409, "adults_only")
    mine = mine or await _chosen(user, sent)
    if not await accounts.take_invite(code):
        raise GONE
    mine = mine or await _add(user, found.user, sent)
    await _they_are_adult(user, sent)
    # The sender may have had another row for them, from before.
    theirs = await accounts.find_linked(found.user.id, user.id) or found.person
    # One alone lets nobody ring: `why_not_call` needs both.
    await accounts.link(theirs.id, user.id)
    await accounts.link(mine.id, found.user.id)
    return NewlyConnected(person_id=mine.id)


@router.delete("/people/{person_id}/connection", status_code=204)
async def end(person: MyPerson, user: MyAccount) -> None:
    if not person.linked_user_id:
        raise HTTPException(404, "Not connected")
    await accounts.end(user.id, person.linked_user_id)
    await accounts.forget_invite(person.id)
