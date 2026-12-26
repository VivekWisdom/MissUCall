"""Notifications in the user's own browsers. No test reaches a push service."""

import asyncio
import base64
import json
import logging
import uuid
from datetime import UTC, datetime

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from missucall import notify, phone_line, store
from missucall.api import app as api
from missucall.core.flow import Event
from missucall.notify import Kind, Note

from .test_rules import person

# The example of RFC 8291, appendix A.
THEIRS = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
AUTH = "BTBZMqHH6r4Tts7J_aSIgg"
ONCE = "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"
SALT = "DGv6ra1nlYgDCS1FRnbzlw"
LOCKED = (
    "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS"
    "6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qu"
    "lcy4a-fN"
)
KEY = base64.urlsafe_b64encode(b"\x07" * 32).decode()  # made up
CHROME = "https://fcm.googleapis.com/fcm/send/made-up"
USER = store.User(7, "Rohan", language="ta")


def raw(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def browser(endpoint: str = CHROME) -> store.Browser:
    return store.Browser(USER.id, endpoint, THEIRS, AUTH)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("WEB_PUSH_KEY", KEY)


@pytest.fixture
def sent(monkeypatch, on):
    """What push services get, with the text as it was before it was locked."""
    found = {"requests": [], "texts": [], "forgotten": [], "status": 201, "browsers": [browser()]}

    def answer(request: httpx.Request) -> httpx.Response:
        found["requests"].append(request)
        return httpx.Response(found["status"])

    real, lock = httpx.AsyncClient, notify.lock
    found["client"] = real

    def client(**given):
        return real(transport=httpx.MockTransport(answer), **given)

    def seen(text, *given, **also):
        found["texts"].append(json.loads(text))
        return lock(text, *given, **also)

    async def browsers_of(_user_id):
        return found["browsers"]

    async def forget(user_id, endpoint):
        found["forgotten"].append((user_id, endpoint))

    monkeypatch.setattr(notify.httpx, "AsyncClient", client)
    monkeypatch.setattr(notify, "lock", seen)
    monkeypatch.setattr(store, "browsers_of", browsers_of)
    monkeypatch.setattr(store, "forget_browser", forget)
    return found


def test_it_locks_text_exactly_as_the_standard_does():
    once = ec.derive_private_key(int.from_bytes(raw(ONCE)), notify.CURVE)
    text = b"When I grow up, I want to be a watermelon"
    assert notify.lock(text, THEIRS, AUTH, once=once, salt=raw(SALT)) == raw(LOCKED)


def test_without_a_key_nothing_is_sent():
    assert notify.public_key() is None
    assert asyncio.run(notify.tell(USER, Note(Kind.RANG))) is False


def test_a_wrong_key_turns_it_off(monkeypatch):
    monkeypatch.setenv("WEB_PUSH_KEY", base64.urlsafe_b64encode(bytes(32)).decode())
    assert notify.public_key() is None


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/x",
        "https://fcm.googleapis.com.example.com/x",
        "https://example.com/fcm.googleapis.com",
        "https://me@fcm.googleapis.com/x",
        "https://fcm.googleapis.com:8443/x",
        "https://169.254.169.254/latest",
        "https://localhost/x",
        "https://evilpush.apple.com.test/x",
        "https://[/x",
        "",
    ],
)
def test_our_server_calls_only_known_push_services(sent, endpoint):
    assert not notify.is_service(endpoint)
    sent["browsers"] = [browser(endpoint)]
    assert asyncio.run(notify.tell(USER, Note(Kind.RANG))) is False
    assert sent["requests"] == []


def test_the_known_ones_are_allowed():
    for host in ("web.push.apple.com", "wns2-pn1p.notify.windows.com", *notify.SERVICES):
        assert notify.is_service(f"https://{host}/made-up")


def test_it_says_who_and_what_happened_and_nothing_that_was_said(sent):
    who = person(name="Kamla")
    assert asyncio.run(notify.tell(USER, Note(Kind.RANG, who, "a-call")))
    assert sent["texts"] == [
        {
            "kind": "rang",
            "name": "Kamla",
            "language": "ta",
            "open": f"/people/{who.id}",
            "tag": "a-call",
        }
    ]
    request = sent["requests"][0]
    assert b"Kamla" not in request.content
    assert request.headers["content-encoding"] == "aes128gcm"
    token = request.headers["authorization"].removeprefix("vapid t=").split(",")[0]
    public = notify._key().public_key()
    claims = jwt.decode(token, public, algorithms=["ES256"], audience="https://fcm.googleapis.com")
    assert claims["sub"].startswith("https://")  # never someone's email address


def test_nothing_replaces_an_emergency_on_the_screen():
    urgent, later = (json.loads(Note(kind, None, "a-call").payload("en")) for kind in ("x", "y"))
    assert urgent["tag"] == later["tag"]
    urgent = json.loads(Note(Kind.EMERGENCY, None, "a-call").payload("en"))
    assert urgent["tag"] != later["tag"]


