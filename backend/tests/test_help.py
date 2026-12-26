"""Someone may need help: the alert during a phone call, and one press to talk to them."""

import asyncio
import inspect
import json
import logging
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from missucall import notify, phone_line, push, store
from missucall.api import help as helping
from missucall.core import incoming
from missucall.core.flow import Event, Outcome, State
from missucall.notify import Kind, Note
from missucall.rooms import CallStatus
from missucall.stores import help as alerts
from missucall.worker import agent

from .test_api import claims, client, database  # noqa: F401
from .test_phone_line import HOOK, NUMBER, after, line  # noqa: F401
from .test_phone_line import call as finished_call
from .test_rules import person
from .test_worker import call, saved, told  # noqa: F401

TAKE = phone_line.take  # `line` puts another in its place
SAID = "my chest hurts so much"
USER = store.User(1, "रोहन", is_owner=True)


@pytest.fixture
def noted(monkeypatch):
    """The alerts in the database, and what the user's browsers were told, in order."""
    seen = {"rows": {}, "told": [], "reached": True, "down": False}

    async def begin(call_id, user_id, who, ending):
        if seen["down"]:
            raise store.StoreError("no")
        if call_id in seen["rows"]:
            return False
        seen["rows"][call_id] = {"user": user_id, "who": who, "ending": ending, "sent": False}
        return True

    async def sent(call_id):
        if seen["down"]:
            raise store.StoreError("no")
        seen["rows"][call_id]["sent"] = True

    async def was_sent(call_id):
        return seen["rows"][call_id]["sent"]

    async def find(user_id, call_id):
        row = seen["rows"].get(call_id)
        return alerts.Alert(row["who"], row["ending"]) if row and row["user"] == user_id else None

    async def tell(user, note):
        seen["told"].append((user.id, note.kind, note.person and note.person.id, note.call_id))
        return seen["reached"]

    for fake in (begin, sent, was_sent, find):
        monkeypatch.setattr(alerts, fake.__name__, fake)
    monkeypatch.setattr(notify, "tell", tell)
    return seen


def need_help(client, secret=HOOK, **body):  # noqa: F811
    body = {"interaction": "call-1", "phone": NUMBER} | body
    headers = {"Authorization": f"Bearer {secret}"}
    return client.post("/api/line/help", json=body, headers=headers)


THE_CALL = str(incoming.id_for("call-1"))


# --- during a call to the phone line


def test_the_user_is_told_while_they_are_still_on_the_line(line, noted, client):  # noqa: F811
    assert need_help(client).json() == {"ok": True}
    assert noted["told"] == [(1, Kind.EMERGENCY, 1, THE_CALL)]


@pytest.mark.parametrize("phone", ["+915550009999", "", None])
def test_a_stranger_or_a_hidden_number_counts_too(line, noted, client, phone):  # noqa: F811
    assert need_help(client, phone=phone).status_code == 200
    assert noted["told"] == [(1, Kind.EMERGENCY, None, THE_CALL)]
    (row,) = noted["rows"].values()
    assert row["ending"] == ("9999" if phone else "")


def test_one_call_alerts_once_however_often_the_agent_asks(line, noted, client):  # noqa: F811
    for _ in range(3):
        assert need_help(client).status_code == 200
    assert len(noted["told"]) == 1
    need_help(client, interaction="call-2")
    assert len(noted["told"]) == 2


def test_only_the_agent_can_ask(line, noted, client):  # noqa: F811
    assert need_help(client, secret="x" * 32).status_code == 403
    assert client.post("/api/line/help", json={"interaction": "call-1"}).status_code == 403
    assert "hmac.compare_digest" in inspect.getsource(helping.someone_needs_help)
    assert not noted["told"]


def test_without_a_phone_line_there_is_no_such_address(noted, client):  # noqa: F811
    assert need_help(client).status_code == 404


def test_what_a_caller_said_goes_nowhere(
    line,  # noqa: F811
    noted,
    client,  # noqa: F811
    caplog,
):
    """Even if the agent, or a caller who talks it into something, sends more than we asked for."""
    caplog.set_level(logging.DEBUG)
    assert need_help(client, reason=SAID, user_name=SAID, transcript=[SAID]).status_code == 200
    bad = client.post(
        "/api/line/help",
        content=json.dumps({"phone": [SAID], "note": SAID}),
        headers={"Authorization": f"Bearer {HOOK}"},
    )
    assert bad.status_code == 422
    assert SAID not in bad.text + caplog.text + repr(noted)
    text = Note(Kind.EMERGENCY, person(name="Kamla"), THE_CALL).payload("en")
    assert set(json.loads(text)) == {"kind", "name", "language", "open", "tag"}


