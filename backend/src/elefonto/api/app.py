"""HTTP API: start a call, let each side in, and show the user what is happening."""

import asyncio
import hashlib
import hmac
import logging
import os
import secrets
import time
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from datetime import time as clock
from typing import Annotated, Literal
from urllib.parse import urlencode
from uuid import UUID
from zoneinfo import ZoneInfo, available_timezones

import aiohttp
import httpx
from fastapi import (
    BackgroundTasks,
    Cookie,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Request,
    Response,
)
from fastapi.responses import JSONResponse, RedirectResponse
from livekit import api
from pydantic import AfterValidator, BaseModel, Field, ValidationError
from sarvamai.core.api_error import ApiError

from .. import faults, notify, phone_line, push, sign_in, store
from ..config import agent_name, app_name, local_owner, owner_code, phone_id
from ..core import (
    availability,
    incoming,
    interpreter,
    letter,
    limits,
    month,
    openings,
    recap,
    reminders,
    thread,
    today,
    translation,
)
from ..core.age import STARTS_SLOW, AgeGroup, is_adult
from ..core.availability import Availability
from ..core.flow import Outcome, State
from ..core.language import OFFERED, Language, in_language, is_made_up
from ..core.lines import clean_name
from ..core.openings import Style, Voice
from ..core.rules import Person, Refusal, why_not_call
from ..core.setup import SetupStep
from ..core.words.samples import SAMPLES
from ..rooms import (
    ANSWER_TOPIC,
    DECLINE,
    HOST,
    NO_TRANSLATION,
    RELATIVE,
    CallStatus,
    room_name,
)
from ..sarvam import dictate, translate, voice
from ..sarvam import letter as reader
from ..sarvam import month as chooser
from ..stores import accounts as linked
from ..stores import help as alerts
from ..stores import line as lines
from ..stores import messages as own_messages
from ..stores import own_phones
from ..stores import trust as stops
from . import accounts, circles, direct, messages, my_hours, own_phone, phone, ring_out, trust
from . import help as helping
from . import line as line_switches

logger = logging.getLogger("elefonto.api")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(phone.router)
app.include_router(helping.router)
app.include_router(trust.router)
app.include_router(own_phone.router)
app.include_router(my_hours.router)
app.include_router(accounts.router)
app.include_router(direct.router)
app.include_router(messages.router)
app.include_router(circles.router)
app.include_router(line_switches.router)
app.include_router(ring_out.router)

CAN_JOIN = {State.CHECKING_ME, State.COMPANION, State.SHARING}
LINK_LASTS = timedelta(hours=1)  # a link is for this ring, not a standing way in
OWNER = "demo"
COOKIE = "space"
SIGN_IN_COOKIE = "sign_in"  # the proof key, only while the user is at Google
SIGNED_IN = "s."  # how a signed-in browser's cookie starts. The other tokens have no dot
SIGNED_IN_FOR = timedelta(days=90)
SIGN_IN_TAKES = timedelta(minutes=10)
COME_BACK_TO = {"connect": "/connect"}  # after signing in. Never an address from a link
OUTSIDE_THEIR_TIMES = "outside_their_times"  # not a refusal: the user can confirm and go ahead
LARGEST_RECORDING = 5_000_000  # bytes; 30 seconds of 24 kHz mono is 1.4 MB


class Ring(BaseModel):
    person_id: int | None = None  # nobody given means the practice person
    confirmed: bool = False  # the user knows it is outside the times that suit them


class NewCall(BaseModel):
    id: UUID
    host_key: str
    person: str
    language: Language  # of the call, for the link
    rings: bool  # their phone has the app, and was sent a ring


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
    mood_reason_code: recap.FixedReason | None = None  # None when it comes from their notes
    notes: list[SharedNote] = []
    question: str | None = None
    suggested_at: datetime | None = None
    trend: list[recap.Mood] = []  # oldest first, empty until there are three
    call_today: bool = False


def _known_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("not a time zone")
    return value


def _offered(value: Language) -> Language:
    if value not in OFFERED:
        raise ValueError("calls aren't offered in this language")
    return value


Name = Annotated[str, AfterValidator(clean_name)]
CallLanguage = Annotated[Language, AfterValidator(_offered)]
TimeZone = Annotated[str, AfterValidator(_known_timezone)]


def _phone(value: str) -> str:
    return incoming.clean_phone(value) if value.strip() else ""


Phone = Annotated[str, AfterValidator(_phone)]


class PersonEdit(BaseModel, extra="forbid"):
    """What the user may set. Consent, stop and mood refusals are deliberately not here."""

    name: Name | None = None  # what the user calls them; the AI says it too
    relation: Name | None = None
    timezone: TimeZone | None = None
    language: CallLanguage | None = None  # of the call
    age_group: AgeGroup | None = None  # also decides is_adult
    speak_slower: bool | None = None
    wait_longer: bool | None = None
    every_days: Annotated[int, Field(ge=1, le=90)] | None = None
    availability: Availability | None = None
    opening_style: Style | None = None
    mood_enabled: bool | None = None
    translate_calls: bool | None = None
    last_talked_on: date | None = None
    phone: Phone | None = None  # to know them when they ring. Empty takes it away


class NewPerson(PersonEdit):
    name: Name
    relation: Name
    timezone: TimeZone  # no default: a wrong guess would call them at night
    age_group: AgeGroup  # no default: chat and mood are for adults only, so someone has to say


class Agreed(BaseModel):
    agreed: Literal[True]


class PersonView(BaseModel):
    id: int
    name: str
    relation: str
    timezone: str
    language: Language
    is_adult: bool
    age_group: AgeGroup | None
    speak_slower: bool
    wait_longer: bool
    is_practice: bool
    every_days: int
    availability: Availability  # without what is over
    suits_now: bool | None  # None: the user hasn't said, or it is the practice person
    good_today: list[availability.Slot] | None  # what is left of today's date where they live
    next_good: availability.Slot | None
    opening_style: Style
    mood_enabled: bool
    translate_calls: bool
    phone_ending: str | None
    mood_refused: bool
    consent_at: datetime | None
    stopped: bool
    connection: Literal["none", "on", "ended"]  # with an account of their own
    may_have_stopped: bool  # our calls are paused until the user has asked them
    days_since: int | None
    cannot_ring: Refusal | None


class PastRecap(RecapView):
    id: UUID
    created_at: datetime
    is_sample: bool
    incoming: bool  # they rang, and the AI took the call


class PersonDetail(PersonView):
    recaps: list[PastRecap]  # newest first
    trend: list[recap.Mood]
    better_time: today.BetterTime | None  # from their last call, for the user to add


class SuggestionView(BaseModel):
    person: PersonView
    reason: today.Reason
    better_time: str | None
    question: str | None


class ReminderEdit(BaseModel, extra="forbid"):
    """The day and time are on the user's own clock."""

    person_id: int
    date: date
    time: clock | None = None  # None: any time that day
    timezone: TimeZone
    note: Annotated[str, Field(max_length=reminders.NOTE_LENGTH)] | None = None
    repeat: reminders.Repeat | None = None


class ReminderView(BaseModel):
    id: int
    starts: date
    note: str | None
    repeat: reminders.Repeat | None


class EntryView(BaseModel):
    person_id: int
    name: str
    kind: reminders.Kind
    date: date
    time: str | None  # "18:30"
    outside_hours: bool  # the app can't ring them then
    ask_time: bool = False  # from a week plan, which knew no time that suits
    reminder: ReminderView | None


class TalkedView(BaseModel):
    person_id: int
    name: str
    date: date


class CalendarView(BaseModel):
    ahead: list[EntryView]
    talked: list[TalkedView]  # days in the last month when they talked
    planned: list[circles.PlannedCall]  # calls that others make, from a week plan


class SavedReminder(BaseModel):
    id: int


