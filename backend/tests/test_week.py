"""The week's plan: every line is allowed, whoever suggested it, and the agent learns no names."""

import asyncio
import json
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import httpx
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


def test_a_plan_is_judged_by_the_rules_that_made_it():
    shared = replace(UNEVEN.lines[1], caller="c1")
    late = replace(shared, day=SUNDAY + timedelta(days=5), at=at(31, 18) + timedelta(days=1))
    good = week.cost(TWICE, [GOOD, shared])
    assert good < week.cost(TWICE, UNEVEN.lines) < week.cost(TWICE, [GOOD, late])
    assert week.cost(TWICE, []) == 0  # so the number of calls has to be compared as well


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


# --- the agent


class Agent:
    """Answers like Sarvam's Managed Agents, as far as its pages describe them."""

    def __init__(self, *turns, delete=200):
        self.turns, self.delete, self.asked = list(turns), delete, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        self.asked.append((request.method, request.url.path, body))
        if request.method == "DELETE":
            return httpx.Response(self.delete)
        if request.url.path == "/v1/conversations":
            return httpx.Response(200, json={"id": "session-1"})
        if request.url.path == "/v1/responses":
            return httpx.Response(202, json={"responseId": "r1"})
        if request.url.path.endswith("/tool-results"):
            # Not JSON: a stream of the rest of the reply. The status says the same afterwards.
            return httpx.Response(
                200, text='data: {"type":"start"}', headers={"content-type": "text/event-stream"}
            )
        turn = self.turns[0]
        if isinstance(turn, Exception):
            raise turn
        if request.url.path.endswith("/status") and "structuredOutput" not in turn:
            return httpx.Response(200, json=self.turns.pop(0))
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "completed"})
        return httpx.Response(200, json=turn)


@pytest.fixture
def agent(monkeypatch):
    monkeypatch.setenv("PLAN_AGENT_ID", "agent-1")
    monkeypatch.setattr(planner, "POLL_SECONDS", 0)
    real = httpx.AsyncClient

    def use(found: Agent) -> Agent:
        monkeypatch.setattr(
            planner.httpx,
            "AsyncClient",
            lambda **given: real(transport=httpx.MockTransport(found), **given),
        )
        return found

    return use


FOUND = about(people=(replace(KAMLA, phone_ending="4321"),))
MINE = week.make(FOUND)
# Two calls by one caller, though another is free too.
TWICE = about(people=(replace(KAMLA, every_days=3),))
UNEVEN = Plan((GOOD, Line(1, "you", SUNDAY + timedelta(days=3), at(30, 18))))


def says(day="2026-12-29", when="2026-12-29T12:30Z", who="P1", caller="C2"):
    return {"person": who, "caller": caller, "day": day, "time": when}


FIRST = says("2026-12-27", "2026-12-27T12:30Z", caller="C1")
SHARED = [FIRST, says("2026-12-30", "2026-12-30T12:30Z")]  # the second one by the other caller


def improve(found=FOUND, plan=MINE, **given):
    return asyncio.run(planner.improve(found, plan, **given))


def test_the_agent_is_off_without_its_setting(agent, monkeypatch):
    talks = agent(Agent({"structuredOutput": {"lines": [says()]}}))
    monkeypatch.delenv("PLAN_AGENT_ID")
    assert improve() is None
    assert talks.asked == []


def test_an_earlier_session_never_stays_behind(agent, monkeypatch):
    talks = agent(Agent())
    assert improve(plan=Plan(()), session="session-0") is None
    monkeypatch.delenv("PLAN_AGENT_ID")
    assert improve(session="session-0") is None
    assert [each[:2] for each in talks.asked] == [("DELETE", "/v1/conversations/session-0")] * 2


def test_a_better_plan_is_used_once_every_line_passed(agent):
    talks = agent(Agent({"structuredOutput": {"lines": SHARED}}))
    found = improve(TWICE, UNEVEN)
    assert found.session_id == "session-1"
    assert [(line.caller, line.at) for line in found.plan.lines] == [
        ("you", at(27, 18)),
        ("c1", at(30, 18)),
    ]
    assert found.plan.lines[0].ask in week.FAMILY_ASKS
    assert "endUserId" not in json.dumps(talks.asked)


@pytest.mark.parametrize(
    "lines",
    [
        # Sarvam's agent did this on 26 December: a call every day for someone due every third.
        [says(f"2026-12-{day}", f"2026-12-{day}T12:30Z", caller="C1") for day in range(27, 32)],
        [*SHARED, says("2027-01-02", "2027-01-02T12:30Z", caller="C1")],
        [FIRST],
        [FIRST, says("2026-12-30", "2026-12-30T12:30Z", caller="C1")],  # the same as ours
        [FIRST, says("2027-01-02", "2027-01-02T12:30Z")],  # shared, but three days late
    ],
    ids=["every day", "one more", "one less", "the same", "late"],
)
def test_a_plan_that_is_no_better_leaves_our_own(agent, lines):
    talks = agent(Agent({"structuredOutput": {"lines": lines}}))
    assert improve(TWICE, UNEVEN) is None
    assert talks.asked[-1][0] == "DELETE"


