"""What visitors may use in a day, and the made-up history they start with."""

import pytest

from missucall.core import samples
from missucall.core.limits import Kind, TooMany, a_day, too_many
from missucall.core.recap import Mood, trend


@pytest.mark.parametrize("kind", [Kind.CALL, Kind.CLONE, Kind.LISTEN])
def test_the_last_one_is_allowed_and_the_next_is_not(kind):
    each, everyone = a_day(kind)
    assert too_many(kind, each - 1, everyone - 1) is None
    assert too_many(kind, each, 0) is TooMany.YOURS
    assert too_many(kind, 0, everyone) is TooMany.EVERYONE


def test_visitors_share_a_hundred_calls_a_day(monkeypatch):
    monkeypatch.delenv("VISITOR_CALLS_A_DAY", raising=False)
    assert a_day(Kind.CALL) == (10, 100)


def test_calls_can_be_switched_off_for_visitors(monkeypatch):
    monkeypatch.setenv("VISITOR_CALLS_A_DAY", "0")
    assert too_many(Kind.CALL, 0, 0) is TooMany.EVERYONE


def test_samples_show_a_trend_and_never_a_low_mood_that_nobody_had():
    moods = [chat.mood for chat in samples.CHATS]
    assert len(trend(moods[::-1])) == 3
    assert Mood.LOW not in moods
    assert all(chat.question.startswith("Ask ") for chat in samples.CHATS)
