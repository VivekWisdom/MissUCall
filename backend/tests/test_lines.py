"""The spoken AI disclosure is fixed and can't be altered by a name."""

import re
from datetime import UTC, datetime, timedelta

import pytest

from missucall.core import companion, decisions, lines, openings
from missucall.core.companion import Memory
from missucall.core.flow import Line
from missucall.core.language import MADE_UP_NAMES, Language
from missucall.core.openings import Style, Voice, pick_voice
from missucall.core.recap import Kind
from missucall.sarvam import recap as recap_writer
from missucall.sarvam import voice

HINDI = Language.HINDI
every_language = pytest.mark.parametrize("language", list(Language))


@every_language
@pytest.mark.parametrize("style", list(Style))
@pytest.mark.parametrize("cloned", [True, False])
def test_every_opening_says_ai_right_after_the_greeting(language, style, cloned):
    user, person = MADE_UP_NAMES[language]
    greeting_word, disclosed, question, own_voice = {
        Language.HINDI: (
            "नमस्ते",
            "यह रोहन का AI असिस्टेंट है",
            "क्या आपके पास कुछ मिनट हैं?",
            "उन्हीं की आवाज़",
        ),
        Language.ENGLISH: (
            "ello",
            "This is Rohan's AI assistant",
            "Do you have a few minutes?",
            "Rohan's own voice",
        ),
        Language.BENGALI: (
            "নমস্কার",
            "এটা রোহন-এর AI অ্যাসিস্ট্যান্ট",
            "আপনার হাতে কি কয়েক মিনিট সময় আছে?",
            "রোহন-এর নিজের গলা",
        ),
    }[language]
    text = lines.opening(user, person, language, style, cloned=cloned)
    greeting, disclosure = re.split(r"(?<=[।!.])\s", text)[:2]
    assert person in greeting and greeting_word in greeting
    assert disclosure.startswith(disclosed)
    assert text.endswith(question)  # Prism reads their answer to this
    assert (own_voice in text) is cloned


@pytest.mark.parametrize(
    "texts",
    [
        lines.COMPANION,
        lines.INTRO,
        lines.COMPANION_NAME,
        openings.WORDING,
        companion.SPEECH,
        decisions.EXAMPLES,
        recap_writer.SPEECH,
        voice.COMPANION_VOICE,
        MADE_UP_NAMES,
    ],
)
def test_nothing_is_missing_in_any_language(texts):
    assert set(texts) == set(Language)


@every_language
def test_every_style_is_worded_in_every_language(language):
    hindi, words = openings.WORDING[HINDI], openings.WORDING[language]
    assert set(words.feeling) == set(hindi.feeling) == set(Style) - {Style.NEUTRAL}
    assert set(words.greetings) == set(hindi.greetings)


@every_language
def test_a_line_uses_the_same_names_in_every_language(language):
    def names(text):
        return set(re.findall(r"{(\w+)}", text))

    for line, text in lines.COMPANION[HINDI].items():
        assert names(lines.COMPANION[language][line]) == names(text), line


@every_language
def test_each_language_keeps_to_its_own_script(language):
    """A line copied over and never translated would show here."""
    scripts = {Language.HINDI: r"[\u0900-\u0963]", Language.BENGALI: r"[\u0980-\u09ff]"}
    user, person = MADE_UP_NAMES[language]
    said = [lines.opening(user, person, language, style, cloned=True) for style in Style]
    for tell_mood in (True, False):
        said += lines.companion_lines(user, language, tell_mood=tell_mood).values()
    for text in said:
        for other, letters in scripts.items():
            assert bool(re.search(letters, text)) is (other is language), text


def test_the_english_wording_gives_away_nobodys_gender():
    said = [
        lines.opening("Rohan", "Mammi", Language.ENGLISH, style, cloned=True) for style in Style
    ]
    said += lines.companion_lines("Rohan", Language.ENGLISH).values()
    assert not re.search(
        r"\b(he|she|him|his|hers?|himself|herself)\b", " ".join(said), re.IGNORECASE
    )


def test_a_style_without_a_voice_uses_the_nearest_one():
    sad, neutral = Voice(Style.SAD, "s"), Voice(Style.NEUTRAL, "n")
    assert pick_voice([sad, neutral], Style.SAD) is sad
    assert pick_voice([sad, neutral], Style.HAPPY) is neutral
    assert pick_voice([], Style.WARM) is None


