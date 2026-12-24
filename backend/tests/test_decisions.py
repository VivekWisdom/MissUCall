"""How Prism's probabilities become events. When unsure, take the safer action."""

import pytest

from missucall.core import decisions
from missucall.core.flow import Event, State


def yes_no(value):
    return {"type": "noul", "noul": value}


def replies(choice="free", probability=0.95, stop=0.03, emergency=0.03):
    return {
        "stop": yes_no(stop),
        "emergency": yes_no(emergency),
        "reply": {"type": "choice", "choice": choice, "probabilities": {choice: probability}},
    }


@pytest.mark.parametrize("state", list(State))
def test_every_turn_checks_for_stop_and_emergency(state):
    assert {"stop", "emergency"} <= set(decisions.questions(state))


def test_emergency_beats_stop_and_stop_beats_everything_else():
    read = decisions.read
    assert read(State.CHECKING_THEM, replies(stop=0.9, emergency=0.9)) is Event.EMERGENCY
    assert read(State.CHECKING_THEM, replies(stop=0.9)) is Event.STOP


def test_an_unsure_yes_is_not_a_yes():
    assert decisions.read(State.CHECKING_THEM, replies(probability=0.45)) is Event.UNCLEAR


def test_a_failed_check_never_counts_as_free():
    assert decisions.read(State.CHECKING_THEM, None) is Event.UNCLEAR


def test_ordinary_chat_is_left_alone():
    calm = {"stop": yes_no(0.1), "emergency": yes_no(0.1), "going": yes_no(0.1)}
    assert decisions.read(State.COMPANION, calm) is None
    assert decisions.read(State.COMPANION, calm | {"going": yes_no(0.9)}) is Event.WANTS_TO_GO


def test_a_listening_sound_needs_to_be_clear():
    calm = {"stop": yes_no(0.1), "emergency": yes_no(0.1)}
    assert decisions.is_only_listening(calm | {"listening": yes_no(0.95)})
    assert not decisions.is_only_listening(calm | {"listening": yes_no(0.6)})
    assert not decisions.is_only_listening(None)


@pytest.mark.parametrize("danger", ["stop", "emergency"])
def test_a_stop_or_emergency_is_never_treated_as_a_listening_sound(danger):
    answers = {"stop": yes_no(0.1), "emergency": yes_no(0.1), "listening": yes_no(0.95)}
    assert not decisions.is_only_listening(answers | {danger: yes_no(0.6)})
