"""The success measure, error alerts, a second try at a recap, and a stop that can't get lost."""

import asyncio
import json
import logging
from datetime import UTC, datetime

import aiohttp
import pytest
from livekit import api as livekit

from missucall import faults, notify, store
from missucall.api import app as module
from missucall.core import decisions, incoming, success
from missucall.core.flow import Event, Outcome, State
from missucall.core.language import Language
from missucall.core.recap import Recap
from missucall.faults import Fault
from missucall.sarvam import prism
from missucall.sarvam import recap as writer
from missucall.stores import trust
from missucall.worker import agent

from .test_api import client, database, room_state  # noqa: F401
from .test_notify import KEY, on, sent  # noqa: F401
from .test_phone_line import HASHING, NUMBER, line  # noqa: F401
from .test_rules import person
from .test_worker import call, finish, saved  # noqa: F401

OWNER = store.User(1, "रोहन", is_owner=True)


def ended(outcome, calls, *, practice=False, incoming=False):
    return {"outcome": outcome, "calls": calls, "practice": practice, "incoming": incoming}


# --- the success measure


def test_only_calls_that_somebody_answered_count():
    rows = [ended("connected", 4), ended("companion", 8), ended("unanswered", 5)]
    found = success.counts(rows, practice=False)
    assert (found.talked, found.answered) == (4, 12)
    assert [one.outcome for one in found.ended] == ["companion", "unanswered", "connected"]


def test_practice_and_the_phone_number_are_apart():
    rows = [
        ended("connected", 1),
        ended("connected", 9, practice=True),
        ended("companion", 3, incoming=True),
    ]
    assert success.counts(rows, practice=False).answered == 1
    assert success.counts(rows, practice=True).talked == 9
    assert success.rang(rows) == 3


@pytest.fixture
def counted(monkeypatch):
    async def how_calls_ended(days):
        return [ended("connected", days)]

    async def count_faults(_days):
        return {"recap": 2}

    monkeypatch.setattr(trust, "how_calls_ended", how_calls_ended)
    monkeypatch.setattr(trust, "count_faults", count_faults)


def test_the_owner_sees_counts_and_nothing_else(client, counted):  # noqa: F811
    found = client.get("/api/numbers").json()
    assert [one["days"] for one in found] == [7, 28]
    assert found[0]["real"] == {
        "talked": 7,
        "answered": 7,
        "ended": [{"outcome": "connected", "calls": 7}],
    }
    assert set(found[0]) == {"days", "real", "practice", "rang", "faults"}
    assert client.get("/api/me").json()["sees_numbers"] is True


def test_nobody_else_may_see_them(client, counted, database):  # noqa: F811
    database["user"] = store.User(2, "Asha")
    assert client.get("/api/numbers").status_code == 404
    assert client.get("/api/me").json()["sees_numbers"] is False


# --- something broke


@pytest.fixture
def noted(monkeypatch):
    """What is counted, with the owner told whenever `due`."""
    seen = {"faults": [], "due": True}

    async def add_fault(kind):
        seen["faults"].append(kind)

    async def owner_to_tell(_at_most_every):
        due, seen["due"] = seen["due"], False
        return OWNER if due else None

    monkeypatch.setattr(trust, "add_fault", add_fault)
    monkeypatch.setattr(trust, "owner_to_tell", owner_to_tell)
    return seen


def test_the_owner_is_told_once_and_only_that_something_broke(noted, sent):  # noqa: F811
    for kind in (Fault.CALL, Fault.RECAP, Fault.SAVE):
        asyncio.run(faults.note(kind))
    assert noted["faults"] == ["call", "recap", "save"]
    [told] = sent["texts"]
    assert (told["kind"], told["open"], told["tag"]) == ("broken", "/numbers", "")
    assert "रोहन" not in json.dumps(told, ensure_ascii=False)


def test_telling_the_owner_is_claimed_for_an_hour_in_one_step(monkeypatch):
    asked = []

    async def send(method, table, *, params, json):
        asked.append((method, table, params, json))
        return []

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(trust.owner_to_tell(faults.TELL_EVERY)) is None
    [(method, table, params, values)] = asked
    assert (method, table, params["is_owner"]) == ("PATCH", "users", "is.true")
    assert params["or"].startswith("(fault_told_at.is.null,fault_told_at.lt.")
    before = datetime.fromisoformat(params["or"].split('"')[1])
    assert 3590 < (datetime.now(UTC) - before).total_seconds() < 3610
    assert set(values) == {"fault_told_at"}


def test_a_failed_notification_is_counted_and_never_loops(noted, sent):  # noqa: F811
    """The one that tells the owner fails too, and that one is not counted."""
    sent["status"] = 500
    assert not asyncio.run(notify.tell(OWNER, notify.Note(notify.Kind.TEST)))
    assert noted["faults"] == ["notification"]
    assert len(sent["requests"]) == 2


def test_a_browser_that_left_is_not_a_failure(noted, sent):  # noqa: F811
    sent["status"] = 410
    asyncio.run(notify.tell(OWNER, notify.Note(notify.Kind.TEST)))
    assert noted["faults"] == []


