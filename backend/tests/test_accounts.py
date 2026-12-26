"""Connecting two accounts: what each may see and do, and how it ends. All names are made up."""

from datetime import UTC, datetime, timedelta

import pytest

from .world import world  # noqa: F401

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


def connect(world, one, other) -> tuple[dict, dict]:  # noqa: F811
    """Returns the row each of them has about the other."""
    mine = world.person(one, "Didi", timezone=ZONE)
    answer = accept(other, invite(one, mine))
    assert answer.status_code == 200, answer.text
    theirs = next(p for p in world.db.rows("people") if p["id"] == answer.json()["person_id"])
    return mine, theirs


@pytest.fixture
def two(world):  # noqa: F811
    """Two accounts, connected, whose phones may ring at any hour."""
    one = world.account("Meera", ring_hours=ALWAYS)
    other = world.account("Tara", ring_hours=ALWAYS)
    mine, theirs = connect(world, one, other)
    return one, other, mine, theirs


def see(client, person: dict) -> dict:
    answer = client.get(f"/api/people/{person['id']}")
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_accepting_connects_both_and_is_the_consent(world, two):  # noqa: F811
    one, other, mine, theirs = two
    for client, row, linked in ((one, mine, other), (other, theirs, one)):
        assert row["linked_user_id"] == world.user(linked)["id"]
        assert row["consent_at"]
        assert see(client, row)["connection"] == "on"
    assert world.user(one)["adult_said_at"]
    assert world.user(other)["adult_said_at"]


def test_the_invite_names_only_its_sender(world):  # noqa: F811
    one = world.account("Meera")
    code = invite(one, world.person(one, "Didi", relation="secret cousin"))
    answer = world.browser().post("/api/connect/look", json={"code": code})
    assert answer.json() == {"name": "Meera", "state": "open", "knows": False}


def test_looking_neither_uses_it_nor_connects(world):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    code = invite(one, world.person(one, "Didi"))
    for _ in range(2):
        assert other.post("/api/connect/look", json={"code": code}).json()["state"] == "open"
    assert not any(row["linked_user_id"] for row in world.db.rows("people"))


def test_an_invite_works_once(world, two):  # noqa: F811
    one, third = two[0], world.account("Ravi")
    code = invite(one, world.person(one, "Bhai"))
    assert accept(third, code).status_code == 200
    fourth = world.account("Anu")
    assert accept(fourth, code).status_code == 404
    assert fourth.post("/api/connect/look", json={"code": code}).status_code == 404


def test_only_the_newest_invite_works(world):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    person = world.person(one, "Didi")
    old, new = invite(one, person), invite(one, person)
    assert accept(other, old).status_code == 404
    assert accept(other, new).status_code == 200


def test_an_invite_expires_after_a_week(world):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    code = invite(one, world.person(one, "Didi"))
    row = world.db.rows("account_invites")[0]
    ends = datetime.fromisoformat(row["expires_at"])
    assert timedelta(days=6) < ends - datetime.now(UTC) <= timedelta(days=7)
    row["expires_at"] = datetime.now(UTC).isoformat()
    assert other.post("/api/connect/look", json={"code": code}).status_code == 404
    assert accept(other, code).status_code == 404


def test_only_its_fingerprint_is_kept(world):  # noqa: F811
    one = world.account("Meera")
    code = invite(one, world.person(one, "Didi"))
    assert code not in str(world.db.tables)


def test_the_sender_cant_accept_their_own(world):  # noqa: F811
    one = world.account("Meera")
    code = invite(one, world.person(one, "Didi"))
    assert one.post("/api/connect/look", json={"code": code}).json()["state"] == "own"
    refused = accept(one, code)
    assert (refused.status_code, refused.json()["detail"]) == (409, "own")
    assert accept(world.account("Tara"), code).status_code == 200  # and it still works


@pytest.mark.parametrize(
    "missing", [{"agreed": False}, {"adult": False}, {"relation": None}, {"timezone": "Nowhere"}]
)
def test_accepting_needs_everything_said(world, missing):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    code = invite(one, world.person(one, "Didi"))
    assert accept(other, code, **missing).status_code == 422
    assert world.db.rows("account_invites")
    assert not any(row["linked_user_id"] for row in world.db.rows("people"))


def test_both_need_an_account(world):  # noqa: F811
    visitor = world.browser()
    assert visitor.post("/api/visit", json={}).status_code == 204
    key = world.db.rows("users")[-1]["id"]
    person = world.db._add("people", {"user_id": key, "name": "Didi"}, "", {})
    assert visitor.post(f"/api/people/{person['id']}/connect", json=YES).status_code == 403
    one = world.account("Meera")
    assert accept(visitor, invite(one, world.person(one, "Didi"))).status_code == 403


@pytest.mark.parametrize(
    ("values", "why"),
    [
        ({"is_adult": False}, "adults_only"),
        ({"is_practice": True}, "adults_only"),
        ({"stopped_at": "2026-12-01T10:00:00+00:00"}, "stopped"),
        ({"stop_heard_at": "2026-12-01T10:00:00+00:00"}, "may_have_stopped"),
    ],
)
def test_who_cant_be_invited(world, values, why):  # noqa: F811
    one = world.account("Meera")
    person = world.person(one, "Didi", **values)
    answer = one.post(f"/api/people/{person['id']}/connect", json=YES)
    assert (answer.status_code, answer.json()["detail"]) == (409, why)