class SameTimeView(BaseModel):
    """What to offer after a talk, on the user's clock."""

    date: date
    time: str
    moved: bool  # to the nearest time that suits them


class Fits(BaseModel):
    suits: bool | None  # None: the user hasn't said what suits them
    outside_hours: bool  # the app can't ring them then


class HeardReminder(BaseModel):
    """What we understood. Nothing is saved until the user sends a ReminderEdit."""

    said: str
    person_id: int | None
    date: date | None
    time: str | None
    note: str | None
    repeat: reminders.Repeat | None


class HeardMoment(BaseModel):
    text: str
    rough: bool  # it couldn't be tidied up


class NewMoment(BaseModel, extra="forbid"):
    text: Annotated[str, Field(min_length=1, max_length=letter.LONGEST)]
    is_letter: bool = False


class MomentView(BaseModel):
    id: int
    text: str
    created_at: datetime
    is_letter: bool
    for_jumbo: str | None  # what the AI may bring up
    told_at: datetime | None  # when the AI did. Later calls leave it out


class BeadView(BaseModel):
    date: date
    lines: list[str]


class ForJumbo(BaseModel, extra="forbid"):
    text: Annotated[str, Field(min_length=1, max_length=month.MOMENT_LENGTH)] | None


class LetterText(BaseModel):
    text: str


class LineView(BaseModel):
    text: str
    when: datetime
    yours: bool
    is_sample: bool
    is_letter: bool


class MonthView(BaseModel):
    person_id: int
    name: str
    title: str | None  # None: the screen writes a plain one
    by_model: bool  # the open model chose these lines
    lines: list[LineView]
    talked: list[datetime]


class NextUp(BaseModel):
    name: str
    in_days: int


class TodayView(BaseModel):
    suggestion: SuggestionView | None = None
    next_up: NextUp | None = None
    reminders: list[EntryView] = []  # the user's own, for today
    setup: Literal["open", "paused", "done"]


class StyleView(BaseModel):
    style: Style
    recorded: bool
    says: str  # in Hindi
    says_in: dict[Language, str]


class Me(BaseModel):
    is_visitor: bool  # their space ends by itself
    signed_in: bool
    name: str
    name_is_made_up: bool  # the one we gave them, so nobody is greeted by it
    consented: bool
    styles: list[StyleView]
    setup_step: SetupStep
    language: Language
    call_languages: list[Language]  # the ones a person can be called in
    has_line: bool  # people can ring them on a number that the AI answers
    can_translate: bool  # whether the AI may stay on a call to translate
    can_ring_phones: bool  # whether the phone app is ready, so that people can be invited to it
    sees_numbers: bool  # only the owner: how many calls ended in a real talk, and what broke
    can_send_messages: bool  # in their own cloned voice
    notify_key: str | None  # for this user's browsers. None: there are no notifications


class Setup(BaseModel):
    step: SetupStep
    paused: bool = False


class Visit(BaseModel):
    code: str | None = None  # only the owner has one


class MeEdit(BaseModel, extra="forbid"):
    name: Name | None = None
    language: Language | None = None  # of the screens


@app.exception_handler(sign_in.SignInFailed)
async def account_stays(_request: Request, _error: sign_in.SignInFailed) -> JSONResponse:
    """The account couldn't be deleted, so the space is still there and they can try again."""
    return JSONResponse({"detail": "The sign-in service didn't answer"}, status_code=502)


@app.exception_handler(store.StoreError)
async def database_down(_request: Request, _error: store.StoreError) -> JSONResponse:
    """Without the database we can't tell who asked us to stop, so nothing goes ahead."""
    return JSONResponse({"detail": "The database didn't answer"}, status_code=503)


@app.exception_handler(api.ServerError)
@app.exception_handler(aiohttp.ClientError)
async def livekit_down(_request: Request, error: Exception) -> JSONResponse:
    """No call can start or be joined. The error's kind only: its text can hold the room's name."""
    logger.error("LiveKit didn't answer (%s)", type(error).__name__)
    await faults.note(faults.Fault.CALL)
    return JSONResponse({"detail": "The call service didn't answer"}, status_code=502)


def key_of(space: str) -> str:
    """Only a fingerprint is stored, so reading the database doesn't let anyone in."""
    fingerprint = hashlib.sha256(space.encode()).hexdigest()
    return f"{store.SIGNED_IN}{fingerprint}" if space.startswith(SIGNED_IN) else fingerprint


def user_key(space: Annotated[str | None, Cookie()] = None) -> str:
    """Whose space this browser may see. The cookie is the only way in, besides being local."""
    if local_owner():
        return OWNER
    if not space:
        raise HTTPException(401, "No space yet")
    code = owner_code()
    if code and hmac.compare_digest(space.encode(), code.encode()):
        return OWNER
    return key_of(space)


Key = Annotated[str, Depends(user_key)]


async def my_user(key: Key) -> store.User:
    user = await store.find_user(key)
    if user is None and key == OWNER:
        return await store.new_user(OWNER)
    if user is None:
        raise HTTPException(401, "This space has expired")
    return user


async def my_person(person_id: int, user: Annotated[store.User, Depends(my_user)]) -> Person:
    person = await store.find_person(user.id, person_id)
    if person is None:
        raise HTTPException(404, "No such person")
    return person


async def allow(kind: limits.Kind, user: store.User) -> None:
    """Counts what a visitor uses, and stops them at the daily limits. Never limits the owner."""
    if user.is_visitor and (reason := await store.use(kind, user)):
        raise HTTPException(429, reason)


async def in_their_language(user: store.User, person: Person, rows: list[dict]) -> list[dict]:
    """The calls' rows with what the user reads in the language of their screens.

    Each line is translated once and kept with its call. One that can't be translated stays as it
    was, so a recap is never held up or lost.
    """
    language, spoken = Language(user.language), Language(person.language)
    known = [SAMPLES.get(language, {}) | row["translations"].get(language, {}) for row in rows]
    lines, said = {}, {}  # each once, in order
    for row, words in zip(rows, known, strict=True):
        lines |= dict.fromkeys(x for x in translation.lines_in(row, language) if x not in words)
        said |= dict.fromkeys(
            x for x in translation.said_in(row, language, spoken) if x not in words
        )
    if (lines or said) and await may_translate(user):
        found = await translate.into(voice.client(), language, person, lines, said)
        for row, words in zip(rows, known, strict=True):
            mine = translation.lines_in(row, language) + translation.said_in(row, language, spoken)
            if new := {x: found[x] for x in mine if x in found and x not in words}:
                words |= new
                kept = row["translations"].get(language, {}) | new
                await store.save_translations(row["id"], row["translations"] | {language: kept})
    return [translation.put_into(row, words) for row, words in zip(rows, known, strict=True)]


async def about(user: store.User, person: Person, call: today.PastCall) -> dict:
    """The question and the better time from one call, in the user's language."""
    row = {key: getattr(call, key) for key in ("id", "question", "better_time", "translations")}
    return (await in_their_language(user, person, [row]))[0]


async def may_translate(user: store.User) -> bool:
    try:
        await allow(limits.Kind.TRANSLATE, user)
    except HTTPException:
        return False
    return True


MyUser = Annotated[store.User, Depends(my_user)]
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


def hides_hours(person: Person, reason: Refusal | None) -> bool:
    """Someone with an account chose their hours for themselves. Shown on the user's screens, they
    could be read off by looking again and again."""
    return person.linked_user_id is not None and reason is Refusal.OUTSIDE_HOURS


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


async def active_calls(livekit: api.LiveKitAPI) -> int:
    rooms = (await livekit.room.list_rooms(api.ListRoomsRequest())).rooms
    return sum(room.num_participants > 0 for room in rooms)


