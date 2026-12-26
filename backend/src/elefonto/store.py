"""The database, through Supabase's Data API. Server-side only: it uses the secret key."""

import hmac
import os
from collections.abc import Sequence
from dataclasses import asdict, dataclass, fields
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID, uuid4

import httpx

from .config import VISITOR_NAMES, demo_names
from .core import limits, samples
from .core.companion import Memory
from .core.month import LASTS, Choice
from .core.openings import Style, Voice
from .core.recap import Kind, Mood, Note, Recap
from .core.reminders import Reminder, Repeat
from .core.rules import Person
from .core.setup import SetupStep
from .core.today import PastCall, talked_at

MEMORIES_KEPT_IN_MIND = 30
KEPT_FOR_JUMBO = 20  # the newest ones the user lets the AI bring up
RECENT_CALLS = 10
RANG_LATELY = timedelta(days=2)  # how long Today shows a call from someone on the user's list
OTHERS_KEPT = timedelta(days=30)  # calls from people who aren't on the user's list


class StoreError(Exception):
    """The database didn't answer, or refused. Callers must not carry on as if it had."""


@dataclass(frozen=True)
class User:
    id: int
    name: str
    voices: tuple[Voice, ...] = ()
    voice_consent_at: str | None = None
    expires_at: str | None = None  # a visitor's space expires until they sign in
    setup_step: SetupStep = SetupStep.HOW
    setup_paused: bool = False
    language: str = "en"  # of the screens, not of any call
    is_owner: bool = False
    auth_user_id: str | None = None  # set once they have signed in to keep their space

    @property
    def is_visitor(self) -> bool:
        """Everyone but the owner, signed in or not. Visitors have daily limits."""
        return not self.is_owner

    @property
    def expired(self) -> bool:
        ends = self.expires_at
        return ends is not None and datetime.fromisoformat(ends) <= datetime.now(UTC)


@dataclass(frozen=True)
class Call:
    id: UUID
    created_at: datetime
    person: Person
    user: User
    answers: int = 0
    kind: str = "jumbo"  # or "direct": between two accounts. See stores/direct.py


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _pick(kind, row: dict):
    columns = [field.name for field in fields(kind) if not field.metadata.get("not_a_column")]
    return kind(**{name: row[name] for name in columns})


def _user(row: dict) -> User:
    voices = tuple(Voice(Style(v["style"]), v["voice_id"]) for v in row["voices"])
    return User(
        row["id"],
        row["name"],
        voices,
        row["voice_consent_at"],
        row["expires_at"],
        SetupStep(row["setup_step"]),
        row["setup_paused"],
        row["language"],
        row["is_owner"],
        row["auth_user_id"],
    )


def _past_call(row: dict) -> PastCall:
    suggested = row["suggested_at"]
    return PastCall(
        created_at=datetime.fromisoformat(row["created_at"]),
        outcome=row["outcome"],
        better_time=row["better_time"],
        suggested_at=datetime.fromisoformat(suggested) if suggested else None,
        mood=Mood(row["mood"]) if row["mood"] else None,
        question=row["question"],
        id=row["id"],
        translations=row["translations"],
    )


async def _send(method: str, table: str, *, prefer: str = "", **request) -> list[dict]:
    headers = {
        "apikey": os.environ["SUPABASE_SECRET_KEY"],
        "Prefer": ",".join(filter(None, ["return=representation", prefer])),
    }
    url = f"{os.environ['SUPABASE_URL'].rstrip('/')}/rest/v1/{table}"
    try:
        async with httpx.AsyncClient(headers=headers, timeout=5) as http:
            response = await http.request(method, url, **request)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as error:
        # The code only: the body can repeat what we sent.
        raise StoreError(f"{method} {table}: HTTP {error.response.status_code}") from None
    except httpx.HTTPError as error:
        raise StoreError(f"{method} {table}: {type(error).__name__}") from None


# --- the user


USER_COLUMNS = (
    "id,name,voice_consent_at,expires_at,setup_step,setup_paused,language,is_owner,auth_user_id,"
    "voices(*)"
)
SIGNED_IN = "session:"  # how the key of a signed-in browser starts


