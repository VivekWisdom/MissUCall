"""Circles: who shares the calls out, and a plan for their week. Nobody in one is ever contacted."""

import logging
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Self
from uuid import UUID
from zoneinfo import ZoneInfo, available_timezones

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, BaseModel, Field, model_validator

from .. import store
from ..core import limits, reminders, week
from ..core.lines import clean_name
from ..core.rules import Person
from ..core.week import Caller, Change, Free, Kind, Line, Week
from ..sarvam import planner
from ..stores import circles as kept
from ..stores.circles import Circle, SavedPlan
from .who import MyUser

logger = logging.getLogger("missucall.circles")
router = APIRouter(prefix="/api/circles")

CIRCLES = 5  # in one space


def _known_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("not a time zone")
    return value


Name = Annotated[str, AfterValidator(clean_name)]
TimeZone = Annotated[str, AfterValidator(_known_timezone)]
FreeTimes = Annotated[list[Free], Field(max_length=14)]


class CallerEdit(BaseModel, extra="forbid"):
    key: Annotated[str, Field(pattern=r"^c[0-9]{1,3}$")] | None = None  # None: a new one
    name: Name
    timezone: TimeZone
    free: FreeTimes = []


class CircleEdit(BaseModel, extra="forbid"):
    name: Name
    timezone: TimeZone  # the user's
    free: FreeTimes = []  # when the user is free
    callers: Annotated[list[CallerEdit], Field(max_length=week.MOST_CALLERS)] = []
    people: Annotated[list[int], Field(max_length=week.MOST_FRIENDS)] = []  # only for friends


class NewCircle(CircleEdit):
    kind: Kind


class CallerView(BaseModel):
    key: str
    name: str
    timezone: str
    free: list[Free]


class CircleView(BaseModel):
    id: int
    kind: Kind
    name: str
    free: list[Free]
    callers: list[CallerView]  # without the user
    people: list[int]


class ChangeEdit(BaseModel, extra="forbid"):
    """Someone is away or busy until that day. "you" is the user."""

    until: date
    person_id: int | None = None
    caller: Annotated[str, Field(max_length=10)] | None = None

    @model_validator(mode="after")
    def _one_of_them(self) -> Self:
        if (self.person_id is None) == (self.caller is None):
            raise ValueError("either a person or a caller")
        return self


class Wanted(BaseModel, extra="forbid"):
    timezone: TimeZone
    changes: Annotated[list[ChangeEdit], Field(max_length=20)] = []


class LineView(BaseModel):
    person_id: int
    name: str
    caller: str
    caller_name: str
    ask: str  # which question, by its name in the app's words
    date: date  # by the caller's clock, or where the person lives if there is no time
    time: str | None
    time_there: str | None  # by the person's clock, when it is another one


class PlanView(BaseModel):
    id: UUID
    starts: date
    ends: date
    changes: list[ChangeEdit]
    lines: list[LineView]
    left_out: list[str]


class Plans(BaseModel):
    in_use: PlanView | None
    draft: PlanView | None


class Use(BaseModel, extra="forbid"):
    id: UUID
    # The questions in the user's language, for the notes of their reminders.
    asks: dict[
        Annotated[str, Field(max_length=20)],
        Annotated[str, Field(max_length=reminders.NOTE_LENGTH)],
    ] = {}


# --- circles


async def my_circle(circle_id: int, user: MyUser) -> Circle:
    for one in await kept.circles_of(user.id):
        if one.id == circle_id:
            return one
    raise HTTPException(404, "No such circle")


MyCircle = Annotated[Circle, Depends(my_circle)]


def callers_from(user: store.User, edit: CircleEdit, before: Circle | None) -> tuple[Caller, ...]:
    """The user first. Someone who was there before keeps their key, which the plans refer to."""
    known = {one.key for one in before.callers} if before else set()
    used = {one.key for one in edit.callers if one.key in known}
    fresh = (key for n in range(1, 1000) if (key := f"c{n}") not in known)
    found = [Caller(week.YOU, user.name, edit.timezone, tuple(edit.free))]
    for one in edit.callers:
        key = one.key if one.key in used else next(fresh)
        used.discard(key)  # sent twice: the second one is someone new
        found.append(Caller(key, one.name, one.timezone, tuple(one.free)))
    return tuple(found)


async def people_from(user: store.User, kind: Kind, edit: CircleEdit) -> tuple[int, ...]:
    if kind is Kind.FAMILY:
        return ()
    mine = {person.id for person, _ in await store.people_of(user.id)}
    if not set(edit.people) <= mine:
        raise HTTPException(404, "No such person")
    return tuple(dict.fromkeys(edit.people))


