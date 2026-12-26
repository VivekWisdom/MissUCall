"""Ask Prism the questions for this point in the call."""

import asyncio
import logging
from collections.abc import Sequence
from typing import NamedTuple

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError
from sarvamai.errors import TooManyRequestsError

from ..core import companion, decisions
from ..core.flow import Event, State
from ..core.language import Language

logger = logging.getLogger("missucall.prism")

MODEL = "sarvam-prism"
TIMEOUT_SECONDS = 1.5
TOLD_SECONDS = 8  # after the call
RETRY_SECONDS = 0.3  # after a rate limit, for as long as the timeout allows
OVERLAP_TIMEOUT_SECONDS = 0.5  # the companion is still talking over them while we wait


class Reading(NamedTuple):
    event: Event | None
    unfinished: bool = False  # they paused in the middle of a sentence
    refuses_mood: bool = False  # they don't want the user told about their mood
    stops: bool = False  # also when the event is an emergency, which comes first


async def ask(sarvam: AsyncSarvamAI, questions: dict, state: dict[str, str]) -> dict:
    response = await sarvam.decisions.create(model=MODEL, state=state, questions=questions)
    return {key: answer.model_dump() for key, answer in response.answers.items()}


def turn(said: str, language: Language, asked: str = "") -> dict[str, str]:
    return {"assistant_said": asked} | decisions.replied(said, language)


async def ask_safely(
    timeout: float, sarvam: AsyncSarvamAI, questions: dict, state: dict[str, str]
) -> dict | None:
    """The answers, or None if Prism didn't give them in time."""

    async def until_it_answers() -> dict:
        while True:
            try:
                return await ask(sarvam, questions, state)
            except TooManyRequestsError:
                await asyncio.sleep(RETRY_SECONDS)

    try:
        return await asyncio.wait_for(until_it_answers(), timeout)
    except (ApiError, httpx.HTTPError, TimeoutError) as error:
        logger.warning("Prism check failed (%s)", type(error).__name__)
        return None


async def understand(
    sarvam: AsyncSarvamAI, state: State, said: str, asked: str, language: Language
) -> Reading:
    questions = decisions.questions(state, language)
    found = await ask_safely(TIMEOUT_SECONDS, sarvam, questions, turn(said, language, asked))
    return Reading(
        decisions.read(state, found, language, said),
        decisions.is_unfinished(found),
        decisions.refuses_mood(found),
        decisions.asks_to_stop(state, found, language, said),
    )


async def knows_user(
    sarvam: AsyncSarvamAI, said: str, asked: str, user: str, language: Language
) -> bool:
    questions = decisions.stranger_question(user)
    found = await ask_safely(TIMEOUT_SECONDS, sarvam, questions, turn(said, language, asked))
    return decisions.knows_user(found)


async def which_were_told(
    sarvam: AsyncSarvamAI, notes: Sequence[str], said: Sequence[str]
) -> list[int]:
    """Nobody is waiting on the line by now."""
    seen = {f"note_{n}": note for n, note in enumerate(notes, 1)}
    questions = companion.told_questions(len(notes))
    found = await ask_safely(
        TOLD_SECONDS, sarvam, questions, seen | {"assistant_said": "\n".join(said)}
    )
    return companion.were_told(len(notes), found)


async def is_only_listening(sarvam: AsyncSarvamAI, said: str, language: Language) -> bool:
    questions = decisions.overlap_questions(language)
    found = await ask_safely(OVERLAP_TIMEOUT_SECONDS, sarvam, questions, turn(said, language))
    return decisions.is_only_listening(found, language, said)
