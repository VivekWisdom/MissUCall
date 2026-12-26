"""Put what the user reads after a call into their language. Prism checks each line.

105B translates the notes: it takes half a second for a whole recap, and it knows from "mother"
how to write a verb whose subject the notes leave out. What the person said themselves goes to
Sarvam's translation model, because 105B got times wrong ("at 7" became "between 7 and 10").
"""

import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Iterable, Sequence

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..core import interpreter, numbers, translation
from ..core.language import Language
from ..core.rules import Person
from . import prism
from .recap import MODEL, fields_of

logger = logging.getLogger("missucall.translate")

TRANSLATOR = "sarvam-translate:v1"
SECONDS = 6  # the user is waiting for the page
CHECK_SECONDS = 3
LIVE_SECONDS = 1.5  # for each of the two models, while two people wait
LIVE_CHECK_SECONDS = 0.6  # Prism usually needs a tenth of that
TEMPERATURES = (0.2, 0.7)  # the second try has to come up with something else


def _prompt(language: Language, person: str, relation: str) -> str:
    name = language.name.capitalize()
    rules = [
        (
            f"Translate short lines for someone who keeps in touch with {person}, their {relation}. "
            f"Write simple spoken {name}, the way a family member would."
        ),
        f"- Nearly every line is about {person} but leaves the name out. Leave it out too.",
        (
            '- "you" is the reader. A line that starts with "Ask" tells the reader what to ask '
            f"{person}: keep it a short, polite instruction to the reader."
        ),
        "- Say exactly the same: nothing added, left out or explained.",
    ]
    if language in translation.WORDING:
        you, they = translation.WORDING[language]
        rules += [
            (
                f"- Never write a line as if {person} were speaking. For a verb about them, write "
                f"{they}. Use the respectful form that suits the reader's {relation}. If "
                f'"{relation}" doesn\'t show whether they are a man or a woman, choose words that '
                "don't show it either."
            ),
            f"- Call the reader {you}.",
            (
                f"- Use {name} letters for everything, also for names and for English words that "
                "people use every day, such as phone."
            ),
        ]
    return "\n".join(rules)


async def _write(
    sarvam: AsyncSarvamAI,
    language: Language,
    person: str,
    relation: str,
    lines: Sequence[str],
    temperature: float,
) -> list[str]:
    keys = [f"line_{n}" for n in range(1, len(lines) + 1)]
    response = await sarvam.chat.completions(
        model=MODEL,
        reasoning_effort=None,
        temperature=temperature,
        max_tokens=2000,
        messages=[
            {"role": "system", "content": _prompt(language, person, relation)},
            {"role": "user", "content": json.dumps(dict(zip(keys, lines, strict=True)))},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "lines",
                "strict": True,
                "schema": fields_of(**{key: {"type": "string"} for key in keys}),
            },
        },
    )
    answer = json.loads(response.choices[0].message.content or "")
    return [answer[key].strip() for key in keys]


async def _batch(
    sarvam: AsyncSarvamAI, language: Language, person: str, relation: str, lines: Sequence[str]
) -> dict[str, str]:
    done: dict[str, str] = {}
    for temperature in TEMPERATURES:
        left = [line for line in lines if line not in done]
        if not left:
            break
        try:
            written = await _write(sarvam, language, person, relation, left, temperature)
        except (ApiError, httpx.HTTPError, ValueError, KeyError) as error:
            logger.warning("translation failed (%s)", type(error).__name__)
            continue
        state: dict[str, str] = {}
        for n, (line, text) in enumerate(zip(left, written, strict=True), 1):
            state |= {f"original_{n}": line, f"translated_{n}": text}
        questions = translation.same_questions(len(left))
        answers = await prism.ask_safely(CHECK_SECONDS, sarvam, questions, state) or {}
        done |= {
            line: text
            for n, (line, text) in enumerate(zip(left, written, strict=True), 1)
            if translation.is_good(line, text, language, answers.get(f"line_{n}"))
        }
    return done