def test_a_database_that_fails_holds_no_alert_up(noted):
    noted["down"] = True
    asyncio.run(phone_line.alert(uuid4(), USER, person(), "1234"))
    assert len(noted["told"]) == 1


# --- and the check after it


def after_the_call(after):  # noqa: F811
    after["events"] = {Event.EMERGENCY}
    asyncio.run(TAKE(finished_call(), USER, person()))


def test_the_check_after_the_call_does_not_alert_twice(line, noted, after, client):  # noqa: F811
    need_help(client)
    after_the_call(after)
    assert len(noted["told"]) == 1
    assert after["saved"]["finish_call"][0][1] == "emergency"  # Today still shows it


def test_it_alerts_if_the_agent_never_did(noted, after):  # noqa: F811
    after_the_call(after)
    assert [kind for _, kind, *_ in noted["told"]] == [Kind.EMERGENCY]


def test_it_tries_again_if_nobody_was_reached(line, noted, after, client):  # noqa: F811
    noted["reached"] = False
    need_help(client)
    noted["reached"] = True
    after_the_call(after)
    assert len(noted["told"]) == 2
    assert all(row["sent"] for row in noted["rows"].values())


def test_only_the_database_decides_who_was_first(monkeypatch):
    asked = []

    async def send(method, table, *, prefer="", params=None, json=None):
        asked.append((method, table, prefer, params, json))
        return []

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(alerts.begin(UUID(THE_CALL), 1, person(), "1234")) is False
    ((method, table, prefer, params, row),) = asked
    assert (method, table, prefer) == ("POST", "help_alerts", "resolution=ignore-duplicates")
    assert params == {"on_conflict": "call_id"}
    assert row == {"call_id": THE_CALL, "user_id": 1, "person_id": 1, "phone_ending": "1234"}


# --- one press to be together


@pytest.fixture
def room(monkeypatch):
    """What LiveKit says about the room, and who is in it."""
    now = {"status": CallStatus("help", "emergency"), "here": {"relative"}}

    async def read_status(_livekit, _call_id):
        return now["status"]

    async def who_is_here(_livekit, _call_id):
        if isinstance(now["here"], Exception):
            raise now["here"]
        return now["here"]

    from missucall.api import app as module

    monkeypatch.setattr(module, "read_status", read_status)
    monkeypatch.setattr(helping, "who_is_here", who_is_here)
    return now


def test_the_notification_opens_the_screen_with_the_button():
    urgent = json.loads(Note(Kind.EMERGENCY, person(), THE_CALL).payload("en"))
    assert urgent["open"] == f"/help#{THE_CALL}"
    assert json.loads(Note(Kind.RANG, person(), THE_CALL).payload("en"))["open"] == "/people/1"


@pytest.mark.parametrize(
    ("status", "here", "state"),
    [
        (CallStatus("ended", "emergency"), {"relative", "agent"}, "telling"),  # 112 comes first
        (CallStatus("help", "emergency"), {"relative"}, "open"),
        (CallStatus("connected", "emergency"), {"relative"}, "open"),  # it was being translated
        (CallStatus("help", "emergency"), {"relative", "host"}, "together"),
        (CallStatus("help", "emergency"), set(), "gone"),
        (CallStatus("companion"), {"relative"}, "gone"),  # nobody needs help on this call
        (None, set(), "gone"),
        (CallStatus("help", "emergency"), TimeoutError(), "gone"),  # then they are told to ring
    ],
)
def test_the_button_is_there_only_while_they_are(
    client,  # noqa: F811
    noted,
    room,
    status,
    here,
    state,
):
    made = client.post("/api/calls").json()["id"]
    room.update(status=status, here=here)
    assert client.get(f"/api/help/{made}").json()["state"] == state
    joined = client.post(f"/api/help/{made}/join")
    if state in ("open", "together"):
        assert claims(joined.json())["sub"] == "host"
        assert claims(joined.json())["video"]["room"] == f"call-{made}"
    else:
        assert joined.status_code == 409