def circle_view(circle: Circle) -> CircleView:
    you = next((one for one in circle.callers if one.key == week.YOU), None)
    return CircleView(
        id=circle.id,
        kind=circle.kind,
        name=circle.name,
        free=list(you.free) if you else [],
        callers=[
            CallerView(key=one.key, name=one.name, timezone=one.timezone, free=list(one.free))
            for one in circle.callers
            if one.key != week.YOU
        ],
        people=list(circle.people),
    )


@router.get("")
async def read_circles(user: MyUser) -> list[CircleView]:
    return [circle_view(one) for one in await kept.circles_of(user.id)]


@router.post("", status_code=201)
async def add_circle(user: MyUser, new: NewCircle) -> CircleView:
    if len(await kept.circles_of(user.id)) >= CIRCLES:
        raise HTTPException(429, limits.TooMany.YOURS)
    callers = callers_from(user, new, None)
    people = await people_from(user, new.kind, new)
    made = await kept.add_circle(user.id, new.kind, new.name, callers, people)
    return circle_view(Circle(made, new.kind, new.name, callers, people))


@router.put("/{circle_id}", status_code=204)
async def edit_circle(user: MyUser, circle: MyCircle, edit: CircleEdit) -> None:
    people = await people_from(user, circle.kind, edit)
    await kept.change_circle(circle.id, edit.name, callers_from(user, edit, circle), people)


@router.delete("/{circle_id}", status_code=204)
async def forget_circle(user: MyUser, circle: MyCircle) -> None:
    """Only the circle, its callers and its plans. People, calls, a yes, a stop and the user's
    reminders stay."""
    await forget_sessions(user.id, circle.id)
    await kept.forget_circle(circle.id)


async def forget_sessions(user_id: int, circle_id: int | None = None) -> None:
    """Before the rows that know about them are gone."""
    for plan in await kept.plans_of(user_id):
        if plan.session_id and circle_id in (None, plan.circle_id):
            await planner.forget(plan.session_id)


async def tidy_up() -> None:
    """For the daily clean-up."""
    for plan_id, session in await kept.old_sessions():
        if await planner.forget(session):
            await kept.session_is_gone(plan_id)
    await kept.forget_old_plans()


# --- the week


def plan_view(plan: SavedPlan | None, circle: Circle, people: dict[int, Person]):
    if plan is None:
        return None
    callers = {one.key: one for one in circle.callers}
    shown = []
    for line in plan.lines:
        person, caller = people.get(line.person_id), callers.get(line.caller)
        # Someone may have been deleted, or said stop, since the plan was made.
        if not person or not caller or not week.may_plan(person, datetime.now(UTC)):
            continue
        there = line.at and line.at.astimezone(ZoneInfo(person.timezone))
        here = line.at and line.at.astimezone(ZoneInfo(caller.timezone))
        same = here and there and here.utcoffset() == there.utcoffset()
        shown.append(
            LineView(
                person_id=person.id,
                name=person.name,
                caller=caller.key,
                caller_name=caller.name,
                ask=line.ask,
                date=here.date() if here else line.day,
                time=here and f"{here:%H:%M}",
                time_there=None if same or not there else f"{there:%H:%M}",
            )
        )
    return PlanView(
        id=plan.id,
        starts=plan.starts,
        ends=plan.starts + timedelta(days=week.DAYS - 1),
        changes=[ChangeEdit(**vars(one)) for one in plan.changes],
        lines=shown,
        left_out=[people[who].name for who in plan.left_out if who in people],
    )


def _current(plans: list[SavedPlan], circle: Circle, *, in_use: bool) -> SavedPlan | None:
    """A plan whose week is over is no plan."""
    for one in plans:
        if one.circle_id == circle.id and one.in_use is in_use:
            today = datetime.now(ZoneInfo(one.timezone)).date()
            if one.starts + timedelta(days=week.DAYS - 1) >= today:
                return one
    return None


@router.get("/{circle_id}/plan")
async def read_plans(user: MyUser, circle: MyCircle) -> Plans:
    plans = await kept.plans_of(user.id)
    people = {person.id: person for person, _ in await store.people_of(user.id)}
    return Plans(
        in_use=plan_view(_current(plans, circle, in_use=True), circle, people),
        draft=plan_view(_current(plans, circle, in_use=False), circle, people),
    )


