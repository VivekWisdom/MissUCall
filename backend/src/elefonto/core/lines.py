"""Fixed lines. No model writes, rewrites or skips these. Only names are filled in.

Wording avoids gendered verbs for the user, because we don't know their gender.
"""

from . import openings
from .flow import Line
from .language import Language
from .openings import Style
from .words import CALL_WORDS

WHILE_TRANSLATING = (
    Line.TRANSLATING,
    Line.EMERGENCY_TOGETHER,
    Line.STOPS_TRANSLATING,
    Line.SAY_AGAIN,
)

FOR_MESSAGES = (Line.CANT_ANSWER, Line.LEAVE_MESSAGE)


def clean_name(value: str) -> str:
    """Names are data. Keep them to one short line so they can't change the script."""
    cleaned = " ".join(value.split())
    if not cleaned or len(cleaned) > 40 or any(c in cleaned for c in "।.!?<>[]{}"):
        raise ValueError("a name must be 1 to 40 characters with no sentence punctuation")
    return cleaned


def opening(
    user: str, person: str, language: Language, style: Style = Style.WARM, *, cloned: bool
) -> str:
    text = openings.template(style, language, cloned=cloned)
    return text.format(user=clean_name(user), person=clean_name(person))


def companion_lines(
    user: str, language: Language, *, tell_mood: bool = True, returning: bool = False
) -> dict[Line, str]:
    """Every fixed line except the opening.

    `tell_mood` adds that the user gets a mood note. When she is `returning`, she asks about
    something from an earlier call instead of the usual first question.
    """
    values = {"user": clean_name(user), "name": CALL_WORDS[language].companion}
    words = CALL_WORDS[language].intro
    intro = [words.start, words.tells_mood if tell_mood else words.tells, words.private]
    if not returning:
        intro.append(words.question)
    texts = {**CALL_WORDS[language].lines, Line.COMPANION_INTRO: " ".join(intro)}
    for line in (*WHILE_TRANSLATING, *FOR_MESSAGES):
        del texts[line]
    return {line: text.format(**values) for line, text in texts.items()}


def message_lines(user: str, language: Language) -> dict[Line, str]:
    """For someone who rang the user and got no answer. The AI says first what it is."""
    words = CALL_WORDS[language]
    opening = " ".join(
        [
            words.lines[Line.CANT_ANSWER],
            words.intro.tells,
            words.intro.private,
            words.lines[Line.LEAVE_MESSAGE],
        ]
    ).format(user=clean_name(user), name=words.companion)
    usual = companion_lines(user, language)
    needed = (
        Line.STOP_CONFIRMED,
        Line.EMERGENCY,
        Line.TECHNICAL,
        Line.GOODBYE,
        Line.STILL_THERE,
        Line.ASK_SHARE,
        Line.ASK_SHARE_AGAIN,
        Line.SHARE_NOTED,
        Line.KEPT,
        Line.CANT_COME,
    )
    return {Line.OPENING: opening} | {line: usual[line] for line in needed}


def interpreter_lines(user: str, spoken: Language, theirs: Language) -> tuple[dict, dict]:
    """What the interpreter says to the called person, and to the user in their own language."""

    def of(language: Language, *wanted: Line) -> dict[Line, str]:
        words = CALL_WORDS[language]
        values = {"user": clean_name(user), "name": words.companion}
        return {line: words.lines[line].format(**values) for line in wanted}

    to_them = of(spoken, Line.HANDOVER, *WHILE_TRANSLATING, Line.STOP_CONFIRMED)
    to_them[Line.TRANSLATING] = f"{to_them.pop(Line.HANDOVER)} {to_them[Line.TRANSLATING]}"
    return to_them, of(theirs, Line.TRANSLATING, Line.STOPS_TRANSLATING, Line.SAY_AGAIN)
