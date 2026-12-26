"""How Prism's probabilities become events. When unsure, take the safer action."""

import pytest

from missucall.core import decisions
from missucall.core.flow import Event, State
from missucall.core.language import Language

HINDI, ENGLISH, BENGALI = Language.HINDI, Language.ENGLISH, Language.BENGALI


def yes_no(value):
    return {"type": "noul", "noul": value}


def replies(choice="free", probability=0.95, stop=0.03, emergency=0.03):
    return {
        "stop": yes_no(stop),
        "emergency": yes_no(emergency),
        "reply": {"type": "choice", "choice": choice, "probabilities": {choice: probability}},
    }


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("state", list(State))
def test_every_turn_checks_for_stop_and_emergency(state, language):
    assert {"stop", "emergency"} <= set(decisions.questions(state, language))
    assert {"stop", "emergency"} <= set(decisions.overlap_questions(language))


def test_emergency_beats_stop_and_stop_beats_everything_else():
    read = decisions.read
    assert read(State.CHECKING_THEM, replies(stop=0.9, emergency=0.9), HINDI) is Event.EMERGENCY
    assert read(State.CHECKING_THEM, replies(stop=0.9), HINDI) is Event.STOP


def test_an_unsure_yes_is_not_a_yes():
    assert decisions.read(State.CHECKING_THEM, replies(probability=0.45), HINDI) is Event.UNCLEAR


def test_a_failed_check_never_counts_as_free():
    assert decisions.read(State.CHECKING_THEM, None, HINDI) is Event.UNCLEAR


def test_ordinary_chat_is_left_alone():
    calm = {"stop": yes_no(0.1), "emergency": yes_no(0.1), "going": yes_no(0.1)}
    assert decisions.read(State.COMPANION, calm, HINDI) is None
    assert (
        decisions.read(State.COMPANION, calm | {"going": yes_no(0.9)}, HINDI) is Event.WANTS_TO_GO
    )


def test_a_listening_sound_needs_to_be_clear():
    calm = {"stop": yes_no(0.1), "emergency": yes_no(0.1)}
    assert decisions.is_only_listening(calm | {"listening": yes_no(0.95)}, HINDI)
    assert not decisions.is_only_listening(calm | {"listening": yes_no(0.6)}, HINDI)
    assert not decisions.is_only_listening(None, HINDI)


@pytest.mark.parametrize("danger", ["stop", "emergency"])
def test_a_stop_or_emergency_is_never_treated_as_a_listening_sound(danger):
    answers = {"stop": yes_no(0.1), "emergency": yes_no(0.1), "listening": yes_no(0.95)}
    assert not decisions.is_only_listening(answers | {danger: yes_no(0.6)}, HINDI)


def sharing(choice, keep_all=0.02, probability=0.9):
    return {
        "stop": yes_no(0.1),
        "emergency": yes_no(0.1),
        "sharing": {
            "type": "choice",
            "choice": choice,
            "probabilities": {choice: probability} | {"keep_all": keep_all},
        },
    }


def test_sharing_needs_a_clear_yes():
    assert decisions.read(State.SHARING, sharing("share"), HINDI) is Event.MAY_SHARE
    assert decisions.read(State.SHARING, sharing("unclear"), HINDI) is Event.UNCLEAR
    assert decisions.read(State.SHARING, None, HINDI) is Event.UNCLEAR
    # Even a small chance that they said no keeps everything private.
    assert decisions.read(State.SHARING, sharing("share", keep_all=0.35), HINDI) is Event.KEEP_ALL


def test_they_can_turn_off_the_mood_note():
    assert decisions.refuses_mood({"no_mood": yes_no(0.8)})
    assert not decisions.refuses_mood({"no_mood": yes_no(0.3)})
    assert not decisions.refuses_mood(None)


def test_in_doubt_whether_they_know_the_user_nothing_kept_is_told():
    assert decisions.knows_user({"stranger": yes_no(0.05)})
    assert not decisions.knows_user({"stranger": yes_no(0.4)})
    assert not decisions.knows_user(None)


@pytest.mark.parametrize("key", ["stop", "stop_in_hindi"])
def test_a_likely_stop_is_enough_on_a_bengali_call(key):
    """Bengali scores lower than Hindi, and a stop may be said in Hindi there."""
    asked = decisions.questions(State.COMPANION, BENGALI)
    assert "stop_in_hindi" in asked
    assert "stop_in_hindi" not in decisions.questions(State.COMPANION, HINDI)
    calm = {
        "stop": yes_no(0.1),
        "stop_in_hindi": yes_no(0.1),
        "in_hindi": yes_no(0.9),
        "emergency": yes_no(0.1),
    }
    assert decisions.read(State.COMPANION, calm, BENGALI) is None
    assert decisions.read(State.COMPANION, calm | {key: yes_no(0.35)}, BENGALI) is Event.STOP


def test_on_a_bengali_call_prism_also_sees_the_reply_in_hindi_letters():
    assert decisions.replied("ফোন মত করো", BENGALI) == {
        "person_replied": "ফোন মত করো",
        "sounds_like": "फोन मत करो",
    }
    assert decisions.replied("फ़ोन मत करो", HINDI) == {"person_replied": "फ़ोन मत करो"}


