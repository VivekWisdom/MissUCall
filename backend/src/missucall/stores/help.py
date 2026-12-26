"""Alerts that someone may need help, from calls to the phone line. Never what was said."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from .. import store
from ..core.rules import Person


@dataclass(frozen=True)
class Alert:
    person: Person | None  # None: a number that isn't on the user's list
    phone_ending: str


async def begin(call_id: UUID, user_id: int, person: Person | None, phone_ending: str) -> bool:
    """False if this call has an alert already. The database decides, so two at once can't both."""
    return await store._add_once(
        "help_alerts",
        call_id=str(call_id),
        user_id=user_id,
        person_id=person and person.id,
        phone_ending=phone_ending,
        key="call_id",
    )


async def sent(call_id: UUID) -> None:
    """At least one of the user's browsers was reached."""
    row = {"sent_at": store._now()}
    await store._send("PATCH", "help_alerts", params={"call_id": f"eq.{call_id}"}, json=row)


async def was_sent(call_id: UUID) -> bool:
    params = {"call_id": f"eq.{call_id}", "sent_at": "not.is.null", "select": "call_id"}
    return bool(await store._send("GET", "help_alerts", params=params))


async def find(user_id: int, call_id: UUID) -> Alert | None:
    """Only if it is this user's."""
    params = {
        "call_id": f"eq.{call_id}",
        "user_id": f"eq.{user_id}",
        "select": "phone_ending,people(*)",
    }
    rows = await store._send("GET", "help_alerts", params=params)
    if not rows:
        return None
    who = rows[0]["people"]
    return Alert(store._pick(Person, who) if who else None, rows[0]["phone_ending"])


async def forget(user_id: int, call_id: UUID) -> None:
    params = {"call_id": f"eq.{call_id}", "user_id": f"eq.{user_id}"}
    await store._send("DELETE", "help_alerts", params=params)


async def forget_old() -> None:
    """With the calls from other numbers, which hold the same four digits."""
    before = (datetime.now(UTC) - store.OTHERS_KEPT).isoformat()
    await store._send("DELETE", "help_alerts", params={"created_at": f"lt.{before}"})
