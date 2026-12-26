"""A plan in the app's calendar: only one that is in use, without doubles, and never a claim that
someone else's call took place."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from .test_planner import DAILY, YES, ZONE, Home

EMPTY = {"ahead": [], "talked": [], "planned": []}


@pytest.fixture
def home(world):
    return Home(world)


def calendar(home, zone=ZONE):
    return home.me.get("/api/calendar", params={"timezone": zone}).json()


def reminders(home):
    return [one for one in calendar(home)["ahead"] if one["reminder"]]


def every_call(home):
    """Who is called on which day, by anyone."""
    found = calendar(home)
    return [(one["person_id"], one["date"]) for one in reminders(home) + found["planned"]]


def test_a_draft_never_touches_the_calendar(home):
    before = calendar(home)
    home.plan()
    assert calendar(home) == before
    assert before["planned"] == [] and not reminders(home)


def test_using_it_shows_the_users_calls_and_the_others(home):
    draft = home.plan()
    used = home.use()
    mine = [one for one in draft["lines"] if one["caller"] == "you"]
    others = [one for one in draft["lines"] if one["caller"] != "you"]
    assert mine and others
    assert used == {
        "day": min(one["date"] for one in draft["lines"]),
        "yours": len(mine),
        "others": len(others),
    }
    shown = calendar(home)
    assert [(one["person_id"], one["date"], one["time"]) for one in reminders(home)] == [
        (one["person_id"], one["date"], one["time"]) for one in mine
    ]
    assert [(one["caller_name"], one["name"], one["date"]) for one in shown["planned"]] == [
        (one["caller_name"], one["name"], one["date"]) for one in others
    ]
    # Nothing says whether it took place, and nothing in it could ring anyone or remind of it.
    assert set(shown["planned"][0]) == {
        *("circle_id", "person_id", "name", "caller_name"),
        *("ask", "date", "time", "time_there", "their_day"),
    }
    assert len(home.world.db.rows("reminders")) == len(mine)
    assert home.world.told == [] and home.world.pushed == []


def test_changing_it_and_using_it_again_leaves_no_doubles(home):
    first = home.plan()
    home.use()
    before = set(every_call(home))
    gone = {"until": str(home.days[3]), "caller": "you"}
    second = home.plan([gone])
    assert set(every_call(home)) == before  # still a draft
    home.use()
    after = every_call(home)
    assert len(after) == len(set(after)) == len(second["lines"]) == len(first["lines"])
    assert not [one for one in reminders(home) if one["date"] <= str(home.days[3])]
    home.plan(fresh=True)
    home.use()
    assert len(every_call(home)) == len(set(every_call(home)))


def test_the_users_own_reminders_are_never_touched(home):
    row = {"person_id": home.kamla["id"], "timezone": ZONE, "note": "her knee", "repeat": None}
    own = [
        row | {"date": str(home.days[1]), "time": "11:15"},
        row | {"date": str(home.days[5]), "time": None, "repeat": "weekly"},
    ]
    for each in own:
        assert home.me.post("/api/reminders", json=each).status_code == 201
    saved = [dict(one) for one in home.world.db.rows("reminders")]
    for changes in ([], [{"until": str(home.days[2]), "caller": "c1"}], []):
        home.plan(changes)
        home.use()
        assert home.world.db.rows("reminders")[:2] == saved
    # Nor does the plan add a second one beside them.
    theirs = [one["date"] for one in reminders(home) if one["person_id"] == home.kamla["id"]]
    assert len(theirs) == len(set(theirs))


def test_todays_calls_stay_when_a_new_plan_starts_tomorrow(home):
    home.plan()
    home.use()
    [plan] = home.world.db.rows("week_plans")
    today = str(home.starts - timedelta(days=1))
    kavya = next(one for one in plan["lines"]["calls"] if one["caller"] == "c1")
    kavya |= {"day": today, "at": None}
    plan["starts"] = today
    home.plan([{"until": str(home.days[1]), "caller": "c1"}])
    home.use()
    planned = calendar(home)["planned"]
    assert (planned[0]["caller_name"], planned[0]["date"]) == ("Kavya", today)
    assert len(every_call(home)) == len(set(every_call(home)))


def test_a_day_that_is_over_shows_none(home):
    home.plan()
    home.use()
    [plan] = home.world.db.rows("week_plans")
    for one in plan["lines"]["calls"]:
        one |= {"day": str(home.starts - timedelta(days=3)), "at": None}
    assert calendar(home)["planned"] == []


def second_circle(home):
    """Friends who also call Papa, and Gopal, who is new."""
    good = {"usual": [{"days": DAILY, "from": "09:00", "to": "20:00"}], "once": [], "away": []}
    gopal = home.person("Gopal", relation="friend", every_days=2, consent_at=YES, availability=good)
    free = [{"days": DAILY, "from": "08:00", "to": "22:00"}]
    new = {"kind": "friends", "name": "School", "timezone": ZONE, "free": []}
    new |= {"people": [home.papa["id"], gopal["id"]]}
    new |= {"callers": [{"name": "Dev", "timezone": ZONE, "free": free}]}
    made = home.me.post("/api/circles", json=new).json()
    return f"/api/circles/{made['id']}/plan"


@pytest.mark.parametrize("both_first", [False, True])
def test_two_circles_on_one_day(home, both_first):
    """Both show, but nobody is called twice that day, whichever draft was made first."""
    first = home.path
    if both_first:
        other = second_circle(home)
        home.plan()
    else:
        home.plan()
        home.use()
        other = second_circle(home)
    home.path = other
    draft = home.plan()
    if both_first:
        home.path = first
        home.use()
        home.path = other
    home.use()
    calls = every_call(home)
    assert len(calls) == len(set(calls))
    circles = {one["circle_id"] for one in calendar(home)["planned"]}
    if not both_first:
        assert draft["lines"] and len(circles) == 2
        days = [
            {one["date"] for one in calendar(home)["planned"] if one["circle_id"] == circle}
            for circle in circles
        ]
        assert days[0] & days[1]


@pytest.mark.parametrize("stop", ["stopped_at", "stop_heard_at"])
def test_someone_who_said_stop_after_the_plan_disappears(home, stop):
    home.plan()
    home.use()
    assert {who for who, _ in every_call(home)} == {home.papa["id"], home.kamla["id"]}
    for one in (home.papa, home.kamla):
        one[stop] = datetime.now(ZoneInfo(ZONE)).isoformat()
    assert calendar(home)["planned"] == []
    if stop == "stopped_at":
        assert calendar(home) == EMPTY


def test_a_call_that_is_on_another_date_for_the_user(home, world):
    """Morning in India is the evening before in New York, where this user is."""
    zone = "America/New_York"
    home.plan()
    home.use()
    [plan] = world.db.rows("week_plans")
    call = next(one for one in plan["lines"]["calls"] if one["caller"] == "c1")
    day = date.fromisoformat(call["day"])
    call["at"] = datetime(day.year, day.month, day.day, 9, tzinfo=ZoneInfo(ZONE)).isoformat()
    [there] = [one for one in calendar(home, zone)["planned"] if one["their_day"] == str(day)]
    assert there["date"] == str(day - timedelta(days=1))
    assert there["time_there"] == "09:00" and there["time"] in ("22:30", "23:30")
    [here] = [one for one in calendar(home)["planned"] if one["their_day"] == str(day)]
    assert (here["date"], here["time"], here["time_there"]) == (str(day), "09:00", None)


def test_the_users_own_call_on_another_date_is_replaced_too(world):
    """The user's reminder is the evening before the plan's first day, and must not stay."""
    home = Home(world)
    zone = "America/New_York"
    row = world.db.rows("circles")[0]
    row["callers"] = [
        one | {"timezone": zone, "free": [{"days": DAILY, "from": "20:00", "to": "23:45"}]}
        for one in row["callers"]
        if one["key"] == "you"
    ]
    morning = [{"days": DAILY, "from": "09:00", "to": "10:00"}]
    for one in (home.papa, home.kamla):
        one["availability"] = {"usual": morning, "once": [], "away": []}
    for _ in range(3):
        answer = home.me.post(home.path, json={"timezone": zone, "fresh": True})
        draft = answer.json()
        assert draft["lines"]
        assert home.me.post(f"{home.path}/use", json={"id": draft["id"]}).status_code == 200
        shown = sorted((one["person_id"], one["date"], one["time"]) for one in _mine(home, zone))
        assert shown == sorted(
            (one["person_id"], one["date"], one["time"]) for one in draft["lines"]
        )


def _mine(home, zone):
    return [one for one in calendar(home, zone)["ahead"] if one["reminder"]]


def test_a_deleted_call_stays_deleted_until_a_new_plan(home):
    home.plan()
    home.use()
    theirs, mine = calendar(home)["planned"][0], reminders(home)[0]
    path = f"{home.path}/calls/{theirs['person_id']}/{theirs['their_day']}"
    assert home.me.delete(path).status_code == 204
    assert home.me.delete(f"/api/reminders/{mine['reminder']['id']}").status_code == 204
    gone = {(one["person_id"], one["date"]) for one in (theirs, mine)}
    assert not gone & set(every_call(home))
    listed = home.me.get(home.path).json()["in_use"]["lines"]  # nor in the text for the family
    assert not gone & {(one["person_id"], one["date"]) for one in listed}
    home.plan(fresh=True)
    home.use()
    assert every_call(home)


def test_the_users_own_call_is_deleted_as_a_reminder_only(home):
    """Else the plan would lose it and the calendar would still show it."""
    home.plan()
    home.use()
    before, mine = every_call(home), reminders(home)[0]
    home.me.delete(f"{home.path}/calls/{mine['person_id']}/{mine['date']}")
    assert every_call(home) == before


def test_another_users_calls_are_out_of_reach(home):
    home.plan()
    home.use()
    other = home.world.account("Tara")
    call = calendar(home)["planned"][0]
    path = f"{home.path}/calls/{call['person_id']}/{call['their_day']}"
    assert other.delete(path).status_code == 404
    assert other.get("/api/calendar", params={"timezone": ZONE}).json()["planned"] == []


def test_a_call_without_a_time_says_so(home):
    for one in (home.papa, home.kamla):
        one["availability"] = {"usual": [], "once": [], "away": []}
    home.plan()
    home.use()
    assert reminders(home) and all(one["ask_time"] for one in reminders(home))
    assert all(one["time"] is None for one in calendar(home)["planned"])
    own = {"person_id": home.papa["id"], "timezone": ZONE, "date": str(home.days[6])}
    home.me.post("/api/reminders", json=own)
    assert [one["ask_time"] for one in reminders(home)][-1] is False


def test_a_plan_saved_before_these_changes_still_opens(home):
    home.plan()
    home.use()
    [plan] = home.world.db.rows("week_plans")
    plan["lines"] = {key: plan["lines"][key] for key in ("calls", "left_out")}
    plan["changes"] = [{"until": str(home.days[0]), "person_id": None, "caller": "c1"}]
    in_use = home.me.get(home.path).json()["in_use"]
    assert in_use["lines"] and in_use["changes"][0]["until"] == str(home.days[0])
    assert calendar(home)["planned"]


@pytest.mark.parametrize(
    "bad",
    [
        {"until": "2026-12-30"},
        {"until": "2026-12-30", "caller": "c1", "person_id": 1},
        {"caller": "c1"},
        {"caller": "c1", "part": "morning"},
        {"person_id": 1, "part": "midnight"},
        {"caller": "c1", "to": "c1"},
        {"person_id": 1, "to": "c1"},
        {"caller": "c1", "until": "2026-12-30", "days": ["2026-12-30"]},
    ],
)
def test_a_change_that_makes_no_sense_is_refused(home, bad):
    body = {"timezone": ZONE, "changes": [bad]}
    assert home.me.post(home.path, json=body).status_code == 422


def test_a_change_about_nobody_here_is_dropped(home):
    ghost = [{"until": str(home.days[2]), "person_id": 9999}, {"caller": "c1", "to": "c9"}]
    assert home.plan(ghost)["changes"] == []
