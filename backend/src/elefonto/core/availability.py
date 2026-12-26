"""When a person likes to be called, in their own time zone. No network here.

This only narrows what `rules` allows. With nothing set, the user hasn't said: that is None here,
never "any time". A date to avoid wins over every other time.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Self
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, Field, StrictInt, model_validator

from .hours import FIRST_HOUR, LAST_HOUR
from .rules import Person

DAYS_AHEAD = 366  # the furthest date the user may set, and how far we look
OPENS, CLOSES = f"{FIRST_HOUR:02}:00", f"{LAST_HOUR:02}:00"


def _in_calling_hours(value: str) -> str:
    if not OPENS <= value <= CLOSES:
        raise ValueError("outside calling hours")
    return value


def _real(value: str) -> str:
    date.fromisoformat(value)
    return value


# Kept as text, because these are their clock and calendar, not moments. ISO text sorts correctly.
Clock = Annotated[
    str, Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$"), AfterValidator(_in_calling_hours)
]
Day = Annotated[str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"), AfterValidator(_real)]
Weekday = Annotated[StrictInt, Field(ge=0, le=6)]  # Monday is 0


class _Times(BaseModel, extra="forbid", frozen=True):
    start: Clock = Field(alias="from")
    end: Clock = Field(alias="to")

    @model_validator(mode="after")
    def _in_order(self) -> Self:
        if self.end <= self.start:
            raise ValueError("it must end after it starts")
        return self


class Usual(_Times):
    days: Annotated[list[Weekday], Field(min_length=1, max_length=7)]

    @model_validator(mode="after")
    def _each_day_once(self) -> Self:
        if len(set(self.days)) < len(self.days):
            raise ValueError("a day is there twice")
        return self


class Once(_Times):
    date: Day


class Away(BaseModel, extra="forbid", frozen=True):
    start: Day = Field(alias="from")
    end: Day = Field(alias="to")  # this day too

    @model_validator(mode="after")
    def _in_order(self) -> Self:
        if self.end < self.start:
            raise ValueError("it must end on or after the day it starts")
        return self


class Availability(BaseModel, extra="forbid", frozen=True):
    usual: Annotated[list[Usual], Field(max_length=14)] = []
    once: Annotated[list[Once], Field(max_length=20)] = []
    away: Annotated[list[Away], Field(max_length=10)] = []

    def avoids(self, day: str) -> bool:
        return any(away.start <= day <= away.end for away in self.away)


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime


def without_past(times: Availability, zone: ZoneInfo, now: datetime) -> Availability:
    """Drops one-off times and dates to avoid that are over."""
    local = now.astimezone(zone)
    today, clock = local.date().isoformat(), local.strftime("%H:%M")
    return Availability(
        usual=times.usual,
        once=[one for one in times.once if (one.date, one.end) > (today, clock)],
        away=[one for one in times.away if one.end >= today],
    )


def too_far(times: Availability, now: datetime) -> bool:
    last = (now + timedelta(days=DAYS_AHEAD)).date().isoformat()
    return any(day > last for day in [o.date for o in times.once] + [a.end for a in times.away])


def _on(times: Availability, zone: ZoneInfo, day: date) -> list[Slot]:
    """That day's good times, in order, with overlapping ones joined."""
    iso = day.isoformat()
    if times.avoids(iso):
        return []
    that_day = [one for one in times.usual if day.weekday() in one.days]
    that_day += [one for one in times.once if one.date == iso]
    joined: list[tuple[str, str]] = []
    for start, end in sorted((one.start, one.end) for one in that_day):
        if joined and start <= joined[-1][1]:
            start, before = joined.pop()
            end = max(end, before)
        joined.append((start, end))
    return [
        Slot(*(datetime.combine(day, time.fromisoformat(at), zone) for at in pair))
        for pair in joined
    ]


def _left_on_day_of(times: Availability, zone: ZoneInfo, now: datetime) -> list[Slot] | None:
    times = without_past(times, zone, now)
    today = now.astimezone(zone).date()
    if not (times.usual or times.once or times.avoids(today.isoformat())):
        return None
    return [slot for slot in _on(times, zone, today) if slot.end > now.astimezone(UTC)]


