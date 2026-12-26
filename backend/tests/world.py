"""Two or more accounts on a made-up database, for tests of what each may see and do."""

import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from livekit import api as livekit

from missucall import notify, push, sign_in, store
from missucall.api import app as module

from .fake_db import FakeDb

SITE = "https://example.test"
ANDROID = "made-up:android-token"


class World:
    """Google knows everyone here. `pushed` has what was sent to phones."""

    def __init__(self) -> None:
        self.db = FakeDb()
        self.codes: dict[str, tuple] = {}
        self.pushed: list[tuple[str, dict]] = []
        self.told: list = []  # notifications in browsers

    def browser(self) -> TestClient:
        return TestClient(module.app, base_url=SITE, follow_redirects=False)

    def account(self, name: str, **values) -> TestClient:
        """Someone with an account, on a browser that is signed in."""
        client = self.browser()
        self.sign_in(client, uuid4())
        self.user(client).update({"name": name, "adult_said_at": None} | values)
        return client

    def sign_in(self, client: TestClient, account) -> None:
        client.get("/api/sign-in")
        code = uuid4().hex
        self.codes[code] = (account, client.cookies["sign_in"].split(".")[0])
        answer = client.get(f"/api/sign-in/back?code={code}")
        assert answer.headers["location"] == "/", answer.headers["location"]

    def user(self, client: TestClient) -> dict:
        """Their row, which can be changed."""
        key = module.key_of(client.cookies["space"])
        session = next(one for one in self.db.rows("sessions") if one["key"] == key)
        return next(one for one in self.db.rows("users") if one["id"] == session["user_id"])

    def person(self, client: TestClient, name: str, **values) -> dict:
        """Someone on this user's list."""
        row = {"user_id": self.user(client)["id"], "name": name} | values
        return self.db._add("people", row, "", {})

    def phone(self, client: TestClient, push_token: str = ANDROID) -> dict[str, str]:
        """Their own phone. Returns what it sends to show who it is."""
        answer = client.put("/api/me/phone", json={"platform": "android", "push_token": push_token})
        assert answer.status_code == 200, answer.text
        return {"Authorization": f"Bearer {answer.json()['device_token']}"}


@pytest.fixture
def world(monkeypatch):
    made = World()
    monkeypatch.delenv("LOCAL_OWNER", raising=False)
    monkeypatch.delenv("OWNER_CODE", raising=False)
    monkeypatch.setenv("LIVEKIT_API_SECRET", "s" * 32)
    monkeypatch.setenv("LIVEKIT_API_KEY", "key")
    monkeypatch.setenv("LIVEKIT_URL", "wss://example.test")
    monkeypatch.setattr(store, "_send", made.db.send)

    async def who_signed_in(code, proof):
        account, wanted = made.codes.pop(code, (None, None))
        if account is None or wanted != proof:
            raise sign_in.SignInFailed("no")
        return account

    async def first_name(_account):
        return None

    async def send(phones, ring):
        made.pushed += [(push_token, ring.payload()) for _, push_token in phones]
        return [push.Sent.YES] * len(phones)

    class NoRooms:
        """LiveKit, with nobody on a call."""

        room = SimpleNamespace(list_rooms=None)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

    async def list_rooms(_request):
        return SimpleNamespace(rooms=[])

    async def tell(user, note, *, only=None):
        made.told.append((user.name, json.loads(note.payload(user.language)), note.waits))
        return True

    NoRooms.room.list_rooms = list_rooms
    monkeypatch.setattr(livekit, "LiveKitAPI", NoRooms)
    monkeypatch.setattr(notify, "tell", tell)
    monkeypatch.setattr(sign_in, "who_signed_in", who_signed_in)
    monkeypatch.setattr(sign_in, "first_name", first_name)
    monkeypatch.setattr(push, "send", send)
    monkeypatch.setattr(push, "services", lambda: {push.Platform.ANDROID: None})
    return made


# --- two accounts

ZONE = "Asia/Kolkata"
YES = {"adult": True, "timezone": ZONE}
ALWAYS = {
    day: {"from": "00:00", "to": "00:00"}
    for day in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
}
NEVER = dict.fromkeys(ALWAYS)


def invite(client, person: dict) -> str:
    answer = client.post(f"/api/people/{person['id']}/connect", json=YES)
    assert answer.status_code == 200, answer.text
    return answer.json()["code"]


def accept(client, code: str, **values):
    sent = YES | {"code": code, "agreed": True, "relation": "friend"} | values
    return client.post("/api/connect/accept", json=sent)


def connect(world, one, other) -> tuple[dict, dict]:
    """Returns the row each of them has about the other."""
    mine = world.person(one, "Didi", timezone=ZONE)
    answer = accept(other, invite(one, mine))
    assert answer.status_code == 200, answer.text
    theirs = next(p for p in world.db.rows("people") if p["id"] == answer.json()["person_id"])
    return mine, theirs


@pytest.fixture
def two(world):
    """Two accounts, connected, whose phones may ring at any hour."""
    one = world.account("Meera", ring_hours=ALWAYS)
    other = world.account("Tara", ring_hours=ALWAYS)
    mine, theirs = connect(world, one, other)
    return one, other, mine, theirs
