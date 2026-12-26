"""Document AI reads a photographed page, and Prism checks that it isn't a private paper."""

import asyncio
import logging

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..core import letter, month
from . import prism

logger = logging.getLogger("missucall.letter")

SECONDS = 45  # a page took 1.5 s when tested
ASK_AGAIN = 1.0
CHECK_SECONDS = 8
WAITING = {"pending", "accepted", "running"}
DONE = {"completed", "partially_completed"}
NOTE_MODEL = "sarvam-105b"
NOTE_SECONDS = 15


async def read(sarvam: AsyncSarvamAI, photo: bytes) -> str:
    """The text of the page, for the user to correct. Raises `letter.Refused`."""
    try:
        text = letter.clean(await asyncio.wait_for(_parse(sarvam, photo), SECONDS))
    except (ApiError, httpx.HTTPError, TimeoutError) as error:
        logger.warning("reading a page failed (%s)", type(error).__name__)
        raise letter.Refused(letter.Problem.FAILED) from None
    if not text:
        raise letter.Refused(letter.Problem.EMPTY)
    found = await prism.ask_safely(CHECK_SECONDS, sarvam, letter.PAPER_QUESTION, {"page": text})
    refused = letter.is_paper(found)
    if refused is None:
        raise letter.Refused(letter.Problem.FAILED)
    if refused:
        raise letter.Refused(letter.Problem.PAPER)
    return text


async def short_note(sarvam: AsyncSarvamAI, text: str) -> str:
    """What the AI might bring up from a letter. Empty if it failed: then the user writes it."""
    try:
        response = await asyncio.wait_for(
            sarvam.chat.completions(
                model=NOTE_MODEL,
                reasoning_effort=None,
                temperature=0.2,
                max_tokens=300,
                messages=[
                    {"role": "system", "content": letter.note_prompt(text)},
                    {"role": "user", "content": text},
                ],
            ),
            NOTE_SECONDS,
        )
    except (ApiError, httpx.HTTPError, TimeoutError) as error:
        logger.warning("a note about a letter failed (%s)", type(error).__name__)
        return ""
    answer = response.choices[0].message.content if response.choices else None
    return month.clean_moment(answer or "").strip("-–— ")


async def _parse(sarvam: AsyncSarvamAI, photo: bytes) -> str:
    # No language: it read the same made-up letters equally well without one, in all 11.
    # The name of the user's file stays here: it can say who or where.
    job = await sarvam.doc_ai.parse(
        file=[("page.jpg", photo, "image/jpeg")],
        content_type="handwritten",
        output_format="md",
    )
    while (state := await sarvam.doc_ai.get_status(job_id=job.job_id)).status in WAITING:
        await asyncio.sleep(ASK_AGAIN)
    if state.status not in DONE:
        raise letter.Refused(letter.Problem.FAILED)
    found = await sarvam.doc_ai.get_results(job_id=job.job_id)
    blocks = [
        block for document in found.documents for page in document.pages for block in page.blocks
    ]
    return letter.text_of((block.layout_tag, block.reading_order, block.text) for block in blocks)
