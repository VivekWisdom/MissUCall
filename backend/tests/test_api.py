"""A call token opens one room, for the microphone only, and sends our worker to it."""

import jwt
from fastapi.testclient import TestClient

from missucall.api.app import app
from missucall.config import agent_name


def test_call_token_is_narrow(monkeypatch):
    monkeypatch.setenv("LIVEKIT_URL", "wss://example.test")
    monkeypatch.setenv("LIVEKIT_API_KEY", "key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "s" * 32)
    client = TestClient(app)
    first, second = client.post("/api/calls").json(), client.post("/api/calls").json()

    claims = jwt.decode(first["token"], options={"verify_signature": False})
    other = jwt.decode(second["token"], options={"verify_signature": False})
    assert claims["video"]["canPublishSources"] == ["microphone"]
    assert claims["video"]["canPublishData"] is False
    assert claims["video"]["room"] != other["video"]["room"]
    assert claims["exp"] - claims["nbf"] <= 300
    assert claims["roomConfig"]["agents"][0]["agentName"] == agent_name()
