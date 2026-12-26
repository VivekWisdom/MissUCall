"""A plan for one week that shares a family's or some friends' calls out. No network here.

Code always makes the plan. `why_not` is the only judge of a line, whoever suggested it: the code
below, the agent at Sarvam, or a plan made yesterday.
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from datetime import time as clock
from enum import StrEnum
from typing import Annotated, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, model_validator

from . import availability
from .availability import Slot, Weekday
from .hours import FIRST_HOUR, LAST_HOUR
from .rules import Person, why_not_reach
from .today import days_since

DAYS = 7
MOST_CALLS = 7
MOST_CALLERS = 5  # besides the user
MOST_FRIENDS = 8  # in a circle of friends. The family is everyone on the list
SHORTEST = timedelta(minutes=30)  # a time that both have, to be worth planning
YOU = "you"  # the user among the callers

# The questions themselves are in `web/lib/words`. A model never writes or picks one.
FAMILY_ASKS = ("play", "song", "lunch", "festival", "nickname", "film", "mischief", "smell")
FRIENDS_ASKS = ("first", "stuck", "eaten", "again", "ten", "badAt", "quote", "tomorrow")


class Kind(StrEnum):
    FAMILY = "family"
    FRIENDS = "friends"


class Free(BaseModel, extra="forbid", frozen=True):
    """When a caller is usually free, on their own clock. Any hour: it may be day where they call."""

    days: Annotated[list[Weekday], Field(min_length=1, max_length=7)]
    start: Annotated[str, Field(alias="from", pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")]
    end: Annotated[str, Field(alias="to", pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")]

    @model_validator(mode="after")
    def _in_order(self) -> Self:
        if self.end <= self.start:
            raise ValueError("it must end after it starts")
        return self


@dataclass(frozen=True)
class Caller:
    key: str  # "you", or one we made up. It means nothing outside this circle
    name: str
    timezone: str
    free: tuple[Free, ...] = ()  # empty: the user hasn't said, never "any time"


@dataclass(frozen=True)
class Change:
    """Someone is away or busy. One of the two is given."""

    until: date  # that day too
    person_id: int | None = None
    caller: str | None = None


@dataclass(frozen=True)
class Line:
    person_id: int
    caller: str
    day: date  # where the person lives
    at: datetime | None  # None: ask them what time suits
    ask: str = ""


@dataclass(frozen=True)
class Plan:
    lines: tuple[Line, ...]
    left_out: tuple[int, ...] = ()  # due this week, but nobody can call them


class Problem(StrEnum):
    UNKNOWN = "unknown_person_or_caller"
    NOT_ALLOWED = "must_not_be_called"
    WRONG_DAY = "not_in_this_week"
    AVOIDED = "they_are_away"
    TWICE = "second_call_that_day"
    CALLER_AWAY = "caller_is_away"
    NOT_FREE = "caller_is_not_free"
    NOT_THEIR_TIME = "not_a_time_that_suits_them"
    TIME_MADE_UP = "their_times_are_not_known"
    TOO_MANY = "too_many_calls"


@dataclass(frozen=True)
class Week:
    """Everything a plan depends on."""

    kind: Kind
    starts: date
    now: datetime
    people: tuple[Person, ...]
    callers: tuple[Caller, ...]
    changes: tuple[Change, ...] = ()
    taken: frozenset[tuple[int, date]] = field(default_factory=frozenset)  # by another circle
    last_pairs: frozenset[tuple[int, str]] = field(default_factory=frozenset)

    def person(self, person_id: int) -> Person | None:
        return next((one for one in self.people if one.id == person_id), None)

    def caller(self, key: str) -> Caller | None:
        return next((one for one in self.callers if one.key == key), None)

    def days(self) -> list[date]:
        return [self.starts + timedelta(days=n) for n in range(DAYS)]


def may_plan(person: Person, now: datetime) -> bool:
    """Adults who said yes to calls. The practice person is played by the user."""
    return person.is_adult and not person.is_practice and why_not_reach(person, now) is None


def _callable(day: date, person: Person) -> Slot:
    """9 AM to 8 PM for everyone, also for someone who chose hours in their own account. The user may
    never see those, and a plan built from them would show them."""
    zone = ZoneInfo(person.timezone)
    ends = [datetime.combine(day, clock(hour), zone) for hour in (FIRST_HOUR, LAST_HOUR)]
    return Slot(*ends)


def _both(some: Iterable[Slot], others: Iterable[Slot]) -> list[Slot]:
    others = list(others)
    found = [Slot(max(a.start, b.start), min(a.end, b.end)) for a in some for b in others]
    return [slot for slot in found if slot.end - slot.start >= SHORTEST]


def _away(week: Week, day: date, *, person_id: int | None = None, caller: str | None = None):
    return any(
        day <= change.until
        and (change.person_id, change.caller) == (person_id, caller)
        and (person_id or caller)
        for change in week.changes
    )


def suits(person: Person, day: date, now: datetime) -> list[Slot] | None:
    """Their good times that day. None: the user hasn't said. Empty: that day doesn't suit them."""
    slots = availability.good_times_on(person, day, now)
    return None if slots is None else _both(slots, [_callable(day, person)])


def free(caller: Caller, inside: Slot) -> list[Slot]:
    """When the caller is free during that time, whatever their own clock says then."""
    zone, found = ZoneInfo(caller.timezone), []
    first, last = (at.astimezone(zone).date() for at in (inside.start, inside.end))
    day = first
    while day <= last:
        for one in caller.free:
            if day.weekday() in one.days:
                ends = [
                    datetime.combine(day, clock.fromisoformat(at), zone)
                    for at in (one.start, one.end)
                ]
                found.append(Slot(*ends))
        day += timedelta(days=1)
    return _both(found, [inside])


def together(week: Week, person: Person, caller: Caller, day: date) -> list[Slot] | None:
    """Times that suit both. None: there may be one, but the user hasn't told us enough. Empty:
    there is none that day."""
    hours, theirs = _callable(day, person), suits(person, day, week.now)
    if theirs == []:
        return []
    if not caller.free:
        return None
    mine = free(caller, hours)
    if theirs is None:
        return None if mine else []
    return _both(theirs, mine)


def why_not(week: Week, line: Line, before: Sequence[Line] = ()) -> Problem | None:
    """The reason this line can't be in the plan, beside the ones before it."""
    person, caller = week.person(line.person_id), week.caller(line.caller)
    if person is None or caller is None:
        return Problem.UNKNOWN
    if not may_plan(person, week.now):
        return Problem.NOT_ALLOWED
    if line.day not in week.days():
        return Problem.WRONG_DAY
    if len(before) >= MOST_CALLS:
        return Problem.TOO_MANY
    if availability.avoids(person, line.day) or _away(week, line.day, person_id=person.id):
        return Problem.AVOIDED
    planned = {(one.person_id, one.day) for one in before} | week.taken
    if (person.id, line.day) in planned:
        return Problem.TWICE
    hours = _callable(line.day, person)
    their_days = [
        at.astimezone(ZoneInfo(caller.timezone)).date() for at in (hours.start, hours.end)
    ]
    if line.at:
        their_days = [line.at.astimezone(ZoneInfo(caller.timezone)).date()]
    if any(_away(week, day, caller=caller.key) for day in their_days):
        return Problem.CALLER_AWAY
    both = together(week, person, caller, line.day)
    if line.at is None:
        return Problem.NOT_FREE if both == [] else None
    if both is None:
        return Problem.TIME_MADE_UP
    if suits(person, line.day, week.now) == []:
        return Problem.NOT_THEIR_TIME
    if line.at <= week.now or not any(slot.start <= line.at < slot.end for slot in both):
        return Problem.NOT_FREE
    return None


