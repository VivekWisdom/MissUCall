"""The hours when someone's own phone may ring."""

# ruff: noqa: F811  the fixture comes from world

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from missucall.core import hours, reminders
from missucall.core.rules import Refusal, TheirSide, may_ring, why_not_call

from .test_rules import INDIA, person
from .world import world  # noqa: F401

WORK = {"from": "09:00", "to": "17:30"}
EVERY_DAY = dict.fromkeys(hours.DAYS, WORK)
NIGHTS = dict.fromkeys(hours.DAYS) | {"fri": {"from": "22:00", "to": "02:00"}}


def at(day: int, clock: str, zone=INDIA) -> datetime:
    """December 2026: the 21st is a Monday."""
    return datetime.combine(date(2026, 12, day), time.fromisoformat(clock), zone)


@pytest.mark.parametrize(
    ("clock", "may"), [("08:59", False), ("09:00", True), ("19:59", True), ("20:00", False)]
)
def test_without_a_choice_it_is_nine_to_eight(clock, may):
    assert hours.allow(None, "Asia/Kolkata", at(21, clock)) is may


@pytest.mark.parametrize(
    ("chosen", "day", "clock", "may"),
    [
        (EVERY_DAY, 21, "17:29", True),
        (EVERY_DAY, 21, "17:30", False),
        (EVERY_DAY, 21, "08:59", False),
        (NIGHTS, 25, "21:59", False),  # a Friday
        (NIGHTS, 25, "23:30", True),
        (NIGHTS, 26, "01:59", True),  # still Friday night
        (NIGHTS, 26, "02:00", False),
        (NIGHTS, 25, "01:00", False),  # Thursday had none
        (dict.fromkeys(hours.DAYS), 21, "12:00", False),  # never
        (EVERY_DAY | {"mon": {"from": "00:00", "to": "00:00"}}, 21, "00:00", True),  # a whole day
        (EVERY_DAY | {"mon": {"from": "00:00", "to": "00:00"}}, 21, "23:59", True),
        ({"mon": WORK}, 21, "12:00", False),  # not all seven: we can't read it, so no
    ],
)
def test_chosen_hours_hold_for_each_day(chosen, day, clock, may):
    assert hours.allow(chosen, "Asia/Kolkata", at(day, clock)) is may


def test_it_is_their_own_clock():
    noon_in_london = at(21, "12:00", ZoneInfo("Europe/London"))
    assert hours.allow(EVERY_DAY, "Europe/London", noon_in_london)
    assert not hours.allow(EVERY_DAY, "Asia/Kolkata", noon_in_london)  # 5:30 PM there


def side(**changes) -> TheirSide:
    values = {"agreed": True, "ring_hours": NIGHTS, "timezone": "Asia/Kolkata"}
    return TheirSide(**(values | changes))


def test_someone_with_an_account_is_rung_in_their_hours_and_no_other():
    night, noon = at(25, "23:00"), at(25, "12:00")
    linked = person(linked_user_id=2, their_side=side())
    assert why_not_call(linked, night) is None and may_ring(linked, night)
    assert why_not_call(linked, noon) is Refusal.OUTSIDE_HOURS and not may_ring(linked, noon)
    # What this user thinks their time zone is doesn't count.
    abroad = person(linked_user_id=2, their_side=side(), timezone="America/New_York")
    assert why_not_call(abroad, night) is None
    # Not chosen: as for anyone.
    plain = person(linked_user_id=2, their_side=side(ring_hours=None))
    assert why_not_call(plain, noon) is None and why_not_call(plain, night) is not None


def test_someone_without_an_account_keeps_nine_to_eight():
    assert why_not_call(person(), at(25, "12:00")) is None
    assert why_not_call(person(), at(25, "23:00")) is Refusal.OUTSIDE_HOURS


@pytest.mark.parametrize("found", [None, side(agreed=False)])
def test_nobody_is_rung_when_their_account_did_not_say_yes(found):
    linked = person(linked_user_id=2, their_side=found)
    assert why_not_call(linked, at(25, "12:00")) is Refusal.NO_CONSENT


def test_a_stop_still_comes_first():
    stopped = person(linked_user_id=2, their_side=side(), stopped_at="2026-12-02T10:00:00+00:00")
    assert why_not_call(stopped, at(25, "23:00")) is Refusal.STOPPED


def test_reminders_never_tell_when_someone_with_an_account_may_be_rung():
    """Asking about every hour of a week would show their hours in detail."""
    linked = person(linked_user_id=2, their_side=side())
    for clock in ("03:00", "12:00", "23:00"):
        when = (date(2026, 12, 25), time.fromisoformat(clock), INDIA)
        assert reminders.outside_hours(linked, *when) is False
    assert reminders.outside_hours(person(), date(2026, 12, 25), time(3), INDIA) is True


# --- choosing them


def test_the_user_chooses_and_reads_their_own_hours(world):
    asha = world.account("Asha")
    before = asha.get("/api/me/hours").json()
    assert (before["hours"], before["help_in_quiet"]) == (None, True)
    chosen = {"hours": NIGHTS, "timezone": "Asia/Kolkata"}
    assert asha.put("/api/me/hours", json=chosen).status_code == 204
    assert asha.get("/api/me/hours").json()["hours"] == NIGHTS
    assert asha.put("/api/me/hours/help", json={"on": False}).status_code == 204
    now = asha.get("/api/me/hours").json()
    assert now["help_in_quiet"] is False
    assert now["may_ring_now"] is hours.allow(NIGHTS, "Asia/Kolkata", datetime.now(UTC))
    ravi = world.account("Ravi")
    assert ravi.get("/api/me/hours").json()["hours"] is None
    assert world.browser().get("/api/me/hours").status_code == 401


@pytest.mark.parametrize(
    "bad",
    [
        {"hours": {"mon": WORK}, "timezone": "Asia/Kolkata"},
        {"hours": EVERY_DAY | {"mon": {"from": "9", "to": "17:00"}}, "timezone": "Asia/Kolkata"},
        {"hours": EVERY_DAY | {"mon": {"from": "09:00", "to": "24:00"}}, "timezone": "UTC"},
        {"hours": EVERY_DAY, "timezone": "Mars/Base"},
        {"hours": EVERY_DAY},
    ],
)
def test_hours_that_make_no_sense_are_refused(world, bad):
    asha = world.account("Asha")
    assert asha.put("/api/me/hours", json=bad).status_code == 422
    assert world.user(asha)["ring_hours"] is None
