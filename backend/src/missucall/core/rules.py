"""Who may be called, and when. No network here."""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from zoneinfo import ZoneInfo

from .age import AgeGroup
from .language import OFFERED, Language
from .openings import Style

FIRST_HOUR, LAST_HOUR = 9, 20  # from 9 AM until 8 PM where they live


@dataclass(frozen=True)
class Person:
    id: int
    name: str
    relation: str
    timezone: str
    language: Language  # of the call
    is_adult: bool
    age_group: AgeGroup | None  # None: added before there were groups, so only is_adult is known
    speak_slower: bool
    wait_longer: bool
    is_practice: bool  # the user plays this person themselves, so nobody else is called
    consent_at: str | None
    stopped_at: str | None
    mood_enabled: bool
    mood_told_at: str | None
    mood_refused_at: str | None  # they said no themselves; the user can't turn it back on
    opening_style: Style
    every_days: int  # how often the user wants to talk
    availability: dict  # what the user set; read it through core/availability.py
    last_talked_at: str | None
    snoozed_until: str | None
    created_at: str
    phone_ending: str | None = None  # the last four digits; the number itself is never kept
    translate_calls: bool = False  # the AI stays and translates; see core/interpreter.py
    stop_heard_at: str | None = None  # they may have asked us to stop; the user must ask them

    @property
    def may_chat(self) -> bool:
        """The companion talks only with adults. For anyone younger the app just connects people."""
        return self.is_adult

    @property
    def mood_allowed(self) -> bool:
        return self.is_adult and self.mood_enabled and not self.mood_refused_at


class Refusal(StrEnum):
    STOPPED = "stopped"
    MAY_HAVE_STOPPED = "may_have_stopped"
    LANGUAGE_OFF = "language_off"
    NO_CONSENT = "no_consent"
    OUTSIDE_HOURS = "outside_hours"


def in_calling_hours(person: Person, when: datetime) -> bool:
    return FIRST_HOUR <= when.astimezone(ZoneInfo(person.timezone)).hour < LAST_HOUR


def why_not_call(person: Person, now: datetime) -> Refusal | None:
    """The reason this person must not be called now, or None. `now` needs a time zone."""
    if person.stopped_at:
        return Refusal.STOPPED
    if person.stop_heard_at:
        return Refusal.MAY_HAVE_STOPPED
    if person.language not in OFFERED:
        return Refusal.LANGUAGE_OFF
    if person.is_practice:
        return None
    if not person.consent_at:
        return Refusal.NO_CONSENT
    if not in_calling_hours(person, now):
        return Refusal.OUTSIDE_HOURS
    return None


def why_not_reach(person: Person, now: datetime) -> Refusal | None:
    """The same for what is not a ring, such as a link they open when they like: calling hours don't
    count, and everything else does."""
    reason = why_not_call(person, now)
    return None if reason is Refusal.OUTSIDE_HOURS else reason


def may_ring(person: Person, now: datetime) -> bool:
    """Whether their own phone may ring. Any phone can be paired, also for the practice person, so
    consent and calling hours count for everyone here."""
    return why_not_call(replace(person, is_practice=False), now) is None
