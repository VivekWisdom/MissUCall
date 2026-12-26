"""What has to be written for each language a call can be in. One file per language beside this."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from ..flow import Line


class Style(StrEnum):
    """In the order we try them when the chosen one has no voice."""

    WARM = "warm"
    NEUTRAL = "neutral"
    HAPPY = "happy"
    EXPRESSIVE = "expressive"
    SAD = "sad"


@dataclass(frozen=True)
class Opening:
    """How calls open. Wording avoids gendered verbs, because we don't know anyone's gender."""

    # The disclosure is the same in every style, and comes before anything else but the greeting.
    disclosure: str
    in_their_voice: str  # carries on the disclosure's sentence
    full_stop: str
    question: str
    greeting: str
    greetings: Mapping[Style, str]  # where a style has its own
    feeling: Mapping[Style, str]


@dataclass(frozen=True)
class Intro:
    """Says what the user will be told, before they say anything."""

    start: str
    tells: str
    tells_mood: str
    private: str
    question: str


@dataclass(frozen=True)
class Chat:
    """What the companion's instructions say about one language. The rules are the same in all."""

    language: str
    style: str
    address: str
    herself: str
    not_an_assistant: str  # her answer to someone hungry and making Maggi
    keeps_a_secret: str  # her answer about money trouble, when a sister is visiting


@dataclass(frozen=True)
class Notes:
    """What the recap's prompts say about the language of the talk. Notes are always in English."""

    translate: str
    days: str  # words that are easy to get wrong
    hours: str


@dataclass(frozen=True)
class Examples:
    """Words that help Prism."""

    breaking_off: str
    mood: str
    listening: str
    stop: str = ""  # Hindi needs none


@dataclass(frozen=True)
class CallWords:
    companion: str  # her name
    before_message: str  # said by her before a message in the user's cloned voice; never skipped
    opening: Opening
    lines: Mapping[Line, str]  # spoken by the companion, never in the cloned voice
    intro: Intro
    chat: Chat
    notes: Notes
    examples: Examples