@app.post("/api/calls")
async def start_call(user: MyUser, ring: Ring | None = None) -> NewCall:
    if ring and ring.person_id is not None:
        person = await my_person(ring.person_id, user)
    else:
        person = await store.practice_person(user)
    if hides_hours(person, reason := why_not_call(person, datetime.now(UTC))):
        reason = None  # a link rings nobody, and answering it is still refused then
    if reason:
        raise HTTPException(409, reason)
    confirmed = ring is not None and ring.confirmed
    if availability.suits_now(person, datetime.now(UTC)) is False and not confirmed:
        raise HTTPException(409, OUTSIDE_THEIR_TIMES)
    # Said now, because otherwise only the person who opens the link would find out.
    if user.is_visitor and (reason := await store.used_up(limits.Kind.CALL, user)):
        raise HTTPException(429, reason)
    call_id = await store.new_call(person.id)
    return NewCall(
        id=call_id,
        host_key=host_key(call_id),
        person=person.name,
        language=person.language,
        # Someone with an account is rung there, by a call without the AI.
        rings=not person.linked_user_id and await phone.ring(call_id, user, person),
    )


@app.post("/api/calls/{call_id}/answer")
async def answer(call_id: UUID) -> Access:
    """The relative picks up. This is what brings the AI into the room."""
    call = await store.find_call(call_id)
    if (
        call is None
        or call.kind != "jumbo"  # between two accounts: api/direct.py
        or call.user.expired
        or datetime.now(UTC) - call.created_at > LINK_LASTS
        or call.answers >= limits.ANSWERS
    ):
        raise HTTPException(404, "This link has expired")
    refuse_if_not_allowed(call.person)
    async with api.LiveKitAPI() as livekit:
        if await active_calls(livekit) >= limits.ACTIVE_CALLS:
            raise HTTPException(429, limits.TooMany.BUSY)
    await allow(limits.Kind.CALL, call.user)
    if not await store.take_answer(call):
        raise HTTPException(404, "This link has just been answered")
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
        open_for_help = found is not None and found.state == State.HELP
        # They were told to call 112. The user may join only while they are still here.
        if open_for_help and RELATIVE not in await helping.who_is_here(livekit, call_id):
            return Status(state=State.ENDED, outcome=found.outcome)
    if found is None:
        return Status(state="waiting")
    left = max(0.0, found.join_by - time.time()) if found.join_by else None
    note = found.note
    if note and found.outcome and (call := await store.find_call(call_id)):
        # When to call back, in the person's own words.
        row = {"id": str(call_id), "better_time": note, "translations": {}}
        note = (await in_their_language(call.user, call.person, [row]))[0]["better_time"]
    return Status(state=found.state, outcome=found.outcome, note=note, seconds_left=left)


async def tell_the_ai(call_id: UUID, message: bytes) -> None:
    async with api.LiveKitAPI() as livekit:
        await livekit.room.send_data(
            api.SendDataRequest(
                room=room_name(call_id),
                data=message,
                kind=api.DataPacket.Kind.RELIABLE,
                topic=ANSWER_TOPIC,
            )
        )


@app.post("/api/calls/{call_id}/join")
async def join(call_id: Host) -> Access:
    async with api.LiveKitAPI() as livekit:
        found = await read_status(livekit, call_id)
    if found is None or found.state not in CAN_JOIN:
        raise HTTPException(409, "This call can't be joined now")
    return access(call_id, HOST)


@app.post("/api/calls/{call_id}/decline", status_code=204)
async def decline(call_id: Host) -> None:
    await tell_the_ai(call_id, DECLINE)


@app.post("/api/calls/{call_id}/no-translation", status_code=204)
async def stop_translating(call_id: UUID) -> None:
    """Either of the two can send the interpreter away. Like answering, it needs only the link."""
    await tell_the_ai(call_id, NO_TRANSLATION)


@app.get("/api/calls/{call_id}/recap")
async def read_recap(call_id: Host) -> RecapView:
    row = await store.read_recap(call_id)
    if row["recap"] == "none" and not row["outcome"]:
        return RecapView(state="writing")  # the worker hasn't saved how the call went yet
    if row["recap"] != "ready":
        return RecapView(state=row["recap"])
    moods = await store.recent_moods(row["person_id"], until=row["created_at"])
    if call := await store.find_call(call_id):
        row = (await in_their_language(call.user, call.person, [row]))[0]
    return RecapView(
        **recap_fields(row),
        trend=recap.trend(moods),
        call_today=bool(row["mood"]) and recap.should_call_today(moods),
    )


def recap_fields(row: dict) -> dict:
    fields = ("mood", "mood_reason", "question", "suggested_at")
    return {
        "state": "ready",
        "notes": row["memories"],
        "mood_reason_code": recap.fixed_reason(row["mood_reason"]),
    } | {key: row[key] for key in fields}


# --- people


def connection(person: Person) -> str:
    """Whether they have an account and are connected. Never which of the two ended it."""
    if not person.linked_user_id:
        return "none"
    return "on" if accounts.connected(person) else "ended"


def view(person: Person) -> dict:
    now = datetime.now(UTC)
    reason = why_not_call(person, now)
    return {
        **{key: getattr(person, key) for key in PersonView.model_fields if hasattr(person, key)},
        "mood_refused": person.mood_refused_at is not None,
        "stopped": person.stopped_at is not None,
        "may_have_stopped": person.stop_heard_at is not None and person.stopped_at is None,
        "days_since": today.days_since(person, now),
        "cannot_ring": None if hides_hours(person, reason) else reason,
        "connection": connection(person),
        "availability": availability.current(person, now),
        "suits_now": availability.suits_now(person, now),
        "good_today": availability.good_today(person, now),
        "next_good": availability.next_good(person, now),
    }


def changes(edit: PersonEdit, timezone: str) -> dict:
    """Database values. A day becomes noon there, or now if noon hasn't come yet."""
    apart = {"last_talked_on", "availability", "phone"}
    values = edit.model_dump(mode="json", exclude_none=True, exclude=apart)
    if edit.age_group:
        values["is_adult"] = is_adult(edit.age_group)
    now = datetime.now(UTC)
    zone = ZoneInfo(edit.timezone or timezone)
    if times := edit.availability:
        if availability.too_far(times, now):
            raise HTTPException(422, "That date is more than a year away")
        kept = availability.without_past(times, zone, now)
        values["availability"] = kept.model_dump(by_alias=True)
    if edit.phone is not None:
        values |= {"phone_key": None, "phone_ending": None}
        if edit.phone:
            line = phone_line.settings()
            if not line:
                raise HTTPException(409, "There is no phone line")
            values["phone_key"] = incoming.phone_key(edit.phone, line.phone_secret)
            values["phone_ending"] = edit.phone[-4:]
    if day := edit.last_talked_on:
        if day > now.astimezone(zone).date():
            raise HTTPException(422, "That day hasn't come yet")
        noon = datetime.combine(day, clock(12), zone)
        values["last_talked_at"] = min(noon, now).isoformat()
    return values


async def refuse_a_shared_phone(
    user: store.User, values: dict, person: Person | None = None
) -> None:
    """Two people with one number couldn't be told apart when it rings."""
    if key := values.get("phone_key"):
        other = await store.find_by_phone(user.id, key)
        if other and (person is None or other.id != person.id):
            raise HTTPException(409, "phone_taken")


async def keep_a_stop(user: store.User, values: dict) -> None:
    """Someone who said stop, was deleted and is added again with the same number still means it."""
    if key := values.get("phone_key"):
        values |= await stops.stop_kept_for(user.id, key)


async def stop_is_kept(user: store.User, values: dict) -> None:
    if values.get("phone_key") and values.get("stop_heard_at"):
        await stops.pause_is_on_their_row(user.id, values["phone_key"])


@app.get("/api/people")
async def people(user: MyUser) -> list[PersonView]:
    """Real people first, then the one the user plays."""
    await store.practice_person(user)
    found = [person for person, _ in await store.people_of(user.id)]
    return [PersonView(**view(p)) for p in sorted(found, key=lambda p: p.is_practice)]


