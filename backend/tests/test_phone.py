"""Pairing the phone app, ringing it, and "stop calling me" from it."""

# ruff: noqa: F811  the fixtures come from test_api

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from missucall import push, store
from missucall.api import phone
from missucall.core import limits

from .test_api import client, database  # noqa: F401
from .test_rules import NOON, person

IPHONE, ANDROID = "ab" * 32, "made-up:android-token"
STOPPED = {"stopped_at": "2026-12-02T10:00:00+00:00"}


@pytest.fixture(autouse=True)
def noon(monkeypatch):
    """Tests must not depend on the time of day."""
    clock = {"now": NOON}

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock["now"].astimezone(tz)

    monkeypatch.setattr(phone, "datetime", Clock)
    phone._wrong.clear()
    return clock


@pytest.fixture
def phones(monkeypatch, database):
    """The two tables behind the app, and what was pushed."""
    database["person"] = person(consent_at=None)
    kept = {"invites": {}, "devices": {}, "pushed": [], "answer": push.Sent.YES}
    kept |= {"on": True, "consents": 0, "asked": 0}

    async def save_invite(person_id, code_hash, ends):
        kept["invites"] = {code_hash: ends}

    async def find_invite(code_hash):
        kept["asked"] += 1
        ends = kept["invites"].get(code_hash)
        if ends is None or ends <= phone.datetime.now(UTC):
            return None
        return store.Paired(database["person"], database["user"])

    async def take_invite(code_hash):
        return kept["invites"].pop(code_hash, None) is not None

    async def pair_device(person_id, token_hash, platform, push_token):
        row = {"id": len(kept["devices"]) + 1, "platform": platform, "push_token": push_token}
        kept["devices"][token_hash] = row

    async def find_device(token_hash):
        row = kept["devices"].get(token_hash)
        if row is None:
            return None
        return store.Device(database["person"], database["user"], row["id"], row["platform"])

    async def change_push_token(device_id, push_token):
        for row in kept["devices"].values():
            if row["id"] == device_id:
                row["push_token"] = push_token

    async def forget_device(device_id):
        kept["devices"] = {k: v for k, v in kept["devices"].items() if v["id"] != device_id}

    async def phones_to_ring(_person_id, _not_since):
        return [store.Phone(**row) for row in kept["devices"].values()]

    async def record_consent(_person_id):
        kept["consents"] += 1
        database["person"] = person(is_adult=database["person"].is_adult)

    async def stop_calls(_person_id):
        database["person"] = person(**STOPPED)

    async def send(to, ring):
        kept["pushed"].append((to, ring.payload()))
        return [kept["answer"]] * len(to)

    for fake in (
        save_invite,
        find_invite,
        take_invite,
        pair_device,
        find_device,
        change_push_token,
        forget_device,
        phones_to_ring,
        record_consent,
        stop_calls,
    ):
        monkeypatch.setattr(store, fake.__name__, fake)
    monkeypatch.setattr(push, "send", send)
    monkeypatch.setattr(push, "services", lambda: {"ios": None} if kept["on"] else {})
    return kept


def new_code(client):
    return client.post("/api/people/1/app-invite").json()["code"]


def pairing(code, **changes):
    values = {"code": code, "platform": "ios", "push_token": IPHONE, "agreed": True}
    return values | changes


def pair(client, **changes):
    """Pairs a phone, and returns what it sends to show who it is."""
    found = client.post("/api/app/pair", json=pairing(new_code(client), **changes)).json()
    return {"Authorization": f"Bearer {found['device_token']}"}


# --- pairing


def test_a_code_is_long_random_and_never_stored_as_it_is(client, phones):
    first, second = new_code(client), new_code(client)
    assert first != second and len(first) >= 43  # 256 bits
    assert list(phones["invites"]) == [phone.fingerprint(second)]
    assert client.get("/api/app/invite", params={"code": first}).status_code == 404  # replaced


def test_they_see_who_asks_before_they_agree(client, phones):
    code = new_code(client)
    for _ in range(2):  # looking doesn't use it up
        seen = client.get("/api/app/invite", params={"code": code})
        assert seen.json() == {
            "user_name": "रोहन",
            "person_name": "मम्मी",
            "language": "hi",
            "is_adult": True,
        }
    assert phones["consents"] == 0


