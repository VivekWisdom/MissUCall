"""How a call opens. Every opening is a fixed line that says it is an AI, and asks one thing.

The clone copies the mood of the recording it was made from, so each style has its own voice.
Wording avoids gendered verbs, because we don't know anyone's gender.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum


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


# The disclosure is the same in every style, and comes before anything else but the greeting.
_DISCLOSURE = "यह {user} का AI असिस्टेंट है"
_IN_THEIR_VOICE = ", जो उन्हीं की आवाज़ में बोल रहा है"
_QUESTION = "क्या आपके पास कुछ मिनट हैं?"

_GREETING = {Style.HAPPY: "नमस्ते {person}!", Style.EXPRESSIVE: "अरे {person}, नमस्ते!"}
_FEELING = {
    Style.WARM: "{user} को आपकी याद आ रही थी।",
    Style.HAPPY: "{user} का आज आपसे बात करने का बड़ा मन है!",
    Style.EXPRESSIVE: "{user} को आपसे ढेर सारी बातें करनी हैं!",
    Style.SAD: "बस, {user} को आपकी बहुत याद आ रही है।",
}


def template(style: Style, *, cloned: bool) -> str:
    """Without a cloned voice it must not claim to be theirs."""
    disclosure = _DISCLOSURE + (_IN_THEIR_VOICE if cloned else "") + "।"
    parts = [_GREETING.get(style, "नमस्ते {person}।"), disclosure, _FEELING.get(style), _QUESTION]
    return " ".join(filter(None, parts))


def pick_voice(voices: Sequence[Voice], wanted: Style) -> Voice | None:
    """The voice for this style, or the nearest one they have. The wording follows the voice."""
    order = [wanted, *Style]
    return min(voices, key=lambda voice: order.index(voice.style), default=None)
