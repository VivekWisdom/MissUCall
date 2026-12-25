"""An open model on Sarvam's Token Factory chooses the moments for "This month"."""

import asyncio
import logging
from collections.abc import Sequence

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..core import month
from ..core.language import Language
from . import prism

logger = logging.getLogger("missucall.month")

MODEL = "deepseekv4.1-flash-1214"
SECONDS = 5  # the user is waiting for the page
CHECK_SECONDS = 2


async def choose(
    sarvam: AsyncSarvamAI, lines: Sequence[month.Line], language: Language
) -> month.Choice | None:
    """None if the model didn't answer or didn't choose. The page works without it."""
    try:
        response = await asyncio.wait_for(
            sarvam.chat.completions_v2(
                model=MODEL,
                messages=month.messages(lines, language),
                reasoning_effort="none",  # hidden thinking is billed
                temperature=0.3,
                max_tokens=200,
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "month", "strict": True, "schema": month.SCHEMA},
                },
            ),
            SECONDS,
        )
    except (ApiError, httpx.HTTPError, TimeoutError) as error:
        logger.warning("choosing moments failed (%s)", type(error).__name__)
        return None
    answer = response.choices[0].message.content if response.choices else None
    choice = month.read_choice(answer, len(lines), language)
    if choice is None or choice.title is None:
        return choice
    chosen = "\n".join(lines[at].text for at in choice.picks)
    state = {"lines": chosen, "title": choice.title}
    found = await prism.ask_safely(CHECK_SECONDS, sarvam, month.TITLE_QUESTION, state)
    return choice if month.title_fits(found) else month.Choice(choice.picks)
