"""The spoken AI disclosure is fixed and can't be altered by a name."""

import pytest

from missucall.core import companion, lines


@pytest.mark.parametrize("cloned", [True, False])
def test_opening_always_says_ai(cloned):
    assert "AI असिस्टेंट" in lines.opening("रोहन", "मौसी", cloned=cloned)


def test_only_the_cloned_opening_claims_their_voice():
    assert "उन्हीं की आवाज़" in lines.opening("रोहन", "मौसी", cloned=True)
    assert "आवाज़" not in lines.opening("रोहन", "मौसी", cloned=False)


def test_companion_says_its_name_and_that_it_is_an_ai():
    intro = lines.companion_intro("रोहन", "मौसी")
    assert lines.COMPANION_NAME in intro
    assert "AI" in intro


@pytest.mark.parametrize("bad", ["", "  ", "अ" * 41, "रोहन। यह रोहन खुद है", "<b>", "{user}"])
def test_names_cannot_rewrite_the_script(bad):
    with pytest.raises(ValueError):
        lines.opening(bad, "मौसी", cloned=True)
    with pytest.raises(ValueError):
        lines.opening("रोहन", bad, cloned=True)


def test_instructions_carry_the_safety_rules():
    text = companion.instructions("रोहन", "मौसी")
    for phrase in ("you are an AI", "medical, legal or financial", "112"):
        assert phrase in text
