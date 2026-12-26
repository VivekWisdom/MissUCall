"""Turn a finished conversation into a recap. The transcript lives only in memory, and only here."""

import asyncio
import json
import logging
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..core import recap
from ..core.language import Language
from ..core.recap import Kind, Note, Recap
from ..core.words import CALL_WORDS
from . import prism

logger = logging.getLogger("missucall.recap")

MODEL = "sarvam-105b"
CHECK_SECONDS = 5  # nobody is waiting on the line, so Prism gets longer than during a call
MAX_NOTES = 8
QUESTION_TRIES = 3
AGAIN_AFTER = 5  # seconds, before the second and last try at a whole recap
NOTE_TRIES = 3  # 105B sometimes returns no notes for a chat that plainly has some


class RecapError(Exception):
    pass


@dataclass(frozen=True)
class Turn:
    by_person: bool
    text: str


@dataclass(frozen=True)
class Talk:
    user: str
    person: str
    turns: Sequence[Turn]
    now: datetime  # their local time
    language: Language
    known: Sequence[str] = ()  # notes from earlier calls
    mood: bool = True  # whether the user may get a mood note
    rang: bool = False  # they rang the user, so call back today unless they gave a time

    @property
    def said(self) -> list[str]:
        return [turn.text for turn in self.turns if turn.by_person]

    def written(self) -> str:
        companion = CALL_WORDS[self.language].companion
        return "\n".join(
            f"{self.person if turn.by_person else companion}: {turn.text}" for turn in self.turns
        )


def fields_of(**properties) -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(properties),
        "properties": properties,
    }


_MAYBE_NUMBER = {"type": ["integer", "null"]}
_CALL_BACK = fields_of(days_from_now=_MAYBE_NUMBER, hour=_MAYBE_NUMBER)
_NOTES = fields_of(
    private_subjects={"type": "array", "items": {"type": "string"}},
    avoid={"type": "array", "items": {"type": "string"}},
    notes={
        "type": "array",
        "items": fields_of(
            kind={"type": "string", "enum": [kind for kind in Kind if kind is not Kind.AVOID]},
            text={"type": "string"},
            private={"type": "boolean"},
        ),
    },
    call_back=_CALL_BACK,
)

_LOOK = fields_of(private={"type": "boolean"})
_LOOK_PROMPT = """Someone told a friend a few things, and asked to keep some of them private. You \
get what they asked to keep private, and one note about them. Decide whether the note gives away \
any of it.
private: true if the note is about one of the private things, mentions it, or would let the reader \
guess it. True if they asked to keep everything private. False if the note is only about \
something else."""


def _call_back_rule(language: Language) -> str:
    return f"""call_back: when they said a phone call would suit them. `hour` is 0 to 23: \
evening is 18, night is 19, morning is 10, afternoon is 14, unless they gave a time. \
{CALL_WORDS[language].notes.hours} Both are null unless they named a day or an hour for a call."""


async def _write(sarvam: AsyncSarvamAI, system: str, text: str, schema: dict | None = None) -> dict:
    """Ask 105B for JSON, or for text without a schema. Two tries, because a rate limit usually clears in seconds."""
    for wait in (3, 0):
        try:
            response = await sarvam.chat.completions(
                model=MODEL,
                reasoning_effort=None,  # off: with it on, some replies were not JSON
                temperature=0.2,
                max_tokens=2000,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": text}],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "answer", "strict": True, "schema": schema},
                }
                if schema
                else {"type": "text"},
            )
            answer = response.choices[0].message.content or ""
            return json.loads(answer) if schema else {"text": answer.strip()}
        except (ApiError, httpx.HTTPError, ValueError) as error:
            logger.warning("105B failed (%s)", type(error).__name__)
            await asyncio.sleep(wait)
    raise RecapError


