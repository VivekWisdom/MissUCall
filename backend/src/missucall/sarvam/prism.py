"""Ask Prism the questions for this point in the call."""

import asyncio
import logging

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..core import decisions
from ..core.flow import Event, State

logger = logging.getLogger("missucall.prism")

MODEL = "sarvam-prism"
TIMEOUT_SECONDS = 1.5


async def answers(sarvam: AsyncSarvamAI, state: State, said: str, asked: str = "") -> dict:
    response = await sarvam.decisions.create(
        model=MODEL,
        state={"assistant_said": asked, "person_replied": said},
        questions=decisions.questions(state),
    )
    return {key: answer.model_dump() for key, answer in response.answers.items()}


async def understand(sarvam: AsyncSarvamAI, state: State, said: str, asked: str) -> Event | None:
    try:
        found = await asyncio.wait_for(answers(sarvam, state, said, asked), TIMEOUT_SECONDS)
    except (ApiError, httpx.HTTPError, TimeoutError) as error:
        logger.warning("Prism check failed (%s)", type(error).__name__)
        found = None
    return decisions.read(state, found)