@pytest.mark.parametrize("trouble", [store.StoreError("down"), RuntimeError("a name"), OSError()])
def test_failing_to_count_a_failure_never_raises_or_logs_words(monkeypatch, caplog, trouble):
    async def add_fault(_kind):
        raise trouble

    monkeypatch.setattr(trust, "add_fault", add_fault)
    with caplog.at_level(logging.DEBUG):
        asyncio.run(faults.note(Fault.CALL))
    assert "a name" not in caplog.text


@pytest.mark.parametrize(
    "trouble", [livekit.ServerError("x", "y", status=503), aiohttp.ClientError()]
)
def test_the_api_counts_a_call_that_cannot_start(client, noted, monkeypatch, trouble):  # noqa: F811
    async def active_calls(_livekit):
        raise trouble

    made = client.post("/api/calls").json()
    monkeypatch.setattr(module, "active_calls", active_calls)
    assert client.post(f"/api/calls/{made['id']}/answer").status_code == 502
    assert noted["faults"] == ["call"]


@pytest.fixture
def broken(monkeypatch):
    kinds = []

    async def note(kind, _times=1):
        kinds.append(kind)

    monkeypatch.setattr(agent.faults, "note", note)
    return kinds


def test_the_worker_counts_a_failed_call_and_a_failed_recap(call, saved, broken, monkeypatch):  # noqa: F811
    async def write(_sarvam, _talk):
        raise writer.RecapError

    monkeypatch.setattr(agent.recap, "write", write)
    finish(call, Outcome.FAILED)
    assert sorted(broken) == ["call", "recap"]
    assert "recap_failed" in [name for name, *_ in saved]


def test_a_call_that_went_well_counts_nothing(call, saved, broken, monkeypatch):  # noqa: F811
    async def write(_sarvam, _talk):
        return Recap()

    monkeypatch.setattr(agent.recap, "write", write)
    finish(call, Outcome.COMPANION)
    assert broken == []


def test_a_recap_that_was_never_finished_is_marked(monkeypatch):
    asked = []

    async def send(method, table, *, params, json):
        asked.append((method, table, params["recap"], json))
        return [{"id": "1"}]

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(trust.give_up_on_lost_recaps()) == 2
    assert asked == [
        ("PATCH", table, "eq.writing", {"recap": "failed"}) for table in ("calls", "other_calls")
    ]


# --- a second try at a recap


@pytest.mark.parametrize(
    "trouble", [writer.RecapError(), KeyError("notes"), ValueError("a secret")]
)
@pytest.mark.parametrize(("failures", "works"), [(1, True), (2, False)])
def test_a_recap_is_tried_once_more_and_no_more(monkeypatch, caplog, trouble, failures, works):
    tries = []

    async def once(_sarvam, _talk):
        tries.append(1)
        if len(tries) <= failures:
            raise trouble
        return Recap(question="Ask how the temple was.")

    monkeypatch.setattr(writer, "_write_once", once)
    monkeypatch.setattr(writer, "AGAIN_AFTER", 0)
    if works:
        assert asyncio.run(writer.write(None, None)).question
    else:
        with pytest.raises(writer.RecapError):
            asyncio.run(writer.write(None, None))
    assert len(tries) == 2
    assert "a secret" not in caplog.text


# --- "stop calling me" and an emergency in one sentence


def both(stop=0.9, emergency=0.9, **more):
    return {"stop": {"noul": stop}, "emergency": {"noul": emergency}} | more


@pytest.mark.parametrize("language", list(Language))
def test_the_emergency_comes_first_and_the_stop_is_still_seen(monkeypatch, language):
    hindi = {"in_hindi": {"noul": 0.0}, "stop_in_hindi": {"noul": 0.0}}

    async def ask_safely(*_):
        return both(**hindi)

    monkeypatch.setattr(prism, "ask_safely", ask_safely)
    found = asyncio.run(prism.understand(None, State.CHECKING_ME, "…", "", language))
    assert (found.event, found.stops) == (Event.EMERGENCY, True)


def test_an_emergency_alone_is_no_stop():
    assert not decisions.asks_to_stop(State.COMPANION, both(stop=0.1), Language.HINDI)
    assert not decisions.asks_to_stop(State.COMPANION, None, Language.HINDI)


def prism_reads(monkeypatch, *, stops):
    async def understand(*_args):
        return prism.Reading(Event.EMERGENCY, stops=stops)

    monkeypatch.setattr(agent.prism, "understand", understand)


