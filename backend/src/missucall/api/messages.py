"""Messages in the user's own cloned voice, for one person. Off unless OWN_VOICE_MESSAGES=1.

The user types or says it, sees it in the other language, hears it, and only then can send it. The
person opens a link, hears the AI and then the message as one clip, and answers by talking. No sound
is kept on either side, and nothing here logs a word.
"""

import logging
import os
import secrets
import wave
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Request, Response
from pydantic import AfterValidator, BaseModel, Field

from .. import notify, store
from ..core import decisions, incoming, limits, message
from ..core.age import pace
from ..core.flow import Event, State
from ..core.language import Language, in_language
from ..core.message import Message
from ..core.openings import pick_voice
from ..core.rules import Person, why_not_call, why_not_reach
from ..sarvam import dictate, prism, translate, voice
from ..stores import messages as sent_ones
from .phone import fingerprint
from .who import MyPerson, MyUser

logger = logging.getLogger("missucall.messages")
router = APIRouter(prefix="/api")

CHECK_SECONDS = 6  # they wait for this one, but a stop or an emergency must not be missed
APPROVAL = "X-Approval"


def is_on() -> bool:
    return os.environ.get("OWN_VOICE_MESSAGES") == "1"


def only_if_on() -> None:
    if not is_on():
        raise HTTPException(404, "There are no messages")


def _words(value: str) -> str:
    if not (cleaned := message.clean(value)):
        raise ValueError("nothing to say")
    return cleaned


Words = Annotated[str, Field(max_length=message.LONGEST), AfterValidator(_words)]


class Typed(BaseModel, extra="forbid"):
    text: Words


class Draft(BaseModel):
    """What the voice would say. Nothing is saved yet."""

    wrote: str
    says: str
    language: Language
    back: str | None  # `says` in the user's language again. None: it wasn't translated


class ToHear(BaseModel, extra="forbid"):
    wrote: Words
    # A translation can be longer than what was typed.
    says: Annotated[str, Field(max_length=3 * message.LONGEST), AfterValidator(_words)]


class ToSend(ToHear):
    approval: Annotated[str, Field(max_length=200)]


class Link(BaseModel):
    code: str
    language: Language


class SentView(BaseModel):
    id: UUID
    wrote: str
    created_at: datetime
    opened_at: datetime | None
    answer: str | None  # as they said it
    answer_shown: str | None  # in the language of the user's screens
    answered_at: datetime | None
    urgent: bool


class Answered(BaseModel):
    person_id: int
    name: str
    urgent: bool


class Code(BaseModel, extra="forbid"):
    """In the body and never in the address, so that it is in no log."""

    code: Annotated[str, Field(min_length=1, max_length=200)]


class Waiting(BaseModel):
    user_name: str
    language: Language
    can_answer: bool


class Understood(BaseModel):
    text: str
    emergency: bool
    stopped: bool


# --- the user


def refuse_if_not_allowed(person: Person) -> None:
    if reason := why_not_call(person, datetime.now(UTC)):
        raise HTTPException(409, reason)


def the_message(user: store.User, person: Person, wrote: str, says: str) -> Message:
    """In the user's own voice, or not at all: there is no other voice for this."""
    chosen = pick_voice(user.voices, person.opening_style)
    if not chosen or not user.voice_consent_at:
        raise HTTPException(409, "no_voice")
    return Message(person.id, wrote, says, person.language, chosen.voice_id)


async def spoken(user: store.User, person: Person, wanted: Message) -> bytes:
    """The AI's fixed line and the message as one clip, so the line can't be left out."""
    name = in_language(user.name, wanted.language)
    speed = pace(person.speak_slower)
    sarvam = voice.client()
    first = await voice.companion_clip(
        sarvam, message.before(name, wanted.language), wanted.language, speed
    )
    then = await voice.in_own_voice(sarvam, wanted, speed)
    try:
        return voice.joined(first.path.read_bytes(), then)
    except (ValueError, wave.Error):
        raise HTTPException(502, "The sound couldn't be read") from None


def sound(clip: bytes, **headers: str) -> Response:
    return Response(clip, media_type="audio/wav", headers={"Cache-Control": "no-store"} | headers)


@router.post("/people/{person_id}/messages/say")
async def write_it_down(request: Request, user: MyUser, person: MyPerson) -> Typed:
    """What the user said, for them to correct. It saves nothing."""
    from .app import spoken as said
    from .app import written_down

    only_if_on()
    found = await written_down(user, await said(request), [person.name])
    return Typed(text=message.clean(found.text)[: message.LONGEST])


@router.post("/people/{person_id}/messages/draft")
async def draft(user: MyUser, person: MyPerson, typed: Typed) -> Draft:
    from .app import allow

    only_if_on()
    refuse_if_not_allowed(person)
    theirs, mine = Language(person.language), Language(user.language)
    # Hindi and Marathi share an alphabet, so there the language of the screens decides.
    usual = mine if mine in (Language.HINDI, Language.MARATHI) else theirs
    written = incoming.language_of(typed.text, usual)
    if written is theirs:
        return Draft(wrote=typed.text, says=typed.text, language=theirs, back=None)
    await allow(limits.Kind.TRANSLATE, user)
    sarvam = voice.client()
    says = await translate.message(sarvam, written, theirs, typed.text)
    back = says and await translate.message(sarvam, theirs, written, says)
    if not says or not back:
        # Without it in their own language, the user couldn't know what they approve.
        raise HTTPException(422, "not_translated")
    return Draft(wrote=typed.text, says=message.clean(says), language=theirs, back=back)


