"""A plan for one week that shares a family's or some friends' calls out. No network here.

Code always makes the plan. `why_not` is the only judge of a line, whoever suggested it: the code
below, or a plan made yesterday. The agent at Sarvam only turns the user's words into changes.
"""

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


class Part(StrEnum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"


# Inside 9 AM to 8 PM, on the clock of the person who is called.
PART_HOURS = {
    Part.MORNING: (FIRST_HOUR, 12),
    Part.AFTERNOON: (12, 17),
    Part.EVENING: (17, LAST_HOUR),
}


@dataclass(frozen=True)
class Change:
    """What is different this week, on some days or until a day. One of:
    - someone has no time: a person or a caller
    - a person would rather talk at a `part` of the day. A wish, which never widens what is allowed
    - a caller hands their calls `to` another one
    """

    until: date | None = None  # that day too
    person_id: int | None = None
    caller: str | None = None
    days: tuple[date, ...] = ()
    part: Part | None = None
    to: str | None = None

    @property
    def about(self) -> tuple:
        """A newer change about the same thing takes the place of the older one."""
        return self.person_id, self.caller, self.part is not None, self.to is not None

    def covers(self, day: date) -> bool:
        return day in self.days or (self.until is not None and day <= self.until)

    def is_over(self, today: date) -> bool:
        return max([*self.days, *([self.until] if self.until else [])], default=today) < today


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
    unmet: tuple[int, ...] = ()  # which changes couldn't be followed everywhere, by number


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
    """Handing calls over takes them away from that caller too."""
    return any(
        change.covers(day)
        and change.part is None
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


def _callers_days(week: Week, line: Line) -> set[date]:
    """Which days it can be for the caller. Without a time it may be two."""
    person, zone = week.person(line.person_id), ZoneInfo(week.caller(line.caller).timezone)
    if line.at:
        return {line.at.astimezone(zone).date()}
    hours = _callable(line.day, person)
    return {at.astimezone(zone).date() for at in (hours.start, hours.end)}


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
    if any(_away(week, day, caller=caller.key) for day in _callers_days(week, line)):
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


def _wish(week: Week, person_id: int, day: date) -> Part | None:
    """The newest one counts."""
    for change in reversed(week.changes):
        if change.part and change.person_id == person_id and change.covers(day):
            return change.part
    return None


def _part_of(day: date, person: Person, part: Part) -> Slot:
    zone = ZoneInfo(person.timezone)
    return Slot(*(datetime.combine(day, clock(hour), zone) for hour in PART_HOURS[part]))


def _misses_wish(week: Week, line: Line) -> bool:
    """Whether this call is at another part of the day than they would like. One without a time
    does only if the caller is never free then."""
    person = week.person(line.person_id)
    if not (part := _wish(week, person.id, line.day)):
        return False
    wanted = _part_of(line.day, person, part)
    if line.at:
        return not wanted.start <= line.at < wanted.end
    caller = week.caller(line.caller)
    return bool(caller.free) and not free(caller, wanted)


def _first(both: Sequence[Slot], busy: Sequence[datetime]) -> datetime:
    """The first time that isn't beside another call of the same caller, if there is one."""
    for slot in both:
        at = _quarter(slot.start)
        while at < slot.end:
            if all(abs(at - other) >= SHORTEST for other in busy):
                return at
            at += timedelta(minutes=15)
    return _quarter(both[0].start)


def _line(week: Week, person: Person, caller: Caller, day: date, lines: Sequence[Line]) -> Line:
    """The first time that suits both, at the part of the day they would like if there is one."""
    both = together(week, person, caller, day)
    if both and (part := _wish(week, person.id, day)):
        both = _both(both, [_part_of(day, person, part)]) or both
    busy = [one.at for one in lines if one.caller == caller.key and one.at]
    at = _first(both, busy).astimezone(UTC) if both else None
    return Line(person.id, caller.key, day, at)


def _best(
    week: Week, person: Person, wanted: int, lines: Sequence[Line], callers: Iterable[Caller]
) -> Line | None:
    """The best call for them near the day it is due, beside those that are planned."""
    best: tuple[tuple, Line] | None = None
    callers = list(callers)
    for ahead, day in enumerate(week.days()):
        for order, caller in enumerate(callers):
            line = _line(week, person, caller, day, lines)
            if why_not(week, line, lines):
                continue
            again = (person.id, caller.key) in week.last_pairs
            cost = (
                2 * abs(ahead - wanted)  # near the day it is due
                + 3 * sum(one.caller == caller.key for one in lines)  # shared out
                + sum(one.day == day for one in lines)  # not all on one day
                + again * (12 if week.kind is Kind.FRIENDS else 2)  # new pairs for friends
                + 8 * _misses_wish(week, line)
            )
            if best is None or (cost, ahead, order) < best[0]:
                best = ((cost, ahead, order), line)
    return best and best[1]


def _ahead(week: Week, line: Line) -> int:
    return (line.day - week.starts).days


def _hand_over(week: Week, line: Line) -> int | None:
    """Which change gives this call to another caller."""
    if week.person(line.person_id) is None or week.caller(line.caller) is None:
        return None
    for number, change in enumerate(week.changes):
        days = _callers_days(week, line)
        if change.to and change.caller == line.caller and any(map(change.covers, days)):
            return number
    return None


def _keep(week: Week, before: Sequence[Line]) -> tuple[list[Line], set[int]]:
    """What stays of an earlier plan. Only the calls that a change is about move, so that the
    others are still where the user saw them. Also says which handovers didn't work out."""
    kept: list[Line] = []
    moved: list[tuple[int | None, Line]] = []
    for line in before:
        number = _hand_over(week, line)
        if number is None and why_not(week, line, kept) is None and not _misses_wish(week, line):
            kept.append(line)
        elif line.day in week.days() and week.person(line.person_id):
            moved.append((number, line))
    unmet = set()
    for number, line in moved:
        person = week.person(line.person_id)
        if number is not None:
            takes = [one for one in week.callers if one.key == week.changes[number].to]
            if found := _best(week, person, _ahead(week, line), kept, takes):
                kept.append(replace(found, ask=line.ask))
            else:
                unmet.add(number)
        elif why_not(week, line, kept) is None:  # only a wish is missed
            found = _best(week, person, _ahead(week, line), kept, week.callers)
            better = found and not _misses_wish(week, found)
            kept.append(replace(found, ask=line.ask) if better else line)
    return kept, unmet


def make(week: Week, before: Sequence[Line] = ()) -> Plan:
    """`before` is the plan that the user is changing."""
    lines, unmet = _keep(week, before)
    due = _wanted(week)
    # Each call that stayed is one of those due: the nearest one.
    for line in list(lines):
        theirs = [one for one in due if one[2].id == line.person_id]
        if not theirs:
            continue
        due.remove(min(theirs, key=lambda one: abs(one[1] - _ahead(week, line))))
    left_out: list[int] = []
    for _, wanted, person in due:
        if len(lines) >= MOST_CALLS:
            break
        if found := _best(week, person, wanted, lines, week.callers):
            lines.append(found)
        elif not any(one.person_id == person.id for one in lines):
            left_out.append(person.id)
    for number, change in enumerate(week.changes):
        theirs = [one for one in lines if one.person_id == change.person_id]
        if change.part and any(_misses_wish(week, one) for one in theirs):
            unmet.add(number)
    return Plan(in_order(week, lines), tuple(dict.fromkeys(left_out)), tuple(sorted(unmet)))


def in_order(week: Week, lines: Iterable[Line]) -> tuple[Line, ...]:
    """By day, each with its question. A call that stayed keeps the one it had."""
    found = sorted(lines, key=lambda one: (one.day, one.at is None, one.at or week.now))
    asked = []
    for number, line in enumerate(found):
        person = week.person(line.person_id)
        asks = FRIENDS_ASKS if person and person.relation == "friend" else FAMILY_ASKS
        at = (week.starts.toordinal() // DAYS + line.person_id + number) % len(asks)
        asked.append(replace(line, ask=line.ask or asks[at]))
    return tuple(asked)
