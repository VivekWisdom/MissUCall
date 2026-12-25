"""Who to call today, and why. One suggestion at most. No network here."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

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


def days_since(person: Person, now: datetime) -> int | None:
    """Calendar days where they live, so that last night counts as yesterday."""
    last = _time(person.last_talked_at)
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
    talked = _time(person.last_talked_at)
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


def next_up(
    people: Sequence[tuple[Person, Sequence[PastCall]]], now: datetime
) -> tuple[Person, int] | None:
    """When nobody is due: who comes next, and in how many days."""
    waits = []
    for person, _ in people:
        since = days_since(person, now)
        waits.append((person, max(1, person.every_days - (since or 0)) if since is not None else 1))
    return min(waits, key=lambda wait: wait[1], default=None)
