"""Who the Today screen suggests, and why."""

from datetime import timedelta

import pytest

from missucall.core.recap import Mood
from missucall.core.today import (
    PastCall,
    Reason,
    better_time,
    days_since,
    next_up,
    suggest,
    why_call,
)

from .test_rules import NOON, person


def ago(**time) -> str:
    return (NOON - timedelta(**time)).isoformat()


def past(hours_ago: float, outcome="companion", **changes) -> PastCall:
    values = {"better_time": None, "suggested_at": None, "mood": None, "question": None}
    return PastCall(
        created_at=NOON - timedelta(hours=hours_ago), outcome=outcome, **(values | changes)
    )


def test_nobody_is_suggested_before_their_time():
    talked = person(last_talked_at=ago(days=6), every_days=7)
    assert why_call(talked, [], NOON) is None
    assert next_up([(talked, [])], NOON) == (talked, 1)


def test_overdue_with_the_days_and_the_last_question():
    calls = [past(30, question="Ask how the knee is."), past(90, question="Ask about the cat.")]
    found = why_call(person(last_talked_at=ago(days=12)), calls, NOON)
    assert (found.reason, found.days_since) == (Reason.OVERDUE, 12)
    assert found.question == "Ask how the knee is."


def test_days_are_counted_by_the_calendar_where_they_live():
    assert days_since(person(last_talked_at=ago(hours=13)), NOON) == 1  # 11 PM last night
    assert days_since(person(last_talked_at=ago(hours=2)), NOON) == 0


def test_two_low_calls_in_a_row_until_the_two_have_talked():
    low = [past(20, mood=Mood.LOW), past(44, mood=Mood.LOW)]
    assert why_call(person(last_talked_at=ago(days=4)), low, NOON).reason is Reason.LOW
    assert why_call(person(last_talked_at=ago(hours=1)), low, NOON) is None


def test_one_low_call_is_not_enough():
    calls = [past(20, mood=Mood.LOW), past(44, mood=Mood.OKAY)]
    assert why_call(person(last_talked_at=ago(days=4)), calls, NOON) is None


def test_their_better_time_counts_from_that_day():
    busy = past(20, "busy", better_time="शाम को", suggested_at=NOON + timedelta(hours=6))
    recent = person(last_talked_at=ago(days=2))
    found = why_call(recent, [busy], NOON)
    assert (found.reason, found.better_time) == (Reason.ASKED, "शाम को")
    later = past(20, "busy", better_time="परसों", suggested_at=NOON + timedelta(days=2))
    assert why_call(recent, [later], NOON) is None


def test_an_emergency_comes_first_even_after_not_today():
    hurt = person(id=2, last_talked_at=ago(days=1), snoozed_until=ago(hours=-10))
    overdue = person(last_talked_at=ago(days=80))
    found = suggest([(overdue, []), (hurt, [past(2, "emergency")])], NOON)
    assert (found.person.id, found.reason) == (2, Reason.EMERGENCY)
    assert why_call(hurt, [past(30, "emergency")], NOON) is None


@pytest.mark.parametrize(("hours", "suggested"), [(-10, False), (1, True)])
def test_not_today_lasts_until_it_runs_out(hours, suggested):
    snoozed = person(last_talked_at=ago(days=12), snoozed_until=ago(hours=hours))
    assert bool(why_call(snoozed, [], NOON)) is suggested


def test_the_longest_wait_for_how_often_you_want_to_talk_comes_first():
    weekly = person(id=1, last_talked_at=ago(days=8), every_days=7)
    daily = person(id=2, last_talked_at=ago(days=4), every_days=1)
    assert suggest([(weekly, []), (daily, [])], NOON).person.id == 2


def test_someone_new_with_no_known_last_talk():
    assert suggest([(person(), [])], NOON).reason is Reason.NEVER
    assert suggest([], NOON) is None
    assert next_up([], NOON) is None


# --- the times that suit them. NOON is a Friday.


def on(day: int, start: str, end: str) -> dict:
    return {"usual": [{"days": [day], "from": start, "to": end}]}


@pytest.mark.parametrize(
    ("times", "suggested"),
    [
        ({}, True),  # we don't know, so it isn't held against them
        (on(4, "17:00", "19:00"), True),
        (on(4, "10:00", "12:30"), True),
        (on(4, "09:00", "12:00"), False),
        (on(5, "17:00", "19:00"), False),
        ({"away": [{"from": "2026-12-24", "to": "2026-12-25"}]}, False),
        (
            on(4, "17:00", "19:00") | {"away": [{"from": "2026-12-25", "to": "2026-12-25"}]},
            False,
        ),
    ],
)
def test_nobody_is_suggested_once_their_times_are_over_for_today(times, suggested):
    overdue = person(last_talked_at=ago(days=12), availability=times)
    assert bool(why_call(overdue, [], NOON)) is suggested


def test_an_emergency_or_two_low_calls_do_not_wait_for_a_good_time():
    tomorrow = on(5, "17:00", "19:00")
    hurt = person(last_talked_at=ago(days=1), availability=tomorrow)
    assert why_call(hurt, [past(2, "emergency")], NOON).reason is Reason.EMERGENCY
    low = [past(20, mood=Mood.LOW), past(44, mood=Mood.LOW)]
    sad = person(last_talked_at=ago(days=4), availability=tomorrow)
    assert why_call(sad, low, NOON).reason is Reason.LOW


def test_the_practice_person_is_suggested_at_any_time():
    played = person(is_practice=True, availability=on(5, "17:00", "19:00"))
    assert suggest([(played, [])], NOON).reason is Reason.NEVER


def test_who_is_next_counts_to_a_day_that_suits_them():
    overdue = person(id=1, last_talked_at=ago(days=12), availability=on(0, "17:00", "19:00"))
    assert next_up([(overdue, [])], NOON) == (overdue, 3)
    soon = person(id=2, last_talked_at=ago(days=5), every_days=7)
    assert next_up([(overdue, []), (soon, [])], NOON) == (soon, 2)
    long_away = person(availability={"away": [{"from": "2026-12-01", "to": "2028-12-01"}]})
    assert next_up([(long_away, [])], NOON) is None


# --- a better time from a call, for the user to add


def busy(hours_ago=1, when=6, said="शाम को") -> PastCall:
    suggested = NOON + timedelta(hours=when)
    return past(hours_ago, "busy", better_time=said, suggested_at=suggested)


def test_a_better_time_is_offered_as_one_hour():
    found = better_time(person(), [busy()], NOON)
    assert found.once.model_dump(by_alias=True) == {
        "date": "2026-12-25",
        "from": "18:00",
        "to": "19:00",
    }
    assert found.said == "शाम को"
    assert better_time(person(), [past(0.5, "no_answer"), busy()], NOON) == found


@pytest.mark.parametrize(
    ("them", "calls"),
    [
        (person(), []),
        (person(), [busy(when=-1)]),  # it has passed
        (person(last_talked_at=ago(minutes=5)), [busy()]),  # they have talked since
        (person(availability=on(4, "17:00", "20:00")), [busy()]),  # already among their times
        (person(availability={"away": [{"from": "2026-12-25", "to": "2026-12-25"}]}), [busy()]),
        (person(is_practice=True), [busy()]),
        (person(timezone="America/New_York"), [busy()]),  # 7:30 in the morning there
    ],
)
def test_no_better_time_is_offered_when_it_would_not_help(them, calls):
    assert better_time(them, calls, NOON) is None