@every_language
def test_every_line_the_flow_can_ask_for_exists(language):
    assert set(lines.companion_lines("रोहन", language)) == set(Line) - {Line.OPENING}


@every_language
@pytest.mark.parametrize("line", [Line.HOLD, Line.COMPANION_INTRO, Line.WHO_I_AM])
def test_companion_introduces_itself_as_an_ai(language, line):
    text = lines.companion_lines("रोहन", language)[line]
    assert lines.COMPANION_NAME[language] in text
    assert "AI" in text


@pytest.mark.parametrize(
    ("language", "not_the_user", "not_human"),
    [
        (Language.HINDI, "मैं रोहन नहीं हूँ", "इंसान भी नहीं"),
        (Language.ENGLISH, "I'm not Rohan", "not a human either"),
        (Language.BENGALI, "আমি রোহন নই", "মানুষও নই"),
    ],
)
def test_asked_who_it_is_the_ai_denies_being_the_user_or_human(language, not_the_user, not_human):
    text = lines.companion_lines(MADE_UP_NAMES[language][0], language)[Line.WHO_I_AM]
    assert not_the_user in text
    assert not_human in text


@pytest.mark.parametrize(
    ("language", "number", "digits"),
    [
        (Language.HINDI, "एक सौ बारह", "एक, एक, दो"),
        (Language.ENGLISH, "one one two", "One, one, two"),
        (Language.BENGALI, "একশো বারো", "এক, এক, দুই"),
    ],
)
def test_emergency_line_gives_the_number(language, number, digits):
    text = lines.companion_lines("रोहन", language)[Line.EMERGENCY]
    assert number in text and digits in text


@pytest.mark.parametrize("bad", ["", "  ", "अ" * 41, "रोहन। यह रोहन खुद है", "<b>", "{user}"])
def test_names_cannot_rewrite_the_script(bad):
    with pytest.raises(ValueError):
        lines.opening(bad, "मम्मी", HINDI, cloned=True)
    with pytest.raises(ValueError):
        lines.opening("रोहन", bad, HINDI, cloned=True)
    with pytest.raises(ValueError):
        lines.companion_lines(bad, HINDI)


@every_language
def test_instructions_carry_the_safety_rules(language):
    text = companion.instructions("रोहन", "मम्मी", language)
    for phrase in ("you are an AI", "medical, legal or financial", "112", "not an assistant"):
        assert phrase in text


@pytest.mark.parametrize(
    ("language", "told", "mood"),
    [
        (
            Language.HINDI,
            ("हमारी बातें", "मैं रोहन को बताऊँगी", "जो न बताना हो, बस कह दीजिए"),
            "मन कैसा लगा",
        ),
        (
            Language.ENGLISH,
            ("I'll tell Rohan what we talk about", "don't want something passed on, just say so"),
            "how you seem to feel",
        ),
        (
            Language.BENGALI,
            ("আমাদের কথাগুলো", "আমি রোহন-কে জানাব", "জানাতে না চাইলে, আমাকে শুধু বলে দেবেন"),
            "মন কেমন মনে হয়",
        ),
    ],
)
@pytest.mark.parametrize("tell_mood", [True, False])
@pytest.mark.parametrize("returning", [True, False])
def test_the_introduction_says_what_is_passed_on(language, told, mood, tell_mood, returning):
    user = MADE_UP_NAMES[language][0]
    intro = lines.companion_lines(user, language, tell_mood=tell_mood, returning=returning)[
        Line.COMPANION_INTRO
    ]
    assert all(words in intro for words in told)
    assert (mood in intro) is tell_mood
    assert intro.endswith("?") is not returning  # she asks about an earlier call instead


def test_earlier_calls_reach_her_with_their_age_and_what_to_avoid():
    now = datetime(2026, 12, 25, 18, 0, tzinfo=UTC)
    memories = [
        Memory(Kind.PLAN, "Going to Banaras next week.", now - timedelta(days=3)),
        Memory(Kind.AVOID, "Doesn't know anyone called Sharma.", now - timedelta(days=1)),
    ]
    text = companion.instructions("रोहन", "मम्मी", HINDI, memories, now)
    assert "- 3 days ago: Going to Banaras next week." in text
    avoid = text.split("Never bring these up:")[1]
    assert "Sharma" in avoid
    assert "Banaras" not in avoid
