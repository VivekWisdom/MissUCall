"""Signing in with Google: who gets into which space, and what is left after deleting."""

import asyncio
import base64
import hashlib
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from missucall import sign_in, store
from missucall.api import app as module
from missucall.core import limits
from missucall.core.openings import Style, Voice

ASHA, RAVI = uuid4(), uuid4()
REAL_CLIENT = httpx.AsyncClient


@pytest.fixture
def world(monkeypatch):
    """Spaces and sessions in memory, and a Google that knows two people."""
    monkeypatch.delenv("LOCAL_OWNER", raising=False)
    monkeypatch.delenv("OWNER_CODE", raising=False)
    kept = {"spaces": {}, "sessions": {}, "codes": {}, "used": [], "refuse": None, "gone": []}
    kept["names"] = {}  # what Google calls them

    def by_id(user_id):
        return next(user for user in kept["spaces"].values() if user.id == user_id)

    async def find_user(key):
        if key.startswith(store.SIGNED_IN):
            return by_id(kept["sessions"][key]) if key in kept["sessions"] else None
        user = kept["spaces"].get(key)
        return None if user and user.expired else user

    async def new_user(key, lasts=None):
        ends = (datetime.now(UTC) + lasts).isoformat()
        kept["spaces"][key] = store.User(len(kept["spaces"]) + 1, "रोहन", expires_at=ends)
        return kept["spaces"][key]

    async def find_signed_in(account):
        found = [u for u in kept["spaces"].values() if u.auth_user_id == str(account)]
        return found[0] if found else None

    async def keep_space(user, account):
        old = next(key for key, value in kept["spaces"].items() if value.id == user.id)
        saved = replace(kept["spaces"].pop(old), expires_at=None, auth_user_id=str(account))
        kept["spaces"][f"kept:{uuid4()}"] = saved

    async def change_user(user_id, **values):
        key = next(key for key, value in kept["spaces"].items() if value.id == user_id)
        kept["spaces"][key] = replace(kept["spaces"][key], **values)

    async def first_name(account):
        return kept["names"].get(account)

    async def open_session(key, user_id, _lasts):
        kept["sessions"][key] = user_id

    async def close_session(key):
        kept["sessions"].pop(key, None)

    async def add_samples(_user):
        pass

    async def expired_users(_at_most):
        return []

    async def use(kind, _user):
        kept["used"].append(kind)
        return kept["refuse"]

    async def who_signed_in(code, proof):
        if code not in kept["codes"]:
            raise sign_in.SignInFailed("no")
        account, wanted = kept["codes"].pop(code)
        if wanted != proof:
            raise sign_in.SignInFailed("another browser")
        return account

    for fake in (
        find_user,
        new_user,
        find_signed_in,
        keep_space,
        change_user,
        open_session,
        close_session,
        add_samples,
        expired_users,
        use,
    ):
        monkeypatch.setattr(store, fake.__name__, fake)
    monkeypatch.setattr(sign_in, "who_signed_in", who_signed_in)
    monkeypatch.setattr(sign_in, "first_name", first_name)
    return kept


def browser():
    return TestClient(module.app, base_url="https://example.test", follow_redirects=False)


def google_says(world, visitor, account):
    """They pressed the button and chose an account. Returns where Google sends them."""
    assert visitor.get("/api/sign-in").status_code == 303
    code = uuid4().hex
    world["codes"][code] = (account, visitor.cookies["sign_in"].split(".")[0])
    return f"/api/sign-in/back?code={code}"


def signs_in(world, visitor, account):
    response = visitor.get(google_says(world, visitor, account))
    assert (response.status_code, response.headers["location"]) == (303, "/")
    return response


def space_of(world, visitor):
    return asyncio.run(store.find_user(module.key_of(visitor.cookies["space"])))


