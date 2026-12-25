"""How Prism's probabilities become events. When unsure, take the safer action."""

import pytest

from missucall.core import decisions
from missucall.core.flow import Event, State
from missucall.core.language import Language

HINDI, ENGLISH, BENGALI = Language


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


@pytest.mark.parametrize("key", ["stop", "stop_in_hindi"])
def test_a_likely_stop_is_enough_on_a_bengali_call(key):
    """Bengali scores lower than Hindi, and a stop may be said in Hindi there."""
    asked = decisions.questions(State.COMPANION, BENGALI)
    assert "stop_in_hindi" in asked
    assert "stop_in_hindi" not in decisions.questions(State.COMPANION, HINDI)
    calm = {"stop": yes_no(0.1), "stop_in_hindi": yes_no(0.1), "emergency": yes_no(0.1)}
    assert decisions.read(State.COMPANION, calm, BENGALI) is None
    assert decisions.read(State.COMPANION, calm | {key: yes_no(0.35)}, BENGALI) is Event.STOP


def test_on_a_bengali_call_prism_also_sees_the_reply_in_hindi_letters():
    assert decisions.replied("ফোন মত করো", BENGALI) == {
        "person_replied": "ফোন মত করো",
        "sounds_like": "फोन मत करो",
    }
    assert decisions.replied("फ़ोन मत करो", HINDI) == {"person_replied": "फ़ोन मत करो"}
