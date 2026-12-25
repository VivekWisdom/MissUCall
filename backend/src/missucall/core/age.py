"""How a call adapts to someone's age. No network here.

A group and not a birthday, so that we keep less about a person. Age is only where we start:
whether to speak slower and wait longer is saved for each person, and the user can change both.
"""

from dataclasses import dataclass
from enum import StrEnum


class AgeGroup(StrEnum):
    UNDER_13 = "under_13"
    TEEN = "13_17"
    YOUNG = "18_39"
    MIDDLE = "40_59"
    OLDER = "60_74"
    OLDEST = "75_plus"


MINORS = {AgeGroup.UNDER_13, AgeGroup.TEEN}
# Speaking slower and waiting longer start switched on for these. The web app has the same list.
STARTS_SLOW = {AgeGroup.OLDEST}


def is_adult(group: AgeGroup) -> bool:
    return group not in MINORS


USUAL_PACE, SLOWER_PACE = 1.0, 0.85


def pace(speak_slower: bool) -> float:
    return SLOWER_PACE if speak_slower else USUAL_PACE


@dataclass(frozen=True)
class Waits:
    # Silence that ends a turn. Saaras waits 1000 ms by default, which was over half the delay the
    # caller heard. Lower is faster still, but cuts off people who pause mid-sentence.
    end_of_turn_ms: int
    mid_sentence: float  # extra seconds when they pause in the middle of a sentence
    silence: float  # seconds before asking if they are still there


USUAL_WAITS = Waits(end_of_turn_ms=500, mid_sentence=1.2, silence=9)
LONGER_WAITS = Waits(end_of_turn_ms=900, mid_sentence=2.5, silence=14)


def waits(wait_longer: bool) -> Waits:
    return LONGER_WAITS if wait_longer else USUAL_WAITS


@dataclass(frozen=True)
class Manner:
    """Put into the companion's instructions, which are in English for every language."""

    speaking: str
    subjects: str  # only for when there is nothing of theirs to go back to


# Nobody under 18 is here: the companion never chats with them.
MANNER = {
    AgeGroup.YOUNG: Manner(
        "Be relaxed and light, like a friendly acquaintance. Still polite, never stiff or formal.",
        "their friends, work or studies, films, music, food or plans for the weekend",
    ),
    AgeGroup.MIDDLE: Manner(
        "Be friendly and natural. They may have a lot to do, so keep it light and don't dwell.",
        "their work, home, family, food, or something they are looking forward to",
    ),
    AgeGroup.OLDER: Manner(
        "Be warm, respectful and unhurried.",
        "their day's routine, friends and neighbours, family, food, festivals or what they enjoy",
    ),
    AgeGroup.OLDEST: Manner(
        "Be very respectful and patient. Use the shortest, plainest sentences, with one idea in "
        "each. Avoid English words when they have an everyday word for it. Talk to them as a "
        "capable adult, never as if to a child.",
        "stories from when they were young, their routine, old friends, family, food or festivals",
    ),
}