def test_the_button_goes_to_google_with_a_proof_that_stays_in_the_browser(world):
    visitor = browser()
    response = visitor.get("/api/sign-in")
    address = urlsplit(response.headers["location"])
    query = {key: value[0] for key, value in parse_qs(address.query).items()}
    assert address.path == "/auth/v1/authorize" and query["provider"] == "google"
    assert query["redirect_to"] == "https://example.test/api/sign-in/back"
    proof = visitor.cookies["sign_in"].split(".")[0]
    digest = base64.urlsafe_b64encode(hashlib.sha256(proof.encode()).digest())
    assert query["code_challenge"] == digest.decode().rstrip("=")
    assert proof not in response.headers["location"]
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie


def test_signing_in_keeps_the_space_they_have(world):
    visitor = browser()
    visitor.post("/api/visit")
    before, old_cookie = space_of(world, visitor), visitor.cookies["space"]
    signs_in(world, visitor, ASHA)
    after = space_of(world, visitor)
    assert (after.id, after.expires_at, after.auth_user_id) == (before.id, None, str(ASHA))
    assert len(world["spaces"]) == 1
    # A copy of the cookie from before opens nothing now.
    copied = browser()
    copied.cookies.set("space", old_cookie)
    assert copied.get("/api/me").status_code == 401


def test_the_same_account_opens_the_same_space_on_another_phone(world):
    laptop, phone = browser(), browser()
    signs_in(world, laptop, ASHA)
    phone.post("/api/visit")  # a trial space there, which is left to end by itself
    trial = space_of(world, phone)
    signs_in(world, phone, ASHA)
    assert space_of(world, phone).id == space_of(world, laptop).id != trial.id
    assert laptop.cookies["space"] != phone.cookies["space"]


def test_nobody_gets_into_someone_elses_space(world):
    asha, ravi = browser(), browser()
    signs_in(world, asha, ASHA)
    signs_in(world, ravi, RAVI)
    assert space_of(world, asha).id != space_of(world, ravi).id
    # Someone else signs in on Asha's computer. Her space must not become theirs.
    hers = space_of(world, asha)
    signs_in(world, asha, RAVI)
    assert space_of(world, asha).id == space_of(world, ravi).id
    assert asyncio.run(store.find_signed_in(ASHA)).id == hers.id
    # Made-up cookies open nothing.
    for guess in (
        "s.",
        "s.guess",
        "session:guess",
        f"kept:{uuid4()}",
        next(iter(world["sessions"])),
    ):
        stranger = browser()
        stranger.cookies.set("space", guess)
        assert stranger.get("/api/me").status_code == 401


def test_a_code_works_only_in_the_browser_that_asked_for_it(world):
    asha, thief = browser(), browser()
    address = google_says(world, asha, ASHA)
    for visitor in (thief, browser()):
        response = visitor.get(address)
        assert response.headers["location"] == "/?sign-in=failed"
        assert "space" not in visitor.cookies
    assert world["sessions"] == {}


def test_a_failed_sign_in_leaves_their_space_alone(world):
    visitor = browser()
    visitor.post("/api/visit")
    before = space_of(world, visitor)
    visitor.get("/api/sign-in")
    response = visitor.get("/api/sign-in/back?error=access_denied")  # they pressed Cancel
    assert response.headers["location"] == "/settings?sign-in=failed"
    assert space_of(world, visitor) == before


def test_someone_who_signed_in_still_has_the_daily_limits(world):
    visitor = browser()
    signs_in(world, visitor, ASHA)
    user = space_of(world, visitor)
    assert user.is_visitor and not user.expired
    assert visitor.get("/api/me").json()["is_visitor"] is False  # nothing ends by itself
    world["refuse"] = limits.TooMany.YOURS
    with pytest.raises(module.HTTPException) as refused:
        asyncio.run(module.allow(limits.Kind.CALL, user))
    assert refused.value.status_code == 429