def test_the_plan_may_reach_someone_ours_left_out(agent):
    """And still nobody else is called more often."""
    both = about(people=(replace(KAMLA, every_days=7), replace(GOPAL, availability=times())))
    only = Plan((GOOD,), left_out=(2,))
    more = says("2026-12-28", "2026-12-28T12:30Z", who="P2")
    agent(Agent({"structuredOutput": {"lines": [FIRST, more]}}))
    assert improve(both, only).plan.left_out == ()


def test_the_agent_gets_labels_and_never_a_name_or_a_number(agent):
    talks = agent(Agent({"structuredOutput": {"lines": [says()]}}))
    child = replace(GOPAL, name="Chintu", is_adult=False)
    named = about(people=(FOUND.people[0], child))
    improve(named, week.make(named))
    sent = json.dumps(talks.asked)
    for secret in ("Kamla", "Chintu", "Rohan", "Asha", "mother", "4321", "Asia", "P2", "mood"):
        assert secret not in sent
    told = json.loads(talks.asked[1][2]["message"]["parts"][0]["text"])
    assert set(told) == {"week", "people", "callers", "could_be", "plan"}
    assert told["people"] == {"P1": {"every_days": 7, "days_since_last_talk": None}}


@pytest.mark.parametrize(
    "answer",
    [
        {"lines": [says(who="P9")]},
        {"lines": [says(caller="C9")]},
        {"lines": [says(when="2026-12-29T18:30Z")]},  # midnight
        {"lines": [says(when="2026-12-29T12:30")]},  # which clock?
        {"lines": [says(day="2027-02-01", when=None)]},
        {"lines": []},
        {"lines": "P1"},
        "a plan in words",
        None,
    ],
)
def test_a_bad_plan_leaves_our_own_and_the_session_is_deleted(agent, answer):
    talks = agent(Agent({"structuredOutput": answer}))
    assert improve() is None
    assert talks.asked[-1][:2] == ("DELETE", "/v1/conversations/session-1")


@pytest.mark.parametrize(
    "turn",
    [
        {"status": "failed", "error": {"code": "schema_mismatch"}},
        {"status": "stopped"},
        {"status": "requires_action", "requiredActions": []},
        httpx.ReadTimeout("slow"),
    ],
)
def test_no_answer_leaves_our_own_plan(agent, turn):
    talks = agent(Agent(turn))
    assert improve() is None
    assert talks.asked[-1][0] == "DELETE"


def test_an_agent_that_takes_too_long_is_not_waited_for(agent, monkeypatch):
    monkeypatch.setattr(planner, "SECONDS", 0.05)
    talks = agent(Agent(*[{"status": "in_progress"}] * 100_000))
    assert improve() is None
    assert talks.asked[-1][0] == "DELETE"


def test_check_plan_tells_the_agent_what_is_wrong(agent):
    bad = {"lines": [says(), says()]}
    call = {
        "type": "function_call",
        "requestId": "q1",
        "toolCallId": "t1",
        "name": "check_plan",
        "arguments": json.dumps(bad),
    }
    waiting = {"status": "requires_action", "requiredActions": [call]}
    talks = agent(Agent(waiting, {"structuredOutput": {"lines": SHARED}}))
    assert improve(TWICE, UNEVEN)
    [given] = [body for _, path, body in talks.asked if path.endswith("/tool-results")]
    assert given["requestId"] == "q1"
    assert json.loads(given["results"][0]["output"]) == [
        {"line": 2, "problem": "second_call_that_day"}
    ]


def test_every_built_in_tool_is_off_and_the_model_is_sarvams():
    assert planner.SETTINGS["model"] == "sarvam-105b"
    tools = planner.SETTINGS["builtin_tools"]
    assert set(tools) >= {"web_search", "sandbox", "code_mode", "subagents", "schedules"}
    assert not any(tools.values())
    assert [one["name"] for one in planner.SETTINGS["functions"]] == ["check_plan"]
    # Sarvam adds about 9,000 tokens of its own to every step. With less, it can't check its plan.
    assert planner.SETTINGS["limits"]["max_tokens_per_turn"] >= 10_000 * (planner.CHECKS + 1)
    assert planner.SETTINGS["reasoning"] == "none"  # 23 seconds with it, 4 without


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

    async def save_draft(circle_id, starts, zone, changes, lines, left_out, session):
        data["plans"] = [one for one in data["plans"] if one.in_use]
        made = kept.SavedPlan(
            uuid4(), circle_id, False, starts, zone, changes, lines, left_out, (), session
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
    assert world["client"].post("/api/circles/1/plan/use", json=body).status_code == 204
    mine = [line for line in draft["lines"] if line["caller"] == "you"]
    assert len(world["reminders"]) == len(mine) > 0
    assert {one.note for one in world["reminders"]} == {"Ask this"}
    assert not any(one.repeat for one in world["reminders"])


def test_a_new_plan_takes_the_place_of_the_old_ones_reminders(world):
    made(world)
    for _ in range(2):
        draft = world["client"].post("/api/circles/1/plan", json=WANTED).json()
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
    assert world["client"].get("/api/circles/1/plan").json() == {"in_use": None, "draft": None}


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