def the_week(
    circle: Circle,
    people: list[Person],
    plans: list[SavedPlan],
    timezone: str,
    changes: tuple[Change, ...],
) -> Week:
    now = datetime.now(UTC)
    if circle.kind is Kind.FRIENDS:
        people = [one for one in people if one.id in circle.people]
    callers = tuple(
        replace(one, timezone=timezone) if one.key == week.YOU else one for one in circle.callers
    )
    # Someone in two circles is counted once.
    others = [one for one in plans if one.in_use and one.circle_id != circle.id]
    before = [one for one in plans if one.in_use and one.circle_id == circle.id]
    return Week(
        kind=circle.kind,
        starts=now.astimezone(ZoneInfo(timezone)).date() + timedelta(days=1),
        now=now,
        people=tuple(people),
        callers=callers,
        changes=changes,
        taken=frozenset((line.person_id, line.day) for one in others for line in one.lines),
        last_pairs=frozenset((line.person_id, line.caller) for one in before for line in one.lines),
    )


@router.post("/{circle_id}/plan")
async def plan_our_week(user: MyUser, circle: MyCircle, wanted: Wanted) -> PlanView:
    """A plan to look at. The one in use stays until the user chooses this one."""
    from .app import allow

    await allow(limits.Kind.PLAN, user)
    found = [person for person, _ in await store.people_of(user.id)]
    plans = await kept.plans_of(user.id)
    changes = tuple(Change(**one.model_dump()) for one in wanted.changes)
    about = the_week(circle, found, plans, wanted.timezone, changes)
    plan, session = week.make(about), None
    old = next((one for one in plans if one.circle_id == circle.id and not one.in_use), None)
    if better := await planner.improve(about, plan, old.session_id if old else None):
        plan, session = better.plan, better.session_id
    saved = await kept.save_draft(
        circle.id, about.starts, wanted.timezone, changes, plan.lines, plan.left_out, session
    )
    return plan_view(saved, circle, {person.id: person for person in found})


@router.post("/{circle_id}/plan/use", status_code=204)
async def use_this_plan(user: MyUser, circle: MyCircle, chosen: Use) -> None:
    """The user's own calls become ordinary reminders, which never call anyone."""
    plans = await kept.plans_of(user.id)
    draft = _current(plans, circle, in_use=False)
    if draft is None or draft.id != chosen.id:
        raise HTTPException(404, "No such plan")
    people = {person.id: person for person, _ in await store.people_of(user.id)}
    zone, now = ZoneInfo(draft.timezone), datetime.now(UTC)
    today = now.astimezone(zone).date()
    mine = await store.reminders_of(user.id)
    old = next((one for one in plans if one.circle_id == circle.id and one.in_use), None)
    # Those from the plan before this one, from the first new day on. Earlier ones still count.
    replaced = [
        one.id
        for one in mine
        if old and one.id in old.reminders and one.on_date >= draft.starts and not one.repeat
    ]
    stay = [one for one in mine if one.id not in replaced]
    wanted = [
        row
        for line in draft.lines
        if line.caller == week.YOU
        and (person := people.get(line.person_id))
        and week.may_plan(person, now)
        and (row := _reminder(line, zone, chosen.asks))["on_date"] >= today.isoformat()
        and not any(
            one.person_id == person.id
            and (day := reminders.next_day(one, person, now))
            and day.isoformat() == row["on_date"]
            for one in stay
        )
    ]
    if len(stay) + len(wanted) > limits.REMINDERS:
        raise HTTPException(429, limits.TooMany.YOURS)
    for reminder_id in replaced:
        await store.forget_reminder(reminder_id)
    made = [(await store.add_reminder(**row, timezone=draft.timezone)).id for row in wanted]
    if draft.session_id:
        await planner.forget(draft.session_id)
    await kept.use(draft, made)


def _reminder(line: Line, zone: ZoneInfo, asks: dict[str, str]) -> dict:
    """On the user's clock, as every reminder."""
    at = line.at and line.at.astimezone(zone)
    return {
        "person_id": line.person_id,
        "on_date": (at.date() if at else line.day).isoformat(),
        "at_time": at and f"{at:%H:%M}",
        "note": reminders.clean_note(asks.get(line.ask)),
        "repeat": None,
    }


@router.delete("/{circle_id}/plan/draft", status_code=204)
async def keep_the_old_one(user: MyUser, circle: MyCircle) -> None:
    for plan in await kept.plans_of(user.id):
        if plan.circle_id == circle.id and not plan.in_use and plan.session_id:
            await planner.forget(plan.session_id)
    await kept.drop_draft(circle.id)