def test_a_stop_after_the_invite_counts(world):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    person = world.person(one, "Didi")
    code = invite(one, person)
    person["stopped_at"] = "2026-12-26T10:00:00+00:00"
    assert accept(other, code).status_code == 404
    assert person["linked_user_id"] is None


def test_nobody_can_use_the_others_people(world):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    mine, theirs = world.person(one, "Didi"), world.person(other, "Friend")
    assert other.post(f"/api/people/{mine['id']}/connect", json=YES).status_code == 404
    code = invite(one, mine)
    # The sender's own row about them isn't theirs to pick.
    assert accept(other, code, person_id=mine["id"]).status_code == 404
    assert accept(other, code, person_id=theirs["id"]).status_code == 200
    assert theirs["linked_user_id"] == world.user(one)["id"]
    assert other.delete(f"/api/people/{mine['id']}/connection").status_code == 404
    assert mine["stopped_at"] is None


@pytest.mark.parametrize(
    "values",
    [
        {"is_adult": False},
        {"is_practice": True},
        {"stopped_at": "2026-12-01T10:00:00+00:00"},
        {"linked_user_id": 999},
    ],
)
def test_who_an_invite_cant_be_put_on(world, values):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara")
    code = invite(one, world.person(one, "Didi"))
    row = world.person(other, "Someone", **values)
    assert accept(other, code, person_id=row["id"]).status_code in (404, 409)
    assert world.db.rows("account_invites")  # nothing was used up


SECRETS = {
    "relation": "cousin nobody knows",
    "name": "Never tell them this name",
}


def test_neither_can_read_anything_of_the_others(world, two):  # noqa: F811
    one, other, mine, theirs = two
    theirs |= SECRETS
    hours = ALWAYS | {"mon": {"from": "03:17", "to": "04:44"}}
    world.user(other).update(ring_hours=hours, timezone="Asia/Tokyo")
    call = world.db._add(
        "calls",
        {"person_id": theirs["id"], "recap": "ready", "mood": "low", "mood_reason": "felt alone"},
        "",
        {},
    )
    for kind, text in (("story", "a private story"), ("avoid", "never ask about it")):
        world.db._add(
            "memories",
            {"person_id": theirs["id"], "call_id": call["id"], "kind": kind, "text": text},
            "",
            {},
        )
    world.db._add("moments", {"person_id": theirs["id"], "text": "a kept line"}, "", {})
    paths = ["/api/me", "/api/me/hours", "/api/people", f"/api/people/{mine['id']}", "/api/today"]
    paths += ["/api/month", "/api/line/calls", f"/api/calendar?timezone={ZONE}"]
    paths += [f"/api/people/{mine['id']}/moments"]
    paths += [f"/api/people/{mine['id']}/thread?timezone={ZONE}"]
    shown = ""
    for path in paths:
        answer = one.get(path)
        assert answer.status_code == 200, path
        shown += answer.text
    for secret in (*SECRETS.values(), "felt alone", "a private story", "never ask", "a kept line"):
        assert secret not in shown
    for secret in ("03:17", "04:44", "Asia/Tokyo", "linked_user_id", "their_side"):
        assert secret not in shown


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", ""),
        ("PATCH", ""),
        ("DELETE", ""),
        ("GET", "/moments"),
        ("GET", f"/thread?timezone={ZONE}"),
        ("POST", "/connect"),
        ("DELETE", "/connection"),
        ("POST", "/talked"),
    ],
)
def test_the_others_row_is_out_of_reach(two, method, path):
    one, _, _, theirs = two
    body = YES if path == "/connect" else {}
    options = {"json": body} if method in ("POST", "PATCH") else {}
    answer = one.request(method, f"/api/people/{theirs['id']}{path}", **options)
    assert answer.status_code == 404


def test_their_quiet_hours_cant_be_read_off_the_screens(world, two):  # noqa: F811
    one, other, mine, _ = two
    pages = []
    for hours in (ALWAYS, NEVER):
        world.user(other)["ring_hours"] = hours
        pages.append(see(one, mine) | {"next_good": None})
        made = one.post("/api/calls", json={"person_id": mine["id"]})
        assert made.status_code == 200, made.text
        assert made.json()["rings"] is False
    assert pages[0] == pages[1]


@pytest.mark.parametrize("ender", [0, 1])
def test_either_can_end_it_and_it_ends_for_both(two, ender):
    people = two[2:]
    path = f"/api/people/{people[ender]['id']}/connection"
    assert two[ender].delete(path).status_code == 204
    for client, row in zip(two[:2], people, strict=True):
        assert row["stopped_at"]
        assert see(client, row)["connection"] == "ended"  # and never who did it
        refused = client.post("/api/calls", json={"person_id": row["id"]})
        assert (refused.status_code, refused.json()["detail"]) == (409, "stopped")
        assert (
            client.post(f"/api/people/{row['id']}/consent", json={"agreed": True}).status_code
            == 409
        )
        assert row["stopped_at"]  # nothing but a new invite brings it back