def test_a_browser_that_no_longer_wants_them_is_forgotten(sent):
    sent["status"] = 410
    assert asyncio.run(notify.tell(USER, Note(Kind.RANG))) is False
    assert sent["forgotten"] == [(USER.id, CHROME)]


def test_a_failure_never_raises_and_logs_no_address(sent, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)

    async def broken(*_, **__):
        raise httpx.ConnectError(f"no way to {CHROME}")

    monkeypatch.setattr(sent["client"], "post", broken)
    assert asyncio.run(notify.tell(USER, Note(Kind.RANG, person(name="Kamla")))) is False
    assert "made-up" not in caplog.text
    assert "Kamla" not in caplog.text

    async def no_database(_user_id):
        raise store.StoreError("no")

    monkeypatch.setattr(store, "browsers_of", no_database)
    assert asyncio.run(notify.tell(USER, Note(Kind.RANG))) is False


# --- the API


@pytest.fixture
def client(monkeypatch, sent):
    sent["saved"] = []

    async def save(found, most):
        sent["saved"].append((found, most))

    monkeypatch.setattr(store, "save_browser", save)
    api.app.dependency_overrides[api.my_user] = lambda: USER
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


HERE = {"endpoint": CHROME, "p256dh": THEIRS, "auth": AUTH}


def test_a_browser_is_saved_for_the_one_who_asks(client, sent):
    assert client.put("/api/notify", json=HERE).status_code == 204
    assert sent["saved"] == [(browser(), notify.BROWSERS)]


@pytest.mark.parametrize(
    "wrong", [{"endpoint": "https://example.com/x"}, {"p256dh": "A" * 87}, {"auth": "short"}]
)
def test_anything_else_is_refused(client, sent, wrong):
    assert client.put("/api/notify", json=HERE | wrong).status_code == 422
    assert sent["saved"] == []


def test_a_browser_from_another_space_counts_as_off(client, sent):
    assert client.post("/api/notify/check", json={"endpoint": CHROME}).json() == {"on": True}
    sent["browsers"] = []
    assert client.post("/api/notify/check", json={"endpoint": CHROME}).json() == {"on": False}


def test_turning_it_off_forgets_this_browser(client, sent):
    assert client.post("/api/notify/stop", json={"endpoint": CHROME}).status_code == 204
    assert sent["forgotten"] == [(USER.id, CHROME)]


def test_a_test_goes_only_to_this_browser(client, sent):
    sent["browsers"] = [browser(), browser(CHROME + "-other")]
    assert client.post("/api/notify/test", json={"endpoint": CHROME}).status_code == 204
    assert [str(request.url) for request in sent["requests"]] == [CHROME]
    assert sent["texts"][0]["kind"] == "test"


def test_the_oldest_browser_goes_when_there_are_too_many(monkeypatch):
    asked = []

    async def send(method, _table, *, params, json=None, prefer=""):
        asked.append((method, params))
        return [{"user_id": 7, "endpoint": f"b{n}", "p256dh": "", "auth": ""} for n in range(3)]

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.save_browser(browser(), 2))
    assert [p["endpoint"] for method, p in asked if method == "DELETE"] == ["eq.b2"]
    assert all(p["user_id"] == "eq.7" for method, p in asked if method != "POST")


# --- after a call to the phone number


@pytest.mark.parametrize("known", [True, False])
@pytest.mark.parametrize(
    ("events", "database", "told"),
    [
        (set(), True, [Kind.RANG]),
        (set(), False, [Kind.RANG]),  # they rang, whatever became of the notes
        ({Event.EMERGENCY}, True, [Kind.EMERGENCY]),
        ({Event.EMERGENCY}, False, [Kind.EMERGENCY, Kind.RANG]),  # at once, before it is saved
        ({Event.STOP}, True, []),  # only from people on the list. Today shows it
    ],
)
def test_the_user_is_told_after_a_phone_call(monkeypatch, known, events, database, told):
    found, who = [], person() if known else None

    async def said(*_):
        return events

    async def tell(_user, note):
        found.append((note.kind, note.person))

    async def nothing(*_, **__):
        if not database:
            raise store.StoreError("no")
        return ()

    async def write(*_):
        return phone_line.recap.Recap()

    monkeypatch.setattr(phone_line, "_said", said)
    monkeypatch.setattr(phone_line.notify, "tell", tell)
    monkeypatch.setattr(phone_line.recap, "write", write)
    monkeypatch.setattr(phone_line.voice, "client", lambda: None)
    for name in (
        "remembered",
        "stop_calls",
        "finish_call",
        "finish_other",
        "save_notes",
        "save_recap",
    ):
        monkeypatch.setattr(store, name, nothing)
    for name in ("recap_failed", "other_failed"):
        monkeypatch.setattr(store, name, nothing)
    now = datetime.now(UTC)
    call = phone_line.Finished(uuid.uuid4(), "+910000000000", now, [(True, "मैं ठीक हूँ")])
    asyncio.run(phone_line.take(call, USER, who))
    if Event.STOP in events and not known:
        told = [Kind.RANG]  # there is nobody to stop calling
    assert found == [(kind, who) for kind in told]
