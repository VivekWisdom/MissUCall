"""Signing in from the phone app, and which phones are the user's own."""

# ruff: noqa: F811  the fixture comes from world

import asyncio
import base64
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest

from missucall.api import app as module
from missucall.api import phone
from missucall.config import app_name
from missucall.stores import own_phones

from .world import ANDROID, world  # noqa: F401

ASHA = uuid4()


def proof():
    verifier = secrets.token_urlsafe(32)
    digest = hashlib.sha256(verifier.encode()).digest()
    return verifier, base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def back_from_google(world, challenge, account=ASHA, language="ta"):
    """What the phone's browser is told to open, and that browser."""
    browser = world.browser()
    started = browser.get("/api/sign-in", params={"app": challenge, "language": language})
    assert started.status_code == 303
    world.codes["google"] = (account, browser.cookies["sign_in"].split(".")[0])
    answer = browser.get("/api/sign-in/back?code=google")
    return answer.headers["location"], browser


def code_in(address):
    return parse_qs(urlsplit(address).query)["code"][0]


def test_the_app_signs_in_with_a_code_and_the_browser_gets_no_session(world):
    verifier, challenge = proof()
    address, browser = back_from_google(world, challenge)
    assert address.startswith(f"{app_name().lower()}://signed-in?code=")
    assert "space" not in browser.cookies and world.db.rows("sessions") == []
    code = code_in(address)
    assert code not in str(world.db.tables)  # only its fingerprint is kept
    view = world.browser()
    entered = view.post("/api/app/enter", json={"code": code, "verifier": verifier})
    assert entered.status_code == 204
    cookie = entered.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
    me = view.get("/api/me").json()
    assert me["signed_in"] and me["language"] == "ta"
    again = {"code": code, "verifier": verifier}
    assert world.browser().post("/api/app/enter", json=again).status_code == 404  # used


def test_the_trial_space_in_the_app_is_kept_and_a_later_sign_in_opens_it(world):
    view = world.browser()
    view.post("/api/visit")
    before = world.db.rows("users")[0]["id"]
    for client in (view, world.browser()):
        verifier, challenge = proof()
        address, _ = back_from_google(world, challenge)
        client.post("/api/app/enter", json={"code": code_in(address), "verifier": verifier})
        assert world.user(client)["id"] == before


def test_a_wrong_verifier_fails_and_uses_the_code_up(world):
    verifier, challenge = proof()
    code = code_in(back_from_google(world, challenge)[0])
    thief = world.browser()
    for guess in (proof()[0], verifier):  # the right one comes too late
        answer = thief.post("/api/app/enter", json={"code": code, "verifier": guess})
        assert answer.status_code == 404
    assert "space" not in thief.cookies and world.db.rows("sessions") == []


def test_an_old_or_made_up_code_fails(world):
    verifier, challenge = proof()
    code = code_in(back_from_google(world, challenge)[0])
    world.db.rows("app_sign_ins")[0]["expires_at"] = datetime.now(UTC).isoformat()
    for wrong in (code, "made-up", ""):
        answer = world.browser().post("/api/app/enter", json={"code": wrong, "verifier": verifier})
        assert answer.status_code == 404


def test_a_code_lasts_two_minutes(world):
    back_from_google(world, proof()[1])
    ends = datetime.fromisoformat(world.db.rows("app_sign_ins")[0]["expires_at"])
    assert timedelta(seconds=110) < ends - datetime.now(UTC) <= timedelta(minutes=2)


@pytest.mark.parametrize("challenge", ["short", "a" * 42, "a" * 44, "a.b" + "c" * 40, "ü" * 43])
def test_only_a_real_challenge_is_taken(world, challenge):
    assert world.browser().get("/api/sign-in", params={"app": challenge}).status_code == 422


def test_a_failed_sign_in_goes_back_to_the_app_without_a_code(world):
    browser = world.browser()
    browser.get("/api/sign-in", params={"app": proof()[1]})
    address = browser.get("/api/sign-in/back?error=access_denied").headers["location"]
    assert address == f"{app_name().lower()}://signed-in?failed=1"


# --- the phone


def phones(world, client):
    return asyncio.run(own_phones.phones_of(world.user(client)["id"]))


def test_only_an_account_can_have_its_own_phone(world, monkeypatch):
    mine = {"platform": "android", "push_token": ANDROID}
    visitor = world.browser()
    assert visitor.put("/api/me/phone", json=mine).status_code == 403
    visitor.post("/api/visit")
    assert visitor.put("/api/me/phone", json=mine).status_code == 403
    monkeypatch.setenv("LOCAL_OWNER", "1")
    assert world.browser().put("/api/me/phone", json=mine).status_code == 403
    monkeypatch.delenv("LOCAL_OWNER")
    asha = world.account("Asha")
    token = world.phone(asha)["Authorization"].split()[1]
    [row] = world.db.rows("user_devices")
    assert row["token_hash"] == phone.fingerprint(token) and token not in str(world.db.tables)
    bad = {"platform": "android", "push_token": "line\nbreak and more"}
    assert asha.put("/api/me/phone", json=bad).status_code == 422


def test_a_phone_that_signed_out_no_longer_rings_or_opens_anything(world):
    asha = world.account("Asha")
    token = world.phone(asha)["Authorization"].split()[1]
    assert [one.push_token for one in phones(world, asha)] == [ANDROID]
    assert asyncio.run(own_phones.whose_phone(phone.fingerprint(token))).name == "Asha"
    user_id = world.user(asha)["id"]
    asha.post("/api/sign-out")
    assert asyncio.run(own_phones.phones_of(user_id)) == []
    assert asyncio.run(own_phones.whose_phone(phone.fingerprint(token))) is None


def test_a_session_that_has_ended_ends_its_phone(world):
    asha = world.account("Asha")
    world.phone(asha)
    world.db.rows("sessions")[0]["expires_at"] = "2026-01-01T00:00:00+00:00"
    assert asyncio.run(own_phones.phones_of(1)) == []


def test_a_phone_belongs_to_whoever_signed_in_there_last(world):
    asha, ravi = world.account("Asha"), world.account("Ravi")
    world.phone(asha)
    world.phone(ravi)
    assert phones(world, asha) == []
    assert len(phones(world, ravi)) == 1
    world.phone(ravi, "another:token-for-it")  # the same phone got a new one
    assert [one.push_token for one in phones(world, ravi)] == ["another:token-for-it"]


def test_the_old_way_in_is_unchanged(world):
    """A normal browser still gets its session and goes to the front page."""
    asha = world.account("Asha")
    assert asha.cookies["space"].startswith(module.SIGNED_IN)
    assert world.db.rows("app_sign_ins") == []
