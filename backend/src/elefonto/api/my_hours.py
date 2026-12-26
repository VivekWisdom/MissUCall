"""The hours when the user's own phone may ring. Only they ever see them."""

from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import available_timezones

from fastapi import APIRouter
from pydantic import AfterValidator, BaseModel

from ..core import hours
from ..core.hours import RingHours
from ..stores import my_hours
from .who import MyUser

router = APIRouter(prefix="/api/me/hours")


def _known(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("not a time zone")
    return value


class HoursView(BaseModel):
    hours: RingHours | None  # None: not chosen, so 9 AM to 8 PM
    timezone: str | None
    help_in_quiet: bool
    may_ring_now: bool


class HoursEdit(BaseModel, extra="forbid"):
    hours: RingHours | None
    timezone: Annotated[str, AfterValidator(_known)]


class HelpEdit(BaseModel, extra="forbid"):
    on: bool


@router.get("")
async def read_hours(user: MyUser) -> HoursView:
    mine = await my_hours.read(user.id)
    return HoursView(
        hours=mine.ring_hours,
        timezone=mine.timezone,
        help_in_quiet=mine.help_in_quiet,
        may_ring_now=bool(
            mine.timezone and hours.allow(mine.ring_hours, mine.timezone, datetime.now(UTC))
        ),
    )


@router.put("", status_code=204)
async def choose_hours(user: MyUser, chosen: HoursEdit) -> None:
    kept = chosen.hours and chosen.hours.model_dump(by_alias=True)
    await my_hours.save(user.id, ring_hours=kept, timezone=chosen.timezone)


@router.put("/help", status_code=204)
async def ring_for_help(user: MyUser, wanted: HelpEdit) -> None:
    """Whether someone who may need help rings through the quiet hours."""
    await my_hours.save(user.id, help_in_quiet=wanted.on)
