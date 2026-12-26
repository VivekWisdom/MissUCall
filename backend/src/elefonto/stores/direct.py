"""One account rings another: two people in a room, and no AI.

Two rows in `calls`, one in each space, because nobody may read the other's. The caller's has the
call's own ID and its times. The one in the space of whoever is rung is an incoming call. If the AI
takes a message, it hangs on that one, and the caller never sees it.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from .. import store
from ..core.flow import Outcome
from ..core.rules import Person

RINGS_FOR = timedelta(seconds=30)


@dataclass(frozen=True)
class Side:
    """One of the two, with their own row about the other."""

    call_id: UUID
    user: store.User
    person: Person
    answers: int


@dataclass(frozen=True)
class Direct:
    id: UUID
    created_at: datetime
    rings_until: datetime
    answered: bool
    ended: bool
    caller: Side
    rung: Side

    def state(self, now: datetime) -> str:
        if self.ended or not (self.answered or now < self.rings_until):
            return "ended"
        return "talking" if self.answered else "ringing"


async def new(person_id: int, their_person_id: int, *, silent: bool) -> UUID:
    """`person_id` is the caller's row, and the other one is that of whoever is rung. When their
    phone may not ring now, the call is over at once, and only shows that someone tried."""
    call_id, now = uuid4(), datetime.now(UTC)
    ends = now if silent else now + RINGS_FOR
    both = {
        "kind": "direct",
        "rings_until": ends.isoformat(),
        "ended_at": now.isoformat() if silent else None,
        "outcome": Outcome.NO_ANSWER,
    }
    mine = {"id": str(call_id), "person_id": person_id, "incoming": False, "direct_id": None}
    theirs = {
        "id": str(uuid4()),
        "person_id": their_person_id,
        "incoming": True,
        "direct_id": str(call_id),
    }
    await store._send("POST", "calls", json=[mine | both, theirs | both])
    return call_id


def _side(row: dict) -> Side:
    paired = store._paired(row)
    return Side(UUID(row["id"]), **paired, answers=row["answers"])


async def find(call_id: UUID) -> Direct | None:
    """Both sides at once. What is shown of it is up to `api/direct.py`."""
    params = {
        "or": f"(id.eq.{call_id},direct_id.eq.{call_id})",
        "kind": "eq.direct",
        "select": f"*,{store.THEIR_PERSON}",
    }
    rows = await store._send("GET", "calls", params=params)
    mine = next((row for row in rows if not row["incoming"] and row["id"] == str(call_id)), None)
    theirs = next((row for row in rows if row["direct_id"] == str(call_id)), None)
    if not mine or not theirs:
        return None  # one of them deleted the other, or their account
    return Direct(
        id=call_id,
        created_at=datetime.fromisoformat(mine["created_at"]),
        rings_until=datetime.fromisoformat(mine["rings_until"]),
        answered=mine["answered_at"] is not None,
        ended=mine["ended_at"] is not None,
        caller=_side(mine),
        rung=_side(theirs),
    )


async def for_message(record_id: UUID) -> Direct | None:
    """The call that this incoming row belongs to."""
    params = {"id": f"eq.{record_id}", "direct_id": "not.is.null", "select": "direct_id"}
    rows = await store._send("GET", "calls", params=params)
    return await find(UUID(rows[0]["direct_id"])) if rows else None


async def ringing_for(user_id: int) -> Direct | None:
    """The newest call that rings this user now."""
    since = (datetime.now(UTC) - RINGS_FOR).isoformat()
    params = {
        "people.user_id": f"eq.{user_id}",
        "kind": "eq.direct",
        "incoming": "is.true",
        "created_at": f"gt.{since}",
        "select": "direct_id,people!inner(user_id)",
        "order": "created_at.desc",
        "limit": 1,
    }
    rows = await store._send("GET", "calls", params=params)
    call = await find(UUID(rows[0]["direct_id"])) if rows else None
    return call if call and call.state(datetime.now(UTC)) == "ringing" else None


async def answer(call: Direct) -> bool:
    """False if it stopped ringing, or another of their phones was first."""
    now = store._now()
    params = {
        "id": f"eq.{call.id}",
        "answered_at": "is.null",
        "ended_at": "is.null",
        "rings_until": f"gt.{now}",
    }
    if not await store._send("PATCH", "calls", params=params, json={"answered_at": now}):
        return False
    both = {"id": f"in.({call.caller.call_id},{call.rung.call_id})"}
    await store._send("PATCH", "calls", params=both, json={"outcome": Outcome.CONNECTED})
    for side in (call.caller, call.rung):
        await store.they_talked(side.person.id)
    return True


async def end(call: Direct) -> None:
    params = {
        "id": f"in.({call.caller.call_id},{call.rung.call_id})",
        "ended_at": "is.null",
    }
    await store._send("PATCH", "calls", params=params, json={"ended_at": store._now()})
