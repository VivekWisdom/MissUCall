"""Reminders and moments through the API: whose they are, and that nothing is saved by itself."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest

from missucall import store
from missucall.api import app as module
from missucall.core import limits, month
from missucall.core.month import Choice
from missucall.sarvam import dictate
from missucall.sarvam import month as chooser
from missucall.stores import circles as kept

from .test_api import client, database  # noqa: F401
from .test_reminders import reminder
from .test_rules import person
from .test_voice import wav

ZONE = "Asia/Kolkata"


@pytest.fixture
def saved(monkeypatch, database):  # noqa: F811
    """Everything written."""
    rows = []

    def note(name, answer=None):
        async def fake(*given, **values):
            rows.append((name, *given, values))
            return answer

        monkeypatch.setattr(store, name, fake)

    note("add_reminder", reminder(id=7))
    for name in ("change_reminder", "forget_reminder"):
        note(name)
    for name in ("keep_moment", "forget_moment", "keep_choice"):
        note(name)
    return rows


@pytest.fixture
def heard(monkeypatch):
    """What Dictate answers, and what it was asked."""
    said = {"written": dictate.Written("Call Mammi", rough=False), "asked": []}

    async def write_down(clip, names, rules=None):
        said["asked"].append((names, rules))
        return said["written"]

    monkeypatch.setattr(dictate, "write_down", write_down)
    return said


@pytest.fixture(autouse=True)
def no_circles(monkeypatch):
    """The calls of a week plan are in test_plan_calendar.py."""

    async def none(_user_id):
        return []

    monkeypatch.setattr(kept, "circles_of", none)
    monkeypatch.setattr(kept, "plans_of", none)


@pytest.fixture(autouse=True)
def talks(monkeypatch):
    """When they talked, for the calendar."""
    found = []

    async def talks_with(person_ids):
        return [(who, when) for who, when in found if who in person_ids]

    monkeypatch.setattr(store, "talks_with", talks_with)
    return found


def new(**changes):
    day = (datetime.now(UTC) + timedelta(days=2)).date().isoformat()
    return {"person_id": 1, "date": day, "timezone": ZONE} | changes


def test_saying_a_reminder_saves_nothing(client, saved, heard):  # noqa: F811
    day = new()["date"]
    form = {"person": 1, "date": day, "time": "18:00", "repeat": None, "note": "the knee"}
    heard["written"] = dictate.Written("Call Mammi", False, json.dumps(form))
    found = client.post(f"/api/reminders/hear?timezone={ZONE}", content=wav(3)).json()
    assert (found["person_id"], found["date"], found["time"]) == (1, day, "18:00")
    assert (found["said"], found["note"]) == ("Call Mammi", "the knee")
    assert saved == []


def test_saying_a_moment_saves_nothing(client, saved, heard):  # noqa: F811
    heard["written"] = dictate.Written("Sang an old  song", rough=True)
    found = client.post("/api/people/1/moments/hear", content=wav(3)).json()
    assert found == {"text": "Sang an old song", "rough": True}
    assert saved == []


def test_someone_who_said_stop_is_not_offered_to_dictate(client, database, heard):  # noqa: F811
    database["person"] = person(stopped_at="2026-12-02T10:00:00+00:00")
    client.post(f"/api/reminders/hear?timezone={ZONE}", content=wav(3))
    [(names, rules)] = heard["asked"]
    assert names == [] and "मम्मी" not in rules


@pytest.mark.parametrize("path", [f"reminders/hear?timezone={ZONE}", "people/1/moments/hear"])
def test_silence_and_bad_clips_are_refused(client, saved, heard, path):  # noqa: F811
    heard["written"] = dictate.Written("", rough=False)
    silent = client.post(f"/api/{path}", content=wav(3))
    assert (silent.status_code, silent.json()["code"]) == (422, "silent")
    for clip, code in ((b"nothing", "unreadable"), (wav(0.2), "length"), (wav(31), "length")):
        assert client.post(f"/api/{path}", content=clip).json()["code"] == code
    assert len(heard["asked"]) == 1


@pytest.mark.parametrize("path", [f"reminders/hear?timezone={ZONE}", "people/1/moments/hear"])
def test_a_visitor_can_only_dictate_so_often(client, database, heard, monkeypatch, path):  # noqa: F811
    asked = []

    async def use(kind, _user):
        asked.append(kind)
        return limits.TooMany.YOURS

    monkeypatch.setattr(store, "use", use)
    database["user"] = store.User(2, "रोहन")
    assert client.post(f"/api/{path}", content=wav(3)).status_code == 429
    assert asked == [limits.Kind.DICTATE] and heard["asked"] == []


def test_a_reminder_is_saved_on_the_users_clock(client, saved):  # noqa: F811
    sent = new(time="18:30", note="  the   knee ", repeat="weekly")
    assert client.post("/api/reminders", json=sent).status_code == 201
    [(name, values)] = saved
    assert name == "add_reminder"
    assert values == {
        "person_id": 1,
        "on_date": sent["date"],
        "at_time": "18:30",
        "timezone": ZONE,
        "note": "the knee",
        "repeat": "weekly",
    }


def test_no_reminder_for_someone_who_said_stop_or_is_not_theirs(client, database, saved):  # noqa: F811
    assert client.post("/api/reminders", json=new(person_id=9)).status_code == 404
    database["person"] = person(stopped_at="2026-12-02T10:00:00+00:00")
    assert client.post("/api/reminders", json=new()).status_code == 409
    assert saved == []


@pytest.mark.parametrize(
    "wrong",
    [{"date": "2020-01-01"}, {"date": "2199-01-01"}, {"timezone": "Mars"}, {"repeat": "yearly"}]
    + [{"time": "25:00"}, {"note": "x" * 201}, {"consent_at": "now"}],
)
def test_a_wrong_reminder_is_refused(client, saved, wrong):  # noqa: F811
    assert client.post("/api/reminders", json=new(**wrong)).status_code == 422
    assert saved == []


def test_only_their_own_reminders_can_be_changed(client, database, saved):  # noqa: F811
    database["reminders"] = [reminder()]
    assert client.put("/api/reminders/2", json=new()).status_code == 404
    assert client.delete("/api/reminders/2").status_code == 404
    assert client.get("/api/reminders/2/file").status_code == 404
    assert client.put("/api/reminders/1", json=new()).status_code == 204
    assert client.delete("/api/reminders/1").status_code == 204
    assert [name for name, *_ in saved] == ["change_reminder", "forget_reminder"]


def test_there_is_a_most(client, database, saved):  # noqa: F811
    database["reminders"] = [reminder(id=n) for n in range(limits.REMINDERS)]
    assert client.post("/api/reminders", json=new()).status_code == 429
    assert saved == []


def test_finished_ones_make_room(client, database, saved):  # noqa: F811
    database["person"] = person(last_talked_at=datetime.now(UTC).isoformat())
    database["reminders"] = [reminder(id=n) for n in range(limits.REMINDERS)]
    assert client.post("/api/reminders", json=new()).status_code == 201
    assert [name for name, *_ in saved] == ["forget_reminder"] * limits.REMINDERS + ["add_reminder"]


def test_changing_one_makes_it_new_again(monkeypatch):
    sent = []

    async def send(_method, _table, **request):
        sent.append(request["json"])
        return []

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.change_reminder(1, note="x"))
    assert "set_at" in sent[0]


def test_a_reminder_does_not_let_anyone_be_rung(client, database):  # noqa: F811
    database["person"] = person(consent_at=None)
    database["reminders"] = [reminder()]
    [entry] = client.get(f"/api/calendar?timezone={ZONE}").json()["ahead"]
    assert entry["kind"] == "reminder"
    refused = client.post("/api/calls", json={"person_id": 1})
    assert (refused.status_code, refused.json()["detail"]) == (409, "no_consent")


def test_the_calendar_shows_each_day_they_talked_once(client, talks):  # noqa: F811
    late = datetime(2026, 12, 20, 20, 0, tzinfo=UTC)  # already the 21st in India
    talks += [(1, late), (1, late + timedelta(hours=2)), (1, late + timedelta(days=2))]
    found = client.get(f"/api/calendar?timezone={ZONE}").json()["talked"]
    assert [(one["name"], one["date"]) for one in found] == [
        ("मम्मी", "2026-12-21"),
        ("मम्मी", "2026-12-23"),
    ]


def test_someone_who_said_stop_is_nowhere_in_the_calendar(client, database, talks):  # noqa: F811
    database["person"] = person(stopped_at="2026-12-02T10:00:00+00:00")
    database["reminders"] = [reminder()]
    talks.append((1, datetime.now(UTC)))
    empty = {"ahead": [], "talked": [], "planned": []}
    assert client.get(f"/api/calendar?timezone={ZONE}").json() == empty


def test_today_and_the_file_show_it(client, database):  # noqa: F811
    database["reminders"] = [reminder(note="the knee")]  # it was missed, so it shows today
    [mine] = client.get("/api/today").json()["reminders"]
    assert (mine["name"], mine["time"], mine["reminder"]["note"]) == ("मम्मी", "18:00", "the knee")
    found = client.get("/api/reminders/1/file")
    assert found.headers["content-type"].startswith("text/calendar")
    assert "SUMMARY:📞 मम्मी" in found.text
    assert "URL:http://testserver/ring?person=1" in found.text.replace("https", "http")


def test_the_same_time_is_offered_and_saving_it_gives_the_file(client, database, saved):  # noqa: F811
    path = f"/api/people/1/same-time?timezone={ZONE}"
    assert client.get(path).json() is None  # the practice person
    began = datetime.now(UTC) - timedelta(minutes=50)
    database["person"] = person(last_talked_at=began.isoformat())
    offer = client.get(path).json()
    local = began.astimezone(ZoneInfo(ZONE))
    assert offer["date"] == (local.date() + timedelta(days=7)).isoformat()
    assert offer["time"] == f"{local.hour:02}:{local.minute // 15 * 15:02}"
    assert offer["moved"] is False
    sent = new(date=offer["date"], time=offer["time"], repeat="weekly")
    assert client.post("/api/reminders", json=sent).json() == {"id": 7}
    assert saved[0][1]["repeat"] == "weekly"
    database["reminders"] = [reminder(repeat="weekly")]
    assert client.get(path).json() is None  # they have one now
    assert client.get("/api/people/9/same-time?timezone=" + ZONE).status_code == 404


def test_it_says_when_a_time_does_not_suit_them(client, database):  # noqa: F811
    path = f"/api/people/1/fits?timezone={ZONE}&date=2027-01-03&time="
    database["person"] = person()
    assert client.get(path + "18:00").json() == {"suits": None, "outside_hours": False}
    assert client.get(path + "21:30").json() == {"suits": None, "outside_hours": True}
    sundays = {"usual": [{"days": [6], "from": "17:00", "to": "19:00"}], "once": [], "away": []}
    database["person"] = person(availability=sundays)
    assert client.get(path + "18:00").json()["suits"] is True
    assert client.get(path + "19:00").json()["suits"] is False
    assert client.get(path + "late").status_code == 422


@pytest.fixture
def remembered(monkeypatch):
    """Two lines the user kept, and an open model that is counted."""
    now = datetime.now(UTC)
    data = {"asked": 0, "kept": None, "choice": Choice((1, 0), "A song and a goat")}

    async def past_recaps(_person_id):
        return []

    async def moments_of(_person_id):
        return [store.Moment(1, "The goat ate it", now), store.Moment(2, "Sang a song", now)]

    async def talks_of(_person_id):
        return [now]

    async def chosen_before(_person_id, _language, _key):
        return data["kept"]

    async def choose(_sarvam, _lines, _language):
        data["asked"] += 1
        return data["choice"]

    for fake in (past_recaps, moments_of, talks_of, chosen_before):
        monkeypatch.setattr(store, fake.__name__, fake)
    monkeypatch.setattr(chooser, "choose", choose)
    monkeypatch.setattr(module.voice, "client", lambda: None)
    return data


def test_the_month_shows_lines_as_they_were_saved(client, saved, remembered):  # noqa: F811
    [page] = client.get("/api/month").json()
    assert (page["title"], page["by_model"]) == ("A song and a goat", True)
    assert {line["text"] for line in page["lines"]} == {"Sang a song", "The goat ate it"}
    assert not {"mood", "mood_reason", "outcome"} & page.keys()
    assert [name for name, *_ in saved] == ["keep_choice"]


def test_the_model_is_asked_once_for_the_same_lines(client, saved, remembered):  # noqa: F811
    remembered["kept"] = Choice((0, 1), "Kept")
    assert client.get("/api/month").json()[0]["title"] == "Kept"
    assert remembered["asked"] == 0 and saved == []


def test_the_month_works_without_the_model(client, saved, remembered):  # noqa: F811
    remembered["choice"] = None
    [page] = client.get("/api/month").json()
    assert (page["title"], page["by_model"], len(page["lines"])) == (None, False, 2)
    assert saved == []  # so that it is asked again next time


def test_a_visitor_over_the_limit_still_gets_the_page(
    client,  # noqa: F811
    database,  # noqa: F811
    remembered,
    monkeypatch,
):
    async def use(_kind, _user):
        return limits.TooMany.YOURS

    monkeypatch.setattr(store, "use", use)
    database["user"] = store.User(2, "रोहन")
    assert client.get("/api/month").json()[0]["by_model"] is False
    assert remembered["asked"] == 0


def test_one_line_is_not_a_page(client, remembered, monkeypatch):  # noqa: F811
    async def moments_of(_person_id):
        return [store.Moment(1, "Alone", datetime.now(UTC))]

    monkeypatch.setattr(store, "moments_of", moments_of)
    assert client.get("/api/month").json() == []


def test_only_real_text_is_kept(client, saved, remembered):  # noqa: F811
    for wrong in ("", "   ", "x" * (month.MOMENT_LENGTH + 1)):
        assert client.post("/api/people/1/moments", json={"text": wrong}).status_code == 422
    assert client.post("/api/people/2/moments", json={"text": "hers"}).status_code == 404
    assert client.post("/api/people/1/moments", json={"text": " a  song "}).status_code == 204
    assert [row[:4] for row in saved] == [("keep_moment", 1, "a song", False)]


def test_deleting_a_moment_deletes_the_title_about_it(monkeypatch):
    sent = []

    async def send(method, table, **request):
        sent.append((method, table, request["params"]["person_id"]))
        return []

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.forget_moment(4, 7))
    assert sent == [("DELETE", "moments", "eq.4"), ("DELETE", "months", "eq.4")]


# --- what goes to Dictate


def answering(monkeypatch, *answers):
    """Stands in for Sarvam. Returns the requests it got."""
    got, left = [], list(answers)

    def handle(request):
        got.append(request)
        status, body = left.pop(0)
        return httpx.Response(status, json=body)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handle), **kw)
    )
    monkeypatch.setattr(dictate, "RETRY_AFTER", 0)
    return got


def test_dictate_gets_the_names_and_no_empty_fields(monkeypatch):
    body = {"text": " Hello. ", "degraded": None, "output": None}
    got = answering(monkeypatch, (200, body))
    found = asyncio.run(dictate.write_down(b"clip", ["Nani", "Nani"]))
    assert found == dictate.Written("Hello.", rough=False)
    sent = got[0].content.decode()
    assert '[{"word": "Nani"}]' in sent and "output_rules" not in sent
    assert str(got[0].url) == "https://api.sarvam.ai/v2/dictate"


def test_dictate_is_asked_again_when_it_is_busy(monkeypatch):
    body = {"text": "um hello", "degraded": "x", "output": {"text": "{}", "degraded": "y"}}
    got = answering(monkeypatch, (429, {}), (200, body))
    found = asyncio.run(dictate.write_down(b"clip", [], "rules"))
    assert found == dictate.Written("um hello", rough=True, form=None)
    assert len(got) == 2 and b"vocabulary" not in got[1].content


def test_a_failed_dictation_is_an_error_and_not_an_empty_form(monkeypatch):
    answering(monkeypatch, (400, {}))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(dictate.write_down(b"clip", []))
