"""Who may be called, and when. No network here."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from zoneinfo import ZoneInfo

FIRST_HOUR, LAST_HOUR = 9, 20  # from 9 AM until 8 PM where they live


@dataclass(frozen=True)
class Person:
    id: int
    name: str
    relation: str
    timezone: str
    is_adult: bool
    is_practice: bool  # the user plays this person themselves, so nobody else is called
    consent_at: str | None
    stopped_at: str | None
    mood_enabled: bool
    mood_told_at: str | None

    @property
    def mood_allowed(self) -> bool:
        return self.is_adult and self.mood_enabled


class Refusal(StrEnum):
    STOPPED = "stopped"
    NO_CONSENT = "no_consent"
    OUTSIDE_HOURS = "outside_hours"


def why_not_call(person: Person, now: datetime) -> Refusal | None:
    """The reason this person must not be called now, or None. `now` needs a time zone."""
    if person.stopped_at:
        return Refusal.STOPPED
    if person.is_practice:
        return None
    if not person.consent_at:
        return Refusal.NO_CONSENT
    if not FIRST_HOUR <= now.astimezone(ZoneInfo(person.timezone)).hour < LAST_HOUR:
        return Refusal.OUTSIDE_HOURS
    return None
