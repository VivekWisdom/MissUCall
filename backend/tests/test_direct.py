"""Ringing another account: who may, what each may see, and the AI when nobody answers."""

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from livekit import api as livekit

from missucall import store
from missucall.core import limits
from missucall.core.flow import Event, Flow, Line, Outcome, State
from missucall.core.recap import Kind, Note, Recap
from missucall.stores import direct

from .test_accounts import see
from .world import NEVER


def ring(client, person: dict, **values):
    return client.post("/api/direct", json={"person_id": person["id"]} | values)


def rung(client, person: dict) -> str:
    answer = ring(client, person)
    assert answer.status_code == 200, answer.text
    return f"/api/direct/{answer.json()['id']}"


def grants(answer) -> livekit.access_token.Claims:
    assert answer.status_code == 200, answer.text
    return livekit.TokenVerifier("key", "s" * 32).verify(answer.json()["token"])


def rows_of(world, path: str) -> tuple[dict, dict]:
    """The caller's row, and the one of whoever was rung."""
    call_id = path.rsplit("/", 1)[1]
    found = world.db.rows("calls")
    mine = next(row for row in found if row["id"] == call_id)
    return mine, next(row for row in found if row["direct_id"] == call_id)


def test_their_phones_and_browsers_ring_and_the_two_talk_without_an_ai(world, two):
    one, other, mine, theirs = two
    phone = world.phone(other)
    path = rung(one, mine)
    [(_, sent)] = world.pushed
    assert (sent["type"], sent["kind"], sent["user_name"]) == ("ring", "direct", theirs["name"])
    assert path.endswith(sent["call_id"])
    [(who, note, waits)] = world.told
    assert (who, note["kind"], note["name"], waits) == ("Tara", "direct", theirs["name"], 30)
    assert note["open"] == f"/talk#{sent['call_id']}"

    page = world.browser()  # the phone app has no cookie
    assert page.get(path, headers=phone).json() == {"state": "ringing"}
    assert one.post(f"{path}/join").status_code == 409  # nobody has answered yet
    theirs_in = grants(page.post(f"{path}/answer", headers=phone))
    assert one.get(path).json() == {"state": "talking"}
    mine_in = grants(one.post(f"{path}/join"))
    assert theirs_in.video.room == mine_in.video.room == f"call-{sent['call_id']}"
    assert theirs_in.identity != mine_in.identity
    for each in (theirs_in, mine_in):
        assert not each.room_config.agents
        assert each.room_config.max_participants == 2
    # Both have talked, and each only on their own row.
    talks = [row["person_id"] for row in world.db.rows("talks")]
    assert sorted(talks) == sorted([mine["id"], theirs["id"]])
    assert one.post(f"{path}/end").status_code == 204
    assert other.get(path).json() == {"state": "ended"}


def test_only_the_first_phone_gets_in(world, two):
    one, other, mine, _ = two
    path = rung(one, mine)
    assert other.post(f"{path}/answer").status_code == 200
    assert other.post(f"{path}/answer").status_code == 409


def test_declining_only_ends_it_and_isnt_told(two):
    one, other, mine, _ = two
    path = rung(one, mine)
    assert other.post(f"{path}/decline").status_code == 204
    assert one.get(path).json() == {"state": "ended"}
    assert other.post(f"{path}/answer").status_code == 409


def test_it_rings_for_half_a_minute(world, two):
    one, other, mine, _ = two
    path = rung(one, mine)
    row, _ = rows_of(world, path)
    rings = datetime.fromisoformat(row["rings_until"]) - datetime.now(UTC)
    assert timedelta(seconds=25) < rings <= timedelta(seconds=30)
    row["rings_until"] = datetime.now(UTC).isoformat()
    assert one.get(path).json() == {"state": "ended"}
    assert other.post(f"{path}/answer").status_code == 409