def _quarter(at: datetime) -> datetime:
    """The next quarter of an hour."""
    late = timedelta(minutes=at.minute % 15, seconds=at.second, microseconds=at.microsecond)
    return at + (timedelta(minutes=15) - late if late else timedelta(0))


def _wanted(week: Week) -> list[tuple[int, int, Person]]:
    """Which calls are due, as (their first, second... call, day of the week, who)."""
    found = []
    for person in week.people:
        if not may_plan(person, week.now):
            continue
        since = days_since(person, week.now)
        due = 0 if since is None else max(0, person.every_days - since - 1)
        elsewhere = sum(who == person.id and day in week.days() for who, day in week.taken)
        for turn, day in enumerate(range(due, DAYS, person.every_days)):
            if turn >= elsewhere:
                found.append((turn, day, person))
    return sorted(found, key=lambda one: (one[0], one[1], one[2].id))


def make(week: Week) -> Plan:
    lines: list[Line] = []
    left_out: list[int] = []
    for turn, wanted, person in _wanted(week):
        if len(lines) >= MOST_CALLS:
            break
        best: tuple[tuple, Line] | None = None
        for ahead, day in enumerate(week.days()):
            for order, caller in enumerate(week.callers):
                both = together(week, person, caller, day)
                at = _quarter(both[0].start).astimezone(UTC) if both else None
                line = Line(person.id, caller.key, day, at)
                if why_not(week, line, lines):
                    continue
                again = (person.id, caller.key) in week.last_pairs
                cost = (
                    2 * abs(ahead - wanted)  # near the day it is due
                    + 3 * sum(one.caller == caller.key for one in lines)  # shared out
                    + sum(one.day == day for one in lines)  # not all on one day
                    + again * (12 if week.kind is Kind.FRIENDS else 2)  # new pairs for friends
                )
                if best is None or (cost, ahead, order) < best[0]:
                    best = ((cost, ahead, order), line)
        if best:
            lines.append(best[1])
        elif turn == 0:
            left_out.append(person.id)
    return Plan(in_order(week, lines), tuple(left_out))


