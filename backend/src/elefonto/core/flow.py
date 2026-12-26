"""The call as an explicit state machine. Models fill in answers; this decides the moves."""

from dataclasses import dataclass
from enum import StrEnum


class State(StrEnum):
    OPENING = "opening"
    CHECKING_THEM = "checking_them"
    CHECKING_ME = "checking_me"
    TRANSLATING = "translating"  # both are talking, and the AI translates between them
    CONNECTED = "connected"
    COMPANION = "companion"
    SHARING = "sharing"  # asking what the user may be told
    WRAP_UP = "wrap_up"
    ENDED = "ended"
    HELP = "help"  # they were told to call 112, the AI has gone, and the user can still join them


class Event(StrEnum):
    OPENING_DONE = "opening_done"
    THEY_ARE_FREE = "they_are_free"
    THEY_ARE_BUSY = "they_are_busy"
    WRONG_PERSON = "wrong_person"
    ASKED_WHO = "asked_who"
    UNCLEAR = "unclear"
    GAVE_TIME = "gave_time"
    I_JOINED = "i_joined"
    I_DECLINED = "i_declined"
    I_TIMED_OUT = "i_timed_out"
    I_LEFT = "i_left"
    NO_TRANSLATION = "no_translation"  # one of them sent the interpreter away
    WANTS_TO_GO = "wants_to_go"
    MAY_SHARE = "may_share"
    KEEP_ALL = "keep_all"
    STOP = "stop"
    EMERGENCY = "emergency"
    NO_ANSWER = "no_answer"
    TIME_LIMIT = "time_limit"
    SERVICE_ERROR = "service_error"
    HUNG_UP = "hung_up"
    TOLD_112 = "told_112"  # the emergency line has been said, and they are still there


class Line(StrEnum):
    OPENING = "opening"
    ASK_AGAIN = "ask_again"
    WHO_I_AM = "who_i_am"
    HOLD = "hold"
    STILL_HOLDING = "still_holding"
    HANDOVER = "handover"
    COMPANION_INTRO = "companion_intro"
    ASK_SHARE = "ask_share"
    ASK_SHARE_AGAIN = "ask_share_again"
    SHARE_NOTED = "share_noted"
    KEPT = "kept"
    ASK_TIME = "ask_time"
    TIME_NOTED = "time_noted"
    ANOTHER_TIME = "another_time"
    CANT_COME = "cant_come"
    WRONG_PERSON = "wrong_person"
    STOP_CONFIRMED = "stop_confirmed"
    EMERGENCY = "emergency"
    STILL_THERE = "still_there"
    GOODBYE = "goodbye"
    TECHNICAL = "technical"
    # Only on a call that is being translated.
    TRANSLATING = "translating"
    EMERGENCY_TOGETHER = "emergency_together"
    STOPS_TRANSLATING = "stops_translating"
    SAY_AGAIN = "say_again"  # to whoever spoke, when a translation can't be trusted
    # Only to someone who rang another account and got no answer.
    CANT_ANSWER = "cant_answer"
    LEAVE_MESSAGE = "leave_message"


class Outcome(StrEnum):
    CONNECTED = "connected"
    COMPANION = "companion"
    BUSY = "busy"
    MISSED = "missed"  # they were free, but the user didn't join and there is no chat
    WRONG_PERSON = "wrong_person"
    STOPPED = "stopped"
    EMERGENCY = "emergency"
    NO_ANSWER = "no_answer"
    FAILED = "failed"
    HUNG_UP = "hung_up"


@dataclass(frozen=True)
class Move:
    state: State
    line: Line | None = None
    outcome: Outcome | None = None


MAX_ASKS = 2  # how often we ask again before giving up on "are you free?"

# Instead of a chat, for people the companion must not talk to.
_NO_CHAT = Move(State.ENDED, Line.CANT_COME, Outcome.MISSED)
_KEEP_ALL = Move(State.ENDED, Line.KEPT, Outcome.COMPANION)

_TRANSLATE = Move(State.TRANSLATING, Line.TRANSLATING, Outcome.CONNECTED)
_BOTH_GONE = Move(State.ENDED, None, Outcome.CONNECTED)
_UNTRANSLATED = Move(State.CONNECTED, Line.STOPS_TRANSLATING, Outcome.CONNECTED)

_END = {
    # These win in every state where the AI is on the call.
    Event.EMERGENCY: Move(State.ENDED, Line.EMERGENCY, Outcome.EMERGENCY),
    Event.STOP: Move(State.ENDED, Line.STOP_CONFIRMED, Outcome.STOPPED),
    Event.SERVICE_ERROR: Move(State.ENDED, Line.TECHNICAL, Outcome.FAILED),
    Event.HUNG_UP: Move(State.ENDED, None, Outcome.HUNG_UP),
}

