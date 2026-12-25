"""Who to call today, and why. One suggestion at most. No network here."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

from .availability import (
    Once,
    an_hour_from,
    current,
    days_until_possible,
    good_today,
    suits_now,
)
from .flow import Outcome
from .recap import Mood, should_call_today
from .rules import Person

EMERGENCY_LASTS = timedelta(hours=24)


@dataclass(frozen=True)
class PastCall:
    created_at: datetime
    outcome: str | None
    better_time: str | None
    suggested_at: datetime | None
    mood: Mood | None
    question: str | None
    id: str | None = None
    translations: dict = field(default_factory=dict)  # by language, then by line


class Reason(StrEnum):
    """The most pressing first."""

    EMERGENCY = "emergency"
    LOW = "low"  # low on their last two calls
    ASKED = "asked"  # they were busy and gave a better time
    CHATTED = "chatted"  # they talked to the companion, not to the user
    OVERDUE = "overdue"
    NEVER = "never"  # we don't know when they last talked


@dataclass(frozen=True)
class Suggestion:
    person: Person
    reason: Reason
    days_since: int | None
    better_time: str | None = None
    question: str | None = None


def _time(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def talked_at(person: Person) -> datetime | None:
    return _time(person.last_talked_at)


def days_since(person: Person, now: datetime) -> int | None:
    """Calendar days where they live, so that last night counts as yesterday."""
    last = talked_at(person)
    if last is None:
        return None
    zone = ZoneInfo(person.timezone)
    return max(0, (now.astimezone(zone).date() - last.astimezone(zone).date()).days)


def end_of_day(person: Person, now: datetime) -> datetime:
    midnight = now.astimezone(ZoneInfo(person.timezone)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return midnight + timedelta(days=1)


def why_call(person: Person, calls: Sequence[PastCall], now: datetime) -> Suggestion | None:
    """Why the user should call this person today, or None. `calls` are newest first."""
    talked = talked_at(person)
    # Once the two have talked, whatever came before is settled.
    calls = [call for call in calls if talked is None or call.created_at > talked]
    since = days_since(person, now)
    question = next((call.question for call in calls if call.question), None)

    def because(reason: Reason, **extra) -> Suggestion:
        return Suggestion(person, reason, since, question=question, **extra)

    if any(
        call.outcome == Outcome.EMERGENCY and now - call.created_at < EMERGENCY_LASTS
        for call in calls
    ):
        return because(Reason.EMERGENCY)
    snoozed = _time(person.snoozed_until)
    if snoozed and now < snoozed:
        return None
    if should_call_today([call.mood for call in calls if call.mood]):
        return because(Reason.LOW)
    if good_today(person, now) == []:
        return None  # the times that suit them are over for today, or today is one to avoid
    due = [c for c in calls if c.suggested_at and c.suggested_at < end_of_day(person, now)]
    if due and due[0] is calls[0]:
        if due[0].better_time:
            return because(Reason.ASKED, better_time=due[0].better_time)
        return because(Reason.CHATTED)
    if since is None:
        return because(Reason.NEVER)
    return because(Reason.OVERDUE) if since >= person.every_days else None


def suggest(
    people: Sequence[tuple[Person, Sequence[PastCall]]], now: datetime
) -> Suggestion | None:
    """The one person to call today."""
    found = [why_call(person, calls, now) for person, calls in people]
    order = list(Reason)

    def pressing(suggestion: Suggestion) -> tuple:
        waited = (suggestion.days_since or 0) / suggestion.person.every_days
        return order.index(suggestion.reason), -waited

    return min((s for s in found if s), key=pressing, default=None)


def days_until(person: Person, now: datetime) -> int | None:
    """In how many days to call them next, on a day that suits them. Never today."""
    since = days_since(person, now)
    wait = max(1, person.every_days - (since or 0)) if since is not None else 1
    more = days_until_possible(person, end_of_day(person, now) + timedelta(days=wait - 1))
    return None if more is None else wait + more


def next_up(
    people: Sequence[tuple[Person, Sequence[PastCall]]], now: datetime
) -> tuple[Person, int] | None:
    """When nobody is due: who comes next, and in how many days."""
    waits = [(person, wait) for person, _ in people if (wait := days_until(person, now))]
    return min(waits, key=lambda wait: wait[1], default=None)


@dataclass(frozen=True)
class BetterTime:
    once: Once
    said: str | None  # in their words. Without them, it is our guess from the last chat


def better_time(person: Person, calls: Sequence[PastCall], now: datetime) -> BetterTime | None:
    """A time from their last call that the user could add. `calls` are newest first."""
    talked = talked_at(person)
    call = next((call for call in calls if call.suggested_at), None)
    if person.is_practice or not call or call.suggested_at <= now:
        return None
    if talked and call.created_at <= talked:
        return None
    once = an_hour_from(call.suggested_at, person)
    if not once or current(person, now).avoids(once.date):
        return None
    if suits_now(person, call.suggested_at):
        return None  # it is among their times already
    return BetterTime(once, call.better_time)