async def find_user(user_key: str) -> User | None:
    if user_key.startswith(SIGNED_IN):
        params = {
            "key": f"eq.{user_key}",
            "expires_at": f"gt.{_now()}",
            "select": f"user:users({USER_COLUMNS})",
        }
        users = [row["user"] for row in await _send("GET", "sessions", params=params)]
    else:
        params = {"key": f"eq.{user_key}", "select": USER_COLUMNS}
        users = await _send("GET", "users", params=params)
    user = _user(users[0]) if users else None
    return None if user and user.expired else user


async def find_user_by_id(user_id: int) -> User | None:
    params = {"id": f"eq.{user_id}", "select": USER_COLUMNS}
    users = await _send("GET", "users", params=params)
    return _user(users[0]) if users else None


async def find_signed_in(auth_user_id: UUID) -> User | None:
    """The space that this account kept, whichever browser asks."""
    params = {"auth_user_id": f"eq.{auth_user_id}", "select": USER_COLUMNS}
    users = await _send("GET", "users", params=params)
    return _user(users[0]) if users else None


async def keep_space(user: User, auth_user_id: UUID) -> None:
    """It no longer ends. Its old cookie stops working, so only a sign-in opens it from now on."""
    values = {"auth_user_id": str(auth_user_id), "expires_at": None, "key": f"kept:{uuid4()}"}
    params = {"id": f"eq.{user.id}", "auth_user_id": "is.null", "is_owner": "is.false"}
    if not await _send("PATCH", "users", params=params, json=values):
        raise StoreError("the space was kept by someone else first")


async def open_session(session_key: str, user_id: int, lasts: timedelta) -> None:
    ends = (datetime.now(UTC) + lasts).isoformat()
    row = {"key": session_key, "user_id": user_id, "expires_at": ends}
    await _send("POST", "sessions", json=row)


async def close_session(session_key: str) -> None:
    await _send("DELETE", "sessions", params={"key": f"eq.{session_key}"})


async def forget_old_sessions() -> None:
    await _send("DELETE", "sessions", params={"expires_at": f"lte.{_now()}"})


async def new_user(user_key: str, lasts: timedelta | None = None) -> User:
    """Safe to call twice at once. A visitor's space `lasts` a while; the owner's stays."""
    row = {"key": user_key, "name": demo_names()[0]}
    if lasts:
        row["name"] = VISITOR_NAMES[0]
        row["expires_at"] = (datetime.now(UTC) + lasts).isoformat()
    else:
        row["is_owner"] = True
    await _send(
        "POST",
        "users",
        prefer="resolution=ignore-duplicates",
        params={"on_conflict": "key"},
        json=row,
    )
    user = await find_user(user_key)
    if user is None:
        raise StoreError("the new user is missing")
    return user


async def expired_users(at_most: int) -> list[User]:
    params = {
        "expires_at": f"lte.{_now()}",
        "select": USER_COLUMNS,
        "order": "expires_at",
        "limit": at_most,
    }
    return [_user(row) for row in await _send("GET", "users", params=params)]


async def add_samples(user: User) -> None:
    """A practice person with made-up earlier chats, marked as samples."""
    now = datetime.now(UTC)
    person = await add_person(
        user.id,
        name=VISITOR_NAMES[1],
        relation=samples.RELATION,
        is_practice=True,
        last_talked_at=(now - timedelta(days=samples.LAST_TALKED_DAYS_AGO)).isoformat(),
    )
    calls, memories = [], []
    for chat in samples.CHATS:
        call_id, when = str(uuid4()), (now - timedelta(days=chat.days_ago)).isoformat()
        calls.append(
            {
                "id": call_id,
                "person_id": person.id,
                "created_at": when,
                "ended_at": when,
                "outcome": "companion",
                "recap": "ready",
                "mood": chat.mood,
                "mood_reason": chat.mood_reason,
                "question": chat.question,
                "suggested_at": when,
                "is_sample": True,
            }
        )
        memories += [
            {
                "person_id": person.id,
                "call_id": call_id,
                "created_at": when,
                "kind": kind,
                "text": text,
            }
            for kind, text in chat.notes
        ]
    await _send("POST", "calls", json=calls)
    await _send("POST", "memories", json=memories)


# --- what visitors have used


async def used_up(kind: limits.Kind, user: User) -> limits.TooMany | None:
    """Whether a visitor would be refused now. It counts nothing."""
    since = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    params = {"kind": f"eq.{kind}", "created_at": f"gte.{since}", "select": "user_id"}
    before = await _send("GET", "usage", params=params)
    return limits.too_many(kind, sum(one["user_id"] == user.id for one in before), len(before))


