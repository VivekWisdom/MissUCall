"""How a call opens. Every opening is a fixed line that says it is an AI, and asks one thing.

The clone copies the mood of the recording it was made from, so each style has its own voice.
Wording avoids gendered verbs, because we don't know anyone's gender.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from .language import Language


class Style(StrEnum):
    """In the order we try them when the chosen one has no voice."""

    WARM = "warm"
    NEUTRAL = "neutral"
    HAPPY = "happy"
    EXPRESSIVE = "expressive"
    SAD = "sad"


@dataclass(frozen=True)
class Voice:
    style: Style
    voice_id: str


@dataclass(frozen=True)
class Wording:
    """One language's openings."""

    # The disclosure is the same in every style, and comes before anything else but the greeting.
    disclosure: str
    in_their_voice: str  # carries on the disclosure's sentence
    full_stop: str
    question: str
    greeting: str
    greetings: Mapping[Style, str]  # where a style has its own
    feeling: Mapping[Style, str]


WORDING = {
    Language.HINDI: Wording(
        disclosure="यह {user} का AI असिस्टेंट है",
        in_their_voice=", जो उन्हीं की आवाज़ में बोल रहा है",
        full_stop="।",
        question="क्या आपके पास कुछ मिनट हैं?",
        greeting="नमस्ते {person}।",
        greetings={Style.HAPPY: "नमस्ते {person}!", Style.EXPRESSIVE: "अरे {person}, नमस्ते!"},
        feeling={
            Style.WARM: "{user} को आपकी याद आ रही थी।",
            Style.HAPPY: "{user} का आज आपसे बात करने का बड़ा मन है!",
            Style.EXPRESSIVE: "{user} को आपसे ढेर सारी बातें करनी हैं!",
            Style.SAD: "बस, {user} को आपकी बहुत याद आ रही है।",
        },
    ),
    Language.ENGLISH: Wording(
        disclosure="This is {user}'s AI assistant",
        in_their_voice=", speaking in {user}'s own voice",
        full_stop=".",
        question="Do you have a few minutes?",
        greeting="Hello {person}.",
        greetings={Style.HAPPY: "Hello {person}!", Style.EXPRESSIVE: "Oh hello, {person}!"},
        feeling={
            Style.WARM: "{user} has been missing you.",
            Style.HAPPY: "{user} would really love to talk to you today!",
            Style.EXPRESSIVE: "{user} has so many things to talk to you about!",
            Style.SAD: "It's just that {user} is missing you a lot.",
        },
    ),
    # The hyphen before "এর" lets it follow any name, whatever letter or script it ends in.
    Language.BENGALI: Wording(
        disclosure="এটা {user}-এর AI অ্যাসিস্ট্যান্ট",
        in_their_voice=", {user}-এর নিজের গলাতেই কথা বলছে",
        full_stop="।",
        question="আপনার হাতে কি কয়েক মিনিট সময় আছে?",
        greeting="নমস্কার {person}।",
        greetings={Style.HAPPY: "নমস্কার {person}!", Style.EXPRESSIVE: "আরে {person}, নমস্কার!"},
        feeling={
            Style.WARM: "{user}-এর আপনার কথা মনে পড়ছিল।",
            Style.HAPPY: "আজ আপনার সঙ্গে কথা বলতে {user}-এর খুব ইচ্ছে করছে!",
            Style.EXPRESSIVE: "আপনার সঙ্গে {user}-এর অনেক অনেক গল্প করার আছে!",
            Style.SAD: "আসলে, আপনার কথা {user}-এর খুব মনে পড়ছে।",
        },
    ),
}


def template(style: Style, language: Language, *, cloned: bool) -> str:
    """Without a cloned voice it must not claim to be theirs."""
    words = WORDING[language]
    disclosure = words.disclosure + (words.in_their_voice if cloned else "") + words.full_stop
    greeting = words.greetings.get(style, words.greeting)
    parts = [greeting, disclosure, words.feeling.get(style), words.question]
    return " ".join(filter(None, parts))


def pick_voice(voices: Sequence[Voice], wanted: Style) -> Voice | None:
    """The voice for this style, or the nearest one they have. The wording follows the voice."""
    order = [wanted, *Style]
    return min(voices, key=lambda voice: order.index(voice.style), default=None)
