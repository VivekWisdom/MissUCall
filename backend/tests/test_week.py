"""The week's plan: every line is allowed, whoever suggested it, and the agent learns no names."""

import asyncio
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from itertools import combinations
from uuid import uuid4

import pytest

from missucall import store
from missucall.api import circles as module
from missucall.config import ROOT
from missucall.core import week
from missucall.core.reminders import Reminder
from missucall.core.week import Caller, Change, Free, Kind, Line, Plan, Problem, Week
from missucall.sarvam import planner
from missucall.stores import circles as kept

from .test_api import client, database, room_state  # noqa: F401
from .test_rules import person

NOW = datetime(2026, 12, 26, 6, tzinfo=UTC)  # Saturday, 11:30 in India
SUNDAY = date(2026, 12, 27)
DAILY = [0, 1, 2, 3, 4, 5, 6]


def free(start, end, days=DAILY):
    return Free(**{"days": days, "from": start, "to": end})


def times(start="17:00", end="19:00", days=DAILY, **more):
    usual = [{"days": days, "from": start, "to": end}]
    return {"usual": usual, "once": [], "away": []} | more


YOU = Caller("you", "Rohan", "Asia/Kolkata", (free("18:00", "22:00"),))
ASHA = Caller("c1", "Asha", "Asia/Dubai", (free("16:00", "21:00"),))
KAMLA = person(id=1, name="Kamla", availability=times())
GOPAL = person(id=2, name="Gopal", availability=times("10:00", "12:00"), every_days=7)


def about(**changed):
    values = {
        "kind": Kind.FAMILY,
        "starts": SUNDAY,
        "now": NOW,
        "people": (KAMLA,),
        "callers": (YOU, ASHA),
    }
    return Week(**(values | changed))


def at(day, hour, minute=0):
    """In India."""
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC) - timedelta(hours=5, minutes=30)


GOOD = Line(1, "you", SUNDAY, at(27, 18))


def test_nobody_has_two_calls_at_the_same_time():
    others = [replace(KAMLA, id=n, availability=times("10:00", "12:00")) for n in (1, 2, 3)]
    alone = replace(YOU, free=(free("08:00", "22:00", days=[6]),))  # only on Sunday
    plan = week.make(about(people=tuple(others), callers=(alone,)))
    assert [line.at for line in plan.lines] == [at(27, 10), at(27, 10, 30), at(27, 11)]
    # With no room for another it is still planned, rather than left out.
    short = [replace(one, availability=times("10:00", "10:30")) for one in others]
    assert len(week.make(about(people=tuple(short), callers=(alone,))).lines) == 3


# --- one line


def test_a_good_line_passes():
    assert week.why_not(about(), GOOD) is None


@pytest.mark.parametrize(
    ("changed", "problem"),
    [
        ({"stopped_at": "2026-12-01T10:00:00+00:00"}, Problem.NOT_ALLOWED),
        ({"stop_heard_at": "2026-12-01T10:00:00+00:00"}, Problem.NOT_ALLOWED),
        ({"consent_at": None}, Problem.NOT_ALLOWED),
        ({"is_adult": False}, Problem.NOT_ALLOWED),
        ({"is_practice": True}, Problem.NOT_ALLOWED),
        (
            {"availability": times(away=[{"from": "2026-12-27", "to": "2026-12-27"}])},
            "they_are_away",
        ),
        ({"availability": times("10:00", "12:00")}, Problem.NOT_FREE),
        ({"availability": times(days=[2])}, Problem.NOT_THEIR_TIME),
        ({"availability": {"usual": [], "once": [], "away": []}}, Problem.TIME_MADE_UP),
    ],
)
def test_a_line_that_is_not_allowed_is_refused(changed, problem):
    assert week.why_not(about(people=(replace(KAMLA, **changed),)), GOOD) == problem


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        (replace(GOOD, person_id=9), Problem.UNKNOWN),
        (replace(GOOD, caller="c9"), Problem.UNKNOWN),
        (replace(GOOD, day=date(2027, 1, 3)), Problem.WRONG_DAY),
        (replace(GOOD, at=at(27, 17, 30)), Problem.NOT_FREE),  # the user is free from six
        (replace(GOOD, at=at(27, 21)), Problem.NOT_FREE),  # after 8 PM where she lives
        (replace(GOOD, at=at(28, 18)), Problem.NOT_FREE),  # another day than it says
    ],
)
def test_a_line_that_does_not_fit_is_refused(line, problem):
    assert week.why_not(about(), line) == problem


