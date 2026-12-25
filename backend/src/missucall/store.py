"""The database, through Supabase's Data API. Server-side only: it uses the secret key."""

import os
from dataclasses import dataclass, fields
from datetime import UTC, datetime
from uuid import UUID

import httpx

from .config import demo_names, demo_voice
from .core.companion import Memory
from .core.recap import Kind, Mood, Recap
from .core.rules import Person

MEMORIES_KEPT_IN_MIND = 30


class StoreError(Exception):
    """The database didn't answer, or refused. Callers must not carry on as if it had."""


@dataclass(frozen=True)
class User:
    id: int
    name: str
    voice_id: str | None


@dataclass(frozen=True)
class Call:
    id: UUID
    created_at: datetime
    person: Person
    user: User


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _pick(kind, row: dict):
    return kind(**{field.name: row[field.name] for field in fields(kind)})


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


# --- the demo user and the person they play themselves


async def practice_person(user_key: str) -> Person:
    """The user's practice person. Creates both the first time."""
    params = {"key": f"eq.{user_key}", "people.is_practice": "is.true", "select": "id,people(*)"}
    users = await _send("GET", "users", params=params)
    user_name, person_name = demo_names()
    if not users:
        await _send(
            "POST",
            "users",
            prefer="resolution=ignore-duplicates",
            params={"on_conflict": "key"},
            json={"key": user_key, "name": user_name} | demo_voice(),
        )
        users = await _send("GET", "users", params=params)
    people = users[0]["people"]
    if not people:
        row = {"user_id": users[0]["id"], "name": person_name, "is_practice": True}
        people = await _send("POST", "people", json=row)
    return _pick(Person, people[0])


async def forget_person(person_id: int) -> None:
    """Deletes them with every call, mood and memory."""
    await _send("DELETE", "people", params={"id": f"eq.{person_id}"})


# --- people


async def _set_person(person_id: int, only_if: dict | None = None, **values) -> None:
    params = {"id": f"eq.{person_id}"} | (only_if or {})
    await _send("PATCH", "people", params=params, json=values)


async def stop_calls(person_id: int) -> None:
    """They said "stop calling me". Keeps the first time they said it."""
    await _set_person(person_id, {"stopped_at": "is.null"}, stopped_at=_now())


async def told_about_mood(person_id: int) -> None:
    await _set_person(person_id, {"mood_told_at": "is.null"}, mood_told_at=_now())


async def turn_off_mood(person_id: int) -> None:
    await _set_person(person_id, mood_enabled=False)


async def they_talked(person_id: int) -> None:
    await _set_person(person_id, last_talked_at=_now())


# --- calls


async def new_call(person_id: int) -> UUID:
    return UUID((await _send("POST", "calls", json={"person_id": person_id}))[0]["id"])


async def find_call(call_id: UUID) -> Call | None:
    params = {"id": f"eq.{call_id}", "select": "id,created_at,people(*,users(*))"}
    rows = await _send("GET", "calls", params=params)
    if not rows:
        return None
    person = rows[0]["people"]
    return Call(
        id=call_id,
        created_at=datetime.fromisoformat(rows[0]["created_at"]),
        person=_pick(Person, person),
        user=_pick(User, person["users"]),
    )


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


async def read_recap(call_id: UUID) -> dict:
    """The recap's row, with the notes the user may see."""
    select = "recap,mood,mood_reason,question,suggested_at,person_id,created_at,memories(kind,text)"
    params = {
        "id": f"eq.{call_id}",
        "select": select,
        "memories.kind": f"neq.{Kind.AVOID}",
        "memories.order": "id",
    }
    rows = await _send("GET", "calls", params=params)
    if not rows:
        raise StoreError("no such call")
    return rows[0]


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
