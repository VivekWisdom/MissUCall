"""The spoken AI disclosure is fixed and can't be altered by a name."""

import re
from datetime import UTC, datetime, timedelta

import pytest

from missucall.core import companion, lines
from missucall.core.companion import Memory
from missucall.core.flow import Line
from missucall.core.language import MADE_UP_NAMES, Language
from missucall.core.openings import Style, Voice, pick_voice
from missucall.core.recap import Kind
from missucall.core.words import CALL_WORDS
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
        Language.TAMIL: (
            "வணக்கம்",
            "இது ரோஹன் சார்பா பேசுற AI அசிஸ்டன்ட்",
            "உங்களுக்கு சில நிமிஷம் நேரம் இருக்கா?",
            "ரோஹன் குரல்லயே",
        ),
        Language.TELUGU: (
            "నమస్కారం",
            "ఇది రోహన్ తరఫున మాట్లాడే AI అసిస్టెంట్",
            "మీకు కొన్ని నిమిషాలు సమయం ఉందా?",
            "రోహన్ గొంతుతోనే",
        ),
        Language.KANNADA: (
            "ನಮಸ್ಕಾರ",
            "ಇದು ರೋಹನ್ ಅವರ AI ಅಸಿಸ್ಟೆಂಟ್",
            "ನಿಮಗೆ ಕೆಲವು ನಿಮಿಷ ಸಮಯ ಇದೆಯಾ?",
            "ಅವರದೇ ಧ್ವನಿಯಲ್ಲಿ",
        ),
        Language.MALAYALAM: (
            "നമസ്കാരം",
            "ഇത് രോഹൻ-ന്റെ AI അസിസ്റ്റന്റ് ആണ്",
            "നിങ്ങൾക്ക് കുറച്ച് മിനിറ്റ് സമയമുണ്ടോ?",
            "രോഹൻ-ന്റെ തന്നെ ശബ്ദത്തിലാണ്",
        ),
        Language.MARATHI: (
            "नमस्कार",
            "हा रोहनचा AI असिस्टंट आहे",
            "तुमच्याकडे काही मिनिटं आहेत का?",
            "रोहनच्याच आवाजात",
        ),
        Language.GUJARATI: (
            "નમસ્તે",
            "આ રોહનનો AI આસિસ્ટન્ટ છે",
            "તમારી પાસે થોડી મિનિટ છે?",
            "રોહનના જ અવાજમાં",
        ),
        Language.PUNJABI: (
            "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ",
            "ਇਹ ਰੋਹਨ ਦਾ AI ਅਸਿਸਟੈਂਟ ਹੈ",
            "ਕੀ ਤੁਹਾਡੇ ਕੋਲ ਕੁਝ ਮਿੰਟ ਹਨ?",
            "ਉਨ੍ਹਾਂ ਦੀ ਹੀ ਆਵਾਜ਼",
        ),
        Language.ODIA: (
            "ନମସ୍କାର",
            "ଏହା ରୋହନଙ୍କ AI ଆସିଷ୍ଟାଣ୍ଟ",
            "ଆପଣଙ୍କ ପାଖରେ କିଛି ମିନିଟ୍ ସମୟ ଅଛି କି?",
            "ତାଙ୍କ ନିଜ ସ୍ୱରରେ",
        ),
    }[language]
    text = lines.opening(user, person, language, style, cloned=cloned)
    greeting, disclosure = re.split(r"(?<=[।!.])\s", text)[:2]
    assert person in greeting and greeting_word in greeting
    assert disclosure.startswith(disclosed)
    assert text.endswith(question)  # Prism reads their answer to this
    assert (own_voice in text) is cloned


@pytest.mark.parametrize("texts", [CALL_WORDS, voice.COMPANION_VOICE, MADE_UP_NAMES])
def test_nothing_is_missing_in_any_language(texts):
    assert set(texts) == set(Language)


@every_language
def test_every_style_is_worded_in_every_language(language):
    hindi, words = CALL_WORDS[HINDI].opening, CALL_WORDS[language].opening
    assert set(words.feeling) == set(hindi.feeling) == set(Style) - {Style.NEUTRAL}
    assert set(words.greetings) == set(hindi.greetings)


@every_language
def test_a_line_uses_the_same_names_in_every_language(language):
    def names(text):
        return set(re.findall(r"{(\w+)}", text))

    hindi, words = CALL_WORDS[HINDI], CALL_WORDS[language]
    assert set(words.lines) == set(hindi.lines)
    for line, text in hindi.lines.items():
        assert names(words.lines[line]) == names(text), line
    for part in ("start", "tells", "tells_mood", "private", "question"):
        assert names(getattr(words.intro, part)) <= {"user", "name"}, part