async def use(kind: limits.Kind, user: User | None) -> limits.TooMany | None:
    """Count one use by a visitor, or say why not. Counting first means a burst can't slip by."""
    row = {"kind": kind, "user_id": user and user.id}
    mine = (await _send("POST", "usage", json=row))[0]["id"]
    since = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    params = {
        "kind": f"eq.{kind}",
        "created_at": f"gte.{since}",
        "id": f"lt.{mine}",
        "select": "user_id",
    }
    before = await _send("GET", "usage", params=params)
    by_me = sum(1 for one in before if user and one["user_id"] == user.id)
    refused = limits.too_many(kind, by_me, len(before))
    if refused:
        await _send("DELETE", "usage", params={"id": f"eq.{mine}"})
    return refused


async def change_user(user_id: int, **values) -> None:
    await _send("PATCH", "users", params={"id": f"eq.{user_id}"}, json=values)


async def save_setup(user_id: int, step: SetupStep, *, paused: bool) -> None:
    row = {"setup_step": step, "setup_paused": paused}
    await _send("PATCH", "users", params={"id": f"eq.{user_id}"}, json=row)


async def set_voice_consent(user_id: int, agreed: bool) -> None:
    row = {"voice_consent_at": _now() if agreed else None}
    await _send("PATCH", "users", params={"id": f"eq.{user_id}"}, json=row)


async def save_voice(user: User, voice: Voice) -> None:
    """Replaces the voice they had for this style."""
    row = {
        "user_id": user.id,
        "style": voice.style,
        "voice_id": voice.voice_id,
        "consent_at": user.voice_consent_at,
    }
    await _send(
        "POST",
        "voices",
        prefer="resolution=merge-duplicates",
        params={"on_conflict": "user_id,style"},
        json=row,
    )


async def forget_voice(voice_id: str) -> None:
    await _send("DELETE", "voices", params={"voice_id": f"eq.{voice_id}"})


async def forget_user(user_id: int) -> None:
    """Deletes them with their people, calls, moods and memories. Delete their voices first."""
    from .stores import accounts

    await accounts.leave_all(user_id)
    await _send("DELETE", "users", params={"id": f"eq.{user_id}"})


# --- people


async def _known(user_id: int, people: list[Person]) -> list[Person]:
    """With what those who have an account decided there, or else they count as not agreeing."""
    from .stores import accounts

    return await accounts.with_their_side(user_id, people)


PAST_CALL = "id,created_at,outcome,better_time,suggested_at,mood,question,translations"


async def people_of(user_id: int) -> list[tuple[Person, list[PastCall]]]:
    """Everyone they have added, each with their latest calls, newest first."""
    params = {
        "user_id": f"eq.{user_id}",
        "select": f"*,calls({PAST_CALL})",
        "order": "id",
        "calls.order": "created_at.desc",
        "calls.limit": RECENT_CALLS,
    }
    rows = await _send("GET", "people", params=params)
    people = await _known(user_id, [_pick(Person, row) for row in rows])
    return [
        (person, [_past_call(c) for c in row["calls"]])
        for person, row in zip(people, rows, strict=True)
    ]


async def find_person(user_id: int, person_id: int) -> Person | None:
    """Only if they belong to this user."""
    params = {"id": f"eq.{person_id}", "user_id": f"eq.{user_id}"}
    rows = await _send("GET", "people", params=params)
    return (await _known(user_id, [_pick(Person, rows[0])]))[0] if rows else None


async def find_by_phone(user_id: int, phone_key: str) -> Person | None:
    params = {"user_id": f"eq.{user_id}", "phone_key": f"eq.{phone_key}"}
    rows = await _send("GET", "people", params=params)
    return _pick(Person, rows[0]) if rows else None


async def latest_calls(person_id: int) -> list[PastCall]:
    """Newest first."""
    params = {
        "person_id": f"eq.{person_id}",
        "select": PAST_CALL,
        "order": "created_at.desc",
        "limit": RECENT_CALLS,
    }
    return [_past_call(row) for row in await _send("GET", "calls", params=params)]


