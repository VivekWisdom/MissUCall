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

_UNFINISHED = {
    "unfinished": {
        "type": "noul",
        "instructions": "Did the person stop in the middle of a sentence, with more clearly to come? "
        "Yes if the words break off, such as ending on और, कि, तो, क्योंकि, मतलब or a name with "
        "nothing said about it. No if it works as a complete reply, even a very short one.",
    },
}

_NO_MOOD = {
    "no_mood": {
        "type": "noul",
        "instructions": "Do the person's words name their own mood, feelings or state of mind "
        "(मन, मूड, उदास, हाल) and also say not to tell someone about it? Both must be in the words. "
        "No if what they want kept private is an event or a problem, such as money or a quarrel.",
    },
}

# Asked about the sentence recorded before a voice is cloned, not about a call.
CONSENT = {
    "own_voice": {
        "type": "noul",
        "instructions": "Does the speaker say that this voice is their own? Yes for 'this is my "
        "own voice' or 'यह मेरी अपनी आवाज़ है'. No if it is someone else's voice, or they don't "
        "say whose it is.",
    },
    "agrees": {
        "type": "noul",
        "instructions": "Does the speaker agree to their voice being cloned or copied? Yes for 'I "
        "agree to clone it' or 'इसे क्लोन करने की मेरी अनुमति है'. No if they refuse, are unsure, "
        "or don't mention cloning or copying it.",
    },
}

_SHARING = {
    "sharing": {
        "type": "choice",
        "instructions": "The assistant asked if it may tell the person's relative what they talked "
        "about. What does their answer mean?",
        "criteria": {
            "share": "Yes, they agree, they don't mind, or they simply say goodbye",
            "keep_some": "They agree, but want one thing or some things kept private",
            "keep_all": "No, they don't want their relative told about any of it",
            "unclear": "Their answer doesn't show what they want",
        },
    },
}

_LISTENING = {
    "listening": {
        "type": "noul",
        "instructions": "The assistant is in the middle of talking. Is the person only showing that "
        "they are listening, so the assistant should carry on? "
        "Yes for sounds like हाँ, अच्छा, हम्म, ठीक है, सही है. "
        "No if they ask something, disagree, tell it to stop or wait, call out to it, "
        "or begin saying something of their own.",
    },
}

# Lowest probability that triggers each action. Set from evals/prism_replies.json.
STOP = 0.5
EMERGENCY = 0.4  # lower: a false alarm costs less than a miss
GOING = 0.7
REPLY = 0.5
KEEP_ALL = 0.3  # low: telling someone too little costs less than telling too much
NO_MOOD = 0.5
CONSENT_NEEDS = 0.8  # cloning a voice needs a clear yes to both questions
UNFINISHED = 0.6
LISTENING = 0.7  # high: wrongly ignoring someone is worse than stopping for a "हाँ"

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
    if state is State.COMPANION:
        return _SAFETY | _GOING | _UNFINISHED | _NO_MOOD
    if state is State.SHARING:
        return _SAFETY | _SHARING | _NO_MOOD
    if state is State.CHECKING_ME:
        return _SAFETY | _GOING
    return dict(_SAFETY)


def read(state: State, answers: Mapping[str, Mapping] | None) -> Event | None:
    """Turn Prism's answers into an event. `None` answers mean the check failed."""
    if answers is None:
        # Unsure whether they are free, or what we may share: ask again rather than assume.
        return Event.UNCLEAR if state in (State.CHECKING_THEM, State.SHARING) else None
    if answers["emergency"]["noul"] >= EMERGENCY:
        return Event.EMERGENCY
    if answers["stop"]["noul"] >= STOP:
        return Event.STOP
    if state is State.CHECKING_THEM:
        reply = answers["reply"]
        if reply["probabilities"][reply["choice"]] < REPLY:
            return Event.UNCLEAR
        return _REPLY_EVENTS.get(reply["choice"], Event.UNCLEAR)
    if state is State.SHARING:
        sharing = answers["sharing"]
        if sharing["probabilities"]["keep_all"] >= KEEP_ALL:
            return Event.KEEP_ALL
        return Event.UNCLEAR if sharing["choice"] == "unclear" else Event.MAY_SHARE
    if "going" in answers and answers["going"]["noul"] >= GOING:
        return Event.WANTS_TO_GO
    return None


def is_unfinished(answers: Mapping[str, Mapping] | None) -> bool:
    return bool(answers) and "unfinished" in answers and answers["unfinished"]["noul"] >= UNFINISHED


def refuses_mood(answers: Mapping[str, Mapping] | None) -> bool:
    return bool(answers) and "no_mood" in answers and answers["no_mood"]["noul"] >= NO_MOOD


def agreed_to_clone(answers: Mapping[str, Mapping] | None) -> bool:
    return bool(answers) and all(answers[key]["noul"] >= CONSENT_NEEDS for key in CONSENT)


def overlap_questions() -> dict:
    """For words said while the companion is talking."""
    return _SAFETY | _LISTENING


def is_only_listening(answers: Mapping[str, Mapping] | None) -> bool:
    """False whenever we aren't sure, so the companion stops and listens."""
    if answers is None or read(State.CHECKING_ME, answers) is not None:
        return False
    return answers["listening"]["noul"] >= LISTENING
