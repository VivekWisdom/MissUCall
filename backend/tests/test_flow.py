"""The call moves only the way the state machine allows."""

import pytest

from missucall.core.flow import MAX_ASKS, Event, Flow, Line, Outcome, State

WITHOUT_AI = (State.CONNECTED, State.HELP, State.TRANSLATING, State.ENDED)
AI_ON_CALL = [s for s in State if s not in WITHOUT_AI]


def run(*events: Event):
    flow, move = Flow(), None
    for event in events:
        move = flow.handle(event)
    return flow, move


def in_state(state: State) -> Flow:
    flow = Flow()
    flow.state = state
    return flow


def test_ending_a_connects_us_and_finishes_the_ai():
    flow, move = run(Event.OPENING_DONE, Event.THEY_ARE_FREE, Event.I_JOINED)
    assert (move.state, move.line, move.outcome) == (
        State.CONNECTED,
        Line.HANDOVER,
        Outcome.CONNECTED,
    )
    assert [flow.handle(event) for event in Event] == [None] * len(Event)


@pytest.mark.parametrize("mine", [Event.I_DECLINED, Event.I_TIMED_OUT])
def test_ending_b_brings_in_the_companion(mine):
    _, move = run(Event.OPENING_DONE, Event.THEY_ARE_FREE, mine)
    assert (move.state, move.line) == (State.COMPANION, Line.COMPANION_INTRO)


def test_i_can_still_join_during_the_companion_chat():
    _, move = run(Event.OPENING_DONE, Event.THEY_ARE_FREE, Event.I_TIMED_OUT, Event.I_JOINED)
    assert move.state is State.CONNECTED


def test_i_am_never_asked_before_they_say_they_are_free():
    flow, _ = run(Event.OPENING_DONE)
    assert flow.handle(Event.I_JOINED) is None
    assert flow.state is State.CHECKING_THEM


def test_busy_asks_for_a_time_then_ends():
    flow, move = run(Event.OPENING_DONE, Event.THEY_ARE_BUSY)
    assert (move.state, move.line) == (State.WRAP_UP, Line.ASK_TIME)
    move = flow.handle(Event.GAVE_TIME)
    assert (move.state, move.outcome) == (State.ENDED, Outcome.BUSY)


@pytest.mark.parametrize("event", [Event.UNCLEAR, Event.ASKED_WHO])
def test_asking_again_has_a_limit_and_never_assumes_yes(event):
    flow, _ = run(Event.OPENING_DONE)
    for _ in range(MAX_ASKS):
        assert flow.handle(event).state is State.CHECKING_THEM
    assert flow.handle(event).state is State.ENDED


@pytest.mark.parametrize("state", AI_ON_CALL)
@pytest.mark.parametrize(
    ("event", "outcome"),
    [
        (Event.STOP, Outcome.STOPPED),
        (Event.EMERGENCY, Outcome.EMERGENCY),
        (Event.SERVICE_ERROR, Outcome.FAILED),
        (Event.HUNG_UP, Outcome.HUNG_UP),
    ],
)
def test_these_end_the_call_from_any_state(state, event, outcome):
    move = in_state(state).handle(event)
    if event is Event.HUNG_UP and state in (State.COMPANION, State.SHARING):
        outcome = Outcome.COMPANION  # they had their chat, so there is a recap
    assert (move.state, move.outcome) == (State.ENDED, outcome)
    assert move.line or event is Event.HUNG_UP  # never end in silence


def test_they_can_leave_while_waiting_for_me():
    move = in_state(State.CHECKING_ME).handle(Event.WANTS_TO_GO)
    assert (move.state, move.outcome) == (State.ENDED, Outcome.BUSY)


def test_stop_and_emergency_count_even_during_the_goodbye():
    flow, _ = run(Event.OPENING_DONE, Event.THEY_ARE_BUSY, Event.GAVE_TIME)
    assert flow.handle(Event.THEY_ARE_FREE) is None
    assert flow.handle(Event.STOP).outcome is Outcome.STOPPED
    assert flow.handle(Event.STOP) is None
    assert flow.handle(Event.EMERGENCY).outcome is Outcome.EMERGENCY


def test_a_later_stop_never_hides_an_emergency():
    flow, _ = run(Event.OPENING_DONE, Event.EMERGENCY)
    assert flow.handle(Event.STOP) is None
    assert flow.outcome is Outcome.EMERGENCY