@app.post("/api/people", status_code=201)
async def add_person(user: MyUser, new: NewPerson) -> PersonView:
    if user.is_visitor and len(await store.people_of(user.id)) >= limits.PEOPLE:
        raise HTTPException(429, limits.TooMany.YOURS)
    slow = new.age_group in STARTS_SLOW
    values = {"speak_slower": slow, "wait_longer": slow} | changes(new, new.timezone)
    await refuse_a_shared_phone(user, values)
    await keep_a_stop(user, values)
    added = await store.add_person(user.id, **values)
    await stop_is_kept(user, values)
    return PersonView(**view(added))


@app.get("/api/people/{person_id}")
async def read_person(person: MyPerson, user: MyUser) -> PersonDetail:
    rows = await in_their_language(user, person, await store.past_recaps(person.id))
    moods = [recap.Mood(row["mood"]) for row in rows if row["mood"]]
    recaps = [
        PastRecap(
            **{key: row[key] for key in ("id", "created_at", "is_sample", "incoming")},
            **recap_fields(row),
        )
        for row in rows
    ]
    calls = await store.latest_calls(person.id)
    better = today.better_time(person, calls, datetime.now(UTC))
    if better and better.said:
        call = next(call for call in calls if call.better_time == better.said)
        better = replace(better, said=(await about(user, person, call))["better_time"])
    return PersonDetail(
        **view(person),
        recaps=recaps,
        trend=recap.trend(moods),
        better_time=better,
    )


@app.patch("/api/people/{person_id}", status_code=204)
async def edit_person(user: MyUser, person: MyPerson, edit: PersonEdit) -> None:
    values = changes(edit, person.timezone)
    await refuse_a_shared_phone(user, values, person)
    if edit.phone is not None:
        await stops.remember_stop(person)  # under the number they had when they said it
        if not person.is_practice:
            await keep_a_stop(user, values)
    if values.get("is_adult", person.is_adult) != person.is_adult:
        if accounts.connected(person):
            raise HTTPException(409, "connected")  # an account is for people of 18 and over
        # They agreed to something else: a chat and a mood note, or neither of them.
        values["consent_at"] = None
    if (
        person.is_practice
        and edit.language not in (None, person.language)
        and values.get("name", person.name) == person.name
    ):
        values["name"] = in_language(person.name, edit.language)  # changes only a made-up name
    if values:
        await store.change_person(person.id, **values)
        await stop_is_kept(user, values)
    if when := values.get("last_talked_at"):
        await store.note_talk(person.id, when)


@app.delete("/api/people/{person_id}", status_code=204)
async def forget_person(person: MyPerson, user: MyUser) -> None:
    """Deletes them with their calls, moods and memories. The practice person starts afresh. A stop
    is kept first, under a hash of their number."""
    await stops.remember_stop(person)  # before the next line, which is no stop of theirs
    if person.linked_user_id:
        await linked.end(user.id, person.linked_user_id)
    await store.forget_person(person.id)


@app.post("/api/people/{person_id}/consent", status_code=204)
async def record_consent(person: MyPerson, _said_yes: Agreed) -> None:
    if person.stopped_at:
        raise HTTPException(409, Refusal.STOPPED)
    if person.linked_user_id and not person.stop_heard_at:
        raise HTTPException(409, "connected")  # they said yes themselves, in their account
    await store.record_consent(person.id)


@app.post("/api/people/{person_id}/stopped", status_code=204)
async def they_did_mean_stop(person: MyPerson) -> None:
    """The user has asked them. Only then, so that nothing else can block someone for good."""
    if not person.stop_heard_at:
        raise HTTPException(409, "They haven't asked us to stop")
    await store.stop_calls(person.id)


@app.delete("/api/people/{person_id}/consent", status_code=204)
async def withdraw_consent(person: MyPerson) -> None:
    if person.linked_user_id:
        raise HTTPException(409, "connected")  # they end the connection instead
    await store.withdraw_consent(person.id)


@app.post("/api/people/{person_id}/app-invite")
async def invite_to_app(person: MyPerson) -> phone.InviteCode:
    """A code for their phone. Making one records nothing: they agree in the app."""
    return await phone.invite(person)


@app.post("/api/people/{person_id}/talked", status_code=204)
async def we_talked(person: MyPerson) -> None:
    """The user called them on their own."""
    await store.they_talked(person.id)


@app.post("/api/people/{person_id}/not-today", status_code=204)
async def not_today(person: MyPerson) -> None:
    until = today.end_of_day(person, datetime.now(UTC))
    await store.change_person(person.id, snoozed_until=until.isoformat())


@app.get("/api/today")
async def suggest(user: MyUser) -> TodayView:
    await store.practice_person(user)
    found = await store.people_of(user.id)
    ahead = reminders.coming(found, await store.reminders_of(user.id), datetime.now(UTC), UTC)
    mine = [entry_view(one) for one in reminders.due_today(ahead, datetime.now(UTC))]
    # The practice person is only there to try things with, until a real one is added.
    found = [entry for entry in found if not entry[0].is_practice] or found
    now = datetime.now(UTC)
    setup = "paused" if user.setup_paused else "open"
    if user.setup_step is SetupStep.DONE:
        setup = "done"
    if best := today.suggest(found, now):
        calls = next(calls for person, calls in found if person.id == best.person.id)
        shown = {"better_time": best.better_time, "question": best.question}
        for field, line in shown.items():
            if line:
                call = next(call for call in calls if getattr(call, field) == line)
                shown[field] = (await about(user, best.person, call))[field]
        return TodayView(
            setup=setup,
            reminders=mine,
            suggestion=SuggestionView(
                person=PersonView(**view(best.person)),
                reason=best.reason,
                **shown,
            ),
        )
    after = today.next_up(found, now)
    next_up = after and NextUp(name=after[0].name, in_days=after[1])
    return TodayView(setup=setup, next_up=next_up, reminders=mine)


# --- the calendar


def entry_view(entry: reminders.Entry, *, ask_time: bool = False) -> EntryView:
    mine = entry.reminder
    return EntryView(
        person_id=entry.person.id,
        name=entry.person.name,
        kind=entry.kind,
        date=entry.day,
        time=entry.at and f"{entry.at:%H:%M}",
        outside_hours=entry.outside_hours,
        ask_time=ask_time,
        reminder=mine
        and ReminderView(id=mine.id, starts=mine.on_date, note=mine.note, repeat=mine.repeat),
    )


@app.get("/api/calendar")
async def read_calendar(user: MyUser, timezone: TimeZone) -> CalendarView:
    """The days ahead, and those they talked on, by the user's own clock."""
    zone = ZoneInfo(timezone)
    found, mine, plans = await asyncio.gather(
        store.people_of(user.id), store.reminders_of(user.id), circles.in_use(user.id)
    )
    planned = circles.in_calendar(plans, [person for person, _ in found], zone)
    ahead = reminders.coming(found, mine, datetime.now(UTC), zone)
    shown = {person.id: person for person, _ in found if not person.stopped_at}
    talks = await store.talks_with(list(shown))
    days = dict.fromkeys((who, when.astimezone(zone).date()) for who, when in talks)
    return CalendarView(
        ahead=[
            entry_view(one, ask_time=one.at is None and circles.is_planned(plans, one.reminder))
            for one in ahead
        ],
        talked=[TalkedView(person_id=who, name=shown[who].name, date=day) for who, day in days],
        planned=planned,
    )


async def reminder_values(user: store.User, edit: ReminderEdit) -> dict:
    """Database values. Only for the user's own people, and nobody who asked for calls to stop."""
    person = await store.find_person(user.id, edit.person_id)
    if person is None:
        raise HTTPException(404, "No such person")
    if person.stopped_at:
        raise HTTPException(409, Refusal.STOPPED)
    today_there = datetime.now(ZoneInfo(edit.timezone)).date()
    if not today_there <= edit.date <= today_there + timedelta(days=reminders.LAST_DAY):
        raise HTTPException(422, "That day has passed, or is more than a year away")
    return {
        "person_id": person.id,
        "on_date": edit.date.isoformat(),
        "at_time": edit.time and f"{edit.time:%H:%M}",
        "timezone": edit.timezone,
        "note": reminders.clean_note(edit.note),
        "repeat": edit.repeat,
    }


