"""Age groups change how a call sounds, and who the companion may talk to."""

import re
from pathlib import Path

import pytest

from missucall.core import age, companion
from missucall.core.age import MANNER, MINORS, AgeGroup
from missucall.core.language import Language
from missucall.sarvam import voice

ROOT = Path(__file__).resolve().parents[2]


def test_only_adults_have_a_way_of_chatting():
    assert set(MANNER) == set(AgeGroup) - MINORS
    assert {group for group in AgeGroup if not age.is_adult(group)} == MINORS


@pytest.mark.parametrize("language", list(Language))
def test_each_group_gets_its_own_instructions(language):
    without = companion.instructions("Rohan", "Mausi", language)
    texts = {
        group: companion.instructions("Rohan", "Mausi", language, age=group) for group in MANNER
    }
    assert len({without, *texts.values()}) == len(MANNER) + 1
    for group, text in texts.items():
        added = set(text.splitlines()) - set(without.splitlines())
        assert len(added) == 2  # how to speak, and what to ask about. No rule is lost
        assert MANNER[group].speaking in text and "Never mention or guess their age" in text


def test_people_added_before_there_were_groups_sound_as_before():
    usual = companion.instructions("Rohan", "Mausi", Language.HINDI)
    assert companion.instructions("Rohan", "Mausi", Language.HINDI, age=None) == usual


def test_a_slower_clip_never_replaces_the_usual_one():
    usual = voice.bulbul_path("x", Language.HINDI, "नमस्ते")
    assert voice.bulbul_path("x", Language.HINDI, "नमस्ते", age.pace(False)) == usual
    assert voice.bulbul_path("x", Language.HINDI, "नमस्ते", age.pace(True)) != usual


def test_the_web_app_has_the_same_groups():
    code = (ROOT / "web/lib/people.ts").read_text(encoding="utf-8")
    shown = re.search(r"AGE_GROUPS = \[(.*?)\]", code, re.DOTALL)[1]
    assert re.findall(r'"(.+?)"', shown) == list(AgeGroup)
    for name, groups in (("MINORS", MINORS), ("STARTS_SLOW", age.STARTS_SLOW)):
        shown = re.search(rf"{name}: AgeGroup\[\] = \[(.*?)\]", code)[1]
        assert set(re.findall(r'"(.+?)"', shown)) == groups
