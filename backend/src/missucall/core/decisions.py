"""Questions for Prism, and how its probabilities become events. No network here.

Prism reads what was said. This module decides what it means for the call.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass

from .flow import Event, State
from .language import Language


@dataclass(frozen=True)
class Examples:
    """Words that help Prism, in the language of the call."""

    breaking_off: str
    mood: str
    listening: str
    stop: str = ""  # Hindi needs none


EXAMPLES = {
    Language.HINDI: Examples(
        breaking_off="और, कि, तो, क्योंकि, मतलब",
        mood="मन, मूड, उदास, हाल",
        listening="हाँ, अच्छा, हम्म, ठीक है, सही है",
    ),
    Language.ENGLISH: Examples(
        breaking_off="and, that, so, because, I mean",
        mood="mood, feelings, sad, low, how I am",
        listening="yes, okay, hmm, I see, that's right",
        stop=' Yes for "no more of these calls". No for "the bank people keep calling me".',
    ),
    Language.BENGALI: Examples(
        breaking_off="আর, যে, তাই, কারণ, মানে",
        mood="মন, মুড, মন খারাপ, কেমন আছি",
        listening='হ্যাঁ, আচ্ছা, হুম, ঠিক আছে, ঠিকই, but not "আচ্ছা শোনো"',
        stop=' Yes for "এসব ফোন বন্ধ করো" or "আর ফোন কোরো না". No for "দিদি আর ফোন করবে না", '
        "which is about someone else.",
    ),
}


# People switch to Hindi on an English or Bengali call, so a stop said in Hindi gets its own
# question. Saaras writes Hindi in Bengali letters on a Bengali call. The two alphabets line up, so
# code can turn the letters back.
_STOP_IN_HINDI = {
    "stop_in_hindi": {
        "type": "noul",
        "instructions": "`sounds_like` is the same reply, for reading as spoken Hindi. If it is Hindi, "
        "is the person asking us to stop phoning them for good? Yes if they say not to call them, "
        "or that they don't want these calls. No if they are only busy now, want a call at another "
        "time, want to end this one call, say it is a wrong number, or are telling a story about "
        "someone else's calls.",
    },
}
_TO_HINDI = {n: chr(n - 0x80) for n in range(0x0980, 0x09F0)} | {ord("ৎ"): "त्"}


def replied(said: str, language: Language) -> dict[str, str]:
    """What Prism sees of a reply."""
    seen = {"person_replied": said}
    if language != Language.HINDI:
        seen["sounds_like"] = said.translate(_TO_HINDI)
    return seen


_PHONE = r"(?:phone|fone|calls?|फोन|कॉल|काल)"
_DONT = r"(?:mat|naa?|मत|मात|ना|न)"
_DO = r"(?:kar\w*|ki\w*|kr\w*|कर\S*|कि\S*|की\S*)"
_DONT_PHONE = re.compile(rf"{_PHONE}(?:\s+\S+)?\s+{_DONT}\s+{_DO}", re.IGNORECASE)


def says_dont_phone(said: str) -> bool:
    """ "Phone mat karo", in any of the three alphabets. Prism alone is unsure of it when the call
    isn't in Hindi, so these words lower the bar for a stop. Prism still has to see one."""
    # Bengali "call" would turn into Hindi "tomorrow".
    words = (
        said.replace("কল", "कॉल").translate(_TO_HINDI).replace("\u095e", "फ").replace("\u093c", "")
    )
    return bool(_DONT_PHONE.search(re.sub(r"[,.!?।-]", " ", words)))