def _of(person: Person) -> tuple[Availability, ZoneInfo]:
    return Availability.model_validate(person.availability), ZoneInfo(person.timezone)


def current(person: Person, now: datetime) -> Availability:
    """What the user set, without what is over."""
    return without_past(*_of(person), now)


def good_today(person: Person, now: datetime) -> list[Slot] | None:
    """What is left of their good times, on today's date where they live.

    None when we don't know. The user plays the practice person, so times don't apply to them.
    """
    return None if person.is_practice else _left_on_day_of(*_of(person), now)


def suits_now(person: Person, now: datetime) -> bool | None:
    slots = good_today(person, now)
    if slots is None:
        return None
    return bool(slots) and slots[0].start <= now


def next_good(person: Person, now: datetime) -> Slot | None:
    """The good time we are in, or the next one."""
    if person.is_practice:
        return None
    times, zone = _of(person)
    today = now.astimezone(zone).date()
    slots = (
        s for ahead in range(DAYS_AHEAD + 1) for s in _on(times, zone, today + timedelta(ahead))
    )
    return next((slot for slot in slots if slot.end > now), None)


def _usual_on(person: Person, day: date) -> list[Slot]:
    """Their weekly good times on that day. A one-off time says nothing about other weeks."""
    times, zone = _of(person)
    return _on(Availability(usual=times.usual), zone, day)


def usually_suits(person: Person, moment: datetime) -> bool | None:
    """Whether this day and time suit them every week. None when we don't know."""
    times, zone = _of(person)
    if person.is_practice or not times.usual:
        return None
    slots = _usual_on(person, moment.astimezone(zone).date())
    return any(slot.start <= moment < slot.end for slot in slots)


def nearest_usual(person: Person, moment: datetime) -> datetime:
    """The closest time in any week that suits them, at the same hour if it can be. It stays as it
    is if it suits them, or if we don't know."""
    if usually_suits(person, moment) is not False:
        return moment
    local, near = moment.astimezone(ZoneInfo(person.timezone)), []
    for by in range(-3, 4):
        same_hour = local + timedelta(days=by)
        for slot in _usual_on(person, same_hour.date()):
            # Not the last minute of a good time: they should have some of it left.
            last = max(slot.start, slot.end - timedelta(minutes=15))
            near.append(min(max(same_hour, slot.start), last))
    return min(near, key=lambda at: abs(at - moment), default=moment)


def good_times_on(person: Person, day: date, now: datetime) -> list[Slot] | None:
    """Their good times on one day. None when we don't know, as in `good_today`."""
    times, zone = _of(person)
    times = without_past(times, zone, now)
    if not (times.usual or times.once or times.avoids(day.isoformat())):
        return None
    return _on(times, zone, day)


def avoids(person: Person, day: date) -> bool:
    return _of(person)[0].avoids(day.isoformat())


def is_away(person: Person, moment: datetime) -> bool:
    times, zone = _of(person)
    return times.avoids(moment.astimezone(zone).date().isoformat())


def days_until_possible(person: Person, start: datetime) -> int | None:
    """Days from `start` to the first one we wouldn't rule out. None if that is over a year."""
    if person.is_practice:
        return 0
    times, zone = _of(person)
    local = start.astimezone(zone)
    for ahead in range(DAYS_AHEAD + 1):
        if _left_on_day_of(times, zone, local + timedelta(days=ahead)) != []:
            return ahead
    return None


def an_hour_from(moment: datetime, person: Person) -> Once | None:
    """A one-off time starting then. None if that isn't inside calling hours where they live."""
    local = moment.astimezone(ZoneInfo(person.timezone))
    start = local.strftime("%H:%M")
    if not OPENS <= start < CLOSES:
        return None
    end = min((local + timedelta(hours=1)).strftime("%H:%M"), CLOSES)
    return Once(**{"date": local.date().isoformat(), "from": start, "to": end})