_MOVES = {
    (State.OPENING, Event.OPENING_DONE): Move(State.CHECKING_THEM),
    (State.CHECKING_THEM, Event.THEY_ARE_FREE): Move(State.CHECKING_ME, Line.HOLD),
    (State.CHECKING_THEM, Event.THEY_ARE_BUSY): Move(State.WRAP_UP, Line.ASK_TIME),
    (State.CHECKING_THEM, Event.WRONG_PERSON): Move(
        State.ENDED, Line.WRONG_PERSON, Outcome.WRONG_PERSON
    ),
    (State.CHECKING_THEM, Event.ASKED_WHO): Move(State.CHECKING_THEM, Line.WHO_I_AM),
    (State.CHECKING_THEM, Event.UNCLEAR): Move(State.CHECKING_THEM, Line.ASK_AGAIN),
    (State.CHECKING_THEM, Event.NO_ANSWER): Move(State.ENDED, Line.GOODBYE, Outcome.NO_ANSWER),
    (State.CHECKING_ME, Event.I_JOINED): Move(State.CONNECTED, Line.HANDOVER, Outcome.CONNECTED),
    (State.CHECKING_ME, Event.I_DECLINED): Move(State.COMPANION, Line.COMPANION_INTRO),
    (State.CHECKING_ME, Event.I_TIMED_OUT): Move(State.COMPANION, Line.COMPANION_INTRO),
    (State.CHECKING_ME, Event.WANTS_TO_GO): Move(State.ENDED, Line.ANOTHER_TIME, Outcome.BUSY),
    # Joining late still beats an AI chat.
    (State.COMPANION, Event.I_JOINED): Move(State.CONNECTED, Line.HANDOVER, Outcome.CONNECTED),
    # Before a normal goodbye, ask what the user may be told.
    (State.COMPANION, Event.WANTS_TO_GO): Move(State.SHARING, Line.ASK_SHARE),
    (State.COMPANION, Event.TIME_LIMIT): Move(State.SHARING, Line.ASK_SHARE),
    (State.COMPANION, Event.NO_ANSWER): Move(State.ENDED, Line.GOODBYE, Outcome.COMPANION),
    (State.COMPANION, Event.HUNG_UP): Move(State.ENDED, None, Outcome.COMPANION),
    (State.SHARING, Event.MAY_SHARE): Move(State.ENDED, Line.SHARE_NOTED, Outcome.COMPANION),
    (State.SHARING, Event.KEEP_ALL): _KEEP_ALL,
    (State.SHARING, Event.UNCLEAR): Move(State.SHARING, Line.ASK_SHARE_AGAIN),
    (State.SHARING, Event.I_JOINED): Move(State.CONNECTED, Line.HANDOVER, Outcome.CONNECTED),
    (State.SHARING, Event.NO_ANSWER): Move(State.ENDED, Line.GOODBYE, Outcome.COMPANION),
    (State.SHARING, Event.HUNG_UP): Move(State.ENDED, None, Outcome.COMPANION),
    (State.WRAP_UP, Event.GAVE_TIME): Move(State.ENDED, Line.TIME_NOTED, Outcome.BUSY),
    (State.WRAP_UP, Event.NO_ANSWER): Move(State.ENDED, Line.ANOTHER_TIME, Outcome.BUSY),
    # The interpreter only ever takes itself away. It never cuts the two of them off.
    (State.TRANSLATING, Event.NO_TRANSLATION): Move(State.CONNECTED, None, Outcome.CONNECTED),
    (State.TRANSLATING, Event.TIME_LIMIT): _UNTRANSLATED,
    (State.TRANSLATING, Event.SERVICE_ERROR): _UNTRANSLATED,
    (State.TRANSLATING, Event.EMERGENCY): Move(
        State.CONNECTED, Line.EMERGENCY_TOGETHER, Outcome.EMERGENCY
    ),
    (State.TRANSLATING, Event.STOP): Move(State.CONNECTED, Line.STOP_CONFIRMED, Outcome.STOPPED),
    # First the 112 line, to its end. Only then may the user come in, and nobody is hung up on.
    (State.ENDED, Event.TOLD_112): Move(State.HELP, None, Outcome.EMERGENCY),
    (State.TRANSLATING, Event.HUNG_UP): _BOTH_GONE,
    (State.TRANSLATING, Event.I_LEFT): _BOTH_GONE,
}


class Flow:
    def __init__(
        self, *, may_chat: bool = True, translate: bool = False, for_message: bool = False
    ) -> None:
        self._may_chat = may_chat
        self._translate = translate  # the user asked for it, and they speak different languages
        self._for_message = for_message  # they rang the user, so nobody has to be fetched
        self.state = State.OPENING
        self.outcome: Outcome | None = None
        self.keep_all = False  # they want the whole chat kept between them and the companion
        self._asks = 0
        self._asked_to_share_again = False

    def handle(self, event: Event) -> Move | None:
        """The next move, or None when the event means nothing in this state."""
        # Once the two people are connected, or it has told them to call 112, the AI has no more say.
        if self.state in (State.CONNECTED, State.HELP):
            return None
        if self.state is State.ENDED and not self._still_matters(event):
            return None
        move = _MOVES.get((self.state, event)) or _END.get(event)
        if move is None:
            return None
        if event is Event.OPENING_DONE and self._for_message:
            move = Move(State.COMPANION)
        if move.state is State.COMPANION and not self._may_chat:
            move = _NO_CHAT
        if event is Event.I_JOINED and self._translate:
            move = _TRANSLATE
        if self.state is State.CHECKING_THEM and move.state is State.CHECKING_THEM:
            self._asks += 1
            if self._asks > MAX_ASKS:
                move = Move(State.ENDED, Line.ANOTHER_TIME, Outcome.BUSY)
        if self.state is State.SHARING and event is Event.UNCLEAR:
            if self._asked_to_share_again:
                move = _KEEP_ALL  # still unsure, so the user is told nothing
            self._asked_to_share_again = True
        if move is _KEEP_ALL:
            self.keep_all = True
        self.state, self.outcome = move.state, move.outcome
        return move

    def _still_matters(self, event: Event) -> bool:
        """A stop request or an emergency counts even while we say goodbye."""
        if event is Event.EMERGENCY:
            return self.outcome is not Outcome.EMERGENCY
        if event is Event.TOLD_112:
            return self.outcome is Outcome.EMERGENCY
        # Never let a later stop request hide an emergency from the user.
        return event is Event.STOP and self.outcome not in (Outcome.EMERGENCY, Outcome.STOPPED)