def test_an_adults_own_tap_is_their_consent(client, phones):
    found = client.post("/api/app/pair", json=pairing(new_code(client))).json()
    assert set(found) == {"device_token", "user_name", "person_name", "language"}
    assert phones["consents"] == 1
    assert list(phones["devices"]) == [phone.fingerprint(found["device_token"])]


@pytest.mark.parametrize("agreed", [False, None, "missing"])
def test_nothing_is_paired_unless_they_agree(client, phones, agreed):
    body = pairing(new_code(client), agreed=agreed)
    if agreed == "missing":
        del body["agreed"]
    assert client.post("/api/app/pair", json=body).status_code == 422
    assert (phones["consents"], phones["devices"]) == (0, {})


def test_someone_under_18_is_paired_without_consent_and_does_not_ring(
    client,
    database,
    phones,
):
    database["person"] = person(is_adult=False, consent_at=None)
    pair(client)
    assert len(phones["devices"]) == 1
    assert phones["consents"] == 0
    assert client.post("/api/calls", json={"person_id": 1}).json()["detail"] == "no_consent"
    assert phones["pushed"] == []


def test_a_code_works_once(client, phones):
    code = new_code(client)
    assert client.post("/api/app/pair", json=pairing(code)).status_code == 200
    assert client.post("/api/app/pair", json=pairing(code)).status_code == 404
    assert client.get("/api/app/invite", params={"code": code}).status_code == 404


def test_of_two_phones_at_the_same_moment_one_is_paired(client, phones, monkeypatch):
    async def someone_was_first(_code_hash):
        return False

    code = new_code(client)
    monkeypatch.setattr(store, "take_invite", someone_was_first)
    assert client.post("/api/app/pair", json=pairing(code)).status_code == 404
    assert (phones["devices"], phones["consents"]) == ({}, 0)


def test_a_code_ends_after_a_day(client, phones, noon):
    found = client.post("/api/people/1/app-invite").json()
    assert datetime.fromisoformat(found["expires_at"]) == NOON + timedelta(hours=24)
    noon["now"] = NOON + timedelta(hours=24, seconds=1)
    assert client.get("/api/app/invite", params={"code": found["code"]}).status_code == 404
    assert client.post("/api/app/pair", json=pairing(found["code"])).status_code == 404


def test_nothing_can_be_paired_after_a_stop(client, database, phones):
    code = new_code(client)
    database["person"] = person(**STOPPED)
    for response in (
        client.post("/api/people/1/app-invite"),
        client.get("/api/app/invite", params={"code": code}),
        client.post("/api/app/pair", json=pairing(code)),
    ):
        assert (response.status_code, response.json()["detail"]) == (409, "stopped")
    assert (phones["devices"], phones["consents"]) == ({}, 0)


def test_a_code_dies_with_its_space(client, database, phones):
    code, mine = new_code(client), pair(client)
    code = new_code(client)
    database["user"] = store.User(1, "रोहन", expires_at="2026-12-01T00:00:00+00:00")
    assert client.get("/api/app/invite", params={"code": code}).status_code == 404
    assert client.get("/api/app/device", headers=mine).status_code == 404


def test_the_practice_person_can_be_invited(client, database, phones):
    database["person"] = person(is_practice=True)
    assert client.post("/api/people/1/app-invite").status_code == 200


def test_only_your_own_person_can_be_invited(client, phones):
    assert client.post("/api/people/2/app-invite").status_code == 404


def test_guessing_codes_is_cut_short_for_that_address_only(client, phones):
    code = new_code(client)
    for guess in range(phone.WRONG_CODES):
        body = pairing(f"guess-{guess}")
        assert client.post("/api/app/pair", json=body).status_code == 404
    asked = phones["asked"]
    assert client.get("/api/app/invite", params={"code": code}).status_code == 429
    assert client.post("/api/app/pair", json=pairing(code)).status_code == 429
    assert phones["asked"] == asked  # the database isn't asked any more
    elsewhere = {"X-Forwarded-For": "203.0.113.9"}
    assert client.post("/api/app/pair", json=pairing(code), headers=elsewhere).status_code == 200


