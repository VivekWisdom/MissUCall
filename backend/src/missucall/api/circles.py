"""Circles: who shares the calls out, and a plan for their week. Nobody in one is ever contacted."""

import asyncio
import logging
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID
from zoneinfo import ZoneInfo, available_timezones

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AfterValidator, BaseModel, Field, model_validator

from .. import store
from ..core import limits, names, reminders, week
from ..core.lines import clean_name
from ..core.rules import Person
from ..core.week import Caller, Change, Free, Kind, Line, Part, Plan, Week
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
CallerKey = Annotated[str, Field(max_length=10)]
Changes = Annotated[list["ChangeEdit"], Field(max_length=20)]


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
    """As `week.Change`: no time, a part of the day they would like, or calls handed `to` another
    caller. "you" is the user."""

    until: date | None = None
    person_id: int | None = None
    caller: CallerKey | None = None
    days: Annotated[list[date], Field(max_length=week.DAYS)] = []
    part: Part | None = None
    to: CallerKey | None = None

    @model_validator(mode="after")
    def _one_of_them(self) -> Self:
        if (self.person_id is None) == (self.caller is None):
            raise ValueError("either a person or a caller")
        if self.until and self.days:
            raise ValueError("either some days or until a day")
        if self.part and (self.to or self.person_id is None):
            raise ValueError("only a person has a part of the day they would like")
        if self.to and (self.caller is None or self.to == self.caller):
            raise ValueError("only a caller can hand calls to another one")
        if not (self.until or self.days or self.part or self.to):
            raise ValueError("on which days?")
        return self

    def change(self, week_ends: date) -> Change:
        """A wish or a handover without days is for this week only."""
        until = self.until or (None if self.days else week_ends)
        days = tuple(sorted(set(self.days)))
        return Change(until, self.person_id, self.caller, days, self.part, self.to)


class Wanted(BaseModel, extra="forbid"):
    timezone: TimeZone
    changes: Changes = []
    fresh: bool = False  # a new plan, whatever the one in use says


class Said(BaseModel, extra="forbid"):
    """A change in the user's own words, beside those made so far."""

    timezone: TimeZone
    changes: Changes = []
    said: Annotated[str, Field(min_length=1, max_length=300)]
    # What the user answered. A word that could mean several people, by the page's own names...
    meant: Annotated[
        dict[Annotated[str, Field(max_length=60)], Annotated[str, Field(max_length=24)]],
        Field(max_length=5),
    ] = {}
    # ...and the agent's one question.
    who: Annotated[str, Field(max_length=24)] | None = None
    day: date | None = None


class Heard(BaseModel):
    said: str


class Outcome(StrEnum):
    PLAN = "plan"  # there is a new draft
    WHO = "who"
    DAY = "day"
    CANNOT = "cannot"
    MISSED = "missed"


class Answer(BaseModel):
    """The app has its own words for each. The agent's are never shown."""

    outcome: Outcome
    word: str | None = None  # the user's own word that could mean several people
    could_be: list[str] = []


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
    not_everywhere: list[int]  # which of these couldn't be followed for every call
    lines: list[LineView]
    left_out: list[str]


class Plans(BaseModel):
    in_use: PlanView | None
    draft: PlanView | None
    can_say: bool  # a change in the user's own words


class Use(BaseModel, extra="forbid"):
    id: UUID
    # The questions in the user's language, for the notes of their reminders.
    asks: dict[
        Annotated[str, Field(max_length=20)],
        Annotated[str, Field(max_length=reminders.NOTE_LENGTH)],
    ] = {}


class Used(BaseModel):
    """What is in the calendar now."""

    day: date | None  # the first one
    yours: int
    others: int


class PlannedCall(BaseModel):
    """A call that someone else makes. On the user's clock."""

    circle_id: int
    person_id: int
    name: str
    caller_name: str
    ask: str
    date: date
    time: str | None
    time_there: str | None
    their_day: date  # where the person lives. It names the call when it is deleted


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
    await planner.forget_old()
    await kept.forget_old_plans()


# --- the week