def cost(week: Week, lines: Sequence[Line]) -> int:
    """How good a whole plan is, by the same rules as `make`. Lower is better. It says nothing about
    how many calls there are, so compare only plans with the same calls for each person."""
    due: dict[int, list[int]] = {}
    for _, day, person in _wanted(week):
        due.setdefault(person.id, []).append(day)
    late = 0
    for who, wanted in due.items():
        days = sorted((one.day - week.starts).days for one in lines if one.person_id == who)
        late += sum(abs(day - want) for day, want in zip(days, wanted, strict=False))

    def pairs(counts: Counter) -> int:
        return sum(n * (n - 1) // 2 for n in counts.values())

    again = sum((one.person_id, one.caller) in week.last_pairs for one in lines)
    return (
        2 * late
        + 3 * pairs(Counter(one.caller for one in lines))
        + pairs(Counter(one.day for one in lines))
        + again * (12 if week.kind is Kind.FRIENDS else 2)
    )


def in_order(week: Week, lines: Iterable[Line]) -> tuple[Line, ...]:
    """By day, each with its question."""
    found = sorted(lines, key=lambda one: (one.day, one.at is None, one.at or week.now))
    asked = []
    for number, line in enumerate(found):
        person = week.person(line.person_id)
        asks = FRIENDS_ASKS if person and person.relation == "friend" else FAMILY_ASKS
        at = (week.starts.toordinal() // DAYS + line.person_id + number) % len(asks)
        asked.append(replace(line, ask=asks[at]))
    return tuple(asked)


def keep_good(week: Week, lines: Iterable[Line]) -> list[Line]:
    """Only what `why_not` lets through."""
    kept: list[Line] = []
    for line in lines:
        if why_not(week, line, kept) is None:
            kept.append(line)
    return kept