SCRIPTS = {
    (Language.HINDI, Language.MARATHI): r"[\u0900-\u0963]",
    (Language.BENGALI,): r"[\u0980-\u09ff]",
    (Language.PUNJABI,): r"[\u0a00-\u0a7f]",
    (Language.GUJARATI,): r"[\u0a80-\u0aff]",
    (Language.ODIA,): r"[\u0b00-\u0b7f]",
    (Language.TAMIL,): r"[\u0b80-\u0bff]",
    (Language.TELUGU,): r"[\u0c00-\u0c7f]",
    (Language.KANNADA,): r"[\u0c80-\u0cff]",
    (Language.MALAYALAM,): r"[\u0d00-\u0d7f]",
}


@every_language
def test_each_language_keeps_to_its_own_script(language):
    """A line copied over and never translated would show here."""
    user, person = MADE_UP_NAMES[language]
    said = [lines.opening(user, person, language, style, cloned=True) for style in Style]
    for tell_mood in (True, False):
        said += lines.companion_lines(user, language, tell_mood=tell_mood).values()
    words = CALL_WORDS[language]
    said += [words.companion, words.chat.not_an_assistant, words.chat.keeps_a_secret]
    for text in said:
        for languages, letters in SCRIPTS.items():
            assert bool(re.search(letters, text)) is (language in languages), text


def test_marathi_is_not_hindi():
    """They share a script, so the test above can't tell them apart."""
    hindi, marathi = CALL_WORDS[HINDI], CALL_WORDS[Language.MARATHI]
    assert not set(marathi.lines.values()) & set(hindi.lines.values())
    said = " ".join(marathi.lines.values())
    assert not re.search(r"(?<!\w)(है|हैं|हूँ|नहीं|आप|मैं|क्या)(?!\w)", said)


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
    assert set(lines.companion_lines("रोहन", language)) == set(Line) - {
        Line.OPENING,
        *lines.WHILE_TRANSLATING,
        *lines.FOR_MESSAGES,
    }


@every_language
def test_someone_who_got_no_answer_first_hears_that_it_is_an_ai(language):
    words = CALL_WORDS[language]
    texts = lines.message_lines("रोहन", language)
    opening = texts[Line.OPENING]
    first = opening.split("।" if "।" in opening else ".")[0]
    assert words.companion in first
    assert "AI" in first
    assert "रोहन" in opening
    assert not any("{" in text for text in texts.values())
    # Nothing of the cloned voice's wording, and no promise about a mood nobody notes here.
    assert words.opening.disclosure.format(user="रोहन") not in opening
    assert words.intro.tells_mood.format(user="रोहन") not in opening


@every_language
@pytest.mark.parametrize("line", [Line.HOLD, Line.COMPANION_INTRO, Line.WHO_I_AM])
def test_companion_introduces_itself_as_an_ai(language, line):
    text = lines.companion_lines("रोहन", language)[line]
    assert CALL_WORDS[language].companion in text
    assert "AI" in text