def test_a_new_space_starts_in_the_language_of_the_screens(world, monkeypatch):
    chosen = []

    async def set_language(user, language):
        chosen.append((user.id, language))

    monkeypatch.setattr(module, "set_language", set_language)
    visitor = browser()
    visitor.get("/api/sign-in?language=ta")
    world["codes"]["c"] = (ASHA, visitor.cookies["sign_in"].split(".")[0])
    visitor.get("/api/sign-in/back?code=c")
    assert chosen == [(1, "ta")]
    signs_in(world, browser(), ASHA)  # it exists now, so it keeps its own language
    assert len(chosen) == 1
    assert browser().get("/api/sign-in?language=xx").status_code == 422


def test_their_first_name_at_google_replaces_the_made_up_one(world):
    world["names"][ASHA] = "Asha"
    visitor = browser()
    visitor.post("/api/visit")
    before = visitor.get("/api/me").json()
    assert before["name_is_made_up"] and before["name"] != "Asha"
    signs_in(world, visitor, ASHA)
    after = visitor.get("/api/me").json()
    assert (after["name"], after["name_is_made_up"]) == ("Asha", False)


def test_the_name_they_typed_stays(world):
    world["names"][ASHA] = "Asha"
    visitor = browser()
    visitor.post("/api/visit")
    assert visitor.patch("/api/me", json={"name": "अशु"}).status_code == 204
    signs_in(world, visitor, ASHA)
    signs_in(world, browser(), ASHA)  # nor does a later sign-in change it
    assert visitor.get("/api/me").json()["name"] == "अशु"


def test_signing_in_works_without_a_name_from_google(world):
    visitor = browser()
    signs_in(world, visitor, ASHA)
    me = visitor.get("/api/me").json()
    assert me["signed_in"] and me["name_is_made_up"]


def test_a_new_space_through_google_counts_like_any_other(world):
    world["refuse"] = limits.TooMany.EVERYONE
    visitor = browser()
    response = visitor.get(google_says(world, visitor, ASHA))
    assert response.headers["location"] == "/?sign-in=failed"
    assert world["used"] == [limits.Kind.VISIT] and world["spaces"] == {}


def test_signing_out_closes_the_space_in_this_browser_only(world):
    laptop, phone = browser(), browser()
    signs_in(world, laptop, ASHA)
    signs_in(world, phone, ASHA)
    cookie = laptop.cookies["space"]
    assert laptop.post("/api/sign-out").status_code == 204
    laptop.cookies.set("space", cookie)  # even if the browser kept it
    assert laptop.get("/api/me").status_code == 401
    assert phone.get("/api/me").status_code == 200


def test_signing_out_never_throws_away_a_trial_space(world):
    visitor = browser()
    visitor.post("/api/visit")
    visitor.post("/api/sign-out")
    assert visitor.get("/api/me").status_code == 200


@pytest.fixture
def deleting(world, monkeypatch):
    def step(name, fails=False):
        async def fake(*args):
            if world.get("fails") == name:
                raise sign_in.SignInFailed("down")
            world["gone"].append((name, args[-1]))

        return fake

    monkeypatch.setattr(module.voice, "client", lambda: None)
    monkeypatch.setattr(module.voice, "forget", step("voice at Sarvam"))
    monkeypatch.setattr(store, "forget_voice", step("voice"))
    monkeypatch.setattr(sign_in, "forget_account", step("account"))
    monkeypatch.setattr(store, "forget_user", step("space"))

    async def no_plans(_user_id):
        return []

    monkeypatch.setattr(module.circles.kept, "plans_of", no_plans)
    return world


def test_deleting_everything_also_deletes_the_google_sign_in(deleting):
    visitor = browser()
    signs_in(deleting, visitor, ASHA)
    key = next(iter(deleting["spaces"]))
    voices = (Voice(Style.WARM, "svc"),)
    deleting["spaces"][key] = replace(deleting["spaces"][key], voices=voices)
    assert visitor.delete("/api/me").status_code == 204
    assert [name for name, _ in deleting["gone"]] == [
        "voice at Sarvam",
        "voice",
        "account",
        "space",
    ]
    assert ("account", str(ASHA)) in deleting["gone"]
    assert "space" not in visitor.cookies