def test_nobody_is_called_twice_on_one_day_not_even_by_another_circle():
    assert week.why_not(about(), replace(GOOD, caller="c1"), [GOOD]) is Problem.TWICE
    assert week.why_not(about(taken=frozenset({(1, SUNDAY)})), GOOD) is Problem.TWICE


def test_someone_who_is_away_or_busy_is_left_alone():
    caller = about(changes=(Change(SUNDAY, caller="you"),))
    assert week.why_not(caller, GOOD) is Problem.CALLER_AWAY
    called = about(changes=(Change(SUNDAY, person_id=1),))
    assert week.why_not(called, GOOD) is Problem.AVOIDED
    assert week.why_not(caller, replace(GOOD, day=date(2026, 12, 28), at=at(28, 18))) is None


# --- the plan


def every_line_passes(found: Week, plan: Plan) -> bool:
    return all(
        week.why_not(found, line, plan.lines[:n]) is None for n, line in enumerate(plan.lines)
    )


def test_every_line_of_our_own_plan_passes_the_same_check():
    found = about(people=(replace(KAMLA, every_days=2), GOPAL))
    plan = week.make(found)
    assert plan.lines and len(plan.lines) <= week.MOST_CALLS
    assert every_line_passes(found, plan)
    assert plan.left_out == (2,)  # nobody is free in the morning


def test_calls_are_shared_out_and_spread_over_the_week():
    found = about(people=(replace(KAMLA, every_days=2),))
    lines = week.make(found).lines
    assert {line.caller for line in lines} == {"you", "c1"}
    assert [line.day.day for line in lines] == [27, 29, 31, 2]


def test_someone_who_was_just_called_waits():
    talked = replace(KAMLA, last_talked_at="2026-12-26T05:00:00+00:00")
    assert week.make(about(people=(replace(talked, every_days=30),))).lines == ()
    [line] = week.make(about(people=(replace(talked, every_days=5),))).lines
    assert line.day == date(2026, 12, 31)


def test_unknown_times_give_a_day_and_no_made_up_time():
    unknown = replace(KAMLA, availability={"usual": [], "once": [], "away": []})
    assert week.make(about(people=(unknown,))).lines[0].at is None
    nobody_said = replace(YOU, free=())
    assert week.make(about(callers=(nobody_said,))).lines[0].at is None


def test_a_caller_in_another_country_is_planned_by_their_own_clock():
    far = Caller("c1", "Asha", "America/New_York", (free("20:30", "23:00"),))
    morning = replace(
        KAMLA,
        availability=times("07:00", "09:00")
        | {"usual": [{"days": DAILY, "from": "09:00", "to": "11:00"}]},
    )
    [line, *_] = week.make(about(people=(morning,), callers=(far,))).lines
    assert line.at == at(27, 9)  # 10:30 PM the evening before in New York
    assert week.why_not(about(people=(morning,), callers=(far,)), line) is None


def test_with_nobody_free_there_is_no_plan():
    busy = replace(YOU, free=(free("02:00", "03:00"),))
    plan = week.make(about(callers=(busy,)))
    assert (plan.lines, plan.left_out) == ((), (1,))


def test_someone_in_two_circles_is_counted_once():
    planned = frozenset({(1, date(2026, 12, 30))})
    assert week.make(about(taken=planned)).lines == ()  # one call a week, and she has it


def test_friends_get_new_pairs():
    friend = replace(KAMLA, relation="friend")
    for last in ("you", "c1"):
        found = about(kind=Kind.FRIENDS, people=(friend,), last_pairs=frozenset({(1, last)}))
        [line] = week.make(found).lines
        assert line.caller != last
        assert line.ask in week.FRIENDS_ASKS


def test_the_questions_are_the_ones_in_the_apps_words():
    words = (ROOT / "web/lib/words/en.ts").read_text("utf-8").split("  question: {")[1]
    for name, keys in (("family", week.FAMILY_ASKS), ("friends", week.FRIENDS_ASKS)):
        block = words.split(f"    {name}: {{")[1].split("    },")[0]
        assert tuple(row.split(":")[0].strip() for row in block.strip().splitlines()) == keys


# --- what the user changes

ARJUN = Caller("c2", "Arjun", "Asia/Kolkata", (free("08:00", "22:00"),))
DAYS = [SUNDAY + timedelta(days=n) for n in range(7)]
OFTEN = replace(KAMLA, every_days=2)