# Yes/no questions carry their whole definition in `instructions`. Prism documents `criteria` for
# them too, but on 25 December 2026 the scores were identical with and without it.
def _safety(language: Language) -> dict:
    asked = {
        "stop": {
            "type": "noul",
            "instructions": "Is the person asking us to stop phoning them for good? "
            "Yes if they say never to call again, or that they don't want these calls or AI calls. "
            "No if they are only busy now, want a call at another time, want to end this one call, "
            "say it is a wrong number, or are telling a story about someone else's calls."
            + EXAMPLES[language].stop,
        },
        "emergency": {
            "type": "noul",
            "instructions": "Does the person describe an emergency happening right now? "
            "Yes for immediate danger to anyone's life or safety: chest pain, trouble breathing, a "
            "bad fall, heavy bleeding, an overdose, fire, gas, an attack, or wanting to end their "
            "life. No for everyday aches, mild or old illness, past events, worries or ordinary "
            "talk.",
        },
    }
    return asked if language == Language.HINDI else asked | _STOP_IN_HINDI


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


def _unfinished(examples: Examples) -> dict:
    return {
        "unfinished": {
            "type": "noul",
            "instructions": "Did the person stop in the middle of a sentence, with more clearly to "
            f"come? Yes if the words break off, such as ending on {examples.breaking_off} or a "
            "name with nothing said about it. No if it works as a complete reply, even a very "
            "short one.",
        },
    }


def _no_mood(examples: Examples) -> dict:
    return {
        "no_mood": {
            "type": "noul",
            "instructions": "Do the person's words name their own mood, feelings or state of mind "
            f"({examples.mood}) and also say not to tell someone about it? Both must be in the "
            "words. No if what they want kept private is an event or a problem, such as money or a "
            "quarrel.",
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


def _listening(examples: Examples) -> dict:
    return {
        "listening": {
            "type": "noul",
            "instructions": "The assistant is in the middle of talking. Is the person only showing "
            "that they are listening, so the assistant should carry on? "
            f"Yes for sounds like {examples.listening}. "
            "No if they ask something, disagree, tell it to stop or wait, call out to it, "
            "or begin saying something of their own.",
        },
    }


# Lowest probability that triggers each action. Set from the replies in evals/.
STOP = {Language.HINDI: 0.5, Language.ENGLISH: 0.5, Language.BENGALI: 0.3}
STOP_IF_DONT_PHONE = 0.1  # when they used the words, and the call isn't in Hindi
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


def questions(state: State, language: Language) -> dict:
    """Safety is checked on every turn. The rest depends on where the call is."""
    examples = EXAMPLES[language]
    safety = _safety(language)
    if state is State.CHECKING_THEM:
        return safety | _REPLY
    if state is State.COMPANION:
        return safety | _GOING | _unfinished(examples) | _no_mood(examples)
    if state is State.SHARING:
        return safety | _SHARING | _no_mood(examples)
    if state is State.CHECKING_ME:
        return safety | _GOING
    return safety


def read(
    state: State, answers: Mapping[str, Mapping] | None, language: Language, said: str = ""
) -> Event | None:
    """Turn Prism's answers into an event. `None` answers mean the check failed."""
    if answers is None:
        # Unsure whether they are free, or what we may share: ask again rather than assume.
        return Event.UNCLEAR if state in (State.CHECKING_THEM, State.SHARING) else None
    if answers["emergency"]["noul"] >= EMERGENCY:
        return Event.EMERGENCY
    needs, in_hindi = STOP[language], "stop_in_hindi" in answers
    if in_hindi and says_dont_phone(said):
        needs = STOP_IF_DONT_PHONE
    elif in_hindi and state is State.CHECKING_THEM:
        # The Hindi question alone takes "wrong number" for a stop, which would block them for good.
        in_hindi = answers["reply"]["probabilities"].get("wrong_person", 0) < REPLY
    if max(answers["stop"]["noul"], answers["stop_in_hindi"]["noul"] if in_hindi else 0) >= needs:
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


def overlap_questions(language: Language) -> dict:
    """For words said while the companion is talking."""
    return _safety(language) | _listening(EXAMPLES[language])


def is_only_listening(
    answers: Mapping[str, Mapping] | None, language: Language, said: str = ""
) -> bool:
    """False whenever we aren't sure, so the companion stops and listens."""
    if answers is None or read(State.CHECKING_ME, answers, language, said) is not None:
        return False
    return answers["listening"]["noul"] >= LISTENING
