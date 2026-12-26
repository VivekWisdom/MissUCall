"""Each time the user had the AI ring someone's ordinary phone. The number is never in here."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID, uuid4

from .. import store
from ..core.rules import Person


@dataclass(frozen=True)
class Ring:
    id: UUID
    created_at: datetime
    state: str  # ringing, connected, no_answer, busy or failed
    attempt_id: str | None


@dataclass(frozen=True)
class Rung(Ring):
    person: Person
    user: store.User


def _ring(row: dict) -> dict:
    return {
        "id": UUID(row["id"]),
        "created_at": datetime.fromisoformat(row["created_at"]),
        "state": row["state"],
        "attempt_id": row["attempt_id"],
    }


async def claim(person_id: int, on_day: date) -> UUID | None:
    """The one try for this day, or None if it is gone. The database decides, so pressing twice at
    once can't ring twice."""
    ring_id = uuid4()
    row = {"id": str(ring_id), "person_id": person_id, "on_day": on_day.isoformat()}
    new = await store._add_once("phone_rings", key="person_id,on_day", **row)
    return ring_id if new else None


async def give_back(ring_id: UUID) -> None:
    """Only when nothing was sent to Sarvam."""
    await store._send("DELETE", "phone_rings", params={"id": f"eq.{ring_id}"})


async def placed(ring_id: UUID, attempt_id: str) -> None:
    params = {"id": f"eq.{ring_id}"}
    await store._send("PATCH", "phone_rings", params=params, json={"attempt_id": attempt_id})


async def end(ring_id: UUID, state: str) -> bool:
    """False if we knew before: an ending counts once."""
    params = {"id": f"eq.{ring_id}", "state": "eq.ringing"}
    return bool(await store._send("PATCH", "phone_rings", params=params, json={"state": state}))


async def latest(person_id: int) -> Ring | None:
    params = {"person_id": f"eq.{person_id}", "order": "created_at.desc", "limit": 1}
    rows = await store._send("GET", "phone_rings", params=params)
    return Ring(**_ring(rows[0])) if rows else None


async def find(ring_id: UUID) -> Rung | None:
    who = f"people(*,user:users!people_user_id_fkey({store.USER_COLUMNS}))"
    params = {"id": f"eq.{ring_id}", "select": f"*,{who}"}
    rows = await store._send("GET", "phone_rings", params=params)
    if not rows:
        return None
    person = rows[0]["people"]
    user = store._user(person["user"])
    return Rung(**_ring(rows[0]), person=store._pick(Person, person), user=user)


async def they_answered(call_id: UUID, person_id: int, at: datetime) -> bool:
    """A chat like any other, which the user started. False if it is there already."""
    return await store._add_once(
        "calls",
        id=str(call_id),
        person_id=person_id,
        created_at=at.isoformat(),
        ended_at=store._now(),
        outcome="companion",
        recap="writing",
    )