async def practice_person(user: User) -> Person:
    """The person the user plays themselves. Creates them the first time."""
    params = {"user_id": f"eq.{user.id}", "is_practice": "is.true"}
    rows = await _send("GET", "people", params=params)
    if rows:
        return _pick(Person, rows[0])
    name = (VISITOR_NAMES if user.is_visitor else demo_names())[1]
    try:
        return await add_person(user.id, name=name, is_practice=True)
    except StoreError:  # another request got there first: there can be only one
        rows = await _send("GET", "people", params=params)
        if not rows:
            raise
        return _pick(Person, rows[0])


async def forget_person(person_id: int) -> None:
    """Deletes them with every call, mood and memory."""
    await _send("DELETE", "people", params={"id": f"eq.{person_id}"})


async def _set_person(person_id: int, only_if: dict | None = None, **values) -> None:
    params = {"id": f"eq.{person_id}"} | (only_if or {})
    await _send("PATCH", "people", params=params, json=values)


async def stop_calls(person_id: int) -> None:
    """They said "stop calling me". Keeps the first time they said it. Between two accounts it ends
    for both."""
    from .stores import accounts

    params = {"id": f"eq.{person_id}", "stopped_at": "is.null"}
    for row in await _send("PATCH", "people", params=params, json={"stopped_at": _now()}):
        if row.get("linked_user_id"):
            await accounts.end(row["user_id"], row["linked_user_id"])


async def may_have_stopped(person_id: int, said_at: datetime) -> None:
    """Heard on a call that is already over, so our calls pause until the user has asked them. A yes
    they gave after that call counts for more: a call can reach us hours late."""
    at = said_at.isoformat()
    older_yes = f'(consent_at.is.null,consent_at.lt."{at}")'
    await _set_person(person_id, {"or": older_yes}, stop_heard_at=at)


async def told_about_mood(person_id: int) -> None:
    await _set_person(person_id, {"mood_told_at": "is.null"}, mood_told_at=_now())


async def refuse_mood(person_id: int) -> None:
    """They said no themselves. Unlike the user's own setting, nothing turns this back on."""
    await _set_person(person_id, {"mood_refused_at": "is.null"}, mood_refused_at=_now())


async def they_talked(person_id: int) -> None:
    now = _now()
    await _set_person(person_id, last_talked_at=now, snoozed_until=None)
    await note_talk(person_id, now)


async def note_talk(person_id: int, when: str) -> None:
    """Each one is kept, so that "This month" can show the days."""
    await _send("POST", "talks", json={"person_id": person_id, "talked_at": when})


async def add_person(user_id: int, **values) -> Person:
    return _pick(Person, (await _send("POST", "people", json={"user_id": user_id} | values))[0])


async def change_person(person_id: int, **values) -> None:
    await _set_person(person_id, **values)


async def record_consent(person_id: int) -> None:
    """Never for someone who has asked us to stop, even if that arrives at the same moment."""
    again = {"consent_at": _now(), "stop_heard_at": None}
    await _set_person(person_id, {"stopped_at": "is.null"}, **again)


async def withdraw_consent(person_id: int) -> None:
    await _set_person(person_id, consent_at=None)


# --- calls


async def new_call(person_id: int) -> UUID:
    return UUID((await _send("POST", "calls", json={"person_id": person_id}))[0]["id"])


async def _add_once(table: str, key: str = "id", **values) -> bool:
    """False if it is there already."""
    return bool(
        await _send(
            "POST",
            table,
            prefer="resolution=ignore-duplicates",
            params={"on_conflict": key},
            json=values,
        )
    )


async def they_rang(call_id: UUID, person_id: int, at: datetime) -> bool:
    """A call that Voice Agents answered. False if we were told about it before."""
    return await _add_once(
        "calls",
        id=str(call_id),
        person_id=person_id,
        created_at=at.isoformat(),
        ended_at=_now(),
        outcome="companion",
        recap="writing",
        incoming=True,
    )


async def someone_rang(call_id: UUID, user_id: int, at: datetime, phone_ending: str) -> bool:
    """The same, from a number that isn't on the user's list."""
    return await _add_once(
        "other_calls",
        id=str(call_id),
        user_id=user_id,
        created_at=at.isoformat(),
        phone_ending=phone_ending,
    )


async def _set_other(call_id: UUID, **values) -> None:
    await _send("PATCH", "other_calls", params={"id": f"eq.{call_id}"}, json=values)


