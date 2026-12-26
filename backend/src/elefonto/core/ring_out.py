"""The AI ringing an ordinary phone, when the user presses for it. No network here.

India's rules count this as an automated call, so it stays off until the phone company knows about
it: see docs/phone-line.md.
"""

from dataclasses import replace
from datetime import date, datetime
from enum import StrEnum
from zoneinfo import ZoneInfo

from .incoming import first_name
from .language import Language, in_language
from .rules import Person, Refusal, why_not_call
from .words import CALL_WORDS


class NoRing(StrEnum):
    """Reasons that only this kind of call has."""

    ADULTS_ONLY = "adults_only"
    OTHER_LANGUAGE = "other_language"
    NO_NUMBER = "no_number"  # the user must save it first, so that a wrong one is noticed


# Said by the agent as its first words. It starts with what it is, says that the call is recorded, and
# names nobody but the user, because anyone may pick up. No model writes it.
# The agent at Sarvam says the same name for the rest of the call (voice-agents/ring-out.md), so when the
# name changes, that agent has to change too.
OPENING = {
    Language.HINDI: (
        "नमस्ते! मैं {ai} हूँ, एक AI। यह फ़ोन {user} की तरफ़ से है। यह कॉल रिकॉर्ड होगी, और सार {user} को "
        "मिलेगा। {user} को आपसे बात करनी है। आपके लिए कब ठीक रहेगा? आगे ऐसे फ़ोन न चाहिए हों, तो बस "
        "बता दीजिए।"
    ),
    Language.ENGLISH: (
        "Hello! I'm {ai}, an AI, calling for {user}. This call is recorded, and {user} gets a "
        "summary. {user} would like to talk to you. When would suit you? If you don't want calls "
        "like this, just say so."
    ),
}


def opening(user: str, language: Language) -> str:
    return OPENING[language].format(
        ai=CALL_WORDS[language].companion, user=first_name(in_language(user, language))
    )


def why_not_ring(person: Person, now: datetime) -> Refusal | NoRing | None:
    """`why_not_call` comes first and always counts, also for the practice person: a real phone would
    ring. So without their recorded yes, after a stop or outside 9 to 8, there is no call."""
    if reason := why_not_call(replace(person, is_practice=False), now):
        return reason
    if not person.may_chat:
        return NoRing.ADULTS_ONLY
    if person.language not in OPENING:
        return NoRing.OTHER_LANGUAGE
    return None if person.phone_ending else NoRing.NO_NUMBER


def day_of(person: Person, now: datetime) -> date:
    return now.astimezone(ZoneInfo(person.timezone)).date()
