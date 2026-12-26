"""What is written for a new visitor, without a database."""

import asyncio
from dataclasses import fields
from datetime import UTC, datetime, timedelta

import pytest

from missucall import store
from missucall.config import VISITOR_NAMES
from missucall.core.rules import Person


@pytest.fixture
def sent(monkeypatch):
    """Everything written, by table. The database answers with the row it was given."""
    rows = []

    async def send(method, table, *, json=None, **_):
        if method == "POST":
            rows.append((table, json))
        if table == "users" and method == "GET":
            row = {"id": 1, "voice_consent_at": None, "expires_at": None, "voices": []}
            row |= {"setup_step": "how", "setup_paused": False, "language": "en"}
            row |= {"is_owner": False, "auth_user_id": None}
            return [row | rows[-1][1]] if rows else []
        if table == "people" and method == "POST":
            return [dict.fromkeys(field.name for field in fields(Person)) | {"id": 1} | json]
        return []

    monkeypatch.setattr(store, "_send", send)
    monkeypatch.setenv("DEMO_USER_NAME", "मालिक")
    monkeypatch.setenv("DEMO_PERSON_NAME", "काकी")
    return rows


def test_a_visitor_never_gets_the_owners_names(sent):
    visitor = asyncio.run(store.new_user("a", timedelta(days=1)))
    assert (visitor.name, visitor.is_visitor) == (VISITOR_NAMES[0], True)
    assert asyncio.run(store.practice_person(visitor)).name == VISITOR_NAMES[1]
    assert "मालिक" not in str(sent) and "काकी" not in str(sent)


def test_the_owner_keeps_their_own_names_and_never_expires(sent):
    owner = asyncio.run(store.new_user("demo"))
    assert (owner.name, owner.is_visitor) == ("मालिक", False)
    assert asyncio.run(store.practice_person(owner)).name == "काकी"


def test_samples_are_marked_and_use_made_up_names(sent, monkeypatch):
    real = store._send

    async def send(method, table, *, json=None, **rest):
        if isinstance(json, list):
            sent.append((table, json))
            return json
        return await real(method, table, json=json, **rest)

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.add_samples(store.User(1, "रोहन")))
    calls = next(rows for table, rows in sent if table == "calls")
    assert len(calls) == 3 and all(call["is_sample"] for call in calls)
    assert "काकी" not in str(sent)


def test_a_stop_from_an_old_call_does_not_undo_a_newer_yes(monkeypatch):
    asked = []

    async def send(method, table, *, params, json):
        asked.append((method, table, params, json))
        return []

    monkeypatch.setattr(store, "_send", send)
    at = datetime(2026, 12, 26, 8, 45, tzinfo=UTC)
    asyncio.run(store.may_have_stopped(3, at))
    [(_, table, params, saved)] = asked
    assert (table, params["id"], saved) == ("people", "eq.3", {"stop_heard_at": at.isoformat()})
    # In quotes, because the time holds a dot and colons.
    assert params["or"] == f'(consent_at.is.null,consent_at.lt."{at.isoformat()}")'


def test_a_new_yes_ends_the_pause_but_never_a_stop(monkeypatch):
    asked = []

    async def send(_method, _table, *, params, json):
        asked.append((params, json))
        return []

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.record_consent(3))
    [(params, saved)] = asked
    assert params["stopped_at"] == "is.null"
    assert saved["consent_at"] and saved["stop_heard_at"] is None


def test_no_phone_rings_while_a_stop_is_open(monkeypatch):
    def row(**people):
        return {"id": 1, "platform": "android", "push_token": "t"} | {
            "people": {"stopped_at": None, "stop_heard_at": None} | people
        }

    async def send(*_, **__):
        return [row(), row(stopped_at="x"), row(stop_heard_at="x")]

    monkeypatch.setattr(store, "_send", send)
    assert len(asyncio.run(store.phones_to_ring(3, datetime.now(UTC)))) == 1