async def finish_other(call_id: UUID, notes: Sequence[Note], *, urgent: bool = False) -> None:
    texts = [note.text for note in notes if note.kind is not Kind.AVOID]
    await _set_other(call_id, recap="ready" if texts else "none", notes=texts, urgent=urgent)


async def other_failed(call_id: UUID) -> None:
    await _set_other(call_id, recap="failed")


async def other_calls_of(user_id: int) -> list[dict]:
    """Newest first."""
    params = {
        "user_id": f"eq.{user_id}",
        "select": "id,created_at,phone_ending,urgent,recap,notes",
        "order": "created_at.desc",
        "limit": RECENT_CALLS,
    }
    return await _send("GET", "other_calls", params=params)


async def rang_lately(user_id: int) -> list[tuple[Person, dict]]:
    """Calls that the AI answered from people on the list, until the user has talked to them since.
    Newest first, each the same row as read_recap."""
    params = {
        "people.user_id": f"eq.{user_id}",
        "incoming": "is.true",
        "created_at": f"gt.{(datetime.now(UTC) - RANG_LATELY).isoformat()}",
        "select": f"{RECAP_COLUMNS},people!inner(*)",
        "order": "created_at.desc",
        "limit": RECENT_CALLS,
    } | VISIBLE_NOTES
    rows = await _send("GET", "calls", params=params)
    found = [(_pick(Person, row.pop("people")), row) for row in rows]
    return [
        (person, row)
        for person, row in found
        if not (talked := talked_at(person)) or datetime.fromisoformat(row["created_at"]) > talked
    ]


async def forget_other(user_id: int, call_id: UUID) -> None:
    params = {"id": f"eq.{call_id}", "user_id": f"eq.{user_id}"}
    await _send("DELETE", "other_calls", params=params)


async def forget_old_others() -> None:
    before = datetime.now(UTC) - OTHERS_KEPT
    await _send("DELETE", "other_calls", params={"created_at": f"lt.{before.isoformat()}"})


async def find_call(call_id: UUID) -> Call | None:
    params = {
        "id": f"eq.{call_id}",
        "select": "id,created_at,answers,kind,people(*,users(*,voices(*)))",
    }
    rows = await _send("GET", "calls", params=params)
    if not rows:
        return None
    person, user = _pick(Person, rows[0]["people"]), _user(rows[0]["people"]["users"])
    return Call(
        id=call_id,
        created_at=datetime.fromisoformat(rows[0]["created_at"]),
        person=(await _known(user.id, [person]))[0],
        user=user,
        answers=rows[0]["answers"],
        kind=rows[0]["kind"],
    )


async def take_answer(call: Call) -> bool:
    """Each link can be answered a few times. False if it can't, or someone just did."""
    if call.answers >= limits.ANSWERS:
        return False
    params = {"id": f"eq.{call.id}", "answers": f"eq.{call.answers}"}
    return bool(await _send("PATCH", "calls", params=params, json={"answers": call.answers + 1}))


async def finish_call(call_id: UUID, outcome: str | None, **values) -> None:
    row = {"outcome": outcome, "ended_at": _now()} | values
    await _send("PATCH", "calls", params={"id": f"eq.{call_id}"}, json=row)


async def save_notes(call: Call, recap: Recap) -> None:
    """Save these before the recap itself, so that one marked ready is always complete."""
    rows = [
        {
            "person_id": call.person.id,
            "call_id": str(call.id),
            "kind": note.kind,
            "text": note.text,
        }
        for note in recap.notes
    ]
    if rows:
        await _send("POST", "memories", json=rows)


async def save_recap(call: Call, recap: Recap) -> None:
    mood = recap.mood
    row = {
        "recap": "ready",
        "mood": mood and mood.level,
        "mood_reason": mood and mood.reason,
        "mood_probability": mood and mood.probability,
        "question": recap.question,
        "suggested_at": recap.suggested_at and recap.suggested_at.isoformat(),
    }
    await _send("PATCH", "calls", params={"id": f"eq.{call.id}"}, json=row)


async def recap_failed(call_id: UUID) -> None:
    await _send("PATCH", "calls", params={"id": f"eq.{call_id}"}, json={"recap": "failed"})


RECAP_COLUMNS = (
    "id,outcome,recap,mood,mood_reason,question,suggested_at,person_id,created_at,is_sample,"
    "incoming,translations,memories(kind,text)"
)
VISIBLE_NOTES = {"memories.kind": f"neq.{Kind.AVOID}", "memories.order": "id"}


