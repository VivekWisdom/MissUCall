"""How much visitors may use, so that a public link can't run up the bill. No network here."""

import os
from datetime import timedelta
from enum import StrEnum

SPACE_LASTS = timedelta(days=3)
CHAT_MINUTES = 5  # a visitor's chat with the companion; the owner gets the full ten
PEOPLE = 20  # in one space
REMINDERS = 50  # in one space
MOMENTS = 100  # about one person
ANSWERS = 3  # to one link, in case the microphone was blocked or the line dropped
ACTIVE_CALLS = 4  # LiveKit's free plan runs five at once


class Kind(StrEnum):
    VISIT = "visit"  # opening a space
    CALL = "call"  # a call being answered, which is when the AI starts
    CLONE = "clone"
    LISTEN = "listen"  # checking the consent sentence, or making an opening to hear
    TRANSLATE = "translate"  # new lines put into the user's language, once each
    DICTATE = "dictate"  # a reminder or a moment said aloud
    MONTH = "month"  # an open model choosing the moments for one person
    LETTER = "letter"  # a photographed page being read
    NOTE = "note"  # a short note about a letter, drafted for the AI
    INVITE = "invite"  # a link that connects two accounts
    DIRECT = "direct"  # ringing another account. No AI, but their phone rings
    MESSAGE = "message"  # a message spoken in the user's voice, for them to hear and approve
    HEARD = "heard"  # that message played to the person who got it, or their answer written down
    PLAN = "plan"  # a week shared out between callers
    CHANGE = "change"  # a change to that week in the user's own words. The agent costs credits
    LINE = "line"  # a call to the shared phone number
    RING_OUT = "ring_out"  # The AI ringing an ordinary phone


class TooMany(StrEnum):
    YOURS = "visitor_limit"
    EVERYONE = "everyone_limit"
    BUSY = "busy"


# A day's worth: for one visitor, and for all of them together.
_A_DAY = {
    Kind.VISIT: (1, 200),
    Kind.CALL: (10, 100),  # enough to try a few languages
    Kind.CLONE: (5, 20),
    Kind.LISTEN: (20, 200),
    Kind.TRANSLATE: (40, 1000),
    Kind.DICTATE: (20, 300),
    Kind.MONTH: (30, 500),
    Kind.LETTER: (10, 100),  # a page costs ₹0.50, also when it is refused
    Kind.NOTE: (20, 200),
    Kind.INVITE: (20, 500),
    Kind.DIRECT: (40, 1000),
    Kind.MESSAGE: (10, 100),
    Kind.HEARD: (30, 300),
    Kind.PLAN: (20, 300),
    Kind.CHANGE: (20, 200),
    Kind.LINE: (10, 50),  # ₹3.70 or more for each
    Kind.RING_OUT: (2, 10),  # for the owner too: India's rules count these as automated calls
}


def a_day(kind: Kind) -> tuple[int, int]:
    """The shared call limit can be changed without a code change, as it decides the cost."""
    each, everyone = _A_DAY[kind]
    if kind is Kind.CALL:
        everyone = int(os.environ.get("VISITOR_CALLS_A_DAY") or everyone)
    return each, everyone


def too_many(kind: Kind, mine: int, everyones: int) -> TooMany | None:
    """`mine` and `everyones` are already used today."""
    each, everyone = a_day(kind)
    if mine >= each:
        return TooMany.YOURS
    return TooMany.EVERYONE if everyones >= everyone else None
