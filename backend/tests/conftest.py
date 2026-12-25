import pytest


@pytest.fixture(autouse=True)
def nothing_real(monkeypatch):
    """No test may reach the live database, Sarvam or LiveKit, whatever `.env` holds."""
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:9")
    for key in ("SUPABASE_SECRET_KEY", "SARVAM_API_KEY", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"):
        monkeypatch.setenv(key, "test")
    monkeypatch.setenv("LIVEKIT_URL", "ws://127.0.0.1:9")