def test_nobody_else_can_look_or_join(client, database, noted, room, monkeypatch):  # noqa: F811
    made = client.post("/api/calls").json()["id"]
    theirs = store.Call(UUID(made), None, person(), store.User(2, "Someone else"))

    async def find_call(_call_id):
        return theirs

    monkeypatch.setattr(store, "find_call", find_call)
    assert client.get(f"/api/help/{made}").status_code == 404
    assert client.post(f"/api/help/{made}/join").status_code == 404
    noted["rows"][UUID(made)] = {"user": 2, "who": person(), "ending": "1234", "sent": True}
    assert client.get(f"/api/help/{made}").status_code == 404


def test_after_a_phone_call_it_says_whom_to_ring_and_there_is_nothing_to_join(
    line,  # noqa: F811
    noted,
    client,  # noqa: F811
):
    need_help(client)
    found = client.get(f"/api/help/{THE_CALL}").json()
    assert found == {"state": "phone", "name": "मम्मी", "phone_ending": "1234"}
    assert client.post(f"/api/help/{THE_CALL}/join").status_code == 404


def test_nothing_rings_the_person_by_itself(line, noted, room, client, database, monkeypatch):  # noqa: F811
    """They may be dialling 112. Only the user rings them, with a press or their own phone."""
    rung = []

    async def send(*args):
        rung.append(args)
        return []

    async def phones_to_ring(*args):
        rung.append(args)
        return []

    monkeypatch.setattr(push, "send", send)
    monkeypatch.setattr(push, "services", lambda: {"android": object()})
    database["person"] = person(is_practice=True)  # so that it can be rung at any hour
    made = client.post("/api/calls").json()["id"]
    rung.clear()  # that one was a press
    monkeypatch.setattr(store, "phones_to_ring", phones_to_ring)
    need_help(client)
    for call_id in (made, THE_CALL):
        client.get(f"/api/help/{call_id}")
        client.post(f"/api/help/{call_id}/join")
    assert rung == []


# --- what the worker does


@pytest.fixture
def on_the_line(call, told, monkeypatch):  # noqa: F811
    """A call whose sound and room are replaced, and what happened to it in order."""
    done = []
    call.perform = agent.Call.perform.__get__(call)
    call.interpreter = None
    call.ctx = SimpleNamespace(room=SimpleNamespace(remote_participants={"relative": object()}))
    call.last_activity = 0.0

    async def interrupt(force):
        pass

    call.session = SimpleNamespace(
        interrupt=interrupt,
        input=SimpleNamespace(set_audio_enabled=lambda on: done.append(("listens", on))),
    )

    def keep(name, shown):
        async def note(*args, **values):
            done.append((name, shown(*args, **values)))

        monkeypatch.setattr(call, name, note)

    keep("play", lambda said: str(said))
    keep("publish", lambda status: (status.state, status.outcome))
    keep("catch_last_words", lambda: None)
    keep("leave", lambda hang_up: hang_up)
    return done


def run_emergency(call):  # noqa: F811
    async def scenario():
        call.dispatch(Event.OPENING_DONE)
        call.dispatch(Event.EMERGENCY)
        while not call.action.done():
            await call.action

    asyncio.run(scenario())


def test_jumbo_says_112_first_then_goes_and_leaves_the_line_open(call, on_the_line):  # noqa: F811
    run_emergency(call)
    assert on_the_line == [
        ("publish", (State.ENDED, Outcome.EMERGENCY)),
        ("play", "emergency"),
        ("catch_last_words", None),
        ("listens", False),  # nothing they say after that is heard by an AI
        ("publish", (State.HELP, Outcome.EMERGENCY)),
        ("leave", False),
    ]
    assert call.flow.outcome is Outcome.EMERGENCY


def test_if_they_have_hung_up_the_line_does_not_stay_open(call, on_the_line):  # noqa: F811
    call.ctx.room.remote_participants.clear()
    run_emergency(call)
    assert on_the_line[-1] == ("leave", True)
    assert ("publish", (State.HELP, Outcome.EMERGENCY)) not in on_the_line


# --- what the agent at Sarvam is told


def test_the_agent_says_112_before_it_tells_us():
    from .test_phone_line import instructions

    (rule,) = [each for each in instructions().splitlines() if each.startswith("- Emergency")]
    assert rule.index("call 112 right now") < rule.index("call tool:alert_someone")
    assert "Never say that anyone is coming" in rule
