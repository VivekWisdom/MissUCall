"""Ask Prism the questions for this point in the call."""

import asyncio
import logging
from typing import NamedTuple

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..core import decisions
from ..core.flow import Event, State

logger = logging.getLogger("missucall.prism")

MODEL = "sarvam-prism"
TIMEOUT_SECONDS = 1.5
OVERLAP_TIMEOUT_SECONDS = 0.5  # the companion is still talking over them while we wait


class Reading(NamedTuple):
    event: Event | None
    unfinished: bool = False  # they paused in the middle of a sentence


async def ask(sarvam: AsyncSarvamAI, questions: dict, said: str, asked: str = "") -> dict:
    response = await sarvam.decisions.create(
        model=MODEL,
        state={"assistant_said": asked, "person_replied": said},
        questions=questions,
    )
    return {key: answer.model_dump() for key, answer in response.answers.items()}


async def _ask_safely(timeout: float, *args) -> dict | None:
    try:
        return await asyncio.wait_for(ask(*args), timeout)
    except (ApiError, httpx.HTTPError, TimeoutError) as error:
        logger.warning("Prism check failed (%s)", type(error).__name__)
        return None


async def understand(sarvam: AsyncSarvamAI, state: State, said: str, asked: str) -> Reading:
    found = await _ask_safely(TIMEOUT_SECONDS, sarvam, decisions.questions(state), said, asked)
    return Reading(decisions.read(state, found), decisions.is_unfinished(found))


async def is_only_listening(sarvam: AsyncSarvamAI, said: str) -> bool:
    found = await _ask_safely(OVERLAP_TIMEOUT_SECONDS, sarvam, decisions.overlap_questions(), said)
    return decisions.is_only_listening(found)
