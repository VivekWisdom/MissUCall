"""The user's own phones ring when someone may need help, and answering puts the two together."""

import asyncio
from types import SimpleNamespace

import pytest
from livekit import api as livekit

from missucall import notify, rings, store
from missucall.api import help_ring
from missucall.core.flow import Outcome
from missucall.rooms import HOST, RELATIVE, CallStatus

from .test_direct import grants, rows_of, rung
from .world import ALWAYS, NEVER

EMERGENCY = notify.Kind.EMERGENCY
TOLD_112 = CallStatus("connected", Outcome.EMERGENCY).dump()
TELLING = CallStatus("ended", Outcome.EMERGENCY).dump()


@pytest.fixture
def home(world):
    """Someone with an account and a phone, and a call that the AI is on with a relative."""
    client = world.account("Asha")
    phone = world.phone(client)
    person = world.person(client, "Nani")
    call = world.db._add("calls", {"person_id": person["id"]}, "", {})
    return SimpleNamespace(client=client, phone=phone, person=person, call_id=call["id"])


@pytest.fixture
def room(monkeypatch):
    """The room of the call: its status, and who is in it. Without a status there is none."""
    made = SimpleNamespace(status=TOLD_112, here={RELATIVE}, asked=0)

    async def list_rooms(_request):
        made.asked += 1
        rooms = [SimpleNamespace(metadata=made.status, num_participants=1)] if made.status else []
        return SimpleNamespace(rooms=rooms)

    async def list_participants(_request):
        here = [SimpleNamespace(identity=one) for one in made.here]
        return SimpleNamespace(participants=here)

    monkeypatch.setattr(livekit.LiveKitAPI.room, "list_rooms", list_rooms)
    monkeypatch.setattr(livekit.LiveKitAPI.room, "list_participants", list_participants, False)
    monkeypatch.setattr(help_ring, "ASKS_EVERY", 0)
    return made


def ring_for(home, *, person=True) -> bool:
    async def ring():
        call = await store.find_call(home.call_id)
        return await rings.for_help(call.user, call.person if person else None, str(home.call_id))

    return asyncio.run(ring())


def test_the_phone_says_who_and_never_what(world, home):
    assert ring_for(home)
    [(_, sent)] = world.pushed
    assert sent.pop("expires_at")
    assert sent == {
        "type": "ring",
        "kind": "help",
        "call_id": str(home.call_id),
        "user_name": "Nani",
        "language": "en",
    }


@pytest.mark.parametrize(
    ("hours", "in_quiet", "times"),
    [(NEVER, True, 1), (NEVER, False, 0), (ALWAYS, False, 1)],
)
def test_it_rings_through_quiet_hours_unless_the_user_said_no(world, home, hours, in_quiet, times):
    world.user(home.client).update(ring_hours=hours, timezone="Asia/Kolkata")
    if not in_quiet:
        answer = home.client.put("/api/me/hours/help", json={"on": False})
        assert answer.is_success, answer.text
    assert ring_for(home) is bool(times)
    assert len(world.pushed) == times


def test_a_stranger_wakes_nobody(world, home):
    assert not ring_for(home, person=False)
    assert world.pushed == []


def test_a_phone_that_signed_out_stays_silent(world, home):
    home.client.post("/api/sign-out")
    ring_for(home)
    assert world.pushed == []


def test_without_the_database_it_only_fails(home, monkeypatch):
    call = asyncio.run(store.find_call(home.call_id))

    async def down(*_, **__):
        raise store.StoreError("down")

    monkeypatch.setattr(store, "_send", down)
    assert asyncio.run(rings.for_help(call.user, call.person, str(home.call_id))) is False


def test_an_emergency_rings_beside_the_notification_and_nothing_else_does(monkeypatch):
    rang = []

    async def for_help(_user, _person, call_id):
        rang.append(call_id)
        return True

    monkeypatch.setattr(rings, "for_help", for_help)
    for kind in notify.Kind:  # browsers get nothing here: there is no key
        assert asyncio.run(notify.tell(None, notify.Note(kind, None, kind))) is (kind is EMERGENCY)
    assert rang == [EMERGENCY]


def test_answering_puts_the_user_in_the_call(world, home, room):
    page = world.browser()  # the phone app has no cookie
    path = f"/api/direct/{home.call_id}"
    assert page.get(path, headers=home.phone).json() == {"state": "ringing"}
    found = grants(page.post(f"{path}/answer", headers=home.phone))
    assert (found.identity, found.video.room) == (HOST, f"call-{home.call_id}")
    room.here.add(HOST)
    assert page.get(path, headers=home.phone).json() == {"state": "talking"}
    assert page.post(f"{path}/decline", headers=home.phone).status_code == 204


def test_nobody_comes_in_before_they_were_told_to_call_112(home, room, monkeypatch):
    monkeypatch.setattr(help_ring, "WAITS_SECONDS", 0.02)
    room.status = TELLING
    assert home.client.post(f"/api/direct/{home.call_id}/answer").status_code == 409
    assert room.asked > 1  # it waits for the words, and then lets them in

    async def told(_seconds):
        room.status = TOLD_112

    monkeypatch.setattr(help_ring, "WAITS_SECONDS", 5)
    monkeypatch.setattr(help_ring, "asyncio", SimpleNamespace(sleep=told))
    assert home.client.post(f"/api/direct/{home.call_id}/answer").status_code == 200


@pytest.mark.parametrize(
    ("status", "here"),
    [
        (None, set()),
        (TOLD_112, set()),  # they hung up
        (CallStatus("connected", Outcome.CONNECTED).dump(), {RELATIVE}),
    ],
)
def test_there_is_no_way_into_any_other_call(home, room, monkeypatch, status, here):
    monkeypatch.setattr(help_ring, "WAITS_SECONDS", 0)
    room.status, room.here = status, here
    assert home.client.post(f"/api/direct/{home.call_id}/answer").status_code == 409


def test_it_is_only_for_the_user_of_that_call(world, home, room):
    other = world.account("Tara")
    path = f"/api/direct/{home.call_id}"
    assert other.get(path).status_code == 404
    for what in ("answer", "decline", "join", "end", "jumbo"):
        assert other.post(f"{path}/{what}").status_code == 404
    for what in ("join", "end", "jumbo"):  # these are for calls between two accounts
        assert home.client.post(f"{path}/{what}").status_code == 404


def test_an_emergency_in_a_message_rings_the_one_it_is_for(world, two, room):
    one, other, mine, _ = two
    path = rung(one, mine)
    other.post(f"{path}/decline")
    grants(one.post(f"{path}/jumbo"))
    _, row = rows_of(world, path)
    help_path = f"/api/direct/{row['id']}"
    assert grants(other.post(f"{help_path}/answer")).identity == HOST
    assert one.post(f"{help_path}/answer").status_code == 404
