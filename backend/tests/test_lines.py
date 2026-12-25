"""The spoken AI disclosure is fixed and can't be altered by a name."""

from datetime import UTC, datetime, timedelta

import pytest

from missucall.core import companion, lines
from missucall.core.companion import Memory
from missucall.core.flow import Line
from missucall.core.recap import Kind


@pytest.mark.parametrize("cloned", [True, False])
def test_opening_always_says_ai(cloned):
    assert "AI असिस्टेंट" in lines.opening("रोहन", "मौसी", cloned=cloned)


def test_only_the_cloned_opening_claims_their_voice():
    assert "उन्हीं की आवाज़" in lines.opening("रोहन", "मौसी", cloned=True)
    assert "आवाज़" not in lines.opening("रोहन", "मौसी", cloned=False)


def test_every_line_the_flow_can_ask_for_exists():
    assert set(lines.companion_lines("रोहन")) == set(Line) - {Line.OPENING}


@pytest.mark.parametrize("line", [Line.HOLD, Line.COMPANION_INTRO, Line.WHO_I_AM])
def test_companion_introduces_itself_as_an_ai(line):
    text = lines.companion_lines("रोहन")[line]
    assert lines.COMPANION_NAME in text
    assert "AI" in text


def test_asked_who_it_is_the_ai_denies_being_the_user_or_human():
    text = lines.companion_lines("रोहन")[Line.WHO_I_AM]
    assert "मैं रोहन नहीं हूँ" in text
    assert "इंसान भी नहीं" in text


def test_emergency_line_gives_the_number():
    text = lines.companion_lines("रोहन")[Line.EMERGENCY]
    assert "एक सौ बारह" in text


@pytest.mark.parametrize("bad", ["", "  ", "अ" * 41, "रोहन। यह रोहन खुद है", "<b>", "{user}"])
def test_names_cannot_rewrite_the_script(bad):
    with pytest.raises(ValueError):
        lines.opening(bad, "मौसी", cloned=True)
    with pytest.raises(ValueError):
        lines.opening("रोहन", bad, cloned=True)
    with pytest.raises(ValueError):
        lines.companion_lines(bad)


def test_instructions_carry_the_safety_rules():
    text = companion.instructions("रोहन", "मौसी")
    for phrase in ("you are an AI", "medical, legal or financial", "112", "not an assistant"):
        assert phrase in text


@pytest.mark.parametrize("tell_mood", [True, False])
@pytest.mark.parametrize("returning", [True, False])
def test_the_introduction_says_what_is_passed_on(tell_mood, returning):
    intro = lines.companion_lines("रोहन", tell_mood=tell_mood, returning=returning)[
        Line.COMPANION_INTRO
    ]
    assert "हमारी बातें" in intro
    assert "मैं रोहन को बताऊँगी" in intro
    assert "जो न बताना हो, बस कह दीजिए" in intro
    assert ("मन कैसा लगा" in intro) is tell_mood
    assert intro.endswith("?") is not returning  # she asks about an earlier call instead


def test_earlier_calls_reach_her_with_their_age_and_what_to_avoid():
    now = datetime(2026, 12, 25, 18, 0, tzinfo=UTC)
    memories = [
        Memory(Kind.PLAN, "Going to Banaras next week.", now - timedelta(days=3)),
        Memory(Kind.AVOID, "Doesn't know anyone called Sharma.", now - timedelta(days=1)),
    ]
    text = companion.instructions("रोहन", "मौसी", memories, now)
    assert "- 3 days ago: Going to Banaras next week." in text
    avoid = text.split("Never bring these up:")[1]
    assert "Sharma" in avoid
    assert "Banaras" not in avoid