@pytest.mark.parametrize("ender", [0, 1])
def test_one_row_alone_already_stops_both(two, ender):
    """As when the database fails between the two."""
    two[2 + ender]["stopped_at"] = "2026-12-26T10:00:00+00:00"
    for client, row in zip(two[:2], two[2:], strict=True):
        answer = client.post("/api/calls", json={"person_id": row["id"]})
        assert answer.status_code == 409


def test_stop_calling_me_ends_it_for_both(world, two):  # noqa: F811
    import asyncio

    from missucall import store

    asyncio.run(store.stop_calls(two[2]["id"]))
    assert two[2]["stopped_at"]
    assert two[3]["stopped_at"]


def test_only_a_new_invite_and_a_new_yes_bring_it_back(world, two):  # noqa: F811
    one, other, mine, theirs = two
    one.delete(f"/api/people/{mine['id']}/connection")
    stranger = world.account("Ravi")
    code = invite(other, theirs)
    assert accept(stranger, code).status_code == 404  # it was made for someone else's account
    assert one.post("/api/connect/look", json={"code": code}).json()["knows"] is True
    assert accept(one, code, relation=None).json()["person_id"] == mine["id"]
    assert see(one, mine)["connection"] == see(other, theirs)["connection"] == "on"


def test_ending_takes_back_an_invite_that_waits(world, two):  # noqa: F811
    one, other, mine, _ = two
    one.delete(f"/api/people/{mine['id']}/connection")
    code = invite(one, mine)
    one.delete(f"/api/people/{mine['id']}/connection")
    assert accept(other, code).status_code == 404


def test_deleting_someone_ends_it_too(two):
    one, other, mine, theirs = two
    assert one.delete(f"/api/people/{mine['id']}").status_code == 204
    assert see(other, theirs)["connection"] == "ended"


def test_deleting_an_account_leaves_no_trace_of_it(world, two, monkeypatch):  # noqa: F811
    from missucall import sign_in

    async def gone(account):
        pass

    monkeypatch.setattr(sign_in, "forget_account", gone)
    one, other, _, theirs = two
    assert one.delete("/api/me").status_code == 204
    assert (theirs["linked_user_id"], theirs["consent_at"]) == (None, None)
    assert see(other, theirs)["cannot_ring"] == "no_consent"


def test_the_users_own_tick_cant_replace_their_yes(two):
    one, _, mine, _ = two
    path = f"/api/people/{mine['id']}/consent"
    assert one.post(path, json={"agreed": True}).status_code == 409
    assert one.delete(path).status_code == 409
    child = one.patch(f"/api/people/{mine['id']}", json={"age_group": "under_13"})
    assert child.status_code == 409


def test_an_account_cant_be_connected_twice(world, two):  # noqa: F811
    one, other, mine, _ = two
    assert one.post(f"/api/people/{mine['id']}/connect", json=YES).status_code == 409
    code = invite(one, world.person(one, "The same one again"))
    assert other.post("/api/connect/look", json={"code": code}).json()["state"] == "already"
    assert accept(other, code).status_code == 409


def test_what_is_theirs_goes_with_the_one_who_accepted(world):  # noqa: F811
    """The new row says nothing that the sender kept about them, or where the sender lives."""
    one, other = world.account("Meera"), world.account("Tara", language="bn")
    code = invite(one, world.person(one, "Didi", timezone="America/New_York"))
    row_id = accept(other, code, timezone="Asia/Tokyo").json()["person_id"]
    row = next(p for p in world.db.rows("people") if p["id"] == row_id)
    assert row["name"] == "Meera"
    assert (row["relation"], row["timezone"], row["language"]) == ("friend", "Asia/Tokyo", "bn")


def test_hours_start_in_the_zone_where_they_are(world):  # noqa: F811
    one, other = world.account("Meera"), world.account("Tara", timezone="Asia/Tokyo")
    connect(world, one, other)
    assert world.user(one)["timezone"] == ZONE
    assert world.user(other)["timezone"] == "Asia/Tokyo"  # chosen before, so it stays


@pytest.mark.parametrize(
    ("to", "lands"), [("connect", "/connect"), ("https://evil.test", "/"), ("", "/")]
)
def test_signing_in_comes_back_only_to_pages_we_know(world, to, lands):  # noqa: F811
    from uuid import uuid4

    client = world.browser()
    client.get("/api/sign-in", params={"to": to})
    world.codes["c"] = (uuid4(), client.cookies["sign_in"].split(".")[0])
    assert client.get("/api/sign-in/back?code=c").headers["location"] == lands


def test_old_invites_go(world):  # noqa: F811
    import asyncio

    from missucall.stores import accounts

    one = world.account("Meera")
    invite(one, world.person(one, "Didi"))
    world.db.rows("account_invites")[0]["expires_at"] = "2026-01-01T00:00:00+00:00"
    asyncio.run(accounts.forget_old_invites())
    assert not world.db.rows("account_invites")
