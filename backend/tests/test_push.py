"""What Apple and Google are sent when a phone should ring. No test reaches them."""

import asyncio
import json
import logging
from datetime import UTC, datetime
from urllib.parse import parse_qs
from uuid import UUID

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization as pem
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from missucall import push
from missucall.push import Platform, Sent

APPLE_KEY = ec.generate_private_key(ec.SECP256R1())
GOOGLE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
IPHONE, ANDROID = "ab" * 32, "made-up:android-token"
RING = push.Ring(
    UUID("00000000-0000-4000-8000-000000000001"),
    "रोहन",
    "hi",
    datetime(2026, 12, 26, 6, 30, tzinfo=UTC),
)
PAYLOAD = {
    "type": "ring",
    "call_id": "00000000-0000-4000-8000-000000000001",
    "user_name": "रोहन",
    "language": "hi",
    "expires_at": "2026-12-26T06:30:00+00:00",
}


def as_text(key) -> str:
    return key.private_bytes(pem.Encoding.PEM, pem.PrivateFormat.PKCS8, pem.NoEncryption()).decode()


@pytest.fixture
def with_apple(monkeypatch):
    for name, value in {
        "APNS_KEY": as_text(APPLE_KEY),
        "APNS_KEY_ID": "KEY1234567",
        "APPLE_TEAM_ID": "TEAM123456",
        "APPLE_BUNDLE_ID": "app.example",
    }.items():
        monkeypatch.setenv(name, value)


@pytest.fixture
def with_google(monkeypatch):
    account = {
        "project_id": "made-up-project",
        "client_email": "ringer@example.test",
        "private_key": as_text(GOOGLE_KEY),
    }
    monkeypatch.setenv("FCM_SERVICE_ACCOUNT", json.dumps(account))
    monkeypatch.setattr(push, "_google_access", {})


@pytest.fixture
def services(monkeypatch):
    """Stands in for Apple and Google. `answer` is what they say to a ring."""
    world = {"sent": [], "answer": httpx.Response(200), "sign_ins": 0}

    def handle(request: httpx.Request) -> httpx.Response:
        if str(request.url) == push.GOOGLE_SIGN_IN:
            world["sign_ins"] += 1
            world["assertion"] = parse_qs(request.content.decode())["assertion"][0]
            return httpx.Response(200, json={"access_token": "access", "expires_in": 3600})
        world["sent"].append(request)
        if isinstance(world["answer"], Exception):
            raise world["answer"]
        return world["answer"]

    monkeypatch.setattr(
        push, "client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(handle))
    )
    return world


def ring(*phones):
    return asyncio.run(push.send(list(phones), RING))


def test_nothing_is_set_up_without_its_keys(monkeypatch, with_apple):
    assert set(push.services()) == {Platform.IOS}
    for name in ("APNS_KEY", "APNS_KEY_ID", "APPLE_TEAM_ID", "APPLE_BUNDLE_ID"):
        with monkeypatch.context() as without:
            without.setenv(name, "")
            assert push.services() == {}


def test_a_phone_whose_service_is_off_is_not_rung(services, with_apple):
    assert ring((Platform.ANDROID, ANDROID)) == [Sent.NO]
    assert services["sent"] == []


@pytest.mark.parametrize("broken", ["not json", "[]", '"text"', '{"project_id": "a"}'])
def test_a_broken_google_file_only_switches_android_off(monkeypatch, with_apple, broken, caplog):
    monkeypatch.setenv("FCM_SERVICE_ACCOUNT", broken)
    assert set(push.services()) == {Platform.IOS}
    assert broken not in caplog.text


def test_apple_gets_a_voip_push_signed_with_our_key(services, with_apple):
    assert ring((Platform.IOS, IPHONE)) == [Sent.YES]
    [request] = services["sent"]
    assert str(request.url) == f"https://api.push.apple.com/3/device/{IPHONE}"
    assert request.headers["apns-push-type"] == "voip"
    assert request.headers["apns-topic"] == "app.example.voip"
    assert request.headers["apns-priority"] == "10"
    left = int(request.headers["apns-expiration"]) - datetime.now(UTC).timestamp()
    assert 0 < left <= push.WAITS_SECONDS  # never delivered late
    token = request.headers["authorization"].removeprefix("bearer ")
    assert jwt.get_unverified_header(token)["kid"] == "KEY1234567"
    claims = jwt.decode(token, APPLE_KEY.public_key(), algorithms=["ES256"])
    assert claims["iss"] == "TEAM123456"
    assert 0 <= datetime.now(UTC).timestamp() - claims["iat"] < 3600
    assert json.loads(request.content) == PAYLOAD