@pytest.mark.parametrize(
    ("platform", "token"),
    [
        ("ios", "../../3/device/abababababababab"),
        ("ios", ANDROID),
        ("ios", ""),
        ("android", "with a space and more"),
        ("android", "x" * 2001),
        ("web", IPHONE),
    ],
)
def test_a_push_token_must_look_like_one(client, phones, platform, token):
    body = pairing(new_code(client), platform=platform, push_token=token)
    assert client.post("/api/app/pair", json=body).status_code == 422
    assert len(phones["invites"]) == 1  # the code still works


# --- a paired phone


def test_a_phone_sees_only_who_calls_it_and_whether_that_is_stopped(client, phones):
    seen = client.get("/api/app/device", headers=pair(client)).json()
    assert seen == {
        "user_name": "रोहन",
        "person_name": "मम्मी",
        "language": "hi",
        "stopped": False,
    }


@pytest.mark.parametrize("sent", ["", "Bearer ", "Bearer made-up", "Basic abc", "made-up"])
@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", "device"), ("PUT", "device"), ("DELETE", "device"), ("POST", "stop")],
)
def test_an_unknown_phone_does_not_exist(client, phones, sent, method, path):
    pair(client)
    body = {"push_token": IPHONE} if method == "PUT" else None
    response = client.request(
        method, f"/api/app/{path}", headers={"Authorization": sent}, json=body
    )
    assert response.status_code == 404
    assert len(phones["devices"]) == 1


def test_a_phone_can_change_its_push_token_and_unpair(client, phones):
    mine = pair(client)
    new = {"push_token": "cd" * 32}
    assert client.put("/api/app/device", headers=mine, json=new).status_code == 204
    assert [row["push_token"] for row in phones["devices"].values()] == ["cd" * 32]
    bad = {"push_token": "../secrets"}
    assert client.put("/api/app/device", headers=mine, json=bad).status_code == 422
    assert client.delete("/api/app/device", headers=mine).status_code == 204
    assert phones["devices"] == {}


def test_stop_calling_me_in_the_app_is_for_good(client, database, phones):
    mine = pair(client)
    assert client.post("/api/app/stop", headers=mine).status_code == 204
    assert client.get("/api/app/device", headers=mine).json()["stopped"] is True
    ring = client.post("/api/calls", json={"person_id": 1})
    yes = client.post("/api/people/1/consent", json={"agreed": True})
    invite = client.post("/api/people/1/app-invite")
    assert [each.status_code for each in (ring, yes, invite)] == [409, 409, 409]
    assert phones["pushed"] == []


# --- ringing


def call(client, **body):
    return client.post("/api/calls", json={"person_id": 1} | body)


@pytest.fixture
def paired(client, database, phones, monkeypatch, noon):
    """A phone that may ring, with every clock at noon."""
    from missucall.api import app as module

    monkeypatch.setattr(module, "datetime", phone.datetime)
    pair(client)
    return phones


def test_a_ring_says_only_what_the_app_needs(client, paired):
    made = call(client).json()
    assert made["rings"] is True
    [(to, payload)] = paired["pushed"]
    assert to == [("ios", IPHONE)]
    assert payload == {
        "type": "ring",
        "call_id": made["id"],
        "user_name": "रोहन",
        "language": "hi",
        "expires_at": "2026-12-25T06:31:00+00:00",
    }


@pytest.mark.parametrize(
    "now_true",
    [
        STOPPED,
        {"consent_at": None},
        {"language": "es"},
        {"timezone": "America/New_York"},  # it is 1:30 AM there
    ],
)
def test_no_ring_when_a_call_is_refused(client, database, paired, now_true):
    database["person"] = person(**now_true)
    assert call(client).status_code == 409
    assert paired["pushed"] == []


@pytest.mark.parametrize(("hour", "rings"), [(8, False), (9, True), (19, True), (20, False)])
@pytest.mark.parametrize("practice", [True, False])
def test_no_phone_rings_outside_9_to_8(
    client,
    database,
    paired,
    noon,
    hour,
    rings,
    practice,
):
    database["person"] = person(is_practice=practice)
    noon["now"] = NOON.replace(hour=hour)
    call(client)
    assert bool(paired["pushed"]) is rings


def test_no_ring_before_the_user_confirms_an_odd_time(client, database, paired):
    evenings = {"days": list(range(7)), "from": "18:00", "to": "20:00"}
    database["person"] = person(availability={"usual": [evenings], "once": [], "away": []})
    assert call(client).json()["detail"] == "outside_their_times"
    assert paired["pushed"] == []
    assert call(client, confirmed=True).json()["rings"] is True