@router.post("/people/{person_id}/messages/hear")
async def hear(user: MyUser, person: MyPerson, wanted: ToHear) -> Response:
    """Exactly what the person will hear. The approval comes with it, and only fits this."""
    from .app import allow

    only_if_on()
    refuse_if_not_allowed(person)
    found = the_message(user, person, wanted.wrote, wanted.says)
    await allow(limits.Kind.MESSAGE, user)
    clip = await spoken(user, person, found)
    approval = message.heard(os.environ["LIVEKIT_API_SECRET"], found, datetime.now(UTC))
    return sound(clip, **{APPROVAL: approval})


@router.post("/people/{person_id}/messages", status_code=201)
async def send(user: MyUser, person: MyPerson, wanted: ToSend) -> Link:
    """Makes the link, which the user sends themselves. Only for what they have just heard."""
    only_if_on()
    refuse_if_not_allowed(person)
    found = the_message(user, person, wanted.wrote, wanted.says)
    secret = os.environ["LIVEKIT_API_SECRET"]
    if not message.was_heard(secret, found, wanted.approval, datetime.now(UTC)):
        raise HTTPException(409, "hear_again")
    code = secrets.token_urlsafe(32)
    await sent_ones.add(found, fingerprint(code))
    return Link(code=code, language=found.language)


@router.get("/people/{person_id}/messages")
async def read_sent(person: MyPerson) -> list[SentView]:
    only_if_on()
    return [SentView(**row) for row in await sent_ones.sent_to(person.id)]


@router.delete("/people/{person_id}/messages/{message_id}", status_code=204)
async def take_back(person: MyPerson, message_id: UUID) -> None:
    """Its link stops working too."""
    await sent_ones.forget(person.id, message_id)


@router.get("/messages/answers")
async def new_answers(user: MyUser) -> list[Answered]:
    """For Today: who answered in the last two days."""
    if not is_on():
        return []
    found: dict[int, Answered] = {}
    for row in await sent_ones.answered_lately(user.id):
        who = row["people"]
        one = found.setdefault(
            who["id"], Answered(person_id=who["id"], name=who["name"], urgent=False)
        )
        one.urgent = one.urgent or row["urgent"]
    return list(found.values())


# --- the person who got it. The code from the link is all they need


async def waiting(code: str) -> sent_ones.Sent:
    only_if_on()
    found = await sent_ones.find(fingerprint(code))
    now = datetime.now(UTC)
    if found is None or found.user.expired or now - found.created_at > message.LINK_LASTS:
        raise HTTPException(404, "This link has expired")
    if reason := why_not_reach(found.person, now):
        raise HTTPException(409, reason)
    return found


@router.post("/messages/open")
async def open_it(sent: Code) -> Waiting:
    found = await waiting(sent.code)
    language = found.message.language
    return Waiting(
        user_name=in_language(found.user.name, language),
        language=language,
        can_answer=found.answers < message.ANSWERS,
    )


@router.post("/messages/listen")
async def listen(sent: Code) -> Response:
    from .app import allow

    found = await waiting(sent.code)
    if message.fingerprint(found.message) != found.approved:
        logger.error("a message is not what its sender approved, so it isn't spoken")
        raise HTTPException(404, "This link has expired")
    await allow(limits.Kind.HEARD, found.user)
    if not await sent_ones.take_open(found):
        raise HTTPException(429, limits.TooMany.YOURS)
    return sound(await spoken(found.user, found.person, found.message))


@router.post("/messages/answer")
async def answer(request: Request, x_code: Annotated[str, Header()]) -> Understood:
    """Written down, checked, and passed on. The clip goes to Sarvam and is then dropped."""
    from .app import allow
    from .app import spoken as said

    found = await waiting(x_code)
    clip = await said(request)
    await allow(limits.Kind.HEARD, found.user)
    if not await sent_ones.take_answer(found):
        raise HTTPException(429, limits.TooMany.YOURS)
    written = await dictate.write_down(clip, [found.person.name, found.user.name])
    if not written.text:
        raise voice.BadRecording(voice.Problem.SILENT, "We couldn't hear anything. Try again.")
    language = incoming.language_of(written.text, found.message.language)  # they may switch
    emergency, stopped = await _safety(written.text, language, found.message.says)
    if emergency:
        # Before anything is saved, so that nothing can hold it up.
        about = notify.Note(notify.Kind.EMERGENCY, found.person, str(found.id), joinable=False)
        await notify.tell(found.user, about)
    if stopped:
        await store.stop_calls(found.person.id)
    await sent_ones.save_answer(found, written.text, urgent=emergency)
    if not emergency:
        await notify.tell(
            found.user, notify.Note(notify.Kind.ANSWERED, found.person, str(found.id))
        )
    whole = "\n".join(filter(None, [found.answer, written.text]))
    theirs = Language(found.user.language)
    if theirs is not language and (
        shown := await translate.message(voice.client(), language, theirs, whole)
    ):
        await sent_ones.save_translation(found, shown)
    return Understood(text=written.text, emergency=emergency, stopped=stopped)


async def _safety(text: str, language: Language, asked: str) -> tuple[bool, bool]:
    """Whether they may need help, and whether they asked us to stop. Both can be true. If the
    check fails nothing is passed on, and they are asked to say it again."""
    answers = await prism.ask_safely(
        CHECK_SECONDS,
        voice.client(),
        decisions.questions(State.OPENING, language),  # the two safety questions
        prism.turn(text, language, asked),
    )
    if answers is None:
        raise HTTPException(502, "It couldn't be checked")
    event = decisions.read(State.OPENING, answers, language, text)
    stops = decisions.asks_to_stop(State.OPENING, answers, language, text)
    return event is Event.EMERGENCY, stops
