"""The AI rings an ordinary phone: never without the setting, the press and their yes. All made up."""

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

from missucall import phone_line, store
from missucall.api import ring_out as api
from missucall.config import ROOT
from missucall.core import incoming, limits, rules
from missucall.core.flow import Event
from missucall.core.language import Language
from missucall.core.ring_out import OPENING, NoRing, opening, why_not_ring
from missucall.core.rules import Refusal
from missucall.sarvam import ring_out
from missucall.stores import ring_out as rings

from .test_api import client, database  # noqa: F401
from .test_phone_line import NUMBER, after, line  # noqa: F401
from .test_rules import person

NOW = datetime(2026, 12, 26, 7, 0, tzinfo=UTC)  # 12:30 PM in India

SETTINGS = {
    "RING_OUT": "1",
    "RING_OUT_KEY": "k",
    "RING_OUT_ORG": "org",
    "RING_OUT_WORKSPACE": "space",
    "RING_OUT_AGENT": "agent",
    "RING_OUT_AGENT_VERSION": "1",
    "RING_OUT_CONNECTION": "connection",
    "RING_OUT_NUMBER": "+915550000001",
}
PATH = "/api/people/1/phone-ring"


@pytest.fixture
def out(monkeypatch, line, database):  # noqa: F811
    """Everything is switched on, she said yes, and it is a good time to call."""
    for name, value in SETTINGS.items():
        monkeypatch.setenv(name, value)
    database["person"] = person(phone_ending="1234")
    monkeypatch.setattr(rules, "in_calling_hours", lambda *_: True)
    line |= {"placed": [], "days": set(), "ended": [], "given_back": 0, "full": None, "kinds": []}

    async def place(_using, *args):
        line["placed"].append(args)
        if isinstance(line.get("answer"), Exception):
            raise line["answer"]
        return line.get("answer", "attempt-1")

    async def claim(person_id, day):
        if (person_id, day) in line["days"]:
            return None
        line["days"].add((person_id, day))
        line["ring"] = uuid4()
        return line["ring"]

    async def give_back(_ring_id):
        line["given_back"] += 1

    async def placed(_ring_id, attempt):
        line["attempt"] = attempt

    async def end(ring_id, state):
        line["ended"].append((ring_id, state))
        return True

    async def latest(_person_id):
        return line.get("latest")

    async def find(ring_id):
        if ring_id != line.get("ring"):
            return None
        who = database["person"]
        return rings.Rung(ring_id, NOW, "ringing", line.get("attempt"), who, database["user"])

    async def they_answered(call_id, person_id, _at):
        new = call_id not in line["known"]
        line["known"].append(call_id)
        return new

    async def use(kind, _user):
        line["kinds"].append(kind)
        return line["full"]

    monkeypatch.setattr(ring_out, "place", place)
    monkeypatch.setattr(store, "use", use)
    for fake in (claim, give_back, placed, end, latest, find, they_answered):
        monkeypatch.setattr(rings, fake.__name__, fake)
    return line


def press(client, phone=NUMBER, **more):  # noqa: F811
    return client.post(PATH, json={"phone": phone} | more)


# --- when no phone may ring


@pytest.mark.parametrize("name", SETTINGS)
def test_without_every_setting_no_phone_rings(out, client, monkeypatch, name):  # noqa: F811
    monkeypatch.delenv(name)
    assert ring_out.settings() is None
    assert press(client).status_code == 404
    assert client.get(PATH).json() == {"on": False, "cannot": None, "state": None}
    assert not out["placed"]


def test_only_a_press_can_place_a_call():
    """One place in the code asks for a call, and it is the user's own request."""
    source = ROOT / "backend" / "src" / "missucall"
    users = [path for path in source.rglob("*.py") if "ring_out.place(" in path.read_text()]
    assert [path.relative_to(source).as_posix() for path in users] == ["api/ring_out.py"]
    assert users[0].read_text().count("ring_out.place(") == 1


@pytest.mark.parametrize(
    ("values", "reason"),
    [
        ({"consent_at": None}, Refusal.NO_CONSENT),
        ({"consent_at": None, "is_practice": True}, Refusal.NO_CONSENT),
        ({"stopped_at": NOW}, Refusal.STOPPED),
        ({"stop_heard_at": NOW}, Refusal.MAY_HAVE_STOPPED),
        ({"is_adult": False}, NoRing.ADULTS_ONLY),
        ({"language": Language.TAMIL}, NoRing.OTHER_LANGUAGE),
        ({"phone_ending": None}, NoRing.NO_NUMBER),
    ],
)
def test_the_rules_say_no(out, client, database, values, reason):  # noqa: F811
    database["person"] = person(**{"phone_ending": "1234"} | values)
    response = press(client)
    assert (response.status_code, response.json()["detail"]) == (409, reason)
    assert client.get(PATH).json()["cannot"] == reason
    assert not out["placed"]


