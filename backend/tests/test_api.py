"""Who can start, answer, watch and join a call."""

import jwt
import pytest
from fastapi.testclient import TestClient

from missucall import stops
from missucall.api import app as module
from missucall.config import agent_name
from missucall.rooms import CallStatus


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("LIVEKIT_URL", "wss://example.test")
    monkeypatch.setenv("LIVEKIT_API_KEY", "key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "s" * 32)
    monkeypatch.setattr(stops, "STOPS", tmp_path / "stopped.json")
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


def test_after_stop_no_call_can_start_or_be_answered(client):
    call = client.post("/api/calls").json()
    stops.stop_calls()
    assert client.post("/api/calls").status_code == 409
    assert client.post(f"/api/calls/{call['id']}/answer").status_code == 409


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