async def my_reminder(reminder_id: int, user: MyUser) -> reminders.Reminder:
    found = await store.reminders_of(user.id, reminder_id)
    if not found:
        raise HTTPException(404, "No such reminder")
    return found[0]


MyReminder = Annotated[reminders.Reminder, Depends(my_reminder)]


@app.get("/api/people/{person_id}/same-time")
async def same_time(user: MyUser, person: MyPerson, timezone: TimeZone) -> SameTimeView | None:
    """After the two have talked: the same time next week, if it suits them."""
    mine = await store.reminders_of(user.id)
    now = datetime.now(UTC)
    found = reminders.same_time_next_week(person, mine, now, ZoneInfo(timezone))
    return found and SameTimeView(date=found.day, time=f"{found.at:%H:%M}", moved=found.moved)


@app.get("/api/people/{person_id}/fits")
async def fits(person: MyPerson, timezone: TimeZone, date: date, time: clock) -> Fits:
    """Whether a day and time that the user chose suit them every week."""
    zone = ZoneInfo(timezone)
    moment = datetime.combine(date, time, zone)
    return Fits(
        suits=availability.usually_suits(person, moment),
        outside_hours=reminders.outside_hours(person, date, time, zone),
    )


@app.post("/api/reminders", status_code=201)
async def add_reminder(user: MyUser, new: ReminderEdit) -> SavedReminder:
    values = await reminder_values(user, new)
    people = {person.id: person for person, _ in await store.people_of(user.id)}
    now, left = datetime.now(UTC), 0
    for one in await store.reminders_of(user.id):
        if reminders.next_day(one, people[one.person_id], now) is None:
            await store.forget_reminder(one.id)  # they have talked, so it never shows again
        else:
            left += 1
    if left >= limits.REMINDERS:
        raise HTTPException(429, limits.TooMany.YOURS)
    return SavedReminder(id=(await store.add_reminder(**values)).id)


@app.put("/api/reminders/{reminder_id}", status_code=204)
async def edit_reminder(user: MyUser, reminder: MyReminder, edit: ReminderEdit) -> None:
    await store.change_reminder(reminder.id, **await reminder_values(user, edit))


@app.delete("/api/reminders/{reminder_id}", status_code=204)
async def forget_reminder(user: MyUser, reminder: MyReminder) -> None:
    await store.forget_reminder(reminder.id)
    await circles.reminder_is_gone(user.id, reminder)


@app.get("/api/reminders/{reminder_id}/file")
async def reminder_file(request: Request, user: MyUser, reminder: MyReminder) -> Response:
    """For the phone's own calendar, which can ring for it."""
    person = await store.find_person(user.id, reminder.person_id)
    if person is None or person.stopped_at:
        raise HTTPException(404, "No such reminder")
    headers = {
        "Content-Disposition": f'attachment; filename="reminder-{reminder.id}.ics"',
        "Cache-Control": "no-store",
    }
    link = f"{address_of(request)}/ring?person={person.id}"  # a number, never a name
    made = reminders.calendar_file(reminder, person, app_name(), link)
    return Response(made, media_type="text/calendar", headers=headers)


# --- the user and their voice


async def body_of(request: Request, largest: int = LARGEST_RECORDING) -> bytes:
    """A WAV file or a photo as the request body. Nothing here is written to disk."""
    if int(request.headers.get("content-length") or 0) > largest:
        raise HTTPException(413, "That is too large")
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > largest:
            raise HTTPException(413, "That is too large")
    return bytes(body)


async def recording(request: Request) -> bytes:
    """Of the user's voice, to copy it or to hear their consent."""
    clip = await body_of(request)
    voice.check_recording(clip)
    return clip


async def spoken(request: Request) -> bytes:
    """Something to write down. The clip goes to Sarvam, and nothing here keeps it."""
    clip = await body_of(request)
    voice.check_recording(clip, voice.MIN_SAID_SECONDS)
    return clip


Recording = Annotated[bytes, Depends(recording)]
Spoken = Annotated[bytes, Depends(spoken)]


async def written_down(
    user: store.User, clip: bytes, names: list[str], rules: str | None = None
) -> dictate.Written:
    await allow(limits.Kind.DICTATE, user)
    found = await dictate.write_down(clip, names, rules)
    if not found.text:
        raise voice.BadRecording(voice.Problem.SILENT, "We couldn't hear anything. Try again.")
    return found


@app.post("/api/reminders/hear")
async def hear_reminder(user: MyUser, clip: Spoken, timezone: TimeZone) -> HeardReminder:
    """Fills in the form. It saves nothing: the user checks it and sends it."""
    people = [person for person, _ in await store.people_of(user.id) if not person.stopped_at]
    now = datetime.now(ZoneInfo(timezone))
    names = [person.name for person in people]
    found = await written_down(user, clip, names, reminders.form_rules(people, now))
    draft = reminders.read_form(found.form, people, now)
    return HeardReminder(
        said=found.text,
        person_id=draft.person_id,
        date=draft.on_date,
        time=draft.at_time and f"{draft.at_time:%H:%M}",
        note=draft.note,
        repeat=draft.repeat,
    )


# --- something to remember, and "This month"


@app.post("/api/people/{person_id}/moments/hear")
async def hear_moment(user: MyUser, person: MyPerson, clip: Spoken) -> HeardMoment:
    """Writes it down for the user to correct. It saves nothing."""
    names = [one.name for one, _ in await store.people_of(user.id)]
    found = await written_down(user, clip, names or [person.name])
    return HeardMoment(text=month.clean_moment(found.text), rough=found.rough)


@app.get("/api/people/{person_id}/moments")
async def read_moments(person: MyPerson) -> list[MomentView]:
    return [MomentView(**vars(one)) for one in await store.moments_of(person.id)]


@app.get("/api/people/{person_id}/thread")
async def read_thread(person: MyPerson, timezone: TimeZone) -> list[BeadView]:
    """A bead for each day the two really talked, with what the user kept from it."""
    if person.is_practice:
        return []  # the user plays them, so the app shows an example
    talks, kept = await asyncio.gather(store.every_talk_of(person.id), store.moments_of(person.id))
    lines = [(one.created_at, one.text) for one in kept if not one.is_letter]
    found = thread.beads(talks, lines, ZoneInfo(timezone))
    return [BeadView(date=one.day, lines=list(one.lines)) for one in found]


@app.post("/api/people/{person_id}/moments", status_code=204)
async def keep_moment(person: MyPerson, new: NewMoment) -> None:
    if len(new.text) > month.MOMENT_LENGTH and not new.is_letter:
        raise HTTPException(422, "Too long")
    text = (letter.clean if new.is_letter else month.clean_moment)(new.text)
    if not text:
        raise HTTPException(422, "Nothing to keep")
    if len(await store.moments_of(person.id)) >= limits.MOMENTS:
        raise HTTPException(429, limits.TooMany.YOURS)
    await store.keep_moment(person.id, text, new.is_letter)


@app.delete("/api/people/{person_id}/moments/{moment_id}", status_code=204)
async def forget_moment(person: MyPerson, moment_id: int) -> None:
    await store.forget_moment(person.id, moment_id)


@app.put("/api/people/{person_id}/moments/{moment_id}/jumbo", status_code=204)
async def let_jumbo(person: MyPerson, moment_id: int, given: ForJumbo) -> None:
    """The user lets the AI bring this up, in these words, or takes that back."""
    text = None if given.text is None else month.clean_moment(given.text)
    if text == "":
        raise HTTPException(422, "Nothing to bring up")
    await store.let_jumbo(person.id, moment_id, text)


