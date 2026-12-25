""" "This month": what the open model may see, and what may reach the page."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from missucall.core import month
from missucall.core.language import Language
from missucall.core.month import Choice, Line
from missucall.core.recap import Kind
from missucall.sarvam import month as chooser

NOW = datetime(2026, 12, 26, 11, 0, tzinfo=UTC)


def row(*notes, days_ago=1, outcome="companion", **more):
    return {
        "created_at": (NOW - timedelta(days=days_ago)).isoformat(),
        "outcome": outcome,
        "is_sample": False,
        "mood": "low",
        "mood_reason": "Felt lonely",
        "question": "Ask about the shop.",
        "better_time": "at seven",
        "memories": [{"kind": kind, "text": text} for kind, text in notes],
    } | more


def line(text, days_ago=1, yours=False):
    return Line(text, NOW - timedelta(days=days_ago), yours)


LINES = [line("Sang an old song"), line("The goat ate the homework"), line("Paid the milk bill")]


def test_the_model_sees_only_lines_the_user_may_see():
    rows = [
        row(
            (Kind.STORY, "Sang an old song"),
            (Kind.AVOID, "Doesn't know Kamla"),
            (Kind.MESSAGE, "Pick up the pickle"),
            (Kind.FACT, "Seems depressed"),
        ),
        row((Kind.FACT, "Fell in the bathroom"), outcome="emergency"),
        row((Kind.FACT, "Wants no calls"), outcome="stopped"),
        row((Kind.FACT, "Too long ago"), days_ago=40),
    ]
    lines = month.lines_of(rows, [line("The goat ate the homework", yours=True)], NOW)
    assert {one.text for one in lines} == {"Sang an old song", "The goat ate the homework"}
    sent = month.messages(lines, Language.ENGLISH)[1]["content"]
    for hidden in ("Kamla", "pickle", "depressed", "bathroom", "no calls", "lonely", "low", "shop"):
        assert hidden not in sent, hidden
    assert "at seven" not in sent


def test_the_same_line_shows_once_and_the_newest_come_first():
    rows = [row((Kind.FACT, "A"), days_ago=5), row((Kind.FACT, "A"), (Kind.FACT, "B"), days_ago=2)]
    lines = month.lines_of(rows, [line("C", 1, yours=True)], NOW)
    assert lines[0].text == "C"
    assert sorted(one.text for one in lines) == ["A", "B", "C"]


def test_without_the_model_what_the_user_kept_comes_first():
    lines = [line("a"), line("b"), line("c"), line("mine", 9, yours=True)]
    assert month.newest(lines) == Choice((3, 0, 1))


def read(picks, title="A song and a goat", language=Language.ENGLISH):
    return month.read_choice(json.dumps({"picks": picks, "title": title}), 3, language)


def test_it_chooses_by_number_and_only_from_the_list():
    assert read([2, 1]) == Choice((1, 0), "A song and a goat")
    assert read([2, 2, 9, 0, -1, True, 1]).picks == (1, 0)
    for too_few in ([], [1], [7, 8]):
        assert read(too_few) is None
    for broken in (None, "", "no", "[]", '{"picks": 3, "title": "x"}', '{"picks": [1, 2]}'):
        assert month.read_choice(broken, 3, Language.ENGLISH) is None


@pytest.mark.parametrize(
    ("title", "language"),
    [
        ("", Language.ENGLISH),
        ("One two three four five six seven", Language.ENGLISH),
        ("A depressed week", Language.ENGLISH),
        ("A song and a goat", Language.HINDI),
        ("x" * 70, Language.ENGLISH),
        ("A song\nand more", Language.ENGLISH),
    ],
)
def test_a_bad_title_is_dropped_and_the_choice_stays(title, language):
    assert read([1, 2], title, language) == Choice((0, 1), None)


def test_a_kept_choice_ends_when_a_line_changes():
    key = month.key_of(LINES, Language.ENGLISH)
    assert key == month.key_of(list(LINES), Language.ENGLISH)
    assert key != month.key_of(LINES[:2], Language.ENGLISH)
    assert key != month.key_of(LINES, Language.HINDI)
    assert "song" not in key


class FakeSarvam:
    """An open model and Prism. `fits` is Prism's answer about the title."""

    def __init__(self, answer, fits=0.9):
        self.answer, self.fits, self.asked = answer, fits, None
        self.chat = SimpleNamespace(completions_v2=self.write)
        self.decisions = SimpleNamespace(create=self.judge)

    async def write(self, **request):
        self.asked = request
        if isinstance(self.answer, Exception):
            raise self.answer
        message = SimpleNamespace(content=self.answer)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    async def judge(self, **_):
        answer = SimpleNamespace(model_dump=lambda: {"noul": self.fits})
        return SimpleNamespace(answers={"fits": answer})


GOOD = json.dumps({"picks": [2, 1], "title": "A song and a goat"})


def test_prism_has_to_agree_with_the_title():
    def choose(fits):
        return asyncio.run(chooser.choose(FakeSarvam(GOOD, fits), LINES, Language.ENGLISH))

    assert choose(0.9) == Choice((1, 0), "A song and a goat")
    assert choose(0.1) == Choice((1, 0), None)


def test_thinking_is_off_because_it_is_billed():
    sarvam = FakeSarvam(GOOD)
    asyncio.run(chooser.choose(sarvam, LINES, Language.ENGLISH))
    assert sarvam.asked["reasoning_effort"] == "none"


def test_the_page_works_when_the_model_does_not_answer():
    for answer in (TimeoutError(), "", None):
        assert asyncio.run(chooser.choose(FakeSarvam(answer), LINES, Language.ENGLISH)) is None