def test_an_open_page_learns_who_rings_by_their_own_name_for_them(world, two):
    one, other, mine, theirs = two
    assert other.get("/api/direct").json() == {"connected": True, "call": None}
    path = rung(one, mine)
    found = other.get("/api/direct").json()["call"]
    call_id = path.rsplit("/", 1)[1]
    assert found == {"id": call_id, "name": theirs["name"], "person_id": theirs["id"]}
    assert one.get("/api/direct").json()["call"] is None  # the caller isn't rung
    assert world.account("Ravi").get("/api/direct").json() == {"connected": False, "call": None}


ROUTES = [
    ("GET", ""),
    ("POST", "/answer"),
    ("POST", "/decline"),
    ("POST", "/join"),
    ("POST", "/end"),
    ("POST", "/jumbo"),
]


@pytest.mark.parametrize(("method", "route"), ROUTES)
def test_a_call_is_only_there_for_the_two_of_them(world, two, method, route):
    one, _, mine, _ = two
    path = rung(one, mine)
    stranger = world.account("Ravi")
    phone = world.phone(stranger)
    assert stranger.request(method, f"{path}{route}").status_code == 404
    assert world.browser().request(method, f"{path}{route}", headers=phone).status_code == 404
    assert world.browser().request(method, f"{path}{route}").status_code == 401
    assert stranger.request(method, f"/api/direct/{uuid4()}{route}").status_code == 404
    assert one.get(path).json() == {"state": "ringing"}  # and nothing changed


def test_each_can_do_only_their_part(two):
    one, other, mine, _ = two
    path = rung(one, mine)
    for client, route in ((one, "answer"), (one, "decline"), (other, "join"), (other, "jumbo")):
        assert client.post(f"{path}/{route}").status_code == 404
    assert one.get(path).json() == {"state": "ringing"}


def test_the_id_of_the_other_row_opens_nothing(world, two):
    one, _other, mine, _ = two
    for row in rows_of(world, rung(one, mine)):
        assert world.browser().post(f"/api/calls/{row['id']}/answer").status_code == 404
        assert one.get(f"/api/calls/{row['id']}").status_code in (403, 422)
    _, theirs = rows_of(world, rung(one, mine))
    assert one.get(f"/api/direct/{theirs['id']}").status_code == 404


def test_someone_who_isnt_connected_cant_be_rung(world, two):
    one, other, mine, theirs = two
    plain = world.person(one, "Bhai", consent_at="2026-12-01T10:00:00+00:00")
    assert ring(one, plain).status_code == 409
    assert ring(one, theirs).status_code == 404  # that row is the other one's
    other.delete(f"/api/people/{theirs['id']}/connection")
    assert ring(one, mine).status_code == 409
    assert ring(other, theirs).status_code == 409
    assert (world.pushed, world.told) == ([], [])
    assert not [row for row in world.db.rows("calls") if row["kind"] == "direct"]


def test_ending_it_while_it_rings_leaves_nobody_to_answer(two):
    one, other, mine, _theirs = two
    path = rung(one, mine)
    one.delete(f"/api/people/{mine['id']}/connection")
    assert other.post(f"{path}/answer").status_code == 409
    assert one.post(f"{path}/end").status_code == 204
    assert one.post(f"{path}/jumbo").status_code == 409


def test_outside_their_hours_nothing_rings_and_jumbo_is_offered(world, two):
    one, other, mine, _ = two
    world.phone(other)
    world.user(other)["ring_hours"] = NEVER
    answer = ring(one, mine)
    assert answer.json()["silent"] is True
    path = f"/api/direct/{answer.json()['id']}"
    assert (world.pushed, world.told) == ([], [])
    assert other.get("/api/direct").json()["call"] is None
    assert other.post(f"{path}/answer").status_code == 409
    assert one.post(f"{path}/jumbo").status_code == 200
    # They find out that someone rang, from their own list.
    [missed] = other.get("/api/line/calls").json()
    assert missed["name"] == "Meera"


def test_the_callers_own_quiet_hours_dont_stop_them(world, two):
    one, _, mine, _ = two
    world.user(one)["ring_hours"] = NEVER
    path = rung(one, mine)
    one.post(f"{path}/end")
    assert one.post(f"{path}/jumbo").status_code == 200