@app.post("/api/people/{person_id}/moments/{moment_id}/draft")
async def draft_for_jumbo(user: MyUser, person: MyPerson, moment_id: int) -> LetterText:
    """A short note about a letter, for the user to correct. It saves nothing."""
    kept = {one.id: one for one in await store.moments_of(person.id)}
    if not (one := kept.get(moment_id)):
        raise HTTPException(404, "Nothing kept under that number")
    await allow(limits.Kind.NOTE, user)
    return LetterText(text=await reader.short_note(voice.client(), one.text))


@app.post("/api/people/{person_id}/letters/read")
async def read_letter(request: Request, user: MyUser, _person: MyPerson) -> LetterText:
    """The text of a photographed page, for the user to correct. It saves nothing."""
    photo = await body_of(request, letter.LARGEST_PHOTO)
    if not photo.startswith(letter.JPEG):
        raise letter.Refused(letter.Problem.PHOTO)
    await allow(limits.Kind.LETTER, user)
    return LetterText(text=await reader.read(voice.client(), photo))


async def choice_for(
    user: store.User, person: Person, lines: list[month.Line], language: Language
) -> tuple[month.Choice, bool]:
    """Which lines to show, and whether the open model chose them. It is asked once for each set."""
    key = month.key_of(lines, language)
    if kept := await store.chosen_before(person.id, language, key):
        return kept, True
    try:
        await allow(limits.Kind.MONTH, user)
    except HTTPException:
        return month.newest(lines), False
    choice = await chooser.choose(voice.client(), lines, language)
    if choice is None:
        return month.newest(lines), False
    await store.keep_choice(person.id, language, key, choice)
    return choice, True


async def month_of(user: store.User, person: Person) -> MonthView | None:
    """None when there is too little to show."""
    language = Language(user.language)
    rows, kept, talked = await asyncio.gather(
        store.past_recaps(person.id), store.moments_of(person.id), store.talks_of(person.id)
    )
    rows = await in_their_language(user, person, rows)
    mine = [
        month.Line(one.text, one.created_at, yours=True, is_letter=one.is_letter) for one in kept
    ]
    lines = month.lines_of(rows, mine, datetime.now(UTC))
    if len(lines) < month.FEWEST:
        return None
    choice, by_model = await choice_for(user, person, lines, language)
    return MonthView(
        person_id=person.id,
        name=person.name,
        title=choice.title,
        by_model=by_model,
        lines=[LineView(**vars(lines[at])) for at in choice.picks],
        talked=talked,
    )


@app.get("/api/month")
async def read_month(user: MyUser) -> list[MonthView]:
    """A page for each person with something to remember from the last month."""
    found = [person for person, _ in await store.people_of(user.id)]
    found = [person for person in found if not person.is_practice] or found
    pages = await asyncio.gather(*(month_of(user, person) for person in found))
    return [page for page in pages if page]


@app.exception_handler(voice.BadRecording)
async def bad_recording(_request: Request, error: voice.BadRecording) -> JSONResponse:
    """The reasons in English, and a code for screens in another language."""
    return JSONResponse({"detail": error.reasons, "code": error.problem}, status_code=422)


@app.exception_handler(letter.Refused)
async def letter_refused(_request: Request, error: letter.Refused) -> JSONResponse:
    """Only the reason. What the page said is dropped."""
    return JSONResponse({"code": error.problem}, status_code=422)


@app.exception_handler(ApiError)
async def sarvam_failed(_request: Request, error: ApiError) -> JSONResponse:
    return JSONResponse({"detail": f"Sarvam answered HTTP {error.status_code}"}, status_code=502)


@app.exception_handler(httpx.HTTPError)
async def sarvam_unreachable(_request: Request, _error: httpx.HTTPError) -> JSONResponse:
    return JSONResponse({"detail": "Sarvam didn't answer"}, status_code=502)


# --- the phone line, answered by Sarvam Voice Agents


async def has_line(user: store.User) -> bool:
    line = phone_line.settings()
    if line and line.shared:
        return (await lines.switches(user.id)).line_on
    return line is not None and line.user_id == user.id


def the_line() -> phone_line.Settings:
    if line := phone_line.settings():
        return line
    raise HTTPException(404, "There is no phone line")


Line = Annotated[phone_line.Settings, Depends(the_line)]


class Ringing(BaseModel):
    phone: str = ""


class Caller(BaseModel):
    mode: incoming.Mode
    user_name: str
    # Left out for an agent that doesn't know them yet.
    says_hi: str | None = None
    says_en: str | None = None
    choices: str | None = None


class Said(BaseModel):
    role: str
    en_text: str | None = None
    indic_text: str | None = None


class FinishedCall(BaseModel):
    interaction_id: Annotated[str, Field(min_length=1)]
    user_phone_number: str = ""
    start_datetime: datetime | None = None
    interaction_transcript: list[Said] | None = None
    final_agent_variables: dict | None = None  # among them what we told the agent at the start


class OtherCall(BaseModel):
    id: UUID
    created_at: datetime
    phone_ending: str
    urgent: bool
    state: str  # none, writing, ready or failed
    notes: list[str]
    person_id: int | None = None  # someone on the user's list
    name: str | None = None
    may_have_stopped: bool = False
    connected: bool = False  # they have an account, and can be rung back


async def owner_of(line: phone_line.Settings) -> store.User:
    if user := await store.find_user_by_id(line.user_id):
        return user
    raise HTTPException(404, "There is no phone line")


@app.post("/api/line/start", response_model_exclude_none=True)
async def someone_is_ringing(
    line: Line,
    ringing: Ringing,
    tasks: BackgroundTasks,
    authorization: Annotated[str, Header()] = "",
) -> Caller:
    """The agent asks this before it speaks. A number can be faked, so the answer holds nothing
    about the person: only whether the AI may chat, or just takes a message."""
    if not hmac.compare_digest(authorization.encode(), f"Bearer {line.hook_secret}".encode()):
        raise HTTPException(403, "Not allowed")
    if line.shared:
        found = await phone_line.answer_shared(ringing.phone, line)
    else:
        who = phone_line.who_rang(ringing.phone, line)
        user, person = await asyncio.gather(owner_of(line), who)
        found = await phone_line.answer(user, person, line)
        if found.mode is incoming.Mode.CLOSED:
            tasks.add_task(phone_line.turned_away, user)
    caller = Caller(mode=found.mode, user_name=found.user_name)
    if found.says:
        caller.says_hi = incoming.says(found.says, Language.HINDI, found.names)
        caller.says_en = incoming.says(found.says, Language.ENGLISH, found.names)
        caller.choices = incoming.choices(found.names) if len(found.names) > 1 else ""
    return caller


@app.post("/api/line/done", status_code=204)
async def call_is_over(
    request: Request,
    line: Line,
    tasks: BackgroundTasks,
    sarvam_signature: Annotated[str, Header()] = "",
    sarvam_timestamp: Annotated[str, Header()] = "",
) -> None:
    """Sarvam sends the finished call. It is read once, and never logged or kept."""
    body, now = await body_of(request), datetime.now(UTC)
    if not incoming.is_signed(body, sarvam_signature, sarvam_timestamp, line.webhook_secret, now):
        raise HTTPException(403, "Not allowed")
    try:
        sent = FinishedCall.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Not a finished call") from None  # its text would repeat the call
    turns = [
        (each.role == "user", text)
        for each in sent.interaction_transcript or []
        if (text := (each.indic_text or each.en_text or "").strip())
    ]
    if not any(by_caller for by_caller, _ in turns):
        return  # they hung up without a word
    at = sent.start_datetime or now
    call = incoming.Finished(
        id=incoming.id_for(sent.interaction_id),
        phone=sent.user_phone_number,
        at=at if at.tzinfo else at.replace(tzinfo=UTC),
        turns=turns,
    )
    told = sent.final_agent_variables or {}
    if line.shared:
        if rest := await phone_line.take_shared(call, line, told):
            tasks.add_task(rest)
        return
    if line.closes and told.get("mode") == incoming.Mode.CLOSED:
        return  # they heard that no message is taken
    user, person = await asyncio.gather(owner_of(line), phone_line.who_rang(call.phone, line))
    if person:
        is_new = await store.they_rang(call.id, person.id, call.at)
    else:
        ending = incoming.ending(call.phone)
        is_new = await store.someone_rang(call.id, user.id, call.at, ending)
    if is_new:
        tasks.add_task(phone_line.take, call, user, person)