async def _said(
    sarvam: AsyncSarvamAI, language: Language, spoken: Language, line: str
) -> dict[str, str]:
    try:
        response = await sarvam.text.translate(
            input=numbers.in_digits(line, spoken),
            source_language_code=f"{spoken}-IN",
            target_language_code=f"{language}-IN",
            model=TRANSLATOR,
        )
    except (ApiError, httpx.HTTPError) as error:
        logger.warning("translation failed (%s)", type(error).__name__)
        return {}
    text = numbers.without_added_part(line, response.translated_text.strip(), spoken, language)
    state = {"original_1": line, "translated_1": text}
    answers = await prism.ask_safely(CHECK_SECONDS, sarvam, translation.same_questions(1), state)
    answer = (answers or {}).get("line_1")
    good = translation.is_good(line, text, language, answer, own_words=True)
    return {line: text} if good and numbers.survive(line, text, spoken, language) else {}


async def into(
    sarvam: AsyncSarvamAI,
    language: Language,
    person: Person,
    lines: Iterable[str],
    said: Iterable[str] = (),
) -> dict[str, str]:
    """Each line with its translation. A line that failed a check, or took too long, is missing."""
    started = time.perf_counter()
    batches, said = translation.in_batches(lines), list(said)

    async def one(work: Awaitable[dict[str, str]]) -> dict[str, str]:
        try:
            return await asyncio.wait_for(work, SECONDS)
        except TimeoutError:
            logger.warning("translation took too long")
            return {}

    work = [_batch(sarvam, language, person.name, person.relation, batch) for batch in batches]
    work += [_said(sarvam, language, Language(person.language), line) for line in said]
    found: dict[str, str] = {}
    for words in await asyncio.gather(*map(one, work)):
        found |= words
    asked = sum(len(batch) for batch in batches) + len(said)
    logger.info(
        "translated %d of %d lines in %.1f s", len(found), asked, time.perf_counter() - started
    )
    return found


async def message(
    sarvam: AsyncSarvamAI, source: Language, target: Language, said: str
) -> str | None:
    """Someone's own words, for the other one to read or hear. None if any check failed."""
    try:
        found = await asyncio.wait_for(_said(sarvam, target, source, said), SECONDS)
    except TimeoutError:
        logger.warning("translation took too long")
        return None
    return found.get(said)


async def _means_the_same(sarvam: AsyncSarvamAI, said: str, text: str) -> bool:
    """Once "I'll call at 8:45" came back as "I will not call at 8:45".

    If Prism doesn't answer in time the sentence goes through. Its numbers were checked already.
    """
    state = {"original_1": said, "translated_1": text}
    questions = translation.same_questions(1)
    answers = await prism.ask_safely(LIVE_CHECK_SECONDS, sarvam, questions, state)
    return answers is None or answers["line_1"]["noul"] >= translation.SAME_LIVE


async def live(
    sarvam: AsyncSarvamAI,
    source: Language,
    target: Language,
    said: str,
    relation: str,
    *,
    user_speaks: bool,
) -> str | None:
    """What one of two people on a call just said, for the other. None if it can't be done.

    105B answers four times faster than the translation model, which steps in when it fails.
    Both get digits, because they often mistook "a quarter to nine".
    """
    said = numbers.in_digits(said, source)

    async def chat() -> str:
        told = interpreter.prompt(source, target, relation, user_speaks=user_speaks)
        response = await sarvam.chat.completions(
            model=MODEL,
            reasoning_effort=None,
            temperature=0.1,
            max_tokens=400,
            messages=[{"role": "system", "content": told}, {"role": "user", "content": said}],
        )
        return response.choices[0].message.content or ""

    async def translator() -> str:
        response = await sarvam.text.translate(
            input=said,
            source_language_code=f"{source}-IN",
            target_language_code=f"{target}-IN",
            model=TRANSLATOR,
        )
        return response.translated_text

    for ask in (chat, translator):
        try:
            text = " ".join((await asyncio.wait_for(ask(), LIVE_SECONDS)).split())
            text = numbers.without_added_part(said, text, source, target)
        except (ApiError, httpx.HTTPError, TimeoutError) as error:
            logger.warning("live translation failed (%s)", type(error).__name__)
            continue
        if interpreter.is_usable(said, text, source, target) and await _means_the_same(
            sarvam, said, text
        ):
            return text
        logger.warning("live translation looked wrong")
    return None