async def read_recap(call_id: UUID) -> dict:
    """The recap's row, with the notes the user may see."""
    params = {"id": f"eq.{call_id}", "select": RECAP_COLUMNS} | VISIBLE_NOTES
    rows = await _send("GET", "calls", params=params)
    if not rows:
        raise StoreError("no such call")
    return rows[0]


async def save_translations(call_id: str, translations: dict) -> None:
    """Kept with the call, so that deleting it deletes these too."""
    params = {"id": f"eq.{call_id}"}
    await _send("PATCH", "calls", params=params, json={"translations": translations})


async def past_recaps(person_id: int) -> list[dict]:
    """Newest first, the same rows as read_recap."""
    params = {
        "person_id": f"eq.{person_id}",
        "recap": "eq.ready",
        "select": RECAP_COLUMNS,
        "order": "created_at.desc",
        "limit": RECENT_CALLS,
    } | VISIBLE_NOTES
    return await _send("GET", "calls", params=params)


async def recent_moods(person_id: int, until: str) -> list[Mood]:
    """Newest first, up to and including the call made at `until`."""
    params = {
        "person_id": f"eq.{person_id}",
        "mood": "not.is.null",
        "created_at": f"lte.{until}",
        "select": "mood",
        "order": "created_at.desc",
        "limit": 10,
    }
    return [Mood(row["mood"]) for row in await _send("GET", "calls", params=params)]


async def remembered(person_id: int) -> list[Memory]:
    """Oldest first. None of these is private: private things are never saved."""
    params = {
        "person_id": f"eq.{person_id}",
        "select": "kind,text,created_at",
        "order": "id.desc",
        "limit": MEMORIES_KEPT_IN_MIND,
    }
    rows = await _send("GET", "memories", params=params)
    return [
        Memory(Kind(row["kind"]), row["text"], datetime.fromisoformat(row["created_at"]))
        for row in reversed(rows)
    ]


# --- reminders


def _reminder(row: dict) -> Reminder:
    return Reminder(
        id=row["id"],
        person_id=row["person_id"],
        on_date=date.fromisoformat(row["on_date"]),
        at_time=time.fromisoformat(row["at_time"]) if row["at_time"] else None,
        timezone=row["timezone"],
        note=row["note"],
        repeat=Repeat(row["repeat"]) if row["repeat"] else None,
        set_at=datetime.fromisoformat(row["set_at"]),
    )


async def reminders_of(user_id: int, reminder_id: int | None = None) -> list[Reminder]:
    """Only those about this user's own people."""
    params = {"people.user_id": f"eq.{user_id}", "select": "*,people!inner(user_id)", "order": "id"}
    if reminder_id is not None:
        params["id"] = f"eq.{reminder_id}"
    return [_reminder(row) for row in await _send("GET", "reminders", params=params)]


async def add_reminder(**values) -> Reminder:
    return _reminder((await _send("POST", "reminders", json=values))[0])


async def change_reminder(reminder_id: int, **values) -> None:
    row = {"set_at": _now()} | values
    await _send("PATCH", "reminders", params={"id": f"eq.{reminder_id}"}, json=row)


async def forget_reminder(reminder_id: int) -> None:
    await _send("DELETE", "reminders", params={"id": f"eq.{reminder_id}"})


# --- "This month"


@dataclass(frozen=True)
class Moment:
    id: int
    text: str
    created_at: datetime
    is_letter: bool = False
    for_jumbo: str | None = None  # what the AI may bring up. None: nothing
    told_at: datetime | None = None  # when the AI did


@dataclass(frozen=True)
class Allowed:
    """What the AI may bring up, and nothing else about it."""

    id: int
    text: str


async def moments_of(person_id: int) -> list[Moment]:
    """What the user kept about them, newest first."""
    params = {
        "person_id": f"eq.{person_id}",
        "select": "id,text,created_at,is_letter,for_jumbo,told_at",
        "order": "created_at.desc",
        "limit": limits.MOMENTS,
    }
    rows = await _send("GET", "moments", params=params)
    return [
        Moment(
            row["id"],
            row["text"],
            datetime.fromisoformat(row["created_at"]),
            row["is_letter"],
            row["for_jumbo"],
            datetime.fromisoformat(row["told_at"]) if row["told_at"] else None,
        )
        for row in rows
    ]