def calls(plan, caller=None):
    return [(one.day, one.caller) for one in plan.lines if caller in (None, one.caller)]


def test_no_time_on_given_days_leaves_the_other_days():
    found = about(callers=(YOU,), changes=(Change(caller="you", days=(DAYS[0], DAYS[2])),))
    assert week.why_not(found, GOOD) is Problem.CALLER_AWAY
    assert week.why_not(found, Line(1, "you", DAYS[1], at(28, 18))) is None
    plan = week.make(replace(found, people=(replace(KAMLA, every_days=1),)))
    assert {day for day, _ in calls(plan)} == set(DAYS) - {DAYS[0], DAYS[2]}


def test_a_change_leaves_the_calls_it_is_not_about():
    found = about(people=(OFTEN, GOPAL), callers=(YOU, ASHA, ARJUN))
    before = week.make(found).lines
    after = week.make(replace(found, changes=(Change(DAYS[2], caller="c1"),)), before)
    stay = [one for one in before if one.caller != "c1" or one.day > DAYS[2]]
    assert stay
    assert set(stay) <= set(after.lines)  # the day, the time and the question too
    assert len(after.lines) == len(before)
    assert week.make(found, before).lines == before  # nothing changed, so nothing moves


def test_one_caller_takes_over_the_calls_of_another():
    found = about(people=(OFTEN,), callers=(YOU, ARJUN))
    before = week.make(found).lines
    mine = calls(Plan(before), "you")
    assert mine
    all_week = Change(DAYS[-1], caller="you", to="c2")
    plan = week.make(replace(found, changes=(all_week,)), before)
    assert calls(plan, "you") == [] and not plan.unmet
    assert [one.day for one in plan.lines] == [one.day for one in before]
    one_day = Change(caller="you", days=(mine[0][0],), to="c2")
    plan = week.make(replace(found, changes=(one_day,)), before)
    assert calls(plan, "you") == mine[1:]
    assert (mine[0][0], "c2") in calls(plan)


def test_taking_over_works_beside_no_time_on_the_same_days():
    """ "I have exams on Monday, so give mine to Arjun", understood as two changes."""
    found = about(people=(OFTEN,), callers=(YOU, ARJUN))
    before = week.make(found).lines
    day = calls(Plan(before), "you")[0][0]
    both = (Change(caller="you", days=(day,)), Change(caller="you", days=(day,), to="c2"))
    plan = week.make(replace(found, changes=both), before)
    assert (day, "c2") in calls(plan)


def test_someone_who_is_never_free_takes_nothing_over_and_we_say_so():
    night = Caller("c3", "Dev", "Asia/Kolkata", (free("21:00", "23:00"),))
    found = about(callers=(YOU, night), changes=(Change(DAYS[-1], caller="you", to="c3"),))
    plan = week.make(found, (GOOD,))
    assert plan.lines == () and plan.left_out == (1,) and plan.unmet == (0,)


ANY_TIME = replace(KAMLA, availability=times("09:00", "20:00"))


@pytest.mark.parametrize(("part", "hour"), [("morning", 9), ("afternoon", 12), ("evening", 17)])
def test_a_wish_picks_the_part_of_the_day(part, hour):
    wish = Change(DAYS[-1], person_id=1, part=week.Part(part))
    found = about(people=(ANY_TIME,), callers=(ARJUN,), changes=(wish,))
    plan = week.make(found, week.make(replace(found, changes=())).lines)
    assert [one.at for one in plan.lines] == [at(27, hour)] and not plan.unmet


def test_a_wish_never_widens_what_is_allowed():
    """Her good times are in the evening, so the call stays there and we say so."""
    wish = Change(DAYS[-1], person_id=1, part=week.Part.MORNING)
    found = about(changes=(wish,))
    plan = week.make(found, (GOOD,))
    assert plan.lines == (replace(GOOD, ask=plan.lines[0].ask),)
    assert plan.unmet == (0,)
    for changed in ({"stopped_at": "2026-12-01T10:00:00+00:00"}, {"consent_at": None}):
        nobody = replace(found, people=(replace(KAMLA, **changed),))
        assert week.make(nobody, (GOOD,)).lines == ()
    unknown = replace(ANY_TIME, availability={"usual": [], "once": [], "away": []})
    [line] = week.make(replace(found, people=(unknown,), callers=(ARJUN,))).lines
    assert line.at is None  # still nobody's guess


