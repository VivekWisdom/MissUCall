"""What goes into a recap, and what never does. No network here.

Private notes are dropped first. The mood reason and the next question are built only from the
notes that are left, so they can't give a private one away.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from .hours import FIRST_HOUR, LAST_HOUR


class Mood(StrEnum):
    BRIGHT = "bright"
    OKAY = "okay"
    LOW = "low"
    NOT_SURE = "not_sure"


class Kind(StrEnum):
    STORY = "story"
    FACT = "fact"
    PLAN = "plan"
    MESSAGE = "message"
    AVOID = "avoid"  # only for the companion: who they don't know, what they won't discuss


@dataclass(frozen=True)
class Note:
    kind: Kind
    text: str
    feeling: Mood = Mood.OKAY  # the mood this one note shows


@dataclass(frozen=True)
class MoodNote:
    level: Mood
    reason: str
    probability: float | None = None


@dataclass(frozen=True)
class Recap:
    notes: tuple[Note, ...] = ()
    mood: MoodNote | None = None  # None when it's turned off, or everything was kept private
    question: str | None = None
    suggested_at: datetime | None = None


# Thresholds. When unsure, a note stays private, a note is dropped, and a mood isn't guessed.
KEEP = 0.5  # asked to keep this one private? In tests, secrets scored 0.64 or more
PRIVATE = 0.05  # low: in tests, notes about something else scored 0.03 or less
ASKED_PRIVACY = 0.6
NO_PRIVACY = 0.3  # below this, they plainly asked for nothing to be kept private
REPEATS = 0.5  # a note that only says what was already known
SAID = 0.5
MOOD = 0.5
FEELING = 0.85
AVOID = 0.6
MIN_WORDS = 12

TELL_YOU_THEMSELVES = "They'd like to tell you themselves."
SAID_TOO_LITTLE = "They didn't say enough to tell."
IN_THE_NOTES = "It comes through in what they shared."


class FixedReason(StrEnum):
    """A mood reason we wrote ourselves, named so that the screens can translate it."""

    THEIRS_TO_TELL = "theirs_to_tell"
    TOO_LITTLE = "too_little"
    IN_THE_NOTES = "in_the_notes"


_FIXED = {
    TELL_YOU_THEMSELVES: FixedReason.THEIRS_TO_TELL,
    SAID_TOO_LITTLE: FixedReason.TOO_LITTLE,
    IN_THE_NOTES: FixedReason.IN_THE_NOTES,
}


def fixed_reason(text: str | None) -> FixedReason | None:
    """None for a reason taken from their notes."""
    return _FIXED.get(text)


_DIAGNOSIS = re.compile(
    r"depress|anxiet|disorder|bipolar|dementia|\bmental|diagnos|suicid|clinical|अवसाद|डिप्रेशन"
    # The same in the languages a recap is translated into.
    r"|मानसिक|नैराश्य|ডিপ্রেশন|বিষণ্ন|অবসাদ|মানসিক|டிப்ரஷன்|டிப்ரெஷன்|மனச்சோர்வு|மனஅழுத்த"
    r"|డిప్రెషన్|మానసిక|కుంగుబాటు|ಡಿಪ್ರೆಶನ್|ಖಿನ್ನತೆ|ಮಾನಸಿಕ|ഡിപ്രഷൻ|വിഷാദ|മാനസിക"
    r"|ડિપ્રેશન|હતાશા|માનસિક|ਡਿਪਰੈਸ਼ਨ|ਡਿਪ੍ਰੈਸ਼ਨ|ਮਾਨਸਿਕ|ଡିପ୍ରେସନ|ଅବସାଦ|ମାନସିକ",
    re.IGNORECASE,
)

# Yes/no definitions go in `instructions`: Prism ignores `criteria` for them.


def _per_note(count: int, question: dict) -> dict:
    """The same question about each note, so that one request covers them all."""
    return {
        f"note_{n}": question | {"instructions": question["instructions"].format(note=f"note_{n}")}
        for n in range(1, count + 1)
    }


def private_questions(count: int) -> dict:
    """Asked without the conversation. With it in view, Prism called safe notes private too."""
    instructions = (
        "The person asked to keep something private: see private_subjects. Does {note} reveal it, "
        "or hint at it, even partly? No if {note} is about something else."
    )
    return _per_note(count, {"type": "noul", "instructions": instructions})


def keep_questions(count: int) -> dict:
    """Asked with the conversation, so it also finds a secret that 105B didn't list."""
    instructions = (
        "Did the person ask to keep what {note} says private, or not to pass it on? Yes also if "
        "they asked it about everything they had told. No if they asked it only about something "
        "else, even if they said that right before or after what {note} says."
    )
    asked = _per_note(count, {"type": "noul", "instructions": instructions})
    return {f"keep_{key}": question for key, question in asked.items()}


def said_questions(count: int) -> dict:
    instructions = (
        "Is {note} true to what the person said in the conversation? No if the assistant said it, "
        "if nobody said it, or if {note} mixes up who did what."
    )
    return _per_note(count, {"type": "noul", "instructions": instructions})


def repeat_questions(count: int) -> dict:
    instructions = (
        "`known` lists what was already known before this conversation. Does {note} only repeat "
        "something in `known`, with nothing new? Yes if it says the same in other words. "
        "No if it is a change, an update or a new detail."
    )
    return _per_note(count, {"type": "noul", "instructions": instructions})


def feeling_questions(count: int) -> dict:
    question = {
        "type": "choice",
        "instructions": "Look only at {note}. How does the person feel about what it describes?",
        "criteria": {
            "bright": "Happy, proud, excited or looking forward to it",
            "low": "Sad, lonely, tired, worried, unwell or missing someone",
            "okay": "Neither. It is ordinary news",
        },
    }
    return _per_note(count, question)