def test_no_phone_rings_at_night():
    night = datetime(2026, 12, 26, 18, 0, tzinfo=UTC)  # 11:30 PM in India
    assert why_not_ring(person(phone_ending="1234"), night) is Refusal.OUTSIDE_HOURS


def test_whatever_stops_a_call_in_the_app_stops_this_one_too():
    for who in (person(consent_at=None), person(stopped_at=NOW), person(stop_heard_at=NOW)):
        assert why_not_ring(who, NOW) == rules.why_not_call(who, NOW) is not None


@pytest.mark.parametrize(
    ("typed", "status", "detail"),
    [("hello", 422, "Not a phone number"), ("+915550009999", 409, "other_number")],
)
def test_only_the_number_saved_for_them_can_be_rung(out, client, typed, status, detail):  # noqa: F811
    response = press(client, typed)
    assert (response.status_code, response.json()["detail"]) == (status, detail)
    assert not out["placed"] and not out["days"]


def test_a_number_abroad_is_refused(out, client, database, monkeypatch):  # noqa: F811
    async def found(*_):
        return database["person"]

    monkeypatch.setattr(store, "find_by_phone", found)
    assert press(client, "+12025550123").json()["detail"] == "other_country"
    assert not out["placed"]


# --- one press, one try


def test_a_press_rings_once_and_says_first_what_it_is(out, client):  # noqa: F811
    assert press(client).status_code == 204
    ((phone, language, says, name, ticket, webhook),) = out["placed"]
    assert phone == NUMBER and language is Language.HINDI and name == "रोहन"
    assert says == opening("रोहन", Language.HINDI)
    assert ticket.startswith(str(out["ring"])) and webhook.endswith("/api/line/rang")
    assert out["kinds"] == ["ring_out"]


def test_a_second_press_that_day_rings_nobody(out, client):  # noqa: F811
    press(client)
    assert press(client).json()["detail"] == "rang_today"
    assert len(out["placed"]) == 1


@pytest.mark.parametrize(
    ("answer", "status", "ended"),
    [(ring_out.NotPlaced("HTTP 400"), 502, ["failed"]), (None, 204, [])],
)
def test_a_call_that_failed_is_never_tried_again(out, client, answer, status, ended):  # noqa: F811
    out["answer"] = answer
    assert press(client).status_code == status
    assert [state for _, state in out["ended"]] == ended
    assert press(client).json()["detail"] == "rang_today"
    assert len(out["placed"]) == 1


def test_the_days_limit_counts_for_the_owner_too(out, client):  # noqa: F811
    out["full"] = limits.TooMany.YOURS
    assert press(client).status_code == 429
    assert not out["placed"] and out["given_back"] == 1
    each, everyone = limits.a_day(limits.Kind.RING_OUT)
    assert 0 < each <= everyone <= 10


def test_the_number_is_neither_logged_nor_sent_back(out, client, caplog):  # noqa: F811
    out["answer"] = ring_out.NotPlaced("HTTP 400")
    with caplog.at_level(logging.DEBUG):
        response = press(client)
    assert NUMBER not in caplog.text and NUMBER[-10:] not in response.text


def test_an_unheard_outcome_is_not_called_ringing_for_ever(out, client):  # noqa: F811
    now = datetime.now(UTC)
    out["latest"] = rings.Ring(uuid4(), now, "ringing", None)
    assert client.get(PATH).json()["state"] == "ringing"
    late = person(timezone="UTC"), now.replace(hour=12, minute=0)
    out["latest"] = rings.Ring(uuid4(), late[1] - timedelta(minutes=11), "ringing", None)
    assert asyncio.run(api.today_with(*late)).state == "unknown"


# --- what Sarvam is sent


