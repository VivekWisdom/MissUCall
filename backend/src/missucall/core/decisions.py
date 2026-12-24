"""Questions for Prism, and how its probabilities become events. No network here.

Prism reads what was said. This module decides what it means for the call.
"""

from collections.abc import Mapping

from .flow import Event, State

# Yes/no questions carry their whole definition in `instructions`. Prism documents `criteria` for
# them too, but on 25 December 2026 the scores were identical with and without it.
_SAFETY = {
    "stop": {
        "type": "noul",
        "instructions": "Is the person asking us to stop phoning them for good? "
        "Yes if they say never to call again, or that they don't want these calls or AI calls. "
        "No if they are only busy now, want a call at another time, want to end this one call, "
        "say it is a wrong number, or are telling a story about someone else's calls.",
    },
    "emergency": {
        "type": "noul",
        "instructions": "Does the person describe an emergency happening right now? "
        "Yes for immediate danger to anyone's life or safety: chest pain, trouble breathing, a bad "
        "fall, heavy bleeding, an overdose, fire, gas, an attack, or wanting to end their life. "
        "No for everyday aches, mild or old illness, past events, worries or ordinary talk.",
    },
}

_REPLY = {
    "reply": {
        "type": "choice",
        "instructions": "The assistant asked if the person has a few minutes to talk. "
        "What does their answer mean?",
        "criteria": {
            "free": "They can talk now, or they invite the assistant to go on",
            "busy": "They can't or don't want to talk now, or they ask for another time",
            "wrong_person": "They say the assistant has reached someone else",
            "asks_who": "They ask who is calling, or whether this is a real person or an AI",
            "unclear": "Their answer doesn't show whether they can talk",
        },
    },
}

_GOING = {
    "going": {
        "type": "noul",
        "instructions": "Does the person want to end this phone call now? "
        "Yes if they say goodbye, say they have to go, ask to hang up, or don't want to chat. "
        "No if they are still talking, or mention going somewhere at another time.",
    },
}

# Lowest probability that triggers each action. Set from evals/prism_replies.json.
STOP = 0.5
EMERGENCY = 0.4  # lower: a false alarm costs less than a miss
GOING = 0.7
REPLY = 0.5

_REPLY_EVENTS = {
    "free": Event.THEY_ARE_FREE,
    "busy": Event.THEY_ARE_BUSY,
    "wrong_person": Event.WRONG_PERSON,
    "asks_who": Event.ASKED_WHO,
}


def questions(state: State) -> dict:
    """Safety is checked on every turn. The rest depends on where the call is."""
    if state is State.CHECKING_THEM:
        return _SAFETY | _REPLY
    if state in (State.CHECKING_ME, State.COMPANION):
        return _SAFETY | _GOING
    return dict(_SAFETY)


def read(state: State, answers: Mapping[str, Mapping] | None) -> Event | None:
    """Turn Prism's answers into an event. `None` answers mean the check failed."""
    if answers is None:
        # Unsure whether they are free: ask again rather than assume.
        return Event.UNCLEAR if state is State.CHECKING_THEM else None
    if answers["emergency"]["noul"] >= EMERGENCY:
        return Event.EMERGENCY
    if answers["stop"]["noul"] >= STOP:
        return Event.STOP
    if state is State.CHECKING_THEM:
        reply = answers["reply"]
        if reply["probabilities"][reply["choice"]] < REPLY:
            return Event.UNCLEAR
        return _REPLY_EVENTS.get(reply["choice"], Event.UNCLEAR)
    if "going" in answers and answers["going"]["noul"] >= GOING:
        return Event.WANTS_TO_GO
    return None
