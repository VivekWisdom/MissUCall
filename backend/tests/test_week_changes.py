"""The made-up sentences for the week plan's agent (`scripts/plan_agent.py try`): each fits what the
plan can do, and no name in one would reach Sarvam. Nothing is sent here."""

import importlib.util
from collections import Counter
from pathlib import Path

import pytest

from missucall.core import names, week
from missucall.core.language import Language
from missucall.sarvam import planner

SCRIPT = Path(__file__).parent.parent.parent / "scripts/plan_agent.py"
spec = importlib.util.spec_from_file_location("plan_agent", SCRIPT)
plan_agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan_agent)
ALL = plan_agent.sentences(None)
each = pytest.mark.parametrize("one", ALL, ids=[one["id"] for one in ALL])


def test_there_are_five_in_each_language_and_ten_difficult_ones():
    everyday = Counter(one["language"] for one in ALL if "hard" not in one)
    assert everyday == {language: 5 for language in Language}
    assert Counter(one["language"] for one in ALL if "hard" in one) == {"hi": 5, "en": 5}
    assert len(plan_agent.sentences("tune")) + len(plan_agent.sentences("report")) == len(ALL)


@each
def test_its_names_become_the_right_labels(one):
    labels, found = plan_agent.hidden(one, plan_agent.family(one["names"]))
    assert not found.unclear
    wanted = one["means"] if isinstance(one["means"], list) else []
    changes = [plan_agent.as_change(row) for row in wanted]
    for label in {labels.of(c.person_id, c.caller) for c in changes} | {
        labels.of(None, c.to) for c in changes if c.to
    }:
        assert label == "C1" or label in found.text  # C1 is "I", which stays as it was said
    for name in one["names"].values():
        assert not {word for word in names._WORD.findall(found.text) if word == name}


@each
def test_the_app_can_do_what_it_means(one):
    if isinstance(one["means"], str):
        planner.Question(one["means"])
        return
    about = plan_agent.family(one["names"])
    labels = planner.Labels(about)
    changes = tuple(plan_agent.as_change(row) for row in one["means"])
    given = {"changes": [labels.write(change) for change in changes], "question": None}
    read, question = planner.checked(labels, given)
    assert question is None and plan_agent.means(read) == plan_agent.means(changes)
    assert week.make(plan_agent.replace(about, changes=read)).lines


def test_until_a_day_is_the_same_as_each_day_up_to_it():
    until = plan_agent.as_change({"kind": "no_time", "who": "Kavya", "until": "Monday"})
    both = plan_agent.as_change({"kind": "no_time", "who": "Kavya", "days": ["Sunday", "Monday"]})
    one = plan_agent.as_change({"kind": "no_time", "who": "Kavya", "days": ["Monday"]})
    assert plan_agent.means([until]) == plan_agent.means([both]) != plan_agent.means([one])
