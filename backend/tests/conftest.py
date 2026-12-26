import pytest


@pytest.fixture(autouse=True)
def nothing_real(monkeypatch):
    """No test may reach the live database, Sarvam or LiveKit, whatever `.env` holds."""
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:9")
    for key in ("SUPABASE_SECRET_KEY", "SARVAM_API_KEY", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"):
        monkeypatch.setenv(key, "test")
    monkeypatch.setenv("LIVEKIT_URL", "ws://127.0.0.1:9")
    # The phone line is on only in tests that set it up, also on a computer whose `.env` has it.
    for key in ("LINE_USER_ID", "LINE_HOOK_SECRET", "LINE_WEBHOOK_SECRET", "PHONE_KEY_SECRET"):
        monkeypatch.setenv(key, "")
