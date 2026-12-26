"""Who may be called, and when."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from missucall.core import rules
from missucall.core.language import Language
from missucall.core.rules import Person, Refusal, may_ring, why_not_call

INDIA = ZoneInfo("Asia/Kolkata")
NOON = datetime(2026, 12, 25, 12, 0, tzinfo=INDIA)


def person(**changes) -> Person:
    values = {
        "id": 1,
        "name": "मम्मी",
        "relation": "mother",
        "timezone": "Asia/Kolkata",
        "language": "hi",
        "is_adult": True,
        "age_group": None,
        "speak_slower": False,
        "wait_longer": False,
        "is_practice": False,
        "consent_at": "2026-12-01T10:00:00+00:00",
        "stopped_at": None,
        "mood_enabled": True,
        "mood_told_at": None,
        "mood_refused_at": None,
        "opening_style": "warm",
        "every_days": 7,
        "availability": {"usual": [], "once": [], "away": []},
        "last_talked_at": None,
        "snoozed_until": None,
        "created_at": "2026-12-01T10:00:00+00:00",
    }
    return Person(**(values | changes))


def test_a_person_who_agreed_can_be_called_in_the_day():
    assert why_not_call(person(), NOON) is None


def test_nobody_is_called_without_consent():
    assert why_not_call(person(consent_at=None), NOON) is Refusal.NO_CONSENT


@pytest.mark.parametrize("practice", [True, False])
def test_a_stop_they_may_have_said_pauses_our_calls(practice):
    heard = person(stop_heard_at="2026-12-02T10:00:00+00:00", is_practice=practice)
    assert why_not_call(heard, NOON) is Refusal.MAY_HAVE_STOPPED
    both = person(stop_heard_at="2026-12-02T10:00:00+00:00", stopped_at="2026-12-03T10:00:00+00:00")
    assert why_not_call(both, NOON) is Refusal.STOPPED  # theirs to undo, not the user's
    assert not may_ring(heard, NOON)


@pytest.mark.parametrize("practice", [True, False])
def test_stop_always_blocks(practice):
    stopped = person(stopped_at="2026-12-02T10:00:00+00:00", is_practice=practice)
    assert why_not_call(stopped, NOON) is Refusal.STOPPED


@pytest.mark.parametrize(
    ("hour", "minute", "allowed"),
    [(8, 59, False), (9, 0, True), (19, 59, True), (20, 0, False), (2, 0, False)],
)
def test_calls_only_between_9_and_8(hour, minute, allowed):
    now = NOON.replace(hour=hour, minute=minute)
    assert why_not_call(person(), now) is (None if allowed else Refusal.OUTSIDE_HOURS)


def test_calling_hours_follow_their_time_zone_not_ours():
    # Noon in India is the middle of the night in New York.
    assert why_not_call(person(timezone="America/New_York"), NOON) is Refusal.OUTSIDE_HOURS


def test_only_a_person_you_play_yourself_skips_consent_and_hours():
    practice = person(is_practice=True, consent_at=None)
    assert why_not_call(practice, NOON.replace(hour=2)) is None


def test_no_mood_for_a_child_or_when_turned_off():
    assert person().mood_allowed
    assert not person(is_adult=False).mood_allowed
    assert not person(mood_enabled=False).mood_allowed


def test_the_user_cannot_turn_on_a_mood_note_the_person_refused():
    refused = person(mood_enabled=True, mood_refused_at="2026-12-02T10:00:00+00:00")
    assert not refused.mood_allowed


@pytest.mark.parametrize("practice", [True, False])
def test_nobody_is_called_in_a_language_that_is_switched_off(monkeypatch, practice):
    bengali = person(language="bn", is_practice=practice)
    monkeypatch.setattr(rules, "OFFERED", tuple(Language))
    assert why_not_call(bengali, NOON) is None
    monkeypatch.setattr(rules, "OFFERED", (Language.HINDI, Language.ENGLISH))
    assert why_not_call(bengali, NOON) is Refusal.LANGUAGE_OFF
    assert why_not_call(person(), NOON) is None


@pytest.mark.parametrize("practice", [True, False])
@pytest.mark.parametrize(
    ("change", "hour", "allowed"),
    [
        ({}, 12, True),
        ({}, 9, True),
        ({}, 8, False),
        ({}, 20, False),
        ({"stopped_at": "2026-12-02T10:00:00+00:00"}, 12, False),
        ({"consent_at": None}, 12, False),
    ],
)
def test_a_phone_rings_only_with_consent_and_in_the_day_whoever_it_is(
    practice, change, hour, allowed
):
    """Anyone's phone can be paired with the practice person, so the rules can't skip it."""
    assert may_ring(person(is_practice=practice, **change), NOON.replace(hour=hour)) is allowed