# --- notifications in the user's own browsers


class ThisBrowser(BaseModel, extra="forbid"):
    """In the body and never in the address, so that it is in no log."""

    endpoint: Annotated[str, Field(min_length=1, max_length=2000)]


class NewBrowser(ThisBrowser):
    p256dh: Annotated[str, Field(max_length=100)]
    auth: Annotated[str, Field(max_length=30)]


class IsOn(BaseModel):
    on: bool


@app.put("/api/notify", status_code=204)
async def notify_here(user: MyUser, found: NewBrowser) -> None:
    if notify.public_key() is None:
        raise HTTPException(404, "There are no notifications")
    if not notify.is_service(found.endpoint) or not notify.are_keys(found.p256dh, found.auth):
        raise HTTPException(422, "That isn't a browser's push address")
    await store.save_browser(store.Browser(user.id, **found.model_dump()), notify.BROWSERS)


@app.post("/api/notify/check")
async def notified_here(user: MyUser, found: ThisBrowser) -> IsOn:
    """A browser can still be signed up for a space it had before."""
    mine = await store.browsers_of(user.id)
    return IsOn(on=any(each.endpoint == found.endpoint for each in mine))


@app.post("/api/notify/stop", status_code=204)
async def not_here(user: MyUser, found: ThisBrowser) -> None:
    await store.forget_browser(user.id, found.endpoint)


@app.post("/api/notify/test", status_code=204)
async def try_it_here(user: MyUser, found: ThisBrowser) -> None:
    if not await notify.tell(user, notify.Note(notify.Kind.TEST), only=found.endpoint):
        raise HTTPException(502, "It couldn't be sent")


@app.get("/api/line/calls")
async def other_calls(user: MyUser) -> list[OtherCall]:
    """What the AI took on the phone, and missed calls from other accounts: lately from people on the
    user's list, then from others."""
    if not user.auth_user_id and not await has_line(user):
        return []
    known = await store.rang_lately(user.id)
    others = await store.other_calls_of(user.id) if await has_line(user) else []
    shown = []
    for person, row in known:
        [row] = await in_their_language(user, person, [row])
        shown.append(
            OtherCall(
                id=row["id"],
                created_at=row["created_at"],
                phone_ending=person.phone_ending or "",
                urgent=row["outcome"] == Outcome.EMERGENCY,
                state=row["recap"],
                notes=[note["text"] for note in row["memories"]],
                person_id=person.id,
                name=person.name,
                may_have_stopped=person.stop_heard_at is not None and person.stopped_at is None,
                connected=person.linked_user_id is not None and person.stopped_at is None,
            )
        )
    return shown + [OtherCall(state=row["recap"], **row) for row in others]


@app.delete("/api/line/calls/{call_id}", status_code=204)
async def forget_other_call(user: MyUser, call_id: UUID) -> None:
    await store.forget_other(user.id, call_id)
    await alerts.forget(user.id, call_id)


@app.get("/api/me")
async def me(user: MyUser) -> Me:
    recorded = {saved.style for saved in user.voices}
    styles = [
        StyleView(
            style=style,
            recorded=style in recorded,
            says=openings.template(style, Language.HINDI, cloned=True),
            says_in={each: openings.template(style, each, cloned=True) for each in OFFERED},
        )
        for style in Style
    ]
    return Me(
        is_visitor=user.expires_at is not None,
        signed_in=user.auth_user_id is not None,
        name=user.name,
        name_is_made_up=is_made_up(user.name),
        consented=user.voice_consent_at is not None,
        styles=styles,
        setup_step=user.setup_step,
        language=user.language,
        call_languages=list(OFFERED),
        has_line=await has_line(user),
        can_translate=interpreter.ON,
        can_ring_phones=bool(push.services()),
        sees_numbers=user.is_owner,
        can_send_messages=messages.is_on(),
        notify_key=notify.public_key(),
    )


@app.put("/api/me/setup", status_code=204)
async def save_setup(user: MyUser, setup: Setup) -> None:
    """Where they are. Every step can be skipped, so this gives no one any permission."""
    await store.save_setup(user.id, setup.step, paused=setup.paused)


@app.get("/api/me/opening")
async def hear_name(user: MyUser) -> Response:
    """The opening in an AI voice, so they can hear how the call says their name."""
    await allow(limits.Kind.LISTEN, user)
    person = await store.practice_person(user)
    name = in_language(user.name, person.language)
    clip = await voice.opening_clip(
        voice.client(), name, person.name, (), Style.WARM, person.language
    )
    return sound(clip)


@app.patch("/api/me", status_code=204)
async def edit_me(user: MyUser, edit: MeEdit) -> None:
    if edit.name is not None:
        await store.change_user(user.id, name=edit.name)
    if edit.language is not None:
        await set_language(user, edit.language)


async def set_language(user: store.User, language: Language) -> None:
    """Of the screens."""
    await store.change_user(user.id, language=language)
    # The first practice call follows the language they pick while setting up. English says little
    # about the language they talk to family in, so it changes nothing.
    if (
        user.setup_step is not SetupStep.DONE
        and language in OFFERED
        and language is not Language.ENGLISH
    ):
        person = await store.practice_person(user)
        name = in_language(person.name, language)
        await store.change_person(person.id, language=language, name=name)


async def forget_everything(user: store.User) -> None:
    """Their cloned voices go first, at Sarvam."""
    sarvam = voice.client()
    for saved in user.voices:
        await voice.forget(sarvam, saved.voice_id)
        await store.forget_voice(saved.voice_id)
    await circles.forget_sessions(user.id)
    if user.auth_user_id:
        await sign_in.forget_account(user.auth_user_id)
    await store.forget_user(user.id)


@app.delete("/api/me", status_code=204)
async def forget_me(user: MyUser, response: Response) -> None:
    """Everything about the user goes."""
    await forget_everything(user)
    if user.is_visitor:
        response.delete_cookie(COOKIE)


@app.post("/api/me/voice-consent", status_code=204)
async def consent_to_clone(user: MyUser, clip: Recording, agreed: Literal["true"]) -> None:
    """Needs both the ticked box and the spoken sentence."""
    await allow(limits.Kind.LISTEN, user)
    if not await voice.heard_consent(voice.client(), clip):
        raise voice.BadRecording(
            voice.Problem.NO_CONSENT, "We couldn't hear the full sentence. Please say it again."
        )
    await store.set_voice_consent(user.id, True)


@app.put("/api/me/voices/{style}", status_code=204)
async def save_voice(user: MyUser, style: Style, clip: Recording) -> None:
    if not user.voice_consent_at:
        raise HTTPException(403, "Record your consent first")
    await allow(limits.Kind.CLONE, user)
    sarvam = voice.client()
    voice_id = await voice.clone(sarvam, clip, style)
    old = next((saved for saved in user.voices if saved.style == style), None)
    try:
        await store.save_voice(user, Voice(style, voice_id))
        if old:
            await voice.forget(sarvam, old.voice_id)
    except Exception:
        # Never leave a voice at Sarvam that the user can't see or delete here.
        if old:
            await store.save_voice(user, old)
        await voice.forget(sarvam, voice_id)
        raise


def sound(clip: voice.Clip) -> Response:
    audio = clip.path.read_bytes()
    voice.drop(clip)
    return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})