def test_one_request_is_sent_and_never_repeated(monkeypatch):
    asked = []

    def refuse(request):
        asked.append(request)
        return httpx.Response(429, json={"phone": NUMBER})

    real = httpx.AsyncClient
    fake = httpx.MockTransport(refuse)
    monkeypatch.setattr(ring_out.httpx, "AsyncClient", lambda **kw: real(transport=fake, **kw))
    for name, value in SETTINGS.items():
        monkeypatch.setenv(name, value)
    args = (NUMBER, Language.HINDI, "नमस्ते", "रोहन", "ticket", "https://example.test/rang")
    with pytest.raises(ring_out.NotPlaced) as problem:
        asyncio.run(ring_out.place(ring_out.settings(), *args))
    assert NUMBER not in str(problem.value) and len(asked) == 1
    body = json.loads(asked[0].content)
    assert body["user_config"] == {"user_phone_number": NUMBER}
    assert body["app_config"]["app_overrides"]["initial_bot_message"] == "नमस्ते"
    assert set(body["app_config"]["agent_variables"]) == {"user_name", "ring"}


# --- how it went


def rang(client, out, status="connected", ticket=None, attempt="attempt-1", said="ठीक है"):  # noqa: F811
    ticket = api.ticket_for(out["ring"], phone_line.settings()) if ticket is None else ticket
    turns = [{"role": "agent", "en_text": "Hello"}]
    if said:
        turns.append({"role": "user", "en_text": said})
    body = {
        "attempt_id": attempt,
        "status": status,
        "interaction_id": "call-9",
        "webhook_config": {"url": "x", "metadata": {"ring": ticket}},
        "interaction_transcript": turns,
    }
    return client.post("/api/line/rang", content=json.dumps(body)).status_code


@pytest.fixture
def taken(monkeypatch, out):
    async def take(call, user, who):
        out["taken"].append((call, who))

    monkeypatch.setattr(phone_line, "take", take)
    return out


def test_a_talk_is_taken_once_and_marked_as_ours(taken, client):  # noqa: F811
    press(client)
    assert rang(client, taken) == rang(client, taken) == 204
    ((call, who),) = taken["taken"]
    assert call.by_us and who.id == 1 and call.phone == "1234"
    assert taken["ended"][0] == (taken["ring"], "connected")


@pytest.mark.parametrize(
    ("status", "said"), [("no_answer", None), ("busy", None), ("connected", "")]
)
def test_without_a_word_from_them_only_the_outcome_is_kept(taken, client, status, said):  # noqa: F811
    press(client)
    assert rang(client, taken, status, said=said) == 204
    assert not taken["taken"] and taken["ended"][0][1] == status


def test_an_outcome_without_our_proof_is_refused(taken, client):  # noqa: F811
    press(client)
    forged = f"{taken['ring']}.{'0' * 64}"
    for ticket in (forged, "", "x", "ü", str(taken["ring"])):
        assert rang(client, taken, ticket=ticket) == 403
    assert rang(client, taken, attempt="another") == 403
    assert not taken["taken"] and not taken["ended"]


def test_a_bad_outcome_never_repeats_what_was_said(out, client):  # noqa: F811
    response = client.post("/api/line/rang", content=json.dumps({"attempt_id": "a", "said": "घर"}))
    assert response.status_code == 422 and "घर" not in response.text


def test_stop_calling_me_on_our_own_call_blocks_all_later_ones(after):  # noqa: F811
    """We dialled their number ourselves, so nobody can have faked it."""
    after["events"] = {Event.STOP}
    call = incoming.Finished(uuid4(), "1234", NOW, [(True, "फ़ोन मत करना")], by_us=True)
    asyncio.run(phone_line.take(call, store.User(1, "रोहन"), person()))
    assert after["saved"]["stop_calls"][0] == (1,)
    assert "may_have_stopped" not in after["saved"]
    assert after["talk"].rang is False


# --- what is said


@pytest.mark.parametrize("language", list(OPENING))
def test_the_opening_discloses_the_ai_and_the_recording_before_anything_else(language):
    says = opening("Asha Rao", language)
    recorded = min(says.find(word) for word in ("record", "रिकॉर्ड") if word in says)
    assert says.index("AI") < recorded < says.index("Asha", recorded) and says.index("AI") < 40
    assert "Rao" not in opening("Asha Rao", language)
    assert ring_out.LANGUAGES.keys() == OPENING.keys()


def test_the_agents_page_starts_with_the_ai_and_the_recording():
    text = (ROOT / "voice-agents/shared-line.md").read_text(encoding="utf-8")
    for greeting, says in (("**Hindi**", "{{says_hi}}"), ("**English**", "{{says_en}}")):
        first = text.split(greeting)[1].strip().splitlines()[0]
        assert "AI" in first.split(says)[0] and first.endswith(says)
        assert "record" in first or "रिकॉर्ड" in first
