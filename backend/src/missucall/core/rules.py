"""Who may be called, and when. No network here."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum

from . import hours
from .age import AgeGroup
from .language import OFFERED, Language
from .openings import Style


@dataclass(frozen=True)
class TheirSide:
    """What someone with their own account decided there. It only answers whether they may be rung:
    the user must never see it."""

    agreed: bool  # they are still connected to this user
    ring_hours: dict | None
    timezone: str | None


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
    linked_user_id: int | None = None  # their own account, once they have accepted an invite
    # Not a column. `stores/accounts.py` adds it for someone with an account.
    their_side: TheirSide | None = field(default=None, metadata={"not_a_column": True})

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
    """9 AM to 8 PM where they live, or the hours they chose themselves in their account."""
    if side := person.their_side:
        return hours.allow(side.ring_hours, side.timezone or person.timezone, when)
    return hours.allow(None, person.timezone, when)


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
    if person.linked_user_id and not (person.their_side and person.their_side.agreed):
        return Refusal.NO_CONSENT  # also when we couldn't ask their account
    if not in_calling_hours(person, now):
        return Refusal.OUTSIDE_HOURS
    return None


def may_leave_message(person: Person, now: datetime) -> bool:
    """Whether the AI may talk to someone who just rang the user from their own account. They are
    the one who called, so no hours count."""
    return person.may_chat and why_not_call(person, now) in (None, Refusal.OUTSIDE_HOURS)


def why_not_reach(person: Person, now: datetime) -> Refusal | None:
    """The same for what is not a ring, such as a link they open when they like: calling hours don't
    count, and everything else does."""
    reason = why_not_call(person, now)
    return None if reason is Refusal.OUTSIDE_HOURS else reason


def may_ring(person: Person, now: datetime) -> bool:
    """Whether their own phone may ring. Any phone can be paired, also for the practice person, so
    consent and calling hours count for everyone here."""
    return why_not_call(replace(person, is_practice=False), now) is None
