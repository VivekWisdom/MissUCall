"""Circles, and the plans for their week. A circle holds no copy of a person: deleting it leaves
people, their consent, their calls and a stop as they are."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from .. import store
from ..core.week import DAYS, Caller, Change, Free, Kind, Line, Part, Plan

SESSIONS_KEPT = timedelta(days=1)  # at Sarvam
PLANS_KEPT = timedelta(days=30)  # long enough for last week's pairs


@dataclass(frozen=True)
class Circle:
    id: int
    kind: Kind
    name: str
    callers: tuple[Caller, ...]
    people: tuple[int, ...]  # only for friends


@dataclass(frozen=True)
class SavedPlan:
    id: UUID
    circle_id: int
    in_use: bool
    starts: date
    timezone: str
    changes: tuple[Change, ...]
    lines: tuple[Line, ...]
    left_out: tuple[int, ...]
    reminders: tuple[int, ...]
    session_id: str | None
    unmet: tuple[int, ...] = ()  # changes that couldn't be followed everywhere, by number
    fresh: bool = False  # made anew, not from the plan in use
    earlier: tuple[Line, ...] = ()  # what is left of the plan before it, until this one starts


# --- circles


def _circle(row: dict) -> Circle:
    callers = tuple(
        Caller(
            one["key"],
            one["name"],
            one["timezone"],
            tuple(Free.model_validate(time) for time in one["free"]),
        )
        for one in row["callers"]
    )
    people = tuple(one["person_id"] for one in row["circle_people"])
    return Circle(row["id"], Kind(row["kind"]), row["name"], callers, people)


def _callers(callers: tuple[Caller, ...]) -> list[dict]:
    return [
        {
            "key": one.key,
            "name": one.name,
            "timezone": one.timezone,
            "free": [time.model_dump(by_alias=True) for time in one.free],
        }
        for one in callers
    ]


async def circles_of(user_id: int) -> list[Circle]:
    params = {"user_id": f"eq.{user_id}", "select": "*,circle_people(person_id)", "order": "id"}
    return [_circle(row) for row in await store._send("GET", "circles", params=params)]


async def _set_people(circle_id: int, people: tuple[int, ...]) -> None:
    params = {"circle_id": f"eq.{circle_id}"}
    await store._send("DELETE", "circle_people", params=params)
    if people:
        rows = [{"circle_id": circle_id, "person_id": one} for one in people]
        await store._send("POST", "circle_people", json=rows)


async def add_circle(
    user_id: int, kind: Kind, name: str, callers: tuple[Caller, ...], people: tuple[int, ...]
) -> int:
    row = {"user_id": user_id, "kind": kind, "name": name, "callers": _callers(callers)}
    made = (await store._send("POST", "circles", json=row))[0]["id"]
    await _set_people(made, people)
    return made


async def change_circle(
    circle_id: int, name: str, callers: tuple[Caller, ...], people: tuple[int, ...]
) -> None:
    row = {"name": name, "callers": _callers(callers)}
    await store._send("PATCH", "circles", params={"id": f"eq.{circle_id}"}, json=row)
    await _set_people(circle_id, people)


async def forget_circle(circle_id: int) -> None:
    await store._send("DELETE", "circles", params={"id": f"eq.{circle_id}"})


# --- plans


def _write_change(one: Change) -> dict:
    return {
        "until": one.until and one.until.isoformat(),
        "person_id": one.person_id,
        "caller": one.caller,
        "days": [day.isoformat() for day in one.days],
        "part": one.part,
        "to": one.to,
    }


def _change(one: dict) -> Change:
    """Those saved before 27 December 2026 have only the first three."""
    return Change(
        until=date.fromisoformat(one["until"]) if one["until"] else None,
        person_id=one["person_id"],
        caller=one["caller"],
        days=tuple(date.fromisoformat(day) for day in one.get("days") or []),
        part=Part(one["part"]) if one.get("part") else None,
        to=one.get("to"),
    )


def _write_line(one: Line) -> dict:
    return {
        "person_id": one.person_id,
        "caller": one.caller,
        "day": one.day.isoformat(),
        "at": one.at.isoformat() if one.at else None,
        "ask": one.ask,
    }


def _line(one: dict) -> Line:
    return Line(
        one["person_id"],
        one["caller"],
        date.fromisoformat(one["day"]),
        datetime.fromisoformat(one["at"]) if one["at"] else None,
        one["ask"],
    )


def _kept(plan: SavedPlan) -> dict:
    """The column `lines`, which holds more than the calls."""
    return {
        "calls": [_write_line(one) for one in plan.lines],
        "left_out": list(plan.left_out),
        "unmet": list(plan.unmet),
        "fresh": plan.fresh,
        "earlier": [_write_line(one) for one in plan.earlier],
    }


def _plan(row: dict) -> SavedPlan:
    kept = row["lines"]
    return SavedPlan(
        id=UUID(row["id"]),
        circle_id=row["circle_id"],
        in_use=row["in_use"],
        starts=date.fromisoformat(row["starts"]),
        timezone=row["timezone"],
        changes=tuple(_change(one) for one in row["changes"]),
        lines=tuple(_line(one) for one in kept["calls"]),
        left_out=tuple(kept["left_out"]),
        reminders=tuple(row["reminders"]),
        session_id=row["session_id"],
        unmet=tuple(kept.get("unmet") or []),
        fresh=kept.get("fresh", False),
        earlier=tuple(_line(one) for one in kept.get("earlier") or []),
    )


async def plans_of(user_id: int) -> list[SavedPlan]:
    params = {
        "circles.user_id": f"eq.{user_id}",
        "select": "*,circles!inner(user_id)",
        "order": "created_at.desc",
    }
    return [_plan(row) for row in await store._send("GET", "week_plans", params=params)]


async def save_draft(
    circle_id: int,
    starts: date,
    timezone: str,
    changes: tuple[Change, ...],
    plan: Plan,
    session_id: str | None,
    *,
    fresh: bool = False,
) -> SavedPlan:
    """There is one at most, so it takes the place of the last."""
    row = {
        "circle_id": circle_id,
        "in_use": False,
        "starts": starts.isoformat(),
        "timezone": timezone,
        "changes": [_write_change(one) for one in changes],
        "lines": {
            "calls": [_write_line(one) for one in plan.lines],
            "left_out": list(plan.left_out),
            "unmet": list(plan.unmet),
            "fresh": fresh,
            "earlier": [],
        },
        "session_id": session_id,
        "created_at": store._now(),
    }
    await store._send("DELETE", "week_plans", params=_draft_of(circle_id))
    return _plan((await store._send("POST", "week_plans", json=row))[0])


def _draft_of(circle_id: int) -> dict:
    return {"circle_id": f"eq.{circle_id}", "in_use": "is.false"}


async def use(plan: SavedPlan, reminders: list[int]) -> None:
    """In place of the one that was in use. `plan` has the lines as they are now."""
    old = {"circle_id": f"eq.{plan.circle_id}", "in_use": "is.true"}
    await store._send("DELETE", "week_plans", params=old)
    row = {"in_use": True, "reminders": reminders, "session_id": None, "lines": _kept(plan)}
    await store._send("PATCH", "week_plans", params={"id": f"eq.{plan.id}"}, json=row)


async def change_lines(plan: SavedPlan) -> None:
    row = {"lines": _kept(plan)}
    await store._send("PATCH", "week_plans", params={"id": f"eq.{plan.id}"}, json=row)


async def drop_draft(circle_id: int) -> None:
    await store._send("DELETE", "week_plans", params=_draft_of(circle_id))


async def old_sessions() -> list[tuple[UUID, str]]:
    before = (datetime.now(UTC) - SESSIONS_KEPT).isoformat()
    params = {
        "session_id": "not.is.null",
        "created_at": f"lt.{before}",
        "select": "id,session_id",
    }
    rows = await store._send("GET", "week_plans", params=params)
    return [(UUID(row["id"]), row["session_id"]) for row in rows]


async def set_session(plan_id: UUID, session_id: str | None) -> None:
    params = {"id": f"eq.{plan_id}"}
    await store._send("PATCH", "week_plans", params=params, json={"session_id": session_id})


async def session_is_gone(plan_id: UUID) -> None:
    await set_session(plan_id, None)


async def forget_old_plans() -> None:
    before = (datetime.now(UTC) - PLANS_KEPT - timedelta(days=DAYS)).isoformat()
    params = {"created_at": f"lt.{before}", "session_id": "is.null"}
    await store._send("DELETE", "week_plans", params=params)