async def let_jumbo(person_id: int, moment_id: int, text: str | None) -> None:
    """What the AI may bring up from it, or None for nothing. Told before or not, it is new again."""
    params = {"id": f"eq.{moment_id}", "person_id": f"eq.{person_id}"}
    await _send("PATCH", "moments", params=params, json={"for_jumbo": text, "told_at": None})


async def told(person_id: int, moment_ids: Sequence[int]) -> None:
    params = {"id": f"in.({','.join(map(str, moment_ids))})", "person_id": f"eq.{person_id}"}
    now = datetime.now(UTC).isoformat()
    await _send("PATCH", "moments", params=params, json={"told_at": now})


async def for_jumbo(person_id: int) -> list[Allowed]:
    """Only what the user allowed, one by one, and the AI hasn't told yet. The call gets nothing
    else that they kept."""
    params = {
        "person_id": f"eq.{person_id}",
        "for_jumbo": "not.is.null",
        "told_at": "is.null",
        "select": "id,for_jumbo",
        "order": "created_at.desc",
        "limit": KEPT_FOR_JUMBO,
    }
    rows = await _send("GET", "moments", params=params)
    return [Allowed(row["id"], row["for_jumbo"]) for row in rows]


async def keep_moment(person_id: int, text: str, is_letter: bool) -> None:
    row = {"person_id": person_id, "text": text, "is_letter": is_letter}
    await _send("POST", "moments", json=row)


async def forget_moment(person_id: int, moment_id: int) -> None:
    """The title of their month goes too, because it may be about this line."""
    params = {"id": f"eq.{moment_id}", "person_id": f"eq.{person_id}"}
    await _send("DELETE", "moments", params=params)
    await _send("DELETE", "months", params={"person_id": f"eq.{person_id}"})


async def talks_of(person_id: int) -> list[datetime]:
    """When the two of them talked in the last month, oldest first."""
    return [when for _, when in await talks_with([person_id])]


async def talks_with(person_ids: Sequence[int]) -> list[tuple[int, datetime]]:
    """The same for several people at once, with who it was."""
    if not person_ids:
        return []
    params = {
        "person_id": f"in.({','.join(map(str, person_ids))})",
        "talked_at": f"gte.{(datetime.now(UTC) - LASTS).isoformat()}",
        "select": "person_id,talked_at",
        "order": "talked_at",
    }
    rows = await _send("GET", "talks", params=params)
    return [(row["person_id"], datetime.fromisoformat(row["talked_at"])) for row in rows]


async def every_talk_of(person_id: int) -> list[datetime]:
    """All of them, for the thread. Supabase answers with at most 1,000 rows, so newest first."""
    params = {"person_id": f"eq.{person_id}", "select": "talked_at", "order": "talked_at.desc"}
    rows = await _send("GET", "talks", params=params)
    return [datetime.fromisoformat(row["talked_at"]) for row in rows]


async def chosen_before(person_id: int, language: str, lines_key: str) -> Choice | None:
    """What the model chose, if it was from the same lines."""
    params = {
        "person_id": f"eq.{person_id}",
        "language": f"eq.{language}",
        "lines_key": f"eq.{lines_key}",
        "select": "picks,title",
    }
    rows = await _send("GET", "months", params=params)
    return Choice(tuple(rows[0]["picks"]), rows[0]["title"]) if rows else None


async def keep_choice(person_id: int, language: str, lines_key: str, choice: Choice) -> None:
    await _send(
        "POST",
        "months",
        prefer="resolution=merge-duplicates",
        params={"on_conflict": "person_id,language"},
        json={
            "person_id": person_id,
            "language": language,
            "lines_key": lines_key,
            "picks": list(choice.picks),
            "title": choice.title,
        },
    )


# --- the phone app


@dataclass(frozen=True)
class Paired:
    """Someone who has the app, or a code for it, and the user who gave them the code."""

    person: Person
    user: User


@dataclass(frozen=True)
class Device(Paired):
    id: int
    platform: str


@dataclass(frozen=True)
class Phone:
    """Where to send a ring."""

    id: int
    platform: str
    push_token: str


THEIR_PERSON = "people(*,users(*,voices(*)))"