def test_the_space_stays_when_the_account_could_not_be_deleted(deleting):
    visitor = browser()
    signs_in(deleting, visitor, ASHA)
    deleting["fails"] = "account"
    assert visitor.delete("/api/me").status_code == 502
    assert deleting["gone"] == []
    assert visitor.get("/api/me").status_code == 200  # so they can try again


# --- what is sent to Supabase


def supabase(monkeypatch, answer):
    asked = []

    def handle(request):
        asked.append(request)
        return answer

    monkeypatch.setattr(
        sign_in.httpx,
        "AsyncClient",
        lambda **rest: REAL_CLIENT(transport=httpx.MockTransport(handle), **rest),
    )
    return asked


def test_only_the_id_of_the_account_is_taken(monkeypatch):
    person = {"id": str(ASHA), "email": "asha@example.test"}
    asked = supabase(monkeypatch, httpx.Response(200, json={"access_token": "x", "user": person}))
    assert asyncio.run(sign_in.who_signed_in("code", "proof")) == ASHA
    assert asked[0].url.path == "/auth/v1/token" and asked[0].url.params["grant_type"] == "pkce"


@pytest.mark.parametrize(
    ("full", "first"),
    [
        ("Asha Rao", "Asha"),
        ("  Asha  ", "Asha"),
        ("आशा राव", "आशा"),
        ("K. Meena", "Meena"),
        ("S K Meena", "Meena"),
        ("Dr. Meena Rao", "Meena"),
        ("Jo Rao", "Jo"),
        ("K.", None),
        ("", None),
        (None, None),
        ("{user} Rao", None),  # names go into fixed sentences
        ("a" * 41, None),
    ],
)
def test_only_the_first_name_is_taken(monkeypatch, full, first):
    account = {"id": str(ASHA), "email": "a@example.test", "user_metadata": {"full_name": full}}
    asked = supabase(monkeypatch, httpx.Response(200, json=account))
    assert asyncio.run(sign_in.first_name(ASHA)) == first
    assert asked[0].method == "GET" and asked[0].url.path == f"/auth/v1/admin/users/{ASHA}"


STRANGE = [httpx.Response(400), httpx.Response(200, json={}), httpx.Response(200, text="?")]


@pytest.mark.parametrize("answer", [*STRANGE, httpx.Response(200, json=[])])
def test_no_name_is_no_problem(monkeypatch, answer):
    supabase(monkeypatch, answer)
    assert asyncio.run(sign_in.first_name(ASHA)) is None


@pytest.mark.parametrize("answer", STRANGE)
def test_a_strange_answer_signs_nobody_in(monkeypatch, answer):
    supabase(monkeypatch, answer)
    with pytest.raises(sign_in.SignInFailed):
        asyncio.run(sign_in.who_signed_in("code", "proof"))


def test_an_account_that_is_already_gone_is_fine(monkeypatch):
    asked = supabase(monkeypatch, httpx.Response(404))
    asyncio.run(sign_in.forget_account(str(ASHA)))
    assert asked[0].method == "DELETE" and UUID(asked[0].url.path.split("/")[-1]) == ASHA
    supabase(monkeypatch, httpx.Response(500))
    with pytest.raises(sign_in.SignInFailed):
        asyncio.run(sign_in.forget_account(str(ASHA)))


def test_a_session_ends(monkeypatch):
    sent = []

    async def send(method, table, **rest):
        sent.append((method, table, rest))
        return []

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(store.find_user(f"{store.SIGNED_IN}abc")) is None
    assert sent[0][1] == "sessions" and sent[0][2]["params"]["expires_at"].startswith("gt.")
    asyncio.run(store.open_session("session:abc", 1, timedelta(days=90)))
    assert sent[1][2]["json"]["expires_at"] > datetime.now(UTC).isoformat()
