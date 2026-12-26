"""How the app is doing, as counts. Only the owner may see them."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException
from pydantic import BaseModel

from ..core import success
from ..stores import trust

router = APIRouter(prefix="/api")


class Period(BaseModel):
    days: int
    real: success.Counts
    practice: success.Counts  # the user played the other person
    rang: int  # calls that the AI took on a phone number
    faults: dict[str, int]  # how often something broke, by kind


async def period(days: int) -> Period:
    rows, faults = await asyncio.gather(trust.how_calls_ended(days), trust.count_faults(days))
    return Period(
        days=days,
        real=success.counts(rows, practice=False),
        practice=success.counts(rows, practice=True),
        rang=success.rang(rows),
        faults=faults,
    )


@router.get("/numbers")
async def read_numbers(space: Annotated[str | None, Cookie()] = None) -> list[Period]:
    """The newest period first. Anyone else is told that there is no such page."""
    from .app import my_user, user_key  # they import this file

    user = await my_user(user_key(space))
    if not user.is_owner:
        raise HTTPException(404, "Not Found")
    return list(await asyncio.gather(*(period(days) for days in success.PERIODS)))