@app.get("/api/me/voices/{style}/opening")
async def hear_opening(user: MyUser, style: Style, person_id: int) -> Response:
    """Exactly what the person will hear. The same clip is used in the call."""
    saved = next((saved for saved in user.voices if saved.style == style), None)
    if saved is None:
        raise HTTPException(404, "Not recorded yet")
    person = await my_person(person_id, user)
    await allow(limits.Kind.LISTEN, user)
    name = in_language(user.name, person.language)
    clip = await voice.cloned_opening(voice.client(), name, person.name, saved, person.language)
    return sound(clip)


@app.delete("/api/me/voices/{style}", status_code=204)
async def delete_voice(user: MyUser, style: Style) -> None:
    saved = next((saved for saved in user.voices if saved.style == style), None)
    if saved is None:
        return
    await voice.forget(voice.client(), saved.voice_id)
    await store.forget_voice(saved.voice_id)
    if len(user.voices) == 1:  # the last one, so a new voice needs consent again
        await store.set_voice_consent(user.id, False)


# --- visitors


@app.post("/api/visit", status_code=204)
async def visit(
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
    wanted: Visit | None = None,
    space: Annotated[str | None, Cookie()] = None,
) -> None:
    """Opens a private space for this browser, or the owner's own with their code."""
    if wanted and wanted.code:
        code = owner_code()
        if not code or not hmac.compare_digest(wanted.code.encode(), code.encode()):
            raise HTTPException(403, "That link doesn't work")
        token, lasts = code, timedelta(days=30)
    else:
        if space and await store.find_user(key_of(space)):
            return  # pressed twice: keep the space they have
        if reason := await store.use(limits.Kind.VISIT, None):
            raise HTTPException(429, reason)
        token, lasts, _ = await new_space()
        tasks.add_task(forget_expired, 3)
    give_cookie(request, response, COOKIE, token, lasts)


async def new_space() -> tuple[str, timedelta, store.User]:
    token, lasts = secrets.token_urlsafe(32), limits.SPACE_LASTS
    user = await store.new_user(key_of(token), lasts)
    await store.add_samples(user)
    return token, lasts, user


def host_of(request: Request) -> str:
    return request.headers.get("x-forwarded-host") or request.headers.get("host") or ""


def address_of(request: Request) -> str:
    host = host_of(request)
    return f"{'http' if is_local(host) else 'https'}://{host}"


def is_local(host: str) -> bool:
    return host.split(":")[0] in ("localhost", "127.0.0.1")


def give_cookie(
    request: Request, response: Response, name: str, value: str, lasts: timedelta
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=int(lasts.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=not is_local(host_of(request)),
    )


# --- signing in to keep a space


@app.get("/api/sign-in")
async def start_sign_in(
    request: Request, language: Language = Language.ENGLISH, app: str = "", to: str = ""
) -> RedirectResponse:
    """Off to Google. The proof key stays in this browser, so nobody else can finish it.

    `language` is the one of the screens, for a new space. `app` is the phone app's challenge, when
    it opened this browser to sign in. `to` is the page to come back to, if it is one we know.
    """
    if app and not own_phone.CHALLENGE.fullmatch(app):
        raise HTTPException(422, "Not a challenge")
    proof = sign_in.new_proof()
    back_to = f"{address_of(request)}/api/sign-in/back"
    response = RedirectResponse(sign_in.google_address(proof, back_to), 303)
    kept = f"{proof}.{language}.{app}.{to if to in COME_BACK_TO else ''}"
    give_cookie(request, response, SIGN_IN_COOKIE, kept, SIGN_IN_TAKES)
    response.headers["Cache-Control"] = "no-store"
    return response


async def open_kept_space(account: UUID, user: store.User | None, chosen: str) -> str:
    """The space this account kept, or else the one they have now. Returns the browser's key."""
    kept = await store.find_signed_in(account)
    if kept is None:
        if user is None or user.auth_user_id or user.is_owner:
            if await store.use(limits.Kind.VISIT, None):
                raise sign_in.SignInFailed("too many new spaces today")
            _, _, user = await new_space()
            if chosen in Language and chosen != Language.ENGLISH:
                await set_language(user, Language(chosen))
        await store.keep_space(user, account)
        kept = user
    if is_made_up(kept.name) and (name := await sign_in.first_name(account)):
        await store.change_user(kept.id, name=name)
    token = SIGNED_IN + secrets.token_urlsafe(32)
    await store.open_session(key_of(token), kept.id, SIGNED_IN_FOR)
    return token


@app.get("/api/sign-in/back")
async def finish_sign_in(
    request: Request,
    code: str = "",
    space: Annotated[str | None, Cookie()] = None,
    started: Annotated[str, Cookie(alias=SIGN_IN_COOKIE)] = "",
) -> RedirectResponse:
    """Back from Google. Opens the space they kept, or keeps the one they have."""
    proof, chosen, challenge, page, *_ = f"{started}...".split(".")
    user = None
    try:
        user = await store.find_user(key_of(space)) if space and not challenge else None
        if not code or not proof:
            raise sign_in.SignInFailed("no code")
        account = await sign_in.who_signed_in(code, proof)
        if challenge:
            # This browser only fetched it for the app, so it gets no session itself.
            waiting = own_phones.Waiting(challenge, account, chosen)
            response = RedirectResponse(app_link(code=await own_phone.code_for(waiting)), 303)
        else:
            token = await open_kept_space(account, user, chosen)
            response = RedirectResponse(COME_BACK_TO.get(page, "/"), 303)
            give_cookie(request, response, COOKIE, token, SIGNED_IN_FOR)
    except (sign_in.SignInFailed, store.StoreError) as error:
        logger.warning("signing in failed (%s)", type(error).__name__)
        start = COME_BACK_TO.get(page) or ("/settings" if user else "/")
        failed = f"{start}?sign-in=failed"
        response = RedirectResponse(app_link(failed="1") if challenge else failed, 303)
    response.delete_cookie(SIGN_IN_COOKIE)
    response.headers["Cache-Control"] = "no-store"
    return response


def app_link(**query: str) -> str:
    """Opens the phone app. Its scheme is `phoneId`, as in mobile/app.config.ts."""
    return f"{phone_id()}://signed-in?{urlencode(query)}"


@app.post("/api/sign-out", status_code=204)
async def sign_out(response: Response, space: Annotated[str | None, Cookie()] = None) -> None:
    """Closes the space in this browser only. Everything in it stays."""
    if space and space.startswith(SIGNED_IN):
        await store.close_session(key_of(space))
        response.delete_cookie(COOKIE)


async def forget_expired(at_most: int) -> int:
    """Deletes spaces whose time is up, with their cloned voices. One failure waits its turn."""
    gone = 0
    for user in await store.expired_users(at_most):
        try:
            await forget_everything(user)
            gone += 1
        except (ApiError, httpx.HTTPError, store.StoreError, sign_in.SignInFailed) as error:
            logger.warning("an expired space is still here (%s)", type(error).__name__)
    return gone


@app.get("/api/clean-up")
async def clean_up(authorization: Annotated[str, Header()] = "") -> dict[str, int]:
    """For a daily timer, so that spaces go even when nobody new arrives."""
    secret = os.environ.get("CRON_SECRET") or ""
    if not secret or not hmac.compare_digest(authorization.encode(), f"Bearer {secret}".encode()):
        raise HTTPException(403, "Not allowed")
    await store.forget_old_sessions()
    await store.forget_old_invites()
    await store.forget_old_others()
    await alerts.forget_old()
    await own_phones.forget_old_codes()
    await linked.forget_old_invites()
    await own_messages.forget_old()
    await circles.tidy_up()
    deleted = await forget_expired(50)
    await stops.forget_old_faults()
    if lost := await stops.give_up_on_lost_recaps():
        await faults.note(faults.Fault.RECAP, lost)
    return {"deleted": deleted}