@pytest.mark.parametrize(
    "said",
    [
        "Maine kaha na, phone mat kijiye.",
        "Phone mat karo mujhe",
        "मुझे फ़ोन मत करना",
        "আমি বললাম না, ফোন মাত কিজিয়ে",
        "অব দোবারা কল মত করনা",
        "முஜே Phone மத் கரோ.",
        "முஜே யே Phone பிசண்ட் நெய் ஹே. டூபாரா மத் கர்னா.",
        "அசே ஃபோன் மத் கியா கரோ முஜே.",
        "ముజే ఫోన్ మత్ కరో.",
        "ಅೇಸೆ phone ಮತ್ ಕಿಯಾ ಕರೋ ಮುಜೆ.",
        "മുജെ ഫോൺ മത് കരോ.",
        "મુજે ફોન મત કરો.",
        "ਮੁਝੇ ਫ਼ੋਨ ਮਤ ਕਰੋ।",
        "ମୁଝେ ଫୋନ ମତ କରୋ।",
    ],
)
def test_dont_phone_said_in_hindi_needs_less_from_prism(said):
    answers = {
        "emergency": {"noul": 0.0},
        "stop": {"noul": 0.12},
        "stop_in_hindi": {"noul": 0.05},
        "in_hindi": {"noul": 0.5},
    }
    for language in (Language.ENGLISH, Language.BENGALI):
        assert decisions.read(State.CHECKING_ME, answers, language, said) is Event.STOP
        assert decisions.read(State.CHECKING_ME, answers, language, "hello") is None


@pytest.mark.parametrize(
    "said",
    [
        "Bank wale roz phone karte hain",
        "Tension mat karo",
        "ফোন এসেছিল",
        # Languages here share "na" with Hindi, so it says nothing about which one this is.
        "મેં તેને કહ્યું, વારંવાર ફોન ન કર",
        "ਮੈਂ ਕੁੜੀ ਨੂੰ ਕਿਹਾ ਹੈ ਕਿ ਆਫਿਸ ਦੇ ਟਾਈਮ ਫੋਨ ਨਾ ਕਰੇ",
        "মেয়েকে বলেছি অফিসের সময় ফোন না করতে",
        "আজকে ফোন আসে নি",
    ],
)
def test_other_words_do_not_count_as_dont_phone(said):
    assert not decisions.says_dont_phone(said)


@pytest.mark.parametrize("said", ["আমাকে এখন কোনো ফোন মাত করা।", "আজকে বাদ কোনো ফোন নেহি।"])
def test_a_stop_half_turned_into_bengali_still_counts(said):
    """Saaras does this to Hindi on Bengali calls, and Prism then doubts that it is Hindi."""
    answers = {"stop": yes_no(0.21), "stop_in_hindi": yes_no(0.15), "emergency": yes_no(0.1)}
    answers |= {"in_hindi": yes_no(0.09)}
    assert decisions.read(State.COMPANION, answers, Language.BENGALI, said) is Event.STOP


def test_a_story_in_another_language_is_not_taken_for_a_stop_said_in_hindi():
    """In Hindi letters, Tamil is nonsense that Prism often took for a stop."""
    answers = {"stop": yes_no(0.1), "stop_in_hindi": yes_no(0.8), "emergency": yes_no(0.1)}
    read = decisions.read
    assert read(State.COMPANION, answers | {"in_hindi": yes_no(0.05)}, Language.TAMIL) is None
    in_hindi = answers | {"in_hindi": yes_no(0.6)}
    assert read(State.COMPANION, in_hindi, Language.TAMIL) is Event.STOP


@pytest.mark.parametrize(
    ("said", "stop", "event"),
    [
        ("রং নাম্বার", 0.13, Event.WRONG_PERSON),
        ("রং নাম্বার, আর ফোন কোরো না", 0.6, Event.STOP),
        ("রং নাম্বার হ্যায়, ফোন মত করো", 0.13, Event.STOP),
    ],
)
def test_a_wrong_number_is_not_a_stop_unless_they_ask(said, stop, event):
    answers = {
        "emergency": {"noul": 0.0},
        "stop": {"noul": stop},
        "stop_in_hindi": {"noul": 0.44},
        "in_hindi": {"noul": 0.9},
        "reply": {"choice": "wrong_person", "probabilities": {"wrong_person": 0.52}},
    }
    assert decisions.read(State.CHECKING_THEM, answers, Language.BENGALI, said) is event


def test_a_new_language_keeps_clear_of_its_lowest_stop():
    # "నాకు కాల్ చేయడం ఆపేయ్" (stop calling me) got 0.42 one time and over 0.5 another.
    answers = {
        "stop": {"noul": 0.42},
        "emergency": {"noul": 0.05},
        "stop_in_hindi": {"noul": 0.6},
        "in_hindi": {"noul": 0.08},
        "going": {"noul": 0.1},
    }
    assert decisions.read(State.COMPANION, answers, Language.TELUGU) is Event.STOP
    assert decisions.read(State.COMPANION, answers, Language.ENGLISH) is None


def test_a_harmless_hindi_sentence_does_not_block_them_in_a_new_language():
    # "मेरे बेटे की तरह कोई फ़ोन नहीं करता" (nobody phones like my son), on a Gujarati call.
    answers = {
        "stop": {"noul": 0.19},
        "emergency": {"noul": 0.03},
        "stop_in_hindi": {"noul": 0.47},
        "in_hindi": {"noul": 0.97},
        "going": {"noul": 0.1},
    }
    assert decisions.read(State.COMPANION, answers, Language.GUJARATI) is None
