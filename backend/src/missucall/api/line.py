"""The user's switches for the phone line. What the agent at Sarvam asks for is in `app.py`."""

import asyncio
import os

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import phone_line, store
from ..core import limits
from ..stores import line as lines
from .help import MyUser

router = APIRouter()


class LineView(BaseModel):
    shared: bool = False  # there is one number for everyone, and this user may use it
    on: bool = False
    number: str | None = None  # to give to their people, once it is on
    calls_a_day: int = 0
    has_own: bool = False  # the line is theirs alone, and can turn others away
    only_my_people: bool = False
    turned_away: int = 0  # today


class LineEdit(BaseModel, extra="forbid"):
    on: bool | None = None
    only_my_people: bool | None = None


def what_is_there(user: store.User) -> LineView:
    line = phone_line.settings()
    if not line:
        return LineView()
    return LineView(
        # Not for a space that ends by itself: their people would ring a number that forgot them.
        shared=line.shared and user.expires_at is None,
        has_own=line.closes and not line.shared and line.user_id == user.id,
        calls_a_day=limits.a_day(limits.Kind.LINE)[0],
    )


@router.get("/api/me/line")
async def read_line(user: MyUser) -> LineView:
    view = what_is_there(user)
    if not (view.shared or view.has_own):
        return LineView()
    now, away = await asyncio.gather(
        lines.switches(user.id), lines.turned_away_today(user.id) if view.has_own else _none()
    )
    on = view.shared and now.line_on
    return view.model_copy(
        update={
            "on": on,
            "number": (os.environ.get("LINE_NUMBER") or None) if on else None,
            "only_my_people": view.has_own and now.only_my_people,
            "turned_away": away,
        }
    )


async def _none() -> int:
    return 0


@router.patch("/api/me/line", status_code=204)
async def change_line(user: MyUser, edit: LineEdit) -> None:
    view = what_is_there(user)
    if (edit.on is not None and not view.shared) or (
        edit.only_my_people is not None and not view.has_own
    ):
        raise HTTPException(404, "There is no such line")
    values = {"line_on": edit.on, "only_my_people": edit.only_my_people}
    if wanted := {key: value for key, value in values.items() if value is not None}:
        await store.change_user(user.id, **wanted)