def _clocks(line: Line, person: Person, zone: ZoneInfo) -> tuple[date, str | None, str | None]:
    """Day and time on that clock, and the time where the person lives if it is another one. A call
    without a time has only their own day."""
    if line.at is None:
        return line.day, None, None
    here, there = line.at.astimezone(zone), line.at.astimezone(ZoneInfo(person.timezone))
    same = here.utcoffset() == there.utcoffset()
    return here.date(), f"{here:%H:%M}", None if same else f"{there:%H:%M}"


def _still(
    lines: Iterable[Line], circle: Circle, people: dict[int, Person]
) -> Iterator[tuple[Line, Person, Caller]]:
    """Someone may have been deleted, or said stop, since the plan was made."""
    callers = {one.key: one for one in circle.callers}
    for line in lines:
        person, caller = people.get(line.person_id), callers.get(line.caller)
        if person and caller and week.may_plan(person, datetime.now(UTC)):
            yield line, person, caller


def plan_view(plan: SavedPlan | None, circle: Circle, people: dict[int, Person]):
    if plan is None:
        return None
    shown = []
    for line, person, caller in _still(plan.lines, circle, people):
        day, at, there = _clocks(line, person, ZoneInfo(caller.timezone))
        shown.append(
            LineView(
                person_id=person.id,
                name=person.name,
                caller=caller.key,
                caller_name=caller.name,
                ask=line.ask,
                date=day,
                time=at,
                time_there=there,
            )
        )
    return PlanView(
        id=plan.id,
        starts=plan.starts,
        ends=plan.starts + timedelta(days=week.DAYS - 1),
        changes=[ChangeEdit(**vars(one)) for one in plan.changes],
        not_everywhere=list(plan.unmet),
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
        can_say=planner.agent_id() is not None,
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


def _known(circle: Circle, about: Week, changes: Iterable[Change]) -> tuple[Change, ...]:
    """Without those that are over, or about someone who isn't there any more."""
    keys = {None, *(one.key for one in circle.callers)}
    people = {None, *(one.id for one in about.people)}
    return tuple(
        one
        for one in changes
        if one.person_id in people
        and {one.caller, one.to} <= keys
        and not one.is_over(about.starts)
    )


@dataclass(frozen=True)
class _Desk:
    """What a new draft is made from."""

    circle: Circle
    about: Week
    people: dict[int, Person]
    in_use: SavedPlan | None
    draft: SavedPlan | None

    def make(self, changes: tuple[Change, ...], *, fresh: bool = False) -> Plan:
        """The user changes the plan they see, so the calls that no change is about stay."""
        about = replace(self.about, changes=changes)
        used = _known(self.circle, about, self.in_use.changes) if self.in_use else ()
        if self.in_use and not fresh and set(used) <= set(changes):
            return week.make(about, self.in_use.lines)
        first = week.make(replace(about, changes=()))
        return week.make(about, first.lines) if changes else first


async def _desk(user: store.User, circle: Circle, timezone: str) -> _Desk:
    people = [person for person, _ in await store.people_of(user.id)]
    plans = await kept.plans_of(user.id)
    return _Desk(
        circle,
        the_week(circle, people, plans, timezone, ()),
        {person.id: person for person in people},
        _current(plans, circle, in_use=True),
        next((one for one in plans if one.circle_id == circle.id and not one.in_use), None),
    )


@router.post("/{circle_id}/plan")
async def plan_our_week(user: MyUser, circle: MyCircle, wanted: Wanted) -> PlanView:
    """A plan to look at. The one in use stays until the user chooses this one."""
    from .app import allow

    await allow(limits.Kind.PLAN, user)
    desk = await _desk(user, circle, wanted.timezone)
    ends = desk.about.days()[-1]
    changes = _known(circle, desk.about, [one.change(ends) for one in wanted.changes])
    fresh = wanted.fresh or bool(desk.draft and desk.draft.fresh and wanted.changes)
    saved = await kept.save_draft(
        circle.id,
        desk.about.starts,
        wanted.timezone,
        changes,
        desk.make(changes, fresh=fresh),
        desk.draft.session_id if desk.draft else None,
        fresh=fresh,
    )
    return plan_view(saved, circle, desk.people)


# --- in the user's own words


def _key(person_id: int | None, caller: str | None) -> str:
    """How the app's page names someone in a list with both kinds."""
    return caller or f"p{person_id}"


@router.post("/{circle_id}/plan/hear")
async def hear_change(user: MyUser, circle: MyCircle, request: Request) -> Heard:
    """Only writes it down. The user reads it and sends it."""
    from .app import spoken, written_down

    if not planner.agent_id():
        raise HTTPException(404, "Off")
    clip = await spoken(request)
    people = {person.id: person for person, _ in await store.people_of(user.id)}
    if circle.kind is Kind.FRIENDS:
        people = {who: one for who, one in people.items() if who in circle.people}
    everyone = [one.name for one in (*people.values(), *circle.callers)]
    return Heard(said=(await written_down(user, clip, everyone)).text)


@router.post("/{circle_id}/plan/say")
async def say_a_change(user: MyUser, circle: MyCircle, said: Said) -> Answer:
    """The agent turns the sentence into changes, and code makes the draft. It gets no name that we
    know. Nothing here keeps or logs the sentence."""
    from .app import allow

    if not planner.agent_id():
        raise HTTPException(404, "Off")
    desk = await _desk(user, circle, said.timezone)
    ends = desk.about.days()[-1]
    changes = _known(circle, desk.about, [one.change(ends) for one in said.changes])
    about = replace(desk.about, changes=changes)
    labels = planner.Labels(about)
    label_of = {_key(who, None): label for label, who in labels.people.items()}
    label_of |= {_key(None, key): label for label, key in labels.callers.items()}
    known = [
        names.Known(label, person.name, person.relation)
        for label, who in labels.people.items()
        if (person := about.person(who))
    ]
    known += [
        names.Known(label, caller.name)
        for label, key in labels.callers.items()
        if (caller := about.caller(key))
    ]
    meant = {names.said_as(word): label_of.get(key, "") for word, key in said.meant.items()}
    hidden = names.hide(said.said, known, meant)
    if hidden.unclear:  # nothing has been sent
        key_of = {label: key for key, label in label_of.items()}
        could_be = [key_of[label] for label in hidden.could_be]
        return Answer(outcome=Outcome.WHO, word=hidden.unclear, could_be=could_be)
    answer = {}
    if said.who:
        answer["who"] = label_of.get(said.who)
    if said.day:
        answer["day"] = said.day.isoformat()

    await allow(limits.Kind.CHANGE, user)
    fresh = bool(desk.draft and desk.draft.fresh)
    shown = desk.draft or desk.in_use
    found = await planner.understand(
        about,
        Plan(shown.lines) if shown else desk.make(changes, fresh=fresh),
        lambda tried: desk.make(tried, fresh=fresh),
        hidden.text,
        answer=answer or None,
        session=desk.draft.session_id if desk.draft else None,
    )
    if found is None:
        if desk.draft and desk.draft.session_id:
            await kept.set_session(desk.draft.id, None)
        return Answer(outcome=Outcome.MISSED)
    if found.question:
        if desk.draft:
            await kept.set_session(desk.draft.id, found.session_id)
        else:  # no plan to keep it with. The next try sends the sentence again
            await planner.forget(found.session_id)
        return Answer(outcome=Outcome(found.question))
    everything = planner.merged(changes, found.changes)
    await kept.save_draft(
        circle.id,
        about.starts,
        said.timezone,
        everything,
        desk.make(everything, fresh=fresh),
        found.session_id,
        fresh=fresh,
    )
    return Answer(outcome=Outcome.PLAN)


# --- the plan in the calendar


def _calendar_day(line: Line, zone: ZoneInfo) -> date:
    return line.at.astimezone(zone).date() if line.at else line.day


@router.post("/{circle_id}/plan/use")
async def use_this_plan(user: MyUser, circle: MyCircle, chosen: Use) -> Used:
    """The user's own calls become ordinary reminders, which never call anyone. The others' calls
    are only shown on their day."""
    plans = await kept.plans_of(user.id)
    draft = _current(plans, circle, in_use=False)
    if draft is None or draft.id != chosen.id:
        raise HTTPException(404, "No such plan")
    people = {person.id: person for person, _ in await store.people_of(user.id)}
    zone, now = ZoneInfo(draft.timezone), datetime.now(UTC)
    today = now.astimezone(zone).date()
    mine = await store.reminders_of(user.id)
    old = next((one for one in plans if one.circle_id == circle.id and one.in_use), None)
    # Another circle may have planned the same call since this draft was made.
    elsewhere = {
        (line.person_id, line.day)
        for one in plans
        if one.in_use and one.circle_id != circle.id
        for line in one.lines
    }
    lines = tuple(one for one in draft.lines if (one.person_id, one.day) not in elsewhere)
    before = (*old.earlier, *old.lines) if old else ()
    # A call of the old plan goes if it is on a day of the new one. On the user's clock it may be
    # the day before.
    late = {(one.person_id, _calendar_day(one, zone)) for one in before if one.day >= draft.starts}
    replaced = [
        one.id
        for one in mine
        if old
        and one.id in old.reminders
        and not one.repeat
        and (one.on_date >= draft.starts or (one.person_id, one.on_date) in late)
    ]
    stay = [one for one in mine if one.id not in replaced]
    planned = [(line, person) for line, person, _ in _still(lines, circle, people)]
    wanted = [
        row
        for line, person in planned
        if line.caller == week.YOU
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
    yesterday = today - timedelta(days=1)  # today for someone behind the user's clock
    earlier = tuple(one for one in before if yesterday <= one.day < draft.starts)
    await kept.use(replace(draft, lines=lines, earlier=earlier), made)
    others = [line for line, _ in planned if line.caller != week.YOU]
    days = [date.fromisoformat(row["on_date"]) for row in wanted]
    days += [_calendar_day(line, zone) for line in others]
    return Used(day=min(days, default=None), yours=len(wanted), others=len(others))


InUse = list[tuple[Circle, SavedPlan]]


async def in_use(user_id: int) -> InUse:
    circles, plans = await asyncio.gather(kept.circles_of(user_id), kept.plans_of(user_id))
    by_id = {one.id: one for one in circles}
    return [(by_id[one.circle_id], one) for one in plans if one.in_use and one.circle_id in by_id]


def is_planned(plans: InUse, reminder: reminders.Reminder | None) -> bool:
    return any(reminder and reminder.id in plan.reminders for _, plan in plans)


def in_calendar(plans: InUse, people: list[Person], zone: ZoneInfo) -> list[PlannedCall]:
    """What others do in the plans in use, from today on. We don't know if a call took place, so
    nothing says so, and a day that is over shows none. The user's own calls are reminders."""
    known, today = {one.id: one for one in people}, datetime.now(zone).date()
    found = []
    for circle, plan in plans:
        for line, person, caller in _still((*plan.earlier, *plan.lines), circle, known):
            day, at, there = _clocks(line, person, zone)
            if caller.key == week.YOU or day < today:
                continue
            found.append(
                PlannedCall(
                    circle_id=circle.id,
                    person_id=person.id,
                    name=person.name,
                    caller_name=caller.name,
                    ask=line.ask,
                    date=day,
                    time=at,
                    time_there=there,
                    their_day=line.day,
                )
            )
    return sorted(found, key=lambda one: (one.date, one.time or "~", one.person_id))


async def _drop(plan: SavedPlan, gone: Callable[[Line], bool]) -> None:
    lines, earlier = (
        tuple(one for one in each if not gone(one)) for each in (plan.lines, plan.earlier)
    )
    if (lines, earlier) != (plan.lines, plan.earlier):
        await kept.change_lines(replace(plan, lines=lines, earlier=earlier))


@router.delete("/{circle_id}/plan/calls/{person_id}/{day}", status_code=204)
async def drop_a_call(user: MyUser, circle: MyCircle, person_id: int, day: date) -> None:
    """Someone else's call, out of the calendar and the plan in use until a new plan is made."""
    for plan in await kept.plans_of(user.id):
        if plan.circle_id == circle.id and plan.in_use:
            await _drop(
                plan,
                lambda line: (
                    line.caller != week.YOU and (line.person_id, line.day) == (person_id, day)
                ),
            )


async def reminder_is_gone(user_id: int, reminder: reminders.Reminder) -> None:
    """The user deleted one of their own calls, so the plan doesn't list it either."""
    for plan in await kept.plans_of(user_id):
        if plan.in_use and reminder.id in plan.reminders:
            zone = ZoneInfo(plan.timezone)
            await _drop(
                plan,
                lambda line, zone=zone: (
                    line.caller == week.YOU
                    and line.person_id == reminder.person_id
                    and _calendar_day(line, zone) == reminder.on_date
                ),
            )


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