@pytest.mark.parametrize("stops", [True, False])
@pytest.mark.parametrize("translating", [True, False])
def test_both_in_one_sentence_alert_the_user_and_store_the_stop(
    call,  # noqa: F811
    saved,  # noqa: F811
    monkeypatch,
    stops,
    translating,
):
    told = []

    async def tell(_user, note):
        told.append(note.kind)
        return True

    monkeypatch.setattr(agent.notify, "tell", tell)
    prism_reads(monkeypatch, stops=stops)

    async def scenario():
        call.disclosed.set()
        call.interpreter = object() if translating else None  # it is there by then
        call.flow.state = State.TRANSLATING if translating else State.COMPANION
        if translating:
            call.said_while_translating(agent.Side(agent.RELATIVE, "hi", False), "…")
            await asyncio.gather(*call.checks)
        else:
            await call.heard("सीने में दर्द है, और फिर कभी फ़ोन मत करना")
        if call.saves:
            await asyncio.wait(call.saves)

    asyncio.run(scenario())
    assert told == ["emergency"]
    assert call.flow.outcome is Outcome.EMERGENCY
    assert ("stop_calls" in [name for name, *_ in saved]) is stops


# --- deleted, and added again with the same number

AT = "2026-12-26T09:00:00+00:00"
NEW = {
    "name": "Kamla",
    "relation": "aunt",
    "timezone": "Asia/Kolkata",
    "age_group": "60_74",
    "phone": NUMBER,
}


@pytest.fixture
def kept(monkeypatch, line, database):  # noqa: F811
    """The table of stops, and the one person's row."""
    seen = {"stops": {}, "added": None, "gone": False, "row": {}}
    key = incoming.phone_key(NUMBER, HASHING)

    async def send(method, table, *, params=None, json=None, prefer=""):
        if table == "people":
            row = {"user_id": 1, "phone_key": key} | seen["row"]
            stopped = row.get("stopped_at") or row.get("stop_heard_at")
            return [row] if stopped and method == "GET" else []
        assert table == "stopped_phones"
        if method == "POST":
            for row in json:
                seen["stops"][row["user_id"], row["phone_key"]] = row
            return json
        where = (int(params["user_id"][3:]), params["phone_key"][3:])
        found = seen["stops"].get(where)
        if method == "DELETE":
            assert params["stopped_at"] == "is.null"
            if found and not found["stopped_at"]:
                del seen["stops"][where]
            return []
        return [{name: found[name] for name in ("stopped_at", "stop_heard_at")}] if found else []

    async def forget_person(_person_id):
        seen["gone"] = True

    async def add_person(user_id, **values):
        seen["added"] = (user_id, values)
        known = {name: values[name] for name in ("stopped_at", "stop_heard_at") if name in values}
        return person(id=9, phone_ending="1234", **known)

    async def find_by_phone(_user_id, _key):
        return None

    monkeypatch.setattr(store, "_send", send)
    for fake in (forget_person, add_person, find_by_phone):
        monkeypatch.setattr(store, fake.__name__, fake)

    def stop(**asked):
        seen["row"] = {"stopped_at": None, "stop_heard_at": None} | asked
        database["person"] = person(phone_ending="1234", **asked)

    seen["stop"] = stop
    return seen


def test_a_stop_survives_deleting_and_adding_them_again(client, kept):  # noqa: F811
    kept["stop"](stopped_at=AT)
    assert client.delete("/api/people/1").status_code == 204
    assert kept["gone"]
    for _ in range(2):  # and again after that
        again = client.post("/api/people", json=NEW).json()
        assert (again["stopped"], again["cannot_ring"]) == (True, "stopped")


def test_only_the_hash_of_their_number_is_kept(client, kept):  # noqa: F811
    kept["stop"](stopped_at=AT)
    client.delete("/api/people/1")
    [row] = kept["stops"].values()
    assert set(row) == {"user_id", "phone_key", "stopped_at", "stop_heard_at"}
    assert NUMBER[-10:] not in str(row)


def test_a_pause_comes_back_once_and_a_new_yes_can_end_it(client, kept):  # noqa: F811
    kept["stop"](stop_heard_at=AT)
    client.delete("/api/people/1")
    again = client.post("/api/people", json=NEW).json()
    assert (again["may_have_stopped"], again["stopped"]) == (True, False)
    assert kept["stops"] == {}


def test_the_stop_stays_in_its_own_space(client, kept, database):  # noqa: F811
    kept["stop"](stopped_at=AT)
    client.delete("/api/people/1")
    database["user"] = store.User(2, "Asha")
    assert client.post("/api/people", json=NEW).json()["stopped"] is False


def test_taking_the_number_away_first_does_not_lose_it(client, kept, monkeypatch):  # noqa: F811
    async def change_person(_person_id, **_values):
        pass

    monkeypatch.setattr(store, "change_person", change_person)
    kept["stop"](stopped_at=AT)
    assert client.patch("/api/people/1", json={"phone": ""}).status_code == 204
    assert client.post("/api/people", json=NEW).json()["stopped"] is True


def test_someone_who_never_asked_leaves_nothing_behind(client, kept):  # noqa: F811
    kept["stop"]()
    client.delete("/api/people/1")
    assert kept["stops"] == {}
    assert client.post("/api/people", json=NEW).json()["stopped"] is False


def test_the_practice_person_starts_afresh(kept, monkeypatch):
    kept["stop"](stopped_at=AT)
    who = person(is_practice=True, phone_ending="1234", stopped_at=AT)
    asyncio.run(trust.remember_stop(who))
    assert kept["stops"] == {}