def test_every_line_passes_whatever_is_changed():
    people = (OFTEN, GOPAL, replace(ANY_TIME, id=3, every_days=1))
    found = about(people=people, callers=(YOU, ASHA, ARJUN))
    before = week.make(found).lines
    options = [
        Change(DAYS[3], person_id=1),
        Change(caller="c1", days=(DAYS[1], DAYS[4])),
        Change(DAYS[-1], person_id=3, part=week.Part.EVENING),
        Change(DAYS[-1], caller="you", to="c1"),
        Change(caller="c2", days=(DAYS[2],), to="you"),
    ]
    for size in range(1, len(options) + 1):
        for chosen in combinations(options, size):
            changed = replace(found, changes=chosen)
            plan = week.make(changed, before)
            assert every_line_passes(changed, plan)
            assert len(plan.lines) <= week.MOST_CALLS


# --- the API


@pytest.fixture
def world(monkeypatch, client, database):  # noqa: F811
    monkeypatch.delenv("PLAN_AGENT_ID", raising=False)
    zone_today = datetime.now(UTC).date()
    data = {"client": client, "database": database, "circles": [], "plans": [], "gone": []}
    data |= {"reminders": database["reminders"], "forgotten": [], "today": zone_today}
    database["person"] = replace(KAMLA, every_days=1)

    async def circles_of(_user_id):
        return data["circles"]

    async def add_circle(_user_id, kind, name, callers, people):
        data["circles"].append(kept.Circle(len(data["circles"]) + 1, kind, name, callers, people))
        return len(data["circles"])

    async def forget_circle(circle_id):
        data["gone"].append(("circle", circle_id))

    async def plans_of(_user_id):
        return data["plans"]

    async def save_draft(circle_id, starts, zone, changes, plan, session, *, fresh=False):
        data["plans"] = [one for one in data["plans"] if one.in_use]
        made = kept.SavedPlan(
            uuid4(), circle_id, False, starts, zone, changes, plan.lines, plan.left_out, (), session
        )
        data["plans"].append(made)
        return made

    async def use(plan, made):
        used = replace(plan, in_use=True, reminders=tuple(made), session_id=None)
        data["plans"] = [used]

    async def drop_draft(_circle_id):
        data["plans"] = [one for one in data["plans"] if one.in_use]

    async def add_reminder(**row):
        made = Reminder(
            len(data["forgotten"]) + len(data["reminders"]) + 1,
            row["person_id"],
            date.fromisoformat(row["on_date"]),
            None,
            row["timezone"],
            row["note"],
            row["repeat"],
            datetime.now(UTC),
        )
        data["reminders"].append(made)
        return made

    async def forget_reminder(reminder_id):
        data["forgotten"].append(reminder_id)
        data["reminders"][:] = [one for one in data["reminders"] if one.id != reminder_id]

    async def forget(session):
        data["gone"].append(("session", session))
        return True

    for fake in (circles_of, add_circle, forget_circle, plans_of, save_draft, use, drop_draft):
        monkeypatch.setattr(kept, fake.__name__, fake)
    for fake in (add_reminder, forget_reminder):
        monkeypatch.setattr(store, fake.__name__, fake)
    monkeypatch.setattr(planner, "forget", forget)
    return data


FAMILY = {
    "kind": "family",
    "name": "Our family",
    "timezone": "Asia/Kolkata",
    "free": [{"days": DAILY, "from": "18:00", "to": "20:00"}],
    "callers": [{"name": "Asha", "timezone": "Asia/Dubai", "free": []}],
}
WANTED = {"timezone": "Asia/Kolkata"}


def made(world, **changed):
    return world["client"].post("/api/circles", json=FAMILY | changed)


def test_a_plan_is_only_looked_at_until_the_user_chooses_it(world):
    assert made(world).status_code == 201
    draft = world["client"].post("/api/circles/1/plan", json=WANTED).json()
    assert draft["lines"] and world["reminders"] == []
    asks = {line["ask"]: "Ask this" for line in draft["lines"]}
    body = {"id": draft["id"], "asks": asks}
    assert world["client"].post("/api/circles/1/plan/use", json=body).status_code == 200
    mine = [line for line in draft["lines"] if line["caller"] == "you"]
    assert len(world["reminders"]) == len(mine) > 0
    assert {one.note for one in world["reminders"]} == {"Ask this"}
    assert not any(one.repeat for one in world["reminders"])