def test_outside_the_times_the_user_noted_they_are_asked_first(two):
    one, _, mine, _ = two
    day = (datetime.now(UTC) + timedelta(hours=5.5)).weekday()
    other_day = {"days": [(day + 3) % 7], "from": "10:00", "to": "11:00"}
    mine["availability"] = {"usual": [other_day], "once": [], "away": []}
    refused = ring(one, mine)
    assert (refused.status_code, refused.json()["detail"]) == (409, "outside_their_times")
    assert ring(one, mine, confirmed=True).status_code == 200


def test_a_phone_that_signed_out_neither_rings_nor_answers(world, two):
    one, other, mine, _ = two
    phone = world.phone(other)
    other.post("/api/sign-out")
    path = rung(one, mine)
    assert world.pushed == []
    assert world.browser().post(f"{path}/answer", headers=phone).status_code == 401


def test_jumbo_comes_only_after_no_answer_and_not_forever(world, two):
    one, other, mine, _ = two
    path = rung(one, mine)
    assert one.post(f"{path}/jumbo").status_code == 409  # it still rings
    other.post(f"{path}/decline")
    got_in = grants(one.post(f"{path}/jumbo"))
    _, theirs = rows_of(world, path)
    assert got_in.video.room == f"call-{theirs['id']}"  # never the room where the two talk
    assert len(got_in.room_config.agents) == 1
    used = [row["user_id"] for row in world.db.rows("usage") if row["kind"] == "call"]
    assert used == [world.user(one)["id"]]
    for _ in range(limits.ANSWERS - 1):
        assert one.post(f"{path}/jumbo").status_code == 200
    assert one.post(f"{path}/jumbo").status_code == 409
    mine_row, _ = rows_of(world, path)
    mine_row["created_at"] = (datetime.now(UTC) - timedelta(minutes=11)).isoformat()
    theirs["answers"] = 0
    assert one.post(f"{path}/jumbo").status_code == 409


def test_after_an_answered_call_there_is_no_jumbo(two):
    one, other, mine, _ = two
    path = rung(one, mine)
    other.post(f"{path}/answer")
    one.post(f"{path}/end")
    assert one.post(f"{path}/jumbo").status_code == 409


def test_the_recap_is_only_for_the_one_who_was_rung(world, two):
    one, other, mine, theirs = two
    path = rung(one, mine)
    other.post(f"{path}/decline")
    one.post(f"{path}/jumbo")
    _, row = rows_of(world, path)
    record = asyncio.run(store.find_call(row["id"]))
    notes = Recap(notes=(Note(Kind.MESSAGE, "bring the blue umbrella"),))
    asyncio.run(store.finish_call(record.id, Outcome.COMPANION, recap="writing"))
    asyncio.run(store.save_notes(record, notes))
    asyncio.run(store.save_recap(record, notes))
    assert "blue umbrella" in str(see(other, theirs)["recaps"])
    [shown] = other.get("/api/line/calls").json()
    assert shown["notes"] == ["bring the blue umbrella"]
    for page in (f"/api/people/{mine['id']}", "/api/line/calls", "/api/today", "/api/people"):
        assert "umbrella" not in one.get(page).text


def test_ringing_has_a_limit(world, two, monkeypatch):
    one, _, mine, _ = two
    monkeypatch.setitem(limits._A_DAY, limits.Kind.DIRECT, (1, 100))
    assert ring(one, mine).status_code == 200
    assert ring(one, mine).status_code == 429


# --- the worker


def test_jumbo_starts_at_once_and_still_hears_a_stop_and_an_emergency():
    flow = Flow(for_message=True)
    move = flow.handle(Event.OPENING_DONE)
    assert (move.state, move.line) == (State.COMPANION, None)
    assert flow.handle(Event.WANTS_TO_GO).line is Line.ASK_SHARE
    for event, outcome in (
        (Event.STOP, Outcome.STOPPED),
        (Event.EMERGENCY, Outcome.EMERGENCY),
    ):
        flow = Flow(for_message=True)
        flow.handle(Event.OPENING_DONE)
        assert flow.handle(event).outcome is outcome


