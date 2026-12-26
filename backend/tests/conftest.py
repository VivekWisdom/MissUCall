import pytest

from .world import two, world  # noqa: F401  accounts on a made-up database


@pytest.fixture(autouse=True)
def nothing_real(monkeypatch):
    """No test may reach the live database, Sarvam, LiveKit, Apple or Google, whatever `.env`
    holds."""
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:9")
    for key in ("SUPABASE_SECRET_KEY", "SARVAM_API_KEY", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"):
        monkeypatch.setenv(key, "test")
    monkeypatch.setenv("LIVEKIT_URL", "ws://127.0.0.1:9")
    for key in ("APNS_KEY", "APNS_KEY_ID", "APPLE_TEAM_ID", "APPLE_BUNDLE_ID", "APNS_SANDBOX"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.delenv("FCM_SERVICE_ACCOUNT", raising=False)
    monkeypatch.setenv("WEB_PUSH_KEY", "")
    # The phone line is on only in tests that set it up, also on a computer whose `.env` has it.
    for key in ("LINE_USER_ID", "LINE_HOOK_SECRET", "LINE_WEBHOOK_SECRET", "PHONE_KEY_SECRET"):
        monkeypatch.setenv(key, "")
    off = ("LINE_CLOSES", "LINE_SHARED", "LINE_NUMBER", "RING_OUT")
    for key in (*off, "OWN_VOICE_MESSAGES", "PLAN_AGENT_ID"):
        monkeypatch.delenv(key, raising=False)