def _notes_prompt(talk: Talk) -> str:
    known = "\n".join(f"- {note}" for note in talk.known) or "- nothing"
    words = CALL_WORDS[talk.language]
    companion, speech = words.companion, words.notes
    return f"""{talk.person} had a phone chat with {companion}, an AI companion. Write notes \
for {talk.user}, who is close to {talk.person} and wasn't on the call. \
Now it is {talk.now:%A %d %B %Y, %H:%M}.

private_subjects: what they asked to keep to themselves, or not to tell {talk.user} or anyone, \
in a few English words each, such as "the trouble at work". Look at the whole chat, and at their \
answer when {companion} asks what may be shared. Empty if they asked for nothing like that.

avoid: people they said they don't know, and subjects they said they don't want to talk about, \
each as a short sentence such as "Doesn't know anyone called Verma." Empty if there are none. Don't \
repeat these in the notes.

notes: at most {MAX_NOTES}, the most personal first.
- Only what {talk.person} said, never what {companion} said. Never guess or add.
- One short sentence each, {speech.translate}. One \
subject per note, and no subject twice.
- Start with the verb, and leave out {talk.person}, he, she and they: "Went to the temple this \
morning." Write other names in Latin letters.
- If they said how they feel or why, put it in the note: "Not sleeping well, and misses the \
children."
- Keep "tomorrow" and "next week" as they said them, never a date.{speech.days}
- Skip greetings, "today was fine", the weather, talk about {companion} or this call, when to \
call, and their answer about what may be shared.
- Skip anything already known, unless it has changed:
{known}

kind: "message" for something to pass on to {talk.user}. "plan" for something coming up. "story" \
for something that happened. "fact" for anything else about their life.
private: true if the note is about one of the private_subjects, or hints at one.
{_call_back_rule(talk.language)}"""


async def _notes(sarvam: AsyncSarvamAI, talk: Talk) -> dict:
    for _ in range(NOTE_TRIES):
        found = await _write(sarvam, _notes_prompt(talk), talk.written(), _NOTES)
        found["notes"] = [
            note | {"text": note["text"].strip()} for note in found["notes"] if note["text"].strip()
        ][:MAX_NOTES]
        found["notes"] += [
            {"kind": Kind.AVOID, "text": text.strip(), "private": False}
            for text in found["avoid"][:MAX_NOTES]
            if text.strip()
        ]
        if found["notes"] or not recap.said_enough(talk.said):
            break
    return found


async def _look_again(
    sarvam: AsyncSarvamAI, subjects: Sequence[str], raw: Sequence[dict]
) -> Sequence[dict]:
    """With the chat in view, 105B also marks harmless news said right beside a secret. So it looks
    at each marked note again, by itself. Prism still checks them all afterwards."""
    if not subjects:
        return raw
    named = "\n".join(f"- {subject}" for subject in subjects)

    async def look(note: dict) -> dict:
        if not note["private"]:
            return note
        text = f"Private:\n{named}\n\nNote:\n{note['text']}"
        try:
            return note | await _write(sarvam, _LOOK_PROMPT, text, _LOOK)
        except RecapError:
            return note

    return await asyncio.gather(*map(look, raw))


async def _check(
    sarvam: AsyncSarvamAI,
    talk: Talk,
    subjects: Sequence[str],
    raw: Sequence[dict],
    careful: bool,
) -> tuple[Note, ...]:
    """The notes that may be shared, after a second model has checked every one."""
    if not raw:
        return ()
    notes = {f"note_{n}": note["text"] for n, note in enumerate(raw, 1)}

    async def ask(questions: dict, **state: str) -> dict:
        return await prism.ask_safely(CHECK_SECONDS, sarvam, questions, state | notes) or {}

    async def nothing() -> dict:
        return {}

    private, said, repeats, feelings = await asyncio.gather(
        ask(recap.private_questions(len(raw)), private_subjects="; ".join(subjects))
        if subjects
        else nothing(),
        ask(
            recap.said_questions(len(raw)) | (recap.keep_questions(len(raw)) if careful else {}),
            conversation=talk.written(),
        ),
        ask(recap.repeat_questions(len(raw)), known="\n".join(f"- {old}" for old in talk.known))
        if talk.known
        else nothing(),
        ask(recap.feeling_questions(len(raw)) | recap.avoid_questions(len(raw))),
    )
    return tuple(
        Note(
            Kind.AVOID if recap.is_avoid(feelings.get(f"avoid_{key}")) else Kind(note["kind"]),
            note["text"],
            recap.feeling(feelings.get(key)),
        )
        for key, note in zip(notes, raw, strict=True)
        if recap.may_share(note["private"], subjects, private.get(key))
        and not (careful and recap.asked_to_keep(said.get(f"keep_{key}")))
        and recap.is_true(said.get(key))
        and not recap.is_old(note["text"], talk.known, repeats.get(key))
    )


