"""Who can start, answer, watch and join a call."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sarvamai.core.api_error import ApiError

from missucall import store
from missucall.api import app as module
from missucall.config import agent_name
from missucall.core import limits, recap
from missucall.core.age import AgeGroup
from missucall.core.language import Language
from missucall.core.openings import Style, Voice
from missucall.core.recap import Mood
from missucall.core.setup import SetupStep
from missucall.core.today import PastCall
from missucall.rooms import CallStatus
from missucall.stores import accounts, own_phones

from .test_rules import NOON, person
from .test_voice import wav


@pytest.fixture
def database(monkeypatch):
    """An in-memory stand-in for Supabase."""
    data = {
        "person": person(is_practice=True),
        "calls": {},
        "answers": 0,
        "active": 0,
        "reminders": [],
        "user": store.User(1, "रोहन", is_owner=True),
    }

    async def people_of(_user_id):
        return [(data["person"], [])]

    async def find_user(_key):
        return data["user"]

    async def practice_person(_user):
        return data["person"]

    async def find_person(_user_id, person_id):
        return data["person"] if person_id == data["person"].id else None

    async def new_call(_person_id):
        call_id = uuid4()
        data["calls"][call_id] = datetime.now(UTC)
        return call_id

    async def find_call(call_id):
        if call_id not in data["calls"]:
            return None
        return store.Call(
            call_id, data["calls"][call_id], data["person"], data["user"], data["answers"]
        )

    async def take_answer(_call):
        data["answers"] += 1
        return True

    async def active_calls(_livekit):
        return data["active"]

    async def reminders_of(_user_id, reminder_id=None):
        return [one for one in data["reminders"] if reminder_id in (None, one.id)]

    monkeypatch.setattr(module, "active_calls", active_calls)
    for fake in (
        people_of,
        take_answer,
        find_user,
        practice_person,
        find_person,
        new_call,
        find_call,
        reminders_of,
    ):
        monkeypatch.setattr(store, fake.__name__, fake)
    return data


@pytest.fixture
def client(monkeypatch, database):
    monkeypatch.setenv("LOCAL_OWNER", "1")
    monkeypatch.setenv("LIVEKIT_URL", "wss://example.test")
    monkeypatch.setenv("LIVEKIT_API_KEY", "key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "s" * 32)
    return TestClient(module.app)


@pytest.fixture
def room_state(monkeypatch):
    """Sets what LiveKit reports about the room."""
    current = {}

    async def read_status(_livekit, _call_id):
        return current.get("status")

    monkeypatch.setattr(module, "read_status", read_status)
    return current


def claims(access):
    return jwt.decode(access["token"], options={"verify_signature": False})


def test_answering_opens_one_room_for_the_microphone_only(client):
    call = client.post("/api/calls").json()
    assert call["language"] == "hi"  # the link follows what is saved, not what a page last showed
    found = claims(client.post(f"/api/calls/{call['id']}/answer").json())
    assert found["sub"] == "relative"
    assert found["video"]["room"] == f"call-{call['id']}"
    assert found["video"]["canPublishSources"] == ["microphone"]
    assert found["video"]["canPublishData"] is False
    assert found["exp"] - found["nbf"] <= 120
    assert found["roomConfig"]["agents"][0]["agentName"] == agent_name()


@pytest.mark.parametrize(
    ("now_true", "reason"),
    [
        ({"stopped_at": "2026-12-25T10:00:00+00:00", "is_practice": True}, "stopped"),
        ({"consent_at": None}, "no_consent"),
    ],
)
def test_a_refused_person_cannot_be_rung_or_answer(client, database, now_true, reason):
    call = client.post("/api/calls").json()
    database["person"] = person(**now_true)
    for path in ("/api/calls", f"/api/calls/{call['id']}/answer"):
        response = client.post(path)
        assert (response.status_code, response.json()["detail"]) == (409, reason)


def test_a_link_works_only_for_a_real_and_recent_call(client, database):
    assert client.post(f"/api/calls/{uuid4()}/answer").status_code == 404
    call = client.post("/api/calls").json()
    database["calls"][UUID(call["id"])] -= timedelta(hours=2)
    assert client.post(f"/api/calls/{call['id']}/answer").status_code == 404


def test_no_call_starts_when_the_database_is_down(client, monkeypatch):
    async def down(*_args):
        raise store.StoreError("no answer")

    monkeypatch.setattr(store, "find_user", down)
    assert client.post("/api/calls").status_code == 503


def test_a_recap_needs_the_host_key_and_shows_a_trend_only_after_three(client, monkeypatch):
    moods = [Mood.LOW, Mood.LOW]
    row = {
        "id": str(uuid4()),
        "is_sample": False,
        "recap": "ready",
        "mood": "low",
        "mood_reason": "Not sleeping well.",
        "question": None,
        "suggested_at": None,
        "person_id": 1,
        "created_at": "2026-12-25T10:00:00+00:00",
        "memories": [{"kind": "fact", "text": "Not sleeping well."}],
        "translations": {},
    }

    async def read_recap(_call_id):
        return row

    async def recent_moods(_person_id, until):
        return moods

    monkeypatch.setattr(store, "read_recap", read_recap)
    monkeypatch.setattr(store, "recent_moods", recent_moods)
    call = client.post("/api/calls").json()
    path = f"/api/calls/{call['id']}/recap"
    assert client.get(path, headers={"X-Host-Key": "wrong"}).status_code == 403
    mine = {"X-Host-Key": call["host_key"]}
    found = client.get(path, headers=mine).json()
    assert (found["mood"], found["trend"], found["call_today"]) == ("low", [], True)
    assert found["mood_reason_code"] is None  # it comes from their notes
    row["mood_reason"] = recap.TELL_YOU_THEMSELVES
    found = client.get(path, headers=mine).json()
    assert found["mood_reason"] == recap.TELL_YOU_THEMSELVES
    assert found["mood_reason_code"] == "theirs_to_tell"  # for screens in another language
    moods.append(Mood.OKAY)
    assert client.get(path, headers=mine).json()["trend"] == ["okay", "low", "low"]


@pytest.mark.parametrize(("outcome", "state"), [(None, "writing"), ("companion", "none")])
def test_a_call_with_nothing_said_does_not_wait_for_a_recap(client, monkeypatch, outcome, state):
    async def read_recap(_call_id):
        return {"recap": "none", "outcome": outcome}

    monkeypatch.setattr(store, "read_recap", read_recap)
    call = client.post("/api/calls").json()
    path, mine = f"/api/calls/{call['id']}/recap", {"X-Host-Key": call["host_key"]}
    assert client.get(path, headers=mine).json()["state"] == state


def test_the_relative_cannot_act_as_the_host(client, room_state):
    room_state["status"] = CallStatus("checking_me")
    call, other = client.post("/api/calls").json(), client.post("/api/calls").json()
    wrong = {"X-Host-Key": other["host_key"]}
    path = f"/api/calls/{call['id']}"
    assert client.get(path, headers=wrong).status_code == 403
    assert client.post(f"{path}/join", headers=wrong).status_code == 403
    assert client.post(f"{path}/decline", headers=wrong).status_code == 403
    assert client.get(path).status_code == 422


@pytest.mark.parametrize(
    ("state", "allowed"),
    [
        ("opening", False),
        ("checking_them", False),
        ("checking_me", True),
        ("companion", True),
        ("sharing", True),
        ("wrap_up", False),
        ("ended", False),
    ],
)
def test_host_joins_only_once_they_are_free(client, room_state, state, allowed):
    call = client.post("/api/calls").json()
    room_state["status"] = CallStatus(state)
    response = client.post(
        f"/api/calls/{call['id']}/join", headers={"X-Host-Key": call["host_key"]}
    )
    assert response.status_code == (200 if allowed else 409)
    if allowed:
        assert claims(response.json())["sub"] == "host"


# --- people


@pytest.fixture
def writes(monkeypatch):
    """Everything the API writes about people and voices, in order."""
    made = []
    names = "change_person record_consent add_person forget_user forget_voice save_voice"
    for name in f"{names} set_voice_consent they_talked".split():

        async def write(*args, _name=name, **values):
            made.append((_name, args, values))
            return person(**values) if _name == "add_person" else None

        monkeypatch.setattr(store, name, write)
    return made


NEW = {
    "name": "नानी",
    "relation": "grandparent",
    "age_group": "60_74",
    "timezone": "Asia/Kolkata",
}


def test_someone_new_cannot_be_rung_until_they_agree(client, database, writes):
    database["person"] = person(consent_at=None)
    assert client.post("/api/calls", json={"person_id": 1}).json()["detail"] == "no_consent"
    assert client.post("/api/people/1/consent", json={"agreed": False}).status_code == 422
    assert client.post("/api/people/1/consent", json={}).status_code == 422
    assert writes == []
    assert client.post("/api/people/1/consent", json={"agreed": True}).status_code == 204
    assert [name for name, *_ in writes] == ["record_consent"]


def test_only_a_stop_we_heard_can_be_made_final_by_the_user(client, database, monkeypatch):
    stopped = []

    async def stop(person_id):
        stopped.append(person_id)

    async def nothing(_person_id):
        return []

    monkeypatch.setattr(store, "stop_calls", stop)
    monkeypatch.setattr(store, "past_recaps", nothing)
    monkeypatch.setattr(store, "latest_calls", nothing)
    assert client.post("/api/people/1/stopped").status_code == 409
    database["person"] = person(stop_heard_at="2026-12-02T10:00:00+00:00")
    assert client.get("/api/people/1").json()["may_have_stopped"] is True
    assert client.post("/api/people/1/stopped").status_code == 204
    assert stopped == [1]


def test_consent_cannot_undo_stop_calling_me(client, database, writes):
    database["person"] = person(stopped_at="2026-12-02T10:00:00+00:00")
    response = client.post("/api/people/1/consent", json={"agreed": True})
    assert (response.status_code, writes) == (409, [])


@pytest.mark.parametrize(
    "field",
    ["consent_at", "stopped_at", "stop_heard_at", "mood_refused_at", "is_practice", "is_adult"],
)
def test_the_user_cannot_set_what_only_the_person_decides(client, writes, field):
    assert client.patch("/api/people/1", json={field: None}).status_code == 422
    assert client.post("/api/people", json=NEW | {field: None}).status_code == 422
    assert writes == []


@pytest.mark.parametrize(
    "bad",
    [
        {"name": "मम्मी। यह रोहन खुद है"},
        {"relation": "{user}"},
        {"timezone": "Mars/Base"},
        {"language": "es"},
        {"every_days": 0},
        {"opening_style": "angry"},
        {"last_talked_on": "2999-01-01"},
    ],
)
def test_bad_details_are_refused(client, writes, bad):
    assert client.patch("/api/people/1", json=bad).status_code == 422
    assert client.post("/api/people", json=NEW | bad).status_code == 422
    assert writes == []


def test_a_language_that_is_switched_off_cannot_be_chosen(client, monkeypatch, writes):
    monkeypatch.setattr(module, "OFFERED", (Language.HINDI, Language.ENGLISH))
    assert client.patch("/api/people/1", json={"language": "bn"}).status_code == 422
    assert client.post("/api/people", json=NEW | {"language": "bn"}).status_code == 422
    assert client.get("/api/me").json()["call_languages"] == ["hi", "en"]
    assert writes == []


@pytest.mark.parametrize(
    ("now", "edit", "saved"),
    [
        ({}, {"language": "en"}, "Mammi"),
        ({}, {"language": "bn", "name": "मम्मी"}, "মাম্মি"),  # a form may send the name back as it was
        ({"name": "Mammi", "language": "en"}, {"language": "hi"}, "मम्मी"),
        ({"name": "शीला"}, {"language": "bn"}, "शीला"),  # typed by the user
        ({}, {"language": "bn", "name": "Mammi"}, "Mammi"),  # typed just now
        ({"name": "Mammi"}, {"language": "hi"}, "Mammi"),  # the language didn't change
        ({"is_practice": False}, {"language": "bn"}, "मम्मी"),  # a real person
    ],
)
def test_only_a_made_up_name_follows_the_language(
    client, monkeypatch, database, writes, now, edit, saved
):
    monkeypatch.setattr(module, "OFFERED", tuple(Language))
    database["person"] = person(**{"is_practice": True} | now)
    assert client.patch("/api/people/1", json=edit).status_code == 204
    [(_, _, values)] = writes
    assert values["language"] == edit["language"]
    assert values.get("name", database["person"].name) == saved


def test_the_language_of_the_screens_is_the_users_own(client, database, monkeypatch):
    saved = []

    async def change_user(user_id, **values):
        saved.append((user_id, values))

    monkeypatch.setattr(store, "change_user", change_user)
    database["user"] = replace(database["user"], setup_step=SetupStep.DONE)
    assert client.get("/api/me").json()["language"] == "en"
    assert client.patch("/api/me", json={"language": "bn"}).status_code == 204
    assert client.patch("/api/me", json={"name": "शीला"}).status_code == 204
    assert saved == [(1, {"language": "bn"}), (1, {"name": "शीला"})]
    assert client.patch("/api/me", json={"language": "es"}).status_code == 422
    assert client.patch("/api/me", json={"voice_consent_at": "now"}).status_code == 422


@pytest.mark.parametrize(
    ("step", "screens", "saved"),
    [
        ("name", "ta", {"language": "ta", "name": "மம்மி"}),
        ("name", "en", None),  # says little about the language they talk to family in
        ("done", "ta", None),  # they have chosen for each person by now
    ],
)
def test_the_practice_call_follows_the_screens_while_setting_up(
    client, database, monkeypatch, writes, step, screens, saved
):
    async def change_user(_user_id, **_values):
        pass

    monkeypatch.setattr(store, "change_user", change_user)
    monkeypatch.setattr(module, "OFFERED", tuple(Language))
    database["user"] = replace(database["user"], setup_step=store.SetupStep(step))
    database["person"] = person(is_practice=True)
    assert client.patch("/api/me", json={"language": screens}).status_code == 204
    assert [values for _, _, values in writes] == ([saved] if saved else [])


def test_someone_has_to_say_how_old_a_new_person_is(client, writes):
    assert client.post("/api/people", json=NEW).status_code == 201
    for wrong in (None, "", "adult"):
        assert client.post("/api/people", json={**NEW, "age_group": wrong}).status_code == 422


@pytest.mark.parametrize("group", list(AgeGroup))
def test_the_age_group_decides_who_is_an_adult_and_how_a_call_starts(client, writes, group):
    assert client.post("/api/people", json=NEW | {"age_group": group}).status_code == 201
    [(_, _, saved)] = writes
    assert saved["is_adult"] is (group not in ("under_13", "13_17"))
    assert saved["speak_slower"] is saved["wait_longer"] is (group == "75_plus")


def test_the_users_choice_of_pace_beats_the_age(client, writes):
    new = NEW | {"age_group": "75_plus", "speak_slower": False}
    assert client.post("/api/people", json=new).status_code == 201
    [(_, _, saved)] = writes
    assert (saved["speak_slower"], saved["wait_longer"]) == (False, True)


@pytest.mark.parametrize(
    ("adult_now", "group", "asks_again"),
    [
        (True, "13_17", True),
        (False, "18_39", True),
        (True, "75_plus", False),
        (False, "under_13", False),
    ],
)
def test_crossing_18_means_asking_them_again(
    client, database, writes, adult_now, group, asks_again
):
    """What they agreed to has changed: a chat and a mood note, or neither."""
    database["person"] = person(is_adult=adult_now)
    assert client.patch("/api/people/1", json={"age_group": group}).status_code == 204
    [(_, _, saved)] = writes
    assert ("consent_at" in saved) is asks_again
    assert saved.get("consent_at") is None


def test_other_edits_leave_their_consent_alone(client, writes):
    assert client.patch("/api/people/1", json={"wait_longer": True}).status_code == 204
    assert [values for *_, values in writes] == [{"wait_longer": True}]


def test_a_new_persons_time_zone_is_never_assumed(client, writes):
    for zone in ({}, {"timezone": None}, {"timezone": ""}):
        without = {key: value for key, value in NEW.items() if key != "timezone"}
        assert client.post("/api/people", json=without | zone).status_code == 422
    assert writes == []


# --- the times that suit them


SAID_NOTHING = {"usual": [], "once": [], "away": []}
ALWAYS = {"days": [0, 1, 2, 3, 4, 5, 6], "from": "09:00", "to": "20:00"}


def at(monkeypatch, moment: datetime):
    """Stops the clock for the API."""

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return moment.astimezone(tz)

    monkeypatch.setattr(module, "datetime", Clock)


def test_outside_their_times_the_user_must_confirm(client, database, monkeypatch):
    at(monkeypatch, NOON)  # a Friday
    evenings = {"usual": [{"days": [4], "from": "17:00", "to": "19:00"}]}
    database["person"] = person(availability=evenings)
    refused = client.post("/api/calls", json={"person_id": 1})
    assert (refused.status_code, refused.json()["detail"]) == (409, "outside_their_times")
    assert client.post("/api/calls").status_code == 409
    assert database["calls"] == {}
    sure = {"person_id": 1, "confirmed": True}
    call = client.post("/api/calls", json=sure)
    assert call.status_code == 200
    # They open the link themselves, so nothing more is asked.
    call_id = call.json()["id"]
    database["calls"][UUID(call_id)] = NOON
    assert client.post(f"/api/calls/{call_id}/answer").status_code == 200
    at(monkeypatch, NOON.replace(hour=18))
    assert client.post("/api/calls", json={"person_id": 1}).status_code == 200


@pytest.mark.parametrize(
    ("now_true", "hour", "reason"),
    [
        ({"stopped_at": "2026-12-25T10:00:00+00:00"}, 12, "stopped"),
        ({"consent_at": None}, 12, "no_consent"),
        ({}, 21, "outside_hours"),
    ],
)
def test_confirming_never_gets_past_a_hard_rule(
    client, database, monkeypatch, now_true, hour, reason
):
    at(monkeypatch, NOON.replace(hour=hour))
    for times in (SAID_NOTHING, {"usual": [ALWAYS]}):
        database["person"] = person(**now_true, availability=times)
        response = client.post("/api/calls", json={"person_id": 1, "confirmed": True})
        assert (response.status_code, response.json()["detail"]) == (409, reason)


def test_with_no_times_set_a_call_is_allowed_and_the_app_says_it_does_not_know(
    client, database, monkeypatch
):
    at(monkeypatch, NOON)
    database["person"] = person()
    assert client.post("/api/calls", json={"person_id": 1}).status_code == 200
    seen = module.view(database["person"])
    assert (seen["suits_now"], seen["good_today"], seen["next_good"]) == (None, None, None)


def test_the_practice_person_can_always_be_tried(client, database, monkeypatch):
    at(monkeypatch, NOON.replace(hour=23))
    evenings = {"usual": [{"days": [0], "from": "17:00", "to": "19:00"}]}
    database["person"] = person(is_practice=True, availability=evenings)
    assert client.post("/api/calls").status_code == 200


def test_their_times_are_saved_as_given_without_what_is_over(client, writes, monkeypatch):
    at(monkeypatch, NOON)
    evening = {"days": [6, 5], "from": "17:00", "to": "20:00"}
    soon = {"date": "2026-12-25", "from": "12:00", "to": "12:30"}
    trip = {"from": "2026-12-20", "to": "2026-12-25"}
    times = {
        "usual": [evening],
        "once": [soon, soon | {"date": "2026-12-24"}, soon | {"from": "11:00", "to": "12:00"}],
        "away": [trip, trip | {"to": "2026-12-24"}],
    }
    assert client.patch("/api/people/1", json={"availability": times}).status_code == 204
    kept = {"usual": [evening], "once": [soon], "away": [trip]}
    assert writes == [("change_person", (1,), {"availability": kept})]
    made = client.post("/api/people", json=NEW | {"availability": times}).json()
    assert made["availability"] == kept


@pytest.mark.parametrize("far", ["2027-12-27", "9999-12-31"])
def test_dates_over_a_year_away_are_refused(client, writes, monkeypatch, far):
    at(monkeypatch, NOON)
    once = {"once": [{"date": far, "from": "17:00", "to": "18:00"}]}
    away = {"away": [{"from": "2026-12-26", "to": far}]}
    for times in (once, away):
        assert client.patch("/api/people/1", json={"availability": times}).status_code == 422
    assert writes == []


def test_a_better_time_is_offered_but_never_added_without_the_user(
    client, database, writes, monkeypatch
):
    at(monkeypatch, NOON)
    evening = NOON.replace(hour=18)

    async def latest_calls(_person_id):
        return [PastCall(NOON - timedelta(hours=1), "busy", "शाम को", evening, None, None)]

    async def past_recaps(_person_id):
        return []

    monkeypatch.setattr(store, "latest_calls", latest_calls)
    monkeypatch.setattr(store, "past_recaps", past_recaps)
    database["user"] = replace(database["user"], language=Language.HINDI)
    database["person"] = person()
    found = client.get("/api/people/1").json()
    once = {"date": "2026-12-25", "from": "18:00", "to": "19:00"}
    assert found["better_time"] == {"once": once, "said": "शाम को"}
    assert found["availability"] == SAID_NOTHING
    assert writes == []


def test_someone_elses_person_does_not_exist_for_me(client, writes):
    for method, path in [
        ("get", "/api/people/2"),
        ("patch", "/api/people/2"),
        ("delete", "/api/people/2"),
        ("post", "/api/people/2/talked"),
    ]:
        body = {"json": {}} if method == "patch" else {}
        assert getattr(client, method)(path, **body).status_code == 404
    assert client.post("/api/calls", json={"person_id": 2}).status_code == 404


# --- the cloned voice


@pytest.fixture
def sarvam(monkeypatch):
    """What happens to voices at Sarvam."""
    done = {"cloned": [], "forgotten": [], "hears_consent": True, "forget_fails": False}

    async def heard_consent(_sarvam, _clip):
        return done["hears_consent"]

    async def clone(_sarvam, _clip, style):
        done["cloned"].append(style)
        return "svc-new"

    async def forget(_sarvam, voice_id):
        if done["forget_fails"] and voice_id != "svc-new":
            raise ApiError(status_code=503)
        done["forgotten"].append(voice_id)

    for fake in (heard_consent, clone, forget):
        monkeypatch.setattr(module.voice, fake.__name__, fake)

    async def no_plans(_user_id):
        return []

    monkeypatch.setattr(module.voice, "client", lambda: None)
    monkeypatch.setattr(module.circles.kept, "plans_of", no_plans)
    return done


AGREED = "2026-12-25T10:00:00+00:00"


def with_voices(*styles):
    voices = tuple(Voice(style, f"svc-{style}") for style in styles)
    return store.User(1, "रोहन", voices, AGREED, is_owner=True)


def test_no_voice_is_cloned_without_consent(client, sarvam, writes):
    assert client.put("/api/me/voices/warm", content=wav(12)).status_code == 403
    assert sarvam["cloned"] == []


def test_consent_needs_the_box_and_the_spoken_sentence(client, sarvam, writes):
    path = "/api/me/voice-consent"
    assert client.post(path, content=wav(6)).status_code == 422
    assert client.post(f"{path}?agreed=false", content=wav(6)).status_code == 422
    sarvam["hears_consent"] = False
    unheard = client.post(f"{path}?agreed=true", content=wav(6))
    assert unheard.status_code == 422
    assert unheard.json()["code"] == "no_consent"
    assert writes == []
    sarvam["hears_consent"] = True
    assert client.post(f"{path}?agreed=true", content=wav(6)).status_code == 204
    assert writes == [("set_voice_consent", (1, True), {})]


def test_a_recording_that_cannot_be_used_says_why_in_words_and_as_a_code(
    client, database, sarvam, writes, monkeypatch
):
    path = "/api/me/voices/warm"
    database["user"] = with_voices()
    for clip, code in [(b"not audio", "unreadable"), (wav(2), "length")]:
        found = client.put(path, content=clip)
        assert found.status_code == 422
        assert found.json()["code"] == code
        assert "Please record it again." in found.json()["detail"][0]

    async def refused(*_):
        raise module.voice.BadRecording(module.voice.Problem.REFUSED, "Too noisy.")

    monkeypatch.setattr(module.voice, "clone", refused)
    found = client.put(path, content=wav(12))
    assert (found.status_code, found.json()) == (422, {"detail": ["Too noisy."], "code": "refused"})
    assert writes == []


def test_recording_a_style_again_deletes_the_old_voice(client, database, sarvam, writes):
    database["user"] = with_voices(Style.WARM)
    assert client.put("/api/me/voices/warm", content=wav(12)).status_code == 204
    assert sarvam["forgotten"] == ["svc-warm"]
    assert [name for name, *_ in writes] == ["save_voice"]


def test_if_the_old_voice_cannot_be_deleted_it_is_kept(client, database, sarvam, writes):
    database["user"] = with_voices(Style.WARM)
    sarvam["forget_fails"] = True
    assert client.put("/api/me/voices/warm", content=wav(12)).status_code == 502
    assert sarvam["forgotten"] == ["svc-new"]
    assert writes[-1][1][1].voice_id == "svc-warm"


def test_deleting_the_user_deletes_every_voice_at_sarvam_first(client, database, sarvam, writes):
    database["user"] = with_voices(Style.WARM, Style.SAD)
    assert client.delete("/api/me").status_code == 204
    assert sarvam["forgotten"] == ["svc-warm", "svc-sad"]
    assert writes[-1] == ("forget_user", (1,), {})


def test_the_user_is_kept_if_a_voice_could_not_be_deleted(client, database, sarvam, writes):
    database["user"] = with_voices(Style.WARM)
    sarvam["forget_fails"] = True
    assert client.delete("/api/me").status_code == 502
    assert writes == []


def test_deleting_the_last_voice_asks_for_consent_again(client, database, sarvam, writes):
    database["user"] = with_voices(Style.WARM, Style.SAD)
    client.delete("/api/me/voices/sad")
    assert [name for name, *_ in writes] == ["forget_voice"]
    database["user"] = with_voices(Style.WARM)
    client.delete("/api/me/voices/warm")
    assert writes[-1] == ("set_voice_consent", (1, False), {})


# --- visitors: private spaces and limits


@pytest.fixture
def visitors(client, monkeypatch, writes, sarvam):
    """The public site: nobody is the owner, and spaces are kept by key."""
    monkeypatch.delenv("LOCAL_OWNER")
    monkeypatch.delenv("OWNER_CODE", raising=False)
    kept = {"spaces": {}, "used": [], "refuse": None, "expired": []}

    async def find_user(key):
        return kept["spaces"].get(key)

    async def new_user(key, lasts=None):
        ends = (datetime.now(UTC) + lasts).isoformat() if lasts else None
        kept["spaces"][key] = store.User(
            len(kept["spaces"]) + 1, "रोहन", expires_at=ends, is_owner=not lasts
        )
        return kept["spaces"][key]

    async def add_samples(_user):
        pass

    async def use(kind, _user):
        kept["used"].append(kind)
        return kept["refuse"]

    async def expired_users(_at_most):
        return kept["expired"]

    async def forget_old_sessions():
        kept["swept"] = True

    async def forget_old_invites():
        kept["invites_swept"] = True

    for fake in (find_user, new_user, add_samples, use, expired_users):
        monkeypatch.setattr(store, fake.__name__, fake)
    for fake in (forget_old_sessions, forget_old_invites):
        monkeypatch.setattr(store, fake.__name__, fake)
    return kept


def browser():
    return TestClient(module.app, base_url="https://example.test")


PRIVATE_PATHS = ["/api/today", "/api/people", "/api/people/1", "/api/me"]


@pytest.mark.parametrize("path", PRIVATE_PATHS)
def test_nothing_is_shown_without_a_space(visitors, path):
    assert browser().get(path).status_code == 401
    guess = browser()
    guess.cookies.set("space", "demo")  # the owner's key is not a way in
    assert guess.get(path).status_code == 401
    assert visitors["spaces"] == {}


def test_each_visitor_gets_their_own_space(visitors):
    one, two = browser(), browser()
    for each in (one, two):
        response = each.post("/api/visit")
        assert response.status_code == 204
        cookie = response.headers["set-cookie"].lower()
        assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
        assert each.get("/api/me").json()["is_visitor"] is True
    assert len(visitors["spaces"]) == 2
    assert one.cookies["space"] not in visitors["spaces"]  # only its fingerprint is stored
    one.post("/api/visit")
    assert len(visitors["spaces"]) == 2  # pressing twice keeps the same space


def test_only_the_right_code_opens_the_owners_space(visitors, monkeypatch):
    code = "c" * 32
    assert browser().post("/api/visit", json={"code": code}).status_code == 403
    monkeypatch.setenv("OWNER_CODE", "short")
    assert browser().post("/api/visit", json={"code": "short"}).status_code == 403
    monkeypatch.setenv("OWNER_CODE", code)
    assert browser().post("/api/visit", json={"code": "wrong"}).status_code == 403
    owner = browser()
    assert owner.post("/api/visit", json={"code": code}).status_code == 204
    assert owner.get("/api/me").json()["is_visitor"] is False


def test_an_expired_space_opens_nothing(client, database):
    past = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    call = client.post("/api/calls").json()
    database["user"] = store.User(1, "रोहन", expires_at=past)
    assert database["user"].expired
    assert client.post(f"/api/calls/{call['id']}/answer").status_code == 404


def test_a_visitor_over_the_limit_cannot_bring_the_ai_in(client, database, monkeypatch):
    call = client.post("/api/calls").json()
    answer = f"/api/calls/{call['id']}/answer"

    async def use(_kind, _user):
        return limits.TooMany.EVERYONE

    monkeypatch.setattr(store, "use", use)
    later = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    database["user"] = store.User(1, "रोहन", expires_at=later)
    response = client.post(answer)
    assert (response.status_code, response.json()["detail"]) == (429, "everyone_limit")
    database["user"] = store.User(1, "रोहन", is_owner=True)  # who has no daily limit
    assert client.post(answer).status_code == 200


@pytest.mark.parametrize("reason", [limits.TooMany.YOURS, limits.TooMany.EVERYONE])
def test_a_visitor_over_the_limit_gets_no_link_to_send(client, database, monkeypatch, reason):
    async def used_up(_kind, _user):
        return reason

    monkeypatch.setattr(store, "used_up", used_up)
    later = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    database["user"] = store.User(1, "रोहन", expires_at=later)
    response = client.post("/api/calls")
    assert (response.status_code, response.json()["detail"]) == (429, reason)
    assert not database["calls"]
    database["user"] = store.User(1, "रोहन", is_owner=True)
    assert client.post("/api/calls").status_code == 200


@pytest.mark.parametrize(("mine", "refused"), [(9, None), (10, limits.TooMany.YOURS)])
def test_looking_at_the_limit_counts_nothing(monkeypatch, mine, refused):
    asked = []

    async def send(method, _table, params):
        asked.append(method)
        return [{"user_id": 1}] * mine + [{"user_id": 2}, {"user_id": None}]

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(store.used_up(limits.Kind.CALL, store.User(1, "रोहन"))) == refused
    assert asked == ["GET"]


def test_a_link_can_be_answered_only_a_few_times(client):
    call = client.post("/api/calls").json()
    found = [client.post(f"/api/calls/{call['id']}/answer").status_code for _ in range(4)]
    assert found == [200, 200, 200, 404]


def test_a_call_waits_when_every_line_is_in_use(client, database):
    call = client.post("/api/calls").json()
    database["active"] = limits.ACTIVE_CALLS
    response = client.post(f"/api/calls/{call['id']}/answer")
    assert (response.status_code, response.json()["detail"]) == (429, "busy")
    assert database["answers"] == 0


def test_cleaning_up_deletes_expired_spaces_and_their_voices(visitors, sarvam, writes, monkeypatch):
    cleaned = []

    async def forget_old_others():
        cleaned.append("calls from others")

    async def forget_old():
        cleaned.append("alerts")

    monkeypatch.setattr(store, "forget_old_others", forget_old_others)
    monkeypatch.setattr(module.alerts, "forget_old", forget_old)

    async def nothing_lost():
        return 0

    monkeypatch.setattr(module.stops, "forget_old_faults", nothing_lost)
    monkeypatch.setattr(module.stops, "give_up_on_lost_recaps", nothing_lost)
    monkeypatch.setattr(own_phones, "forget_old_codes", forget_old_others)
    monkeypatch.setattr(accounts, "forget_old_invites", forget_old_others)
    monkeypatch.setattr(module.own_messages, "forget_old", nothing_lost)
    monkeypatch.setattr(module.circles, "tidy_up", nothing_lost)
    visitors["expired"] = [with_voices(Style.WARM)]
    assert browser().get("/api/clean-up").status_code == 403
    monkeypatch.setenv("CRON_SECRET", "secret")
    assert browser().get("/api/clean-up").status_code == 403
    timer = {"Authorization": "Bearer secret"}
    assert browser().get("/api/clean-up", headers=timer).json() == {"deleted": 1}
    assert sarvam["forgotten"] == ["svc-warm"]
    assert visitors["invites_swept"]
    assert writes[-1] == ("forget_user", (1,), {})
    assert sorted(cleaned) == ["alerts"] + ["calls from others"] * 3
    sarvam["forget_fails"] = True  # Sarvam is down: keep the space, so its voice isn't lost
    assert browser().get("/api/clean-up", headers=timer).json() == {"deleted": 0}


# --- first-time setup


def test_setup_opens_until_it_is_finished_or_put_off(client, database, writes):
    assert client.get("/api/today").json()["setup"] == "open"
    database["user"] = replace(database["user"], setup_step=SetupStep.VOICE, setup_paused=True)
    assert client.get("/api/today").json()["setup"] == "paused"
    assert client.get("/api/me").json()["setup_step"] == "voice"
    database["user"] = replace(database["user"], setup_step=SetupStep.DONE)
    assert client.get("/api/today").json()["setup"] == "done"


def test_skipping_setup_gives_no_permission(client, sarvam, monkeypatch):
    """Reaching the end by skipping changes nothing but the place."""
    saved = []

    async def save_setup(user_id, step, *, paused):
        saved.append((user_id, step, paused))

    monkeypatch.setattr(store, "save_setup", save_setup)
    assert client.put("/api/me/setup", json={"step": "done"}).status_code == 204
    assert saved == [(1, SetupStep.DONE, False)]
    assert client.put("/api/me/setup", json={"step": "admin"}).status_code == 422
    assert client.put("/api/me/voices/warm", content=wav(12)).status_code == 403


def test_hearing_your_name_never_uses_the_cloned_voice(client, database, monkeypatch, tmp_path):
    used = []

    async def opening_clip(_sarvam, user, person, voices, style, language):
        used.append((user, person, voices, style, language))
        path = tmp_path / "clip.wav"
        path.write_bytes(b"sound")
        return module.voice.Clip("", path)

    monkeypatch.setattr(module.voice, "client", lambda: None)
    monkeypatch.setattr(module.voice, "opening_clip", opening_clip)
    database["user"] = with_voices(Style.WARM)
    response = client.get("/api/me/opening")
    assert (response.content, response.headers["cache-control"]) == (b"sound", "no-store")
    assert used[0][2] == ()
