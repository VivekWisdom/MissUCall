"""Made-up history for a new visitor's practice person, always labelled as a sample.

It lets someone see a recap, a trend and a memory before their first call. Nothing here is real.
"""

from dataclasses import dataclass

from .recap import Kind, Mood

RELATION = "mother"
LAST_TALKED_DAYS_AGO = 12


@dataclass(frozen=True)
class SampleChat:
    days_ago: int
    mood: Mood
    mood_reason: str
    question: str
    notes: tuple[tuple[Kind, str], ...]


CHATS = (
    SampleChat(
        9,
        Mood.BRIGHT,
        "The marigolds on the balcony have finally bloomed.",
        "Ask for a picture of the marigolds.",
        (
            (Kind.FACT, "The marigolds on the balcony have finally bloomed."),
            (
                Kind.STORY,
                "As a girl, shared one umbrella with sister Kamla all monsoon, walking to school.",
            ),
        ),
    ),
    SampleChat(
        5,
        Mood.OKAY,
        "Has been going for a short walk with a neighbour every evening.",
        "Ask how the evening walks are going.",
        (
            (Kind.FACT, "Goes for a short walk with a neighbour every evening."),
            (Kind.MESSAGE, "There is a jar of mango pickle put aside for you."),
        ),
    ),
    SampleChat(
        2,
        Mood.OKAY,
        "Is learning to make video calls on a new phone.",
        "Ask how the new phone is.",
        (
            (Kind.FACT, "Got a new phone and is learning to make video calls."),
            (Kind.PLAN, "Sister Kamla is coming to stay next week."),
        ),
    ),
)