async def _question(sarvam: AsyncSarvamAI, talk: Talk, shared: Sequence[Note]) -> str | None:
    """Sees only the notes the user may see."""
    notes = "\n".join(
        f"- {'Coming up: ' if note.kind is Kind.PLAN else ''}{note.text}"
        for note in shared
        if note.kind is not Kind.AVOID
    )
    if not notes:
        return None
    system = (
        "You help someone keep in touch with a person they care about. You get notes about that "
        "person's life, and reply with the one thing worth asking about on the next phone call."
    )
    text = f"""Notes:
{notes}

Reply with one short English instruction that starts with the word Ask, for example: Ask how the \
wedding went. For something coming up, ask about getting ready for it. Pick the person, plan or \
feeling that matters most to them. Keep it warm and light: never ask what caused a worry or an \
illness. Don't use he, she or they. Don't give advice."""
    for _ in range(QUESTION_TRIES):
        try:
            question = (await _write(sarvam, system, text))["text"]
        except RecapError:
            break  # the rest of the recap is still worth having
        if not recap.is_question(question):
            continue
        state = {"notes": notes, "question": question}
        found = await prism.ask_safely(CHECK_SECONDS, sarvam, recap.GROUNDED_QUESTION, state)
        if found and recap.is_true(found["grounded"]):
            return question
    return None


async def write(sarvam: AsyncSarvamAI, talk: Talk) -> Recap:
    """Tries once more if it breaks off, whatever the reason: what was said is gone afterwards."""
    for wait in (AGAIN_AFTER, 0):
        try:
            return await _write_once(sarvam, talk)
        except Exception as error:  # noqa: BLE001  its text could repeat what was said
            logger.warning("the recap broke off (%s)", type(error).__name__)
        await asyncio.sleep(wait)
    raise RecapError


async def _write_once(sarvam: AsyncSarvamAI, talk: Talk) -> Recap:
    started = time.perf_counter()
    chat = {"conversation": talk.written()}
    found, answers = await asyncio.gather(
        _notes(sarvam, talk),
        prism.ask_safely(CHECK_SECONDS, sarvam, recap.CHAT_QUESTIONS, chat),
    )
    raw = found["notes"]
    careful = not recap.asked_for_nothing_private(answers)
    if not careful:
        raw = [note | {"private": False} for note in raw]
        subjects = []
    else:
        # A note flagged private also names a subject, for checking the others against.
        subjects = [subject for subject in found["private_subjects"] if subject.strip()]
        raw = await _look_again(sarvam, subjects, raw)
        subjects += [note["text"] for note in raw if note["private"]]
    unclear = recap.nothing_is_safe(subjects, answers)
    shared = () if unclear else await _check(sarvam, talk, subjects, raw, careful)
    kept_private = unclear or bool(subjects)
    enough = recap.said_enough(talk.said)
    if not enough:  # from a word or two, 105B makes up news, times and questions
        shared = tuple(note for note in shared if note.kind is Kind.MESSAGE)
    mood = None
    if talk.mood:
        mood = recap.mood_note(answers if enough else None, shared, kept_private=kept_private)
    call_back = found["call_back"] if enough else {"days_from_now": None, "hour": None}
    suggested_at = recap.next_call(talk.now, call_back["days_from_now"], call_back["hour"])
    if talk.rang and call_back["days_from_now"] is None and call_back["hour"] is None:
        suggested_at = talk.now
    result = Recap(
        notes=shared,
        mood=mood,
        question=await _question(sarvam, talk, shared) if enough else None,
        suggested_at=suggested_at,
    )
    logger.info("recap written in %.1f s", time.perf_counter() - started)
    return result


async def when_to_call(
    sarvam: AsyncSarvamAI, said: str, now: datetime, language: Language
) -> datetime | None:
    """The time in a busy person's own words, such as "शाम को सात बजे". None if there isn't one."""
    system = f"""A busy person was asked when to call back. Now it is {now:%A %d %B %Y, %H:%M}.
{_call_back_rule(language)}"""
    try:
        found = (await _write(sarvam, system, said, fields_of(call_back=_CALL_BACK)))["call_back"]
    except RecapError:
        return None
    if found["days_from_now"] is None and found["hour"] is None:
        return None
    return recap.next_call(now, found["days_from_now"], found["hour"])
