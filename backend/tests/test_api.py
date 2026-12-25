"""Who can start, answer, watch and join a call."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from missucall import store
from missucall.api import app as module
from missucall.config import agent_name
from missucall.core.recap import Mood
from missucall.rooms import CallStatus

from .test_rules import person


@pytest.fixture
def database(monkeypatch):
    """An in-memory stand-in for Supabase."""
    data = {"person": person(is_practice=True), "calls": {}}

    async def practice_person(_key):
        return data["person"]

    async def new_call(_person_id):
        call_id = uuid4()
        data["calls"][call_id] = datetime.now(UTC)
        return call_id

    async def find_call(call_id):
        if call_id not in data["calls"]:
            return None
        user = store.User(1, "रोहन", None)
        return store.Call(call_id, data["calls"][call_id], data["person"], user)

    for fake in (practice_person, new_call, find_call):
        monkeypatch.setattr(store, fake.__name__, fake)
    return data


@pytest.fixture
def client(monkeypatch, database):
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

    monkeypatch.setattr(store, "practice_person", down)
    assert client.post("/api/calls").status_code == 503


def test_a_recap_needs_the_host_key_and_shows_a_trend_only_after_three(client, monkeypatch):
    moods = [Mood.LOW, Mood.LOW]
    row = {
        "recap": "ready",
        "mood": "low",
        "mood_reason": "Not sleeping well.",
        "question": None,
        "suggested_at": None,
        "person_id": 1,
        "created_at": "2026-12-25T10:00:00+00:00",
        "memories": [{"kind": "fact", "text": "Not sleeping well."}],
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
    moods.append(Mood.OKAY)
    assert client.get(path, headers=mine).json()["trend"] == ["okay", "low", "low"]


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
