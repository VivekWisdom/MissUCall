"""The times that suit a person: what may be set, whether now is one, and when the next one is."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from missucall.core.availability import (
    Availability,
    an_hour_from,
    current,
    days_until_possible,
    good_today,
    next_good,
    suits_now,
)

from .test_rules import NOON, person  # NOON is a Friday

NEW_YORK, LONDON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
MON, FRI, SAT, SUN = 0, 4, 5, 6


def usual(*days, start="17:00", end="19:00"):
    return {"days": list(days), "from": start, "to": end}


def once(date, start="17:00", end="18:00"):
    return {"date": date, "from": start, "to": end}


def away(first, last):
    return {"from": first, "to": last}


def who(zone="Asia/Kolkata", **times):
    return person(timezone=zone, availability=times)


def at(slot):
    return slot and (slot.start.strftime("%a %d %H:%M"), slot.end.strftime("%H:%M"))


# --- what may be set


def test_the_edges_of_the_day_are_allowed():
    whole = Availability.model_validate({"usual": [usual(*range(7), start="09:00", end="20:00")]})
    assert whole.usual[0].days == list(range(7))


@pytest.mark.parametrize(
    "bad",
    [
        {"usual": [usual(MON, start="08:59")]},
        {"usual": [usual(MON, end="20:01")]},
        {"usual": [usual(MON, start="19:00", end="17:00")]},
        {"usual": [usual(MON, start="17:00", end="17:00")]},
        {"usual": [usual(MON, start="9:00")]},
        {"usual": [usual(MON, start="17:60")]},
        {"usual": [usual(MON, start="17:00:00")]},
        {"usual": [usual(MON, start="१७:००")]},
        {"usual": [usual(MON, start=1700)]},
        {"usual": [usual()]},
        {"usual": [usual(7)]},
        {"usual": [usual(-1)]},
        {"usual": [usual(True)]},
        {"usual": [usual("1")]},
        {"usual": [usual(MON, MON)]},
        {"usual": [usual(MON)] * 15},
        {"usual": [usual(MON) | {"note": "any time"}]},
        {"usual": "any"},
        {"once": [once("2026-02-29")]},
        {"once": [once("20261225")]},
        {"once": [once("2026-12-25T10:00")]},
        {"once": [once("2026-12-25", start="07:00")]},
        {"once": [once("2026-12-25")] * 21},
        {"away": [away("2026-12-26", "2026-12-25")]},
        {"away": [away("2026-12-26", "soon")]},
        {"away": [away("2026-12-25", "2026-12-26")] * 11},
        {"any": []},
    ],
)
def test_anything_else_is_refused(bad):
    with pytest.raises(ValidationError):
        Availability.model_validate(bad)


# --- does now suit them


def test_nothing_set_means_we_do_not_know():
    for unknown in (who(), who(usual=[], once=[], away=[])):
        assert suits_now(unknown, NOON) is None
        assert good_today(unknown, NOON) is None
        assert next_good(unknown, NOON) is None


@pytest.mark.parametrize(
    ("hour", "minute", "suits"), [(16, 59, False), (17, 0, True), (18, 59, True), (19, 0, False)]
)
def test_a_time_starts_on_the_minute_and_ends_before_its_last(hour, minute, suits):
    assert suits_now(who(usual=[usual(FRI)]), NOON.replace(hour=hour, minute=minute)) is suits


def test_the_next_time_is_the_one_we_are_in_or_the_first_to_come():
    them = who(usual=[usual(FRI), usual(SUN, start="10:00", end="11:00")])
    assert at(next_good(them, NOON)) == ("Fri 25 17:00", "19:00")
    assert at(next_good(them, NOON.replace(hour=18))) == ("Fri 25 17:00", "19:00")
    assert at(next_good(them, NOON.replace(hour=19))) == ("Sun 27 10:00", "11:00")


def test_a_single_day_comes_round_again_next_week():
    them = who(usual=[usual(FRI, start="10:00", end="11:00")])
    assert at(next_good(them, NOON)) == ("Fri 01 10:00", "11:00")


def test_several_times_in_a_day_are_in_order_and_joined_when_they_overlap():
    them = who(
        usual=[usual(FRI, start="18:00", end="20:00"), usual(FRI, start="10:00", end="12:30")],
        once=[once("2026-12-25", start="17:00", end="18:00")],
    )
    assert [at(slot) for slot in good_today(them, NOON)] == [
        ("Fri 25 10:00", "12:30"),
        ("Fri 25 17:00", "20:00"),
    ]
    assert len(good_today(them, NOON.replace(hour=13))) == 1


# --- one-off times and dates to avoid


def test_a_one_off_time_that_has_passed_counts_for_nothing():
    them = who(once=[once("2026-12-25", start="10:00", end="11:00")])
    assert suits_now(them, NOON.replace(hour=10)) is True
    assert suits_now(them, NOON.replace(hour=11)) is None  # back to not knowing
    assert current(them, NOON).once == []


def test_waiting_for_a_one_off_time_is_not_a_good_time():
    them = who(once=[once("2026-12-27")])
    assert suits_now(them, NOON) is False
    assert at(next_good(them, NOON)) == ("Sun 27 17:00", "18:00")


def test_dates_to_avoid_win_and_include_the_last_day():
    trip = [away("2026-12-25", "2027-01-01")]
    them = who(usual=[usual(FRI)], once=[once("2026-12-28")], away=trip)
    assert suits_now(them, NOON.replace(hour=17)) is False
    assert good_today(them, NOON) == []
    assert at(next_good(them, NOON)) == ("Fri 08 17:00", "19:00")


def test_with_only_dates_to_avoid_other_days_are_unknown():
    them = who(away=[away("2026-12-25", "2026-12-26")])
    assert suits_now(them, NOON) is False
    assert suits_now(them, NOON + timedelta(days=2)) is None
    assert days_until_possible(them, NOON) == 2


def test_dates_to_avoid_are_dropped_the_day_after():
    them = who(away=[away("2026-12-20", "2026-12-25")])
    assert len(current(them, NOON.replace(hour=23)).away) == 1
    assert current(them, NOON + timedelta(days=1)).away == []


def test_someone_away_for_over_a_year_has_no_next_time():
    them = who(usual=[usual(FRI)], away=[away("2026-12-25", "2028-01-01")])
    assert next_good(them, NOON) is None
    assert days_until_possible(them, NOON) is None


# --- time zones and clock changes


def test_their_clock_decides_whatever_zone_the_user_is_in():
    # 9 AM on Monday in India is still Sunday evening in New York.
    them = who(usual=[usual(MON, start="09:00", end="10:00")])
    sunday = datetime(2026, 12, 27, 22, 45, tzinfo=NEW_YORK)
    assert suits_now(them, sunday) is True
    assert at(next_good(them, sunday)) == ("Mon 28 09:00", "10:00")
    assert next_good(them, sunday).start.astimezone(NEW_YORK).strftime("%a %H:%M") == "Sun 22:30"
    assert suits_now(them, sunday + timedelta(days=1)) is False


def test_today_is_the_date_where_they_live():
    # Friday evening in New York is already Saturday in India.
    friday = datetime(2026, 12, 25, 20, 0, tzinfo=NEW_YORK)
    assert good_today(who(usual=[usual(FRI)]), friday) == []
    assert [at(slot) for slot in good_today(who(usual=[usual(SAT)]), friday)] == [
        ("Sat 26 17:00", "19:00")
    ]


@pytest.mark.parametrize(
    ("zone", "before", "hours"),
    [
        (NEW_YORK, datetime(2026, 3, 7, 18, 0), 23),  # clocks go forward on Sunday the 8th
        (NEW_YORK, datetime(2026, 10, 31, 18, 0), 25),  # and back on 1 November
        (LONDON, datetime(2026, 3, 28, 18, 0), 23),
        (LONDON, datetime(2026, 10, 24, 18, 0), 25),
    ],
)
def test_five_oclock_stays_five_oclock_when_the_clocks_change(zone, before, hours):
    them = who(zone.key, usual=[usual(*range(7), start="17:00", end="18:00")])
    now = before.replace(tzinfo=zone).astimezone(UTC)
    today, tomorrow = next_good(them, now - timedelta(hours=1)), next_good(them, now)
    assert (today.start.hour, tomorrow.start.hour) == (17, 17)
    gap = tomorrow.start.astimezone(UTC) - today.start.astimezone(UTC)
    assert gap == timedelta(hours=hours)
    assert suits_now(them, now + timedelta(hours=hours - 0.5)) is True
    assert suits_now(them, now + timedelta(hours=hours)) is False


def test_the_users_hour_moves_when_their_clocks_change():
    them = who(usual=[usual(SAT, SUN, start="18:00", end="19:00")])
    hours = [
        next_good(them, datetime(2026, 3, day, tzinfo=UTC)).start.astimezone(NEW_YORK).hour
        for day in (7, 8)
    ]
    assert hours == [7, 8]


# --- the practice person, and a better time


def test_times_do_not_apply_to_the_practice_person():
    played = person(is_practice=True, availability={"usual": [usual(SUN)]})
    assert suits_now(played, NOON) is None
    assert next_good(played, NOON) is None
    assert days_until_possible(played, NOON) == 0


@pytest.mark.parametrize(
    ("moment", "start", "end"),
    [
        (NOON, "12:00", "13:00"),
        (NOON.replace(hour=19, minute=30), "19:30", "20:00"),
        (NOON.replace(hour=20), None, None),
        (NOON.replace(hour=8), None, None),
        (datetime(2026, 12, 25, 4, 0, tzinfo=UTC), "09:30", "10:30"),
    ],
)
def test_a_better_time_lasts_an_hour_inside_calling_hours(moment, start, end):
    found = an_hour_from(moment, person())
    assert (found and (found.start, found.end)) == (start and (start, end))
