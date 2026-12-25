"""Who the Today screen suggests, and why."""

from datetime import timedelta

import pytest

from missucall.core.recap import Mood
from missucall.core.today import PastCall, Reason, days_since, next_up, suggest, why_call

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