def test_a_new_plan_takes_the_place_of_the_old_ones_reminders(world):
    made(world)
    for _ in range(2):
        draft = world["client"].post("/api/circles/1/plan", json=WANTED).json()
        assert draft["lines"]
        world["client"].post("/api/circles/1/plan/use", json={"id": draft["id"]})
    mine = [line for line in draft["lines"] if line["caller"] == "you"]
    assert len(world["reminders"]) == len(mine)
    assert world["forgotten"]


def test_keeping_the_old_one_drops_the_draft_and_its_session(world):
    made(world)
    world["client"].post("/api/circles/1/plan", json=WANTED)
    world["plans"][0] = replace(world["plans"][0], session_id="session-1")
    assert world["client"].delete("/api/circles/1/plan/draft").status_code == 204
    assert world["gone"] == [("session", "session-1")]
    assert world["client"].get("/api/circles/1/plan").json() == {
        "in_use": None,
        "draft": None,
        "can_say": False,
    }


def test_deleting_a_circle_touches_nobody_in_it(world, monkeypatch):
    made(world)

    async def never(*_args, **_given):
        raise AssertionError("a person was touched")

    for name in ("forget_person", "change_person", "withdraw_consent", "stop_calls"):
        monkeypatch.setattr(store, name, never)
    assert world["client"].delete("/api/circles/1").status_code == 204
    assert world["gone"] == [("circle", 1)]
    sql = (ROOT / "supabase/migrations/20261227093000_family.sql").read_text("utf-8")
    assert "alter table public.people" not in sql


def test_someone_who_says_stop_after_the_plan_is_no_longer_in_it(world):
    made(world)
    draft = world["client"].post("/api/circles/1/plan", json=WANTED).json()
    stopped = replace(world["database"]["person"], stopped_at="2026-12-26T10:00:00+00:00")
    world["database"]["person"] = stopped
    assert world["client"].get("/api/circles/1/plan").json()["draft"]["lines"] == []
    world["client"].post("/api/circles/1/plan/use", json={"id": draft["id"]})
    assert world["reminders"] == []


def test_a_circle_holds_five_callers_and_eight_friends(world):
    caller = {"name": "Asha", "timezone": "Asia/Dubai"}
    assert made(world, callers=[caller] * 5).status_code == 201
    assert made(world, callers=[caller] * 6).status_code == 422
    assert made(world, kind="friends", people=[1]).status_code == 201
    assert made(world, kind="friends", people=[2]).status_code == 404  # not on the user's list
    assert made(world, kind="friends", people=list(range(9))).status_code == 422
    assert made(world, kind="club").status_code == 422


def test_a_caller_keeps_their_key_when_the_circle_changes():
    user = store.User(1, "Rohan")
    before = kept.Circle(1, Kind.FAMILY, "Home", (YOU, ASHA), ())
    edit = module.CircleEdit(
        name="Home",
        timezone="Asia/Kolkata",
        callers=[
            {"name": "Meera", "timezone": "Asia/Kolkata"},
            {"key": "c1", "name": "Asha", "timezone": "Asia/Dubai"},
            {"key": "c1", "name": "Dev", "timezone": "Asia/Dubai"},
        ],
    )
    keys = [one.key for one in module.callers_from(user, edit, before)]
    assert keys == ["you", "c2", "c1", "c3"]


def test_plans_count_for_a_visitor(world, monkeypatch):
    async def refused(kind, _user):
        assert kind == "plan"
        return "visitor_limit"

    monkeypatch.setattr(store, "use", refused)
    made(world)
    world["database"]["user"] = replace(world["database"]["user"], is_owner=False)
    assert world["client"].post("/api/circles/1/plan", json=WANTED).status_code == 429


def test_old_sessions_are_deleted_and_tried_again_if_sarvam_is_down(monkeypatch):
    first, second, cleared = uuid4(), uuid4(), []

    async def old_sessions():
        return [(first, "a"), (second, "b")]

    async def forget(session):
        return session == "a"

    async def session_is_gone(plan_id):
        cleared.append(plan_id)

    async def forget_old_plans():
        cleared.append("old")

    for fake in (old_sessions, session_is_gone, forget_old_plans):
        monkeypatch.setattr(kept, fake.__name__, fake)
    monkeypatch.setattr(planner, "forget", forget)
    asyncio.run(module.tidy_up())
    assert cleared == [first, "old"]