def avoid_questions(count: int) -> dict:
    instructions = (
        "Is {note} only about someone the person doesn't know, or a subject the person doesn't "
        "want to talk about?"
    )
    asked = _per_note(count, {"type": "noul", "instructions": instructions})
    return {f"avoid_{key}": question for key, question in asked.items()}


def is_avoid(answer: Mapping | None) -> bool:
    return answer is not None and answer["noul"] >= AVOID


GROUNDED_QUESTION = {
    "grounded": {
        "type": "noul",
        "instructions": "Does the question ask only about people, events and things that are in the "
        "notes? No if it mentions anything the notes don't, or treats a future plan as if it had "
        "already happened.",
    },
}
CHAT_QUESTIONS = {
    "asked_privacy": {
        "type": "noul",
        "instructions": "Did the person ask the assistant to keep anything private, or not to tell "
        "someone something? Yes even if they asked it about only one small thing.",
    },
    "mood": {
        "type": "choice",
        "instructions": "Judging only by what the person said about their life, "
        "what mood do their words show over the whole conversation?",
        "criteria": {
            "bright": "Mostly happy, excited, proud or looking forward to something",
            "okay": "Ordinary and settled, or a mix of good and bad",
            "low": "Mostly sad, lonely, tired, worried or missing someone",
            "not_sure": "Their words say little about how they are",
        },
    },
}


def nothing_is_safe(subjects: Sequence[str], answers: Mapping[str, Mapping] | None) -> bool:
    """True when they asked for privacy but we can't tell about what, or the check failed."""
    if answers is None:
        return True
    return answers["asked_privacy"]["noul"] >= ASKED_PRIVACY and not subjects


def asked_for_nothing_private(answers: Mapping[str, Mapping] | None) -> bool:
    return answers is not None and answers["asked_privacy"]["noul"] < NO_PRIVACY


def may_share(flagged_private: bool, subjects: Sequence[str], answer: Mapping | None) -> bool:
    """Both models have to agree. A failed check keeps the note out."""
    if flagged_private:
        return False
    return not subjects or (answer is not None and answer["noul"] < PRIVATE)


def asked_to_keep(answer: Mapping | None) -> bool:
    """A failed check counts as yes."""
    return answer is None or answer["noul"] >= KEEP


def is_true(answer: Mapping | None) -> bool:
    return answer is not None and answer["noul"] >= SAID


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


def is_old(text: str, known: Sequence[str], answer: Mapping | None = None) -> bool:
    """The AI brings up earlier chats, so old news can look as if it was said again today."""
    if any(_words(text) == _words(old) for old in known):
        return True
    return answer is not None and answer["noul"] >= REPEATS


def feeling(answer: Mapping | None) -> Mood:
    if answer is None or answer["probabilities"][answer["choice"]] < FEELING:
        return Mood.OKAY
    return Mood(answer["choice"])


def said_enough(turns: Sequence[str]) -> bool:
    return sum(len(turn.split()) for turn in turns) >= MIN_WORDS


def mood_note(
    answers: Mapping[str, Mapping] | None, shared: Sequence[Note], *, kept_private: bool
) -> MoodNote:
    """The level with its reason. `None` answers mean too little was said, or the check failed."""
    not_sure = MoodNote(Mood.NOT_SURE, SAID_TOO_LITTLE)
    if answers is None:
        return not_sure
    found = answers["mood"]
    level, probability = Mood(found["choice"]), found["probabilities"][found["choice"]]
    if level is Mood.NOT_SURE or probability < MOOD:
        return not_sure
    told = [note for note in shared if note.kind is not Kind.AVOID]
    matching = [note.text for note in told if note.feeling is level]
    if not matching and level is not Mood.LOW:
        matching = [note.text for note in told]  # ordinary news is reason enough for these
    reasons = [text for text in matching if is_plain(text)]
    if reasons:
        reason = " ".join(reasons[:2])
    elif matching:
        reason = IN_THE_NOTES  # never repeat a word that sounds like a diagnosis
    elif kept_private:
        reason = TELL_YOU_THEMSELVES
    else:
        return not_sure  # never show a mood without a reason
    return MoodNote(level, reason, probability)


def is_plain(text: str) -> bool:
    """False for words that sound like a diagnosis."""
    return not _DIAGNOSIS.search(text)


def is_question(text: str) -> bool:
    """One plain "Ask ..." line. Models sometimes explain themselves instead."""
    return bool(re.fullmatch(r"Ask\b[^\n]{5,140}", text)) and is_plain(text)


def next_call(now: datetime, days: int | None, hour: int | None) -> datetime:
    """When to call next, inside calling hours. `now` is their local time.

    Uses what they said. Otherwise the same time tomorrow, because they were free then today.
    """
    if days is not None and not 0 <= days <= 30:
        days = None
    if hour is not None and not 0 <= hour <= 23:
        hour = None
    if days is None:
        days = 0 if hour is not None else 1
    hour = min(max(now.hour if hour is None else hour, FIRST_HOUR), LAST_HOUR - 1)
    when = (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)
    return when if when > now else when + timedelta(days=1)


def trend(moods: Sequence[Mood]) -> list[Mood]:
    """Their recent moods, oldest first, once there are three to compare. Newest first in."""
    known = [mood for mood in moods if mood is not Mood.NOT_SURE]
    return known[:5][::-1] if len(known) >= 3 else []


def should_call_today(moods: Sequence[Mood]) -> bool:
    """Two low calls in a row. Newest first."""
    return len(moods) >= 2 and all(mood is Mood.LOW for mood in moods[:2])