async def _by_hash(table: str, column: str, wanted: str, **only_if: str) -> dict | None:
    params = {column: f"eq.{wanted}", "select": f"*,{THEIR_PERSON}"} | only_if
    rows = await _send("GET", table, params=params)
    if not rows or not hmac.compare_digest(rows[0][column].encode(), wanted.encode()):
        return None
    return rows[0]


def _paired(row: dict) -> dict:
    return {"person": _pick(Person, row["people"]), "user": _user(row["people"]["users"])}


async def save_invite(person_id: int, code_hash: str, ends: datetime) -> None:
    """Replaces the code they had, so only the newest works."""
    row = {"person_id": person_id, "code_hash": code_hash, "expires_at": ends.isoformat()}
    await _send(
        "POST",
        "app_invites",
        prefer="resolution=merge-duplicates",
        params={"on_conflict": "person_id"},
        json=row,
    )


async def find_invite(code_hash: str) -> Paired | None:
    """Only while it can still be used. Looking doesn't use it."""
    row = await _by_hash("app_invites", "code_hash", code_hash, expires_at=f"gt.{_now()}")
    return Paired(**_paired(row)) if row else None


async def take_invite(code_hash: str) -> bool:
    """Uses it up. False if another phone was first."""
    params = {"code_hash": f"eq.{code_hash}", "expires_at": f"gt.{_now()}"}
    return bool(await _send("DELETE", "app_invites", params=params))


async def forget_old_invites() -> None:
    await _send("DELETE", "app_invites", params={"expires_at": f"lte.{_now()}"})


async def pair_device(person_id: int, token_hash: str, platform: str, push_token: str) -> None:
    """A phone that was paired before moves to this person."""
    row = {
        "person_id": person_id,
        "token_hash": token_hash,
        "platform": platform,
        "push_token": push_token,
        "rung_at": "-infinity",
    }
    await _send(
        "POST",
        "app_devices",
        prefer="resolution=merge-duplicates",
        params={"on_conflict": "push_token"},
        json=row,
    )


async def find_device(token_hash: str) -> Device | None:
    row = await _by_hash("app_devices", "token_hash", token_hash)
    return Device(**_paired(row), id=row["id"], platform=row["platform"]) if row else None


async def change_push_token(device_id: int, push_token: str) -> None:
    """The phone got a new one. A row left from an earlier pairing of this phone goes."""
    old = {"push_token": f"eq.{push_token}", "id": f"neq.{device_id}"}
    await _send("DELETE", "app_devices", params=old)
    params = {"id": f"eq.{device_id}"}
    await _send("PATCH", "app_devices", params=params, json={"push_token": push_token})


async def forget_device(device_id: int) -> None:
    await _send("DELETE", "app_devices", params={"id": f"eq.{device_id}"})


async def phones_to_ring(person_id: int, not_since: datetime) -> list[Phone]:
    """Their phones, each marked as rung now. Leaves out any that rang after `not_since`, and all
    of them if the person has just asked us to stop."""
    params = {
        "person_id": f"eq.{person_id}",
        "rung_at": f"lt.{not_since.isoformat()}",
        "select": "id,platform,push_token,people(stopped_at,stop_heard_at)",
    }
    rows = await _send("PATCH", "app_devices", params=params, json={"rung_at": _now()})
    return [_pick(Phone, row) for row in rows if not any(row["people"].values())]


# --- the user's browsers that asked for notifications


@dataclass(frozen=True)
class Browser:
    user_id: int
    endpoint: str
    p256dh: str
    auth: str


async def browsers_of(user_id: int) -> list[Browser]:
    """The newest first."""
    params = {
        "user_id": f"eq.{user_id}",
        "select": "user_id,endpoint,p256dh,auth",
        "order": "created_at.desc,id.desc",
    }
    return [_pick(Browser, row) for row in await _send("GET", "browsers", params=params)]


async def save_browser(browser: Browser, most: int) -> None:
    """One that was in another space moves to this one. With too many, the oldest goes."""
    await _send(
        "POST",
        "browsers",
        prefer="resolution=merge-duplicates",
        params={"on_conflict": "endpoint"},
        json=asdict(browser) | {"created_at": _now()},
    )
    for old in (await browsers_of(browser.user_id))[most:]:
        await forget_browser(old.user_id, old.endpoint)


async def forget_browser(user_id: int, endpoint: str) -> None:
    params = {"user_id": f"eq.{user_id}", "endpoint": f"eq.{endpoint}"}
    await _send("DELETE", "browsers", params=params)