def test_a_key_with_its_line_breaks_written_out_works_too(services, with_apple, monkeypatch):
    monkeypatch.setenv("APNS_KEY", as_text(APPLE_KEY).replace("\n", "\\n"))
    monkeypatch.setenv("APNS_SANDBOX", "1")
    assert ring((Platform.IOS, IPHONE)) == [Sent.YES]
    assert services["sent"][0].url.host == "api.sandbox.push.apple.com"


def test_the_real_client_speaks_http2():
    """Apple accepts nothing else. This needs the `http2` extra to be installed."""

    async def make():
        async with push.client() as http:
            return http._transport._pool._http2

    assert asyncio.run(make())


def test_google_gets_a_high_priority_message_with_only_data(services, with_google):
    assert ring((Platform.ANDROID, ANDROID)) == [Sent.YES]
    [request] = services["sent"]
    address = "https://fcm.googleapis.com/v1/projects/made-up-project/messages:send"
    assert str(request.url) == address
    assert request.headers["authorization"] == "Bearer access"
    assert json.loads(request.content) == {
        "message": {
            "token": ANDROID,
            "data": PAYLOAD,
            "android": {"priority": "HIGH", "ttl": f"{push.WAITS_SECONDS}s"},
        }
    }
    claims = jwt.decode(
        services["assertion"],
        GOOGLE_KEY.public_key(),
        algorithms=["RS256"],
        audience=push.GOOGLE_SIGN_IN,
    )
    assert (claims["iss"], claims["scope"]) == ("ringer@example.test", push.GOOGLE_SCOPE)
    ring((Platform.ANDROID, ANDROID))
    assert services["sign_ins"] == 1  # the access is kept until it ends


def fcm_error(status: int, code: str) -> httpx.Response:
    kind = "type.googleapis.com/google.firebase.fcm.v1.FcmError"
    details = [{"@type": kind, "errorCode": code}]
    return httpx.Response(status, json={"error": {"code": status, "details": details}})


@pytest.mark.parametrize(
    ("platform", "token", "answer", "meaning"),
    [
        ("ios", IPHONE, httpx.Response(410, json={"reason": "Unregistered"}), Sent.GONE),
        ("ios", IPHONE, httpx.Response(410, json={"reason": "ExpiredToken"}), Sent.GONE),
        # It can also mean that our own setting is wrong, and then no phone may be forgotten.
        ("ios", IPHONE, httpx.Response(400, json={"reason": "BadDeviceToken"}), Sent.NO),
        ("ios", IPHONE, httpx.Response(503, text="<html>"), Sent.NO),
        ("android", ANDROID, fcm_error(404, "UNREGISTERED"), Sent.GONE),
        ("android", ANDROID, fcm_error(403, "SENDER_ID_MISMATCH"), Sent.NO),
        ("android", ANDROID, httpx.Response(404, json={"error": {"status": "NOT_FOUND"}}), Sent.NO),
        ("android", ANDROID, httpx.Response(500, json=["odd"]), Sent.NO),
        ("android", ANDROID, httpx.ConnectError("no network"), Sent.NO),
    ],
)
def test_only_a_token_that_is_gone_counts_as_gone(
    services, with_apple, with_google, platform, token, answer, meaning
):
    services["answer"] = answer
    assert ring((Platform(platform), token)) == [meaning]


@pytest.mark.parametrize("key", ["not a key", "-----BEGIN PRIVATE KEY-----\nAAAA\n"])
def test_a_broken_key_never_raises(services, with_apple, with_google, monkeypatch, key):
    monkeypatch.setenv("APNS_KEY", key)
    answers = ring((Platform.IOS, IPHONE), (Platform.ANDROID, ANDROID))
    assert answers == [Sent.NO, Sent.YES]  # and the other phone still rings


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(200),
        httpx.Response(400, json={"reason": f"Bad {IPHONE}"}),
        httpx.ConnectError(f"no way to {IPHONE} {ANDROID}"),
    ],
)
def test_no_token_name_or_payload_reaches_the_logs(
    services, with_apple, with_google, caplog, answer
):
    services["answer"] = answer
    with caplog.at_level(logging.DEBUG):
        ring((Platform.IOS, IPHONE), (Platform.ANDROID, ANDROID))
    for private in (IPHONE, ANDROID, "रोहन", PAYLOAD["call_id"], "access", "BEGIN"):
        assert private not in caplog.text