def test_no_ring_over_a_visitors_daily_limit(client, database, paired, monkeypatch):
    async def used_up(_kind, _user):
        return limits.TooMany.YOURS

    database["user"] = store.User(2, "रोहन")
    monkeypatch.setattr(store, "used_up", used_up)
    assert call(client).status_code == 429
    assert paired["pushed"] == []


def test_without_push_settings_the_link_works_as_before(client, paired):
    assert client.get("/api/me").json()["can_ring_phones"] is True
    paired["on"] = False
    assert client.get("/api/me").json()["can_ring_phones"] is False
    made = call(client)
    assert (made.status_code, made.json()["rings"]) == (200, False)
    assert paired["pushed"] == []


def test_someone_without_the_app_gets_a_link_and_no_ring(client, paired):
    paired["devices"].clear()
    assert call(client).json()["rings"] is False


@pytest.mark.parametrize(("answer", "left"), [(push.Sent.NO, 1), (push.Sent.GONE, 0)])
def test_a_push_that_fails_never_breaks_the_call(client, paired, answer, left):
    paired["answer"] = answer
    made = call(client)
    assert (made.status_code, made.json()["rings"]) == (200, False)
    assert len(paired["devices"]) == left  # one that is gone is forgotten


def test_a_database_that_fails_while_ringing_never_breaks_the_call(
    client,
    paired,
    monkeypatch,
):
    async def down(*_):
        raise store.StoreError("down")

    monkeypatch.setattr(store, "phones_to_ring", down)
    made = call(client)
    assert (made.status_code, made.json()["rings"]) == (200, False)


# --- what is asked of the database


@pytest.fixture
def sent(monkeypatch):
    """Every request to the database, and the rows it answers with."""
    world = {"rows": [], "asked": []}

    async def send(method, table, *, prefer="", params=None, json=None):
        world["asked"].append((method, table, prefer, params, json))
        return world["rows"]

    monkeypatch.setattr(store, "_send", send)
    return world


def test_a_stop_at_the_last_moment_still_keeps_the_phone_quiet(sent):
    row = {"id": 1, "platform": "ios", "push_token": IPHONE}
    moment = datetime.now(UTC)
    sent["rows"] = [row | {"people": {"stopped_at": None}}]
    assert asyncio.run(store.phones_to_ring(1, moment)) == [store.Phone(**row)]
    sent["rows"] = [row | {"people": {"stopped_at": "2026-12-26T10:00:00+00:00"}}]
    assert asyncio.run(store.phones_to_ring(1, moment)) == []
    method, table, _, params, json = sent["asked"][0]
    assert (method, table) == ("PATCH", "app_devices")
    # Marked and read in one step, so that two presses don't ring it twice.
    assert params["rung_at"] == f"lt.{moment.isoformat()}" and "rung_at" in json


def test_a_code_is_used_up_only_while_it_lasts(sent):
    assert asyncio.run(store.take_invite("a" * 64)) is False
    method, table, _, params, _ = sent["asked"][0]
    assert (method, table) == ("DELETE", "app_invites")
    assert params["expires_at"].startswith("gt.")


def test_a_row_must_match_the_fingerprint_exactly(sent):
    sent["rows"] = [{"code_hash": "b" * 64, "token_hash": "b" * 64}]
    assert asyncio.run(store.find_invite("a" * 64)) is None
    assert asyncio.run(store.find_device("a" * 64)) is None


def test_a_phone_belongs_to_one_person(sent):
    asyncio.run(store.pair_device(1, "a" * 64, "ios", IPHONE))
    _, _, prefer, params, _ = sent["asked"][0]
    assert (prefer, params) == ("resolution=merge-duplicates", {"on_conflict": "push_token"})


def test_ringing_waits_until_the_last_ring_is_over(phones, database, monkeypatch, noon):
    since = []

    async def phones_to_ring(_person_id, not_since):
        since.append(not_since)
        return []

    monkeypatch.setattr(store, "phones_to_ring", phones_to_ring)
    asyncio.run(phone.ring(uuid4(), database["user"], person()))
    assert since == [NOON - phone.RING_LASTS]