@pytest.mark.parametrize(
    ("language", "not_the_user", "not_human"),
    [
        (Language.HINDI, "मैं रोहन नहीं हूँ", "इंसान भी नहीं"),
        (Language.ENGLISH, "I'm not Rohan", "not a human either"),
        (Language.BENGALI, "আমি রোহন নই", "মানুষও নই"),
        (Language.TAMIL, "நான் ரோஹன் இல்லை", "மனுஷரும் இல்லை"),
        (Language.TELUGU, "నేను రోహన్ కాదు", "మనిషిని కూడా కాదు"),
        (Language.KANNADA, "ನಾನು ರೋಹನ್ ಅಲ್ಲ", "ಮನುಷ್ಯರೂ ಅಲ್ಲ"),
        (Language.MALAYALAM, "ഞാൻ രോഹൻ അല്ല", "മനുഷ്യനുമല്ല"),
        (Language.MARATHI, "मी रोहन नाही", "माणूसही नाही"),
        (Language.GUJARATI, "હું રોહન નથી", "માણસ પણ નથી"),
        (Language.PUNJABI, "ਮੈਂ ਰੋਹਨ ਨਹੀਂ ਹਾਂ", "ਇਨਸਾਨ ਵੀ ਨਹੀਂ"),
        (Language.ODIA, "ମୁଁ ରୋହନ ନୁହେଁ", "ମଣିଷ ବି ନୁହେଁ"),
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
        (Language.TAMIL, "நூற்றி பன்னிரண்டு", "ஒன்று, ஒன்று, இரண்டு"),
        (Language.TELUGU, "నూట పన్నెండు", "ఒకటి, ఒకటి, రెండు"),
        (Language.KANNADA, "ನೂರ ಹನ್ನೆರಡ", "ಒಂದು, ಒಂದು, ಎರಡು"),
        (Language.MALAYALAM, "നൂറ്റിപ്പന്ത്രണ്ട", "ഒന്ന്, ഒന്ന്, രണ്ട്"),
        (Language.MARATHI, "एकशे बारा", "एक, एक, दोन"),
        (Language.GUJARATI, "એકસો બાર", "એક, એક, બે"),
        (Language.PUNJABI, "ਇੱਕ ਸੌ ਬਾਰਾਂ", "ਇੱਕ, ਇੱਕ, ਦੋ"),
        (Language.ODIA, "ଶହେ ବାର", "ଏକ, ଏକ, ଦୁଇ"),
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
        (
            Language.TAMIL,
            ("நாம பேசுறதை", "ரோஹன் கிட்ட சொல்வேன்", "சொல்ல வேண்டாம்னா"),
            "மனசு எப்படி இருக்குன்னு",
        ),
        (
            Language.TELUGU,
            ("మనం మాట్లాడుకునేవి", "రోహన్ కి చెప్తాను", "చెప్పొద్దనుకుంటే"),
            "మనసు ఎలా ఉందనిపించిందో",
        ),
        (
            Language.KANNADA,
            ("ನಾವು ಮಾತಾಡುವುದನ್ನು", "ರೋಹನ್ ಅವರಿಗೆ ಹೇಳುತ್ತೇನೆ", "ಹೇಳಬಾರದು ಅಂದರೆ"),
            "ಮನಸ್ಸು ಹೇಗಿದೆ",
        ),
        (
            Language.MALAYALAM,
            ("നമ്മൾ സംസാരിക്കുന്നത", "രോഹൻ-നോട് പറയും", "പറയേണ്ടെങ്കിൽ"),
            "മനസ്സ് എങ്ങനെയുണ്ടെന്ന്",
        ),
        (
            Language.MARATHI,
            ("आपलं बोलणं", "रोहनला सांगेन", "काही सांगायचं नसेल"),
            "मन कसं वाटलं",
        ),
        (
            Language.GUJARATI,
            ("આપણી વાતો", "રોહનને જણાવીશ", "જે ન જણાવવું હોય"),
            "મન કેવું લાગ્યું",
        ),
        (
            Language.PUNJABI,
            ("ਸਾਡੀਆਂ ਗੱਲਾਂ", "ਰੋਹਨ ਨੂੰ ਦੱਸਾਂਗੀ", "ਜੋ ਨਾ ਦੱਸਣਾ ਹੋਵੇ"),
            "ਮਨ ਕਿਹੋ ਜਿਹਾ ਲੱਗਿਆ",
        ),
        (
            Language.ODIA,
            ("ଆମ କଥାବାର୍ତ୍ତା", "ରୋହନଙ୍କୁ ଜଣାଇବି", "ଜଣାଇବାକୁ ଚାହିଁବେ ନାହିଁ"),
            "ମନ କେମିତି ଲାଗିଲା",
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


def test_what_the_user_allowed_is_told_as_theirs():
    text = companion.instructions("रोहन", "मम्मी", HINDI, kept=["The goat ate my homework."])
    before, after = text.split("- The goat ate my homework.")
    assert "wrote down and lets you bring up" in before and "mean रोहन, never you" in before
    assert "Never bring these up" not in after
    assert "lets you bring up" not in companion.instructions("रोहन", "मम्मी", HINDI)


@every_language
def test_the_interpreter_says_what_it_is_and_what_it_hears(language):
    """Both are told in their own language before a word is translated."""
    to_them, to_me = lines.interpreter_lines("रोहन", language, language)
    assert set(to_them) == {*lines.WHILE_TRANSLATING, Line.STOP_CONFIRMED}
    assert set(to_me) == {Line.TRANSLATING, Line.STOPS_TRANSLATING, Line.SAY_AGAIN}
    for text in (*to_them.values(), *to_me.values()):
        assert not re.search(r"[{}]", text)
    for told in (to_them[Line.TRANSLATING], to_me[Line.TRANSLATING]):
        assert re.search(r"\bAI", told)
    # The two of them stay on the line, so it must not say that it is ending the call.
    ends = CALL_WORDS[language].lines[Line.EMERGENCY].format(user="रोहन").rstrip("।.").split()[-5:]
    assert " ".join(ends) not in to_them[Line.EMERGENCY_TOGETHER]