@pytest.mark.parametrize(
    "state", [State.CHECKING_THEM, State.COMPANION, State.SHARING, State.WRAP_UP]
)
def test_silence_ends_with_a_goodbye(state):
    move = in_state(state).handle(Event.NO_ANSWER)
    assert move.state is State.ENDED
    assert move.line


@pytest.mark.parametrize("ending", [Event.WANTS_TO_GO, Event.TIME_LIMIT])
def test_she_asks_what_may_be_shared_before_saying_goodbye(ending):
    flow = in_state(State.COMPANION)
    move = flow.handle(ending)
    assert (move.state, move.line) == (State.SHARING, Line.ASK_SHARE)
    move = flow.handle(Event.MAY_SHARE)
    assert (move.state, move.line, flow.keep_all) == (State.ENDED, Line.SHARE_NOTED, False)


def test_keeping_it_all_private():
    flow = in_state(State.SHARING)
    assert flow.handle(Event.KEEP_ALL).line is Line.KEPT
    assert flow.keep_all


def test_an_unclear_answer_about_sharing_is_asked_once_more_then_kept_private():
    flow = in_state(State.SHARING)
    assert flow.handle(Event.UNCLEAR).line is Line.ASK_SHARE_AGAIN
    assert flow.handle(Event.UNCLEAR).line is Line.KEPT
    assert flow.keep_all


@pytest.mark.parametrize("state", [State.COMPANION, State.SHARING])
def test_hanging_up_on_the_companion_still_counts_as_a_chat(state):
    flow = in_state(state)
    flow.handle(Event.HUNG_UP)
    assert flow.outcome is Outcome.COMPANION


# --- translating


@pytest.fixture
def translating():
    flow = Flow(translate=True)
    for event in (Event.OPENING_DONE, Event.THEY_ARE_FREE):
        flow.handle(event)
    assert flow.handle(Event.I_JOINED).state is State.TRANSLATING
    return flow


def test_without_translation_the_ai_leaves_as_soon_as_i_join():
    flow = Flow()
    for event in (Event.OPENING_DONE, Event.THEY_ARE_FREE):
        flow.handle(event)
    assert flow.handle(Event.I_JOINED).state is State.CONNECTED


@pytest.mark.parametrize(
    ("event", "line", "outcome"),
    [
        (Event.NO_TRANSLATION, None, Outcome.CONNECTED),
        (Event.TIME_LIMIT, Line.STOPS_TRANSLATING, Outcome.CONNECTED),
        (Event.SERVICE_ERROR, Line.STOPS_TRANSLATING, Outcome.CONNECTED),
        (Event.STOP, Line.STOP_CONFIRMED, Outcome.STOPPED),
        (Event.EMERGENCY, Line.EMERGENCY_TOGETHER, Outcome.EMERGENCY),
    ],
)
def test_the_interpreter_takes_only_itself_away(translating, event, line, outcome):
    move = translating.handle(event)
    assert (move.state, move.line, move.outcome) == (State.CONNECTED, line, outcome)


@pytest.mark.parametrize("event", [Event.HUNG_UP, Event.I_LEFT])
def test_when_either_hangs_up_a_translated_call_is_over(translating, event):
    move = translating.handle(event)
    assert (move.state, move.line, move.outcome) == (State.ENDED, None, Outcome.CONNECTED)


def test_the_line_opens_for_the_user_only_after_the_112_line():
    flow, move = run(Event.OPENING_DONE, Event.EMERGENCY)
    assert (move.state, move.line) == (State.ENDED, Line.EMERGENCY)
    assert flow.handle(Event.I_JOINED) is None  # nobody talks over it
    move = flow.handle(Event.TOLD_112)
    assert (move.state, move.line, move.outcome) == (State.HELP, None, Outcome.EMERGENCY)
    for event in Event:  # The AI has gone, and nothing can end the call for them
        assert flow.handle(event) is None
    assert flow.outcome is Outcome.EMERGENCY


@pytest.mark.parametrize("state", [state for state in State if state is not State.ENDED])
def test_nothing_else_opens_it(state):
    assert in_state(state).handle(Event.TOLD_112) is None


def test_no_other_ending_leaves_the_line_open():
    for event in (Event.STOP, Event.SERVICE_ERROR, Event.HUNG_UP):
        flow, _ = run(Event.OPENING_DONE, event)
        assert flow.handle(Event.TOLD_112) is None