def test_nobody_under_18_chats_here_either():
    move = Flow(for_message=True, may_chat=False).handle(Event.OPENING_DONE)
    assert (move.state, move.line) == (State.ENDED, Line.CANT_COME)


@pytest.fixture
def message(world, two):
    """The worker's side of a call that nobody answered."""
    from missucall.worker.message import MessageCall, on_the_line

    one, other, mine, theirs = two
    theirs |= {"name": "My secret nickname", "relation": "nosy cousin", "speak_slower": False}
    world.user(one)["language"] = "bn"
    path = rung(one, mine)
    other.post(f"{path}/decline")
    one.post(f"{path}/jumbo")
    _, row = rows_of(world, path)

    async def make():
        record = await store.find_call(row["id"])
        rang = await direct.for_message(record.id)
        person = on_the_line(rang.caller.user, rang.caller.person, record.person)
        return MessageCall(SimpleNamespace(), record, person)

    return asyncio.run(make())


def test_jumbo_gives_the_caller_nothing_away(message):
    said = message.instructions() + str(message.lines_to_speak()._makers)
    assert "Meera" in said  # what the caller calls themselves
    assert "Tara" in said
    for secret in ("My secret nickname", "nosy cousin"):
        assert secret not in said
    assert (message.memories, message.kept, message.mood_wanted) == ([], [], False)


def test_jumbo_speaks_the_callers_language_and_never_the_cloned_voice(message, monkeypatch):
    from missucall.sarvam import voice

    async def cloned(*_args, **_more):
        raise AssertionError("no cloned voice here")

    asked = []

    async def companion(_sarvam, text, language, pace):
        asked.append((text, language))

    monkeypatch.setattr(voice, "opening_clip", cloned)
    monkeypatch.setattr(voice, "cloned_opening", cloned)
    monkeypatch.setattr(voice, "companion_clip", companion)

    async def make_all():
        for make in message.lines_to_speak()._makers.values():
            await make()

    asyncio.run(make_all())
    assert {language for _, language in asked} == {"bn"}
    assert any("AI" in text for text, _ in asked)


def test_the_one_who_was_rung_reads_about_them_by_their_own_name(message, monkeypatch, world):
    from missucall.sarvam import recap

    found = Recap(notes=(Note(Kind.MESSAGE, "call me on Sunday"),))
    seen = []

    async def write(_sarvam, talk):
        seen.append(talk)
        return found

    monkeypatch.setattr(recap, "write", write)

    async def scenario():
        message.flow.handle(Event.OPENING_DONE)
        message.flow.handle(Event.NO_ANSWER)
        message.talk.append(recap.Turn(True, "please call me on Sunday"))
        await message.finish()

    world.told.clear()
    asyncio.run(scenario())
    assert (seen[0].person, seen[0].rang, seen[0].mood) == ("My secret nickname", True, False)
    [(who, note, _)] = world.told
    assert (who, note["kind"], note["name"]) == ("Tara", "rang", "My secret nickname")
    assert message.talk == []


def test_a_stop_said_to_jumbo_ends_it_for_both(message, two):
    async def scenario():
        async def perform(_move):
            pass

        message.perform = perform
        message.flow.handle(Event.OPENING_DONE)
        message.dispatch(Event.STOP)
        await asyncio.gather(*message.saves)

    asyncio.run(scenario())
    assert two[2]["stopped_at"]
    assert two[3]["stopped_at"]


@pytest.mark.parametrize("stopped", [False, True])
def test_a_stop_that_came_meanwhile_keeps_jumbo_out(world, two, stopped):
    from missucall.worker import agent

    one, other, mine, theirs = two
    path = rung(one, mine)
    other.post(f"{path}/decline")
    one.post(f"{path}/jumbo")
    _, row = rows_of(world, path)
    if stopped:
        other.delete(f"/api/people/{theirs['id']}/connection")

    async def make():
        return await agent.message_call(SimpleNamespace(), await store.find_call(row["id"]))

    assert (asyncio.run(make()) is None) is stopped
