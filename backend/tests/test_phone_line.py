"""Calls that Sarvam Voice Agents answers for the user. All people and numbers are made up."""

import asyncio
import hashlib
import hmac
import json
import time
from datetime import UTC, datetime, timedelta

import pytest

from missucall import phone_line, store
from missucall.config import ROOT
from missucall.core import incoming
from missucall.core.flow import Event
from missucall.core.incoming import Mode
from missucall.core.language import Language
from missucall.core.recap import Kind, Note, Recap
from missucall.sarvam import recap as writer
from missucall.stores import trust

from .test_api import client, database, room_state  # noqa: F401
from .test_rules import person

HOOK, SIGNING, HASHING = "h" * 32, "whsec_" + "w" * 32, "p" * 32
NUMBER = "+915550001234"


@pytest.fixture
def line(monkeypatch, client, database):  # noqa: F811
    """The line belongs to user 1, and the person in the database has NUMBER."""
    monkeypatch.setenv("LINE_USER_ID", "1")
    monkeypatch.setenv("LINE_HOOK_SECRET", HOOK)
    monkeypatch.setenv("LINE_WEBHOOK_SECRET", SIGNING)
    monkeypatch.setenv("PHONE_KEY_SECRET", HASHING)
    seen = {"known": [], "others": [], "saved": [], "taken": []}
    database["person"] = person()

    async def find_by_phone(_user_id, key):
        return database["person"] if key == incoming.phone_key(NUMBER, HASHING) else None

    async def find_user_by_id(user_id):
        return database["user"] if user_id == 1 else None

    async def they_rang(call_id, person_id, _at):
        new = call_id not in seen["known"]
        seen["known"].append(call_id)
        return new

    async def someone_rang(call_id, _user_id, _at, ending):
        seen["others"].append((call_id, ending))
        return True

    async def take(call, user, who):
        seen["taken"].append((call, who))

    for fake in (find_by_phone, find_user_by_id, they_rang, someone_rang):
        monkeypatch.setattr(store, fake.__name__, fake)
    monkeypatch.setattr(phone_line, "take", take)
    return seen


def finished(phone=NUMBER, interaction="call-1", said="कल फ़ोन करना"):
    turns = [{"role": "agent", "en_text": "Hello"}]
    if said:
        turns.append({"role": "user", "en_text": "Call tomorrow", "indic_text": said})
    return {
        "interaction_id": interaction,
        "user_phone_number": phone,
        "start_datetime": "2026-12-26T07:16:25Z",
        "interaction_transcript": turns,
        "something_new": 1,
    }


def deliver(client, call, secret=SIGNING, at=None):  # noqa: F811
    body = json.dumps(call).encode()
    stamp = str(int(at or time.time()))
    signed = hmac.new(secret.encode(), f"{stamp}.".encode() + body, hashlib.sha256).hexdigest()
    headers = {"Sarvam-Signature": f"sha256={signed}", "Sarvam-Timestamp": stamp}
    return client.post("/api/line/done", content=body, headers=headers).status_code


def ask(client, phone, secret=HOOK):  # noqa: F811
    headers = {"Authorization": f"Bearer {secret}"}
    return client.post("/api/line/start", json={"phone": phone}, headers=headers)


def test_without_its_settings_there_is_no_line(client):  # noqa: F811
    assert deliver(client, finished()) == 404
    assert ask(client, NUMBER).status_code == 404
    assert client.get("/api/me").json()["has_line"] is False


@pytest.mark.parametrize("name", ["LINE_HOOK_SECRET", "LINE_WEBHOOK_SECRET", "PHONE_KEY_SECRET"])
def test_a_short_secret_keeps_the_line_off(line, monkeypatch, name):
    monkeypatch.setenv(name, "short")
    assert phone_line.settings() is None


@pytest.mark.parametrize(
    "text", ["98765 43210", "098765-43210", "+91 98765 43210", "919876543210", "0091 9876543210"]
)
def test_one_number_is_known_however_it_is_written(text):
    assert incoming.clean_phone(text) == "+919876543210"


@pytest.mark.parametrize("text", ["", "12345", "anonymous", "+0123456789"])
def test_what_is_not_a_number_is_refused(text):
    with pytest.raises(ValueError):
        incoming.clean_phone(text)


def test_jumbo_chats_only_with_adults_on_the_list(line, client, database):  # noqa: F811
    assert ask(client, NUMBER).json() == {"mode": "chat", "user_name": "रोहन"}
    assert ask(client, "+915550009999").json()["mode"] == "message"
    assert ask(client, "").json()["mode"] == "message"  # a hidden number
    database["person"] = person(is_adult=False)
    assert ask(client, NUMBER).json()["mode"] == "message"


def test_the_agent_is_told_nothing_about_the_person(line, client):  # noqa: F811
    assert set(ask(client, NUMBER).json()) == {"mode", "user_name"}


def test_only_the_agent_may_ask_who_rings(line, client):  # noqa: F811
    assert ask(client, NUMBER, "x" * 32).status_code == 403


def test_a_finished_call_is_taken_once(line, client):  # noqa: F811
    assert deliver(client, finished()) == deliver(client, finished()) == 204
    ((call, who),) = line["taken"]
    assert who.id == 1
    assert call.turns == [(False, "Hello"), (True, "कल फ़ोन करना")]


@pytest.mark.parametrize(("secret", "late"), [("x" * 32, 0), (SIGNING, 3600), (SIGNING, -3600)])
def test_a_forged_or_old_delivery_is_refused(line, client, secret, late):  # noqa: F811
    assert deliver(client, finished(), secret, time.time() - late) == 403
    assert not line["taken"]


def test_a_bad_delivery_never_repeats_what_was_said(line, client):  # noqa: F811
    body = json.dumps({"interaction_transcript": [{"en_text": "a secret"}]}).encode()
    stamp = str(int(time.time()))
    signed = hmac.new(SIGNING.encode(), f"{stamp}.".encode() + body, hashlib.sha256).hexdigest()
    headers = {"Sarvam-Signature": f"sha256={signed}", "Sarvam-Timestamp": stamp}
    response = client.post("/api/line/done", content=body, headers=headers)
    assert response.status_code == 422
    assert "secret" not in response.text


def test_a_call_without_a_word_leaves_nothing(line, client):  # noqa: F811
    assert deliver(client, finished(said="")) == 204
    assert not line["known"] and not line["taken"]


def test_a_stranger_is_kept_apart_with_four_digits_only(line, client):  # noqa: F811
    assert deliver(client, finished(phone="+915550009876")) == 204
    assert [ending for _, ending in line["others"]] == ["9876"]
    assert line["taken"][0][1] is None


# --- after the call


@pytest.fixture
def after(monkeypatch):
    """Records what is saved, with Prism and 105B replaced."""
    seen = {"events": set(), "saved": {}, "talk": None}
    found = Recap(
        notes=(Note(Kind.MESSAGE, "Wants a call."), Note(Kind.STORY, "Went to the temple.")),
        question="Ask how the temple was.",
        suggested_at=datetime(2026, 12, 26, tzinfo=UTC),
    )

    async def said(_sarvam, _talk):
        if isinstance(seen["events"], Exception):
            raise seen["events"]
        return seen["events"]

    async def write(_sarvam, talk):
        seen["talk"] = talk
        return found

    async def remembered(_person_id):
        return []

    def keep(name):
        async def save(*args, **values):
            seen["saved"][name] = (args, values)

        monkeypatch.setattr(store, name, save)

    for name in [
        "stop_calls",
        "may_have_stopped",
        "finish_call",
        "finish_other",
        "save_notes",
        "save_recap",
        "recap_failed",
        "other_failed",
    ]:
        keep(name)
    monkeypatch.setattr(store, "remembered", remembered)
    monkeypatch.setattr(phone_line, "_said", said)
    monkeypatch.setattr(writer, "write", write)
    return seen


def call():
    return incoming.Finished(
        incoming.id_for("call-1"),
        NUMBER,
        datetime(2026, 12, 26, 7, 16, tzinfo=UTC),
        [(False, "नमस्ते"), (True, "आज मंदिर गई थी")],
    )


USER = store.User(1, "रोहन", is_owner=True)


def test_a_known_adult_gets_a_recap_without_a_mood(after):
    asyncio.run(phone_line.take(call(), USER, person()))
    (_, found), _ = after["saved"]["save_recap"]
    assert len(found.notes) == 2 and found.question and found.mood is None
    assert after["talk"].mood is False
    assert after["talk"].rang is True


def test_from_a_child_only_the_message_is_kept(after):
    asyncio.run(phone_line.take(call(), USER, person(is_adult=False)))
    (_, found), _ = after["saved"]["save_recap"]
    assert [note.kind for note in found.notes] == [Kind.MESSAGE]
    assert found.question is None and found.mood is None


def test_stop_calling_me_pauses_our_calls_until_the_user_has_asked(after):
    """It is read only after the call, so nobody could ask them whether they meant it."""
    after["events"] = {Event.STOP}
    asyncio.run(phone_line.take(call(), USER, person()))
    assert after["saved"]["may_have_stopped"][0] == (1, call().at)  # when it was said
    assert "stop_calls" not in after["saved"]
    assert "save_recap" in after["saved"]  # their message isn't lost


def test_an_emergency_is_shown_and_a_stop_still_counts(after):
    after["events"] = {Event.STOP, Event.EMERGENCY}
    asyncio.run(phone_line.take(call(), USER, person()))
    assert after["saved"]["finish_call"][0][1] == "emergency"
    assert "may_have_stopped" in after["saved"]


def test_a_strangers_emergency_is_marked(after):
    after["events"] = {Event.EMERGENCY}
    asyncio.run(phone_line.take(call(), USER, None))
    assert after["saved"]["finish_other"][1] == {"urgent": True}


def test_without_the_safety_check_nothing_is_passed_on(after):
    after["events"] = phone_line.Unchecked()
    asyncio.run(phone_line.take(call(), USER, person()))
    assert set(after["saved"]) == {"recap_failed"}


def test_every_turn_of_theirs_is_checked(monkeypatch):
    asked = []

    async def ask_safely(_seconds, _sarvam, _questions, state):
        asked.append(state["person_replied"])
        stop = 0.9 if "मत" in state["person_replied"] else 0.0
        return {"stop": {"noul": stop}, "emergency": {"noul": 0.0}}

    monkeypatch.setattr(phone_line.prism, "ask_safely", ask_safely)
    turns = [writer.Turn(True, "नमस्ते"), writer.Turn(False, "जी"), writer.Turn(True, "फ़ोन मत करना")]
    talk = writer.Talk("रोहन", "मम्मी", turns, datetime.now(UTC), Language.HINDI)
    assert asyncio.run(phone_line._said(None, talk)) == {Event.STOP}
    assert len(asked) == 2


def test_a_stop_in_the_same_breath_as_an_emergency_is_not_lost(monkeypatch):
    async def ask_safely(_seconds, _sarvam, _questions, _state):
        return {"stop": {"noul": 0.9}, "emergency": {"noul": 0.9}}

    monkeypatch.setattr(phone_line.prism, "ask_safely", ask_safely)
    turns = [writer.Turn(True, "मैं गिर गई हूँ, और अब फ़ोन मत करना")]
    talk = writer.Talk("रोहन", "मम्मी", turns, datetime.now(UTC), Language.HINDI)
    assert asyncio.run(phone_line._said(None, talk)) == {Event.STOP, Event.EMERGENCY}


@pytest.mark.parametrize(
    ("text", "usual", "expected"),
    [
        ("கோவிலுக்கு போனேன்", None, Language.TAMIL),
        ("मी घरी आहे", Language.MARATHI, Language.MARATHI),
        ("मैं घर पर हूँ", Language.TAMIL, Language.HINDI),
        ("I went home", Language.HINDI, Language.ENGLISH),
    ],
)
def test_the_language_comes_from_the_alphabet(text, usual, expected):
    assert incoming.language_of(text, usual) is expected


def test_the_agent_online_gets_only_the_two_modes_it_knows():
    """The others need the newer agent, so `answer` gives them only with LINE_CLOSES."""
    assert set(Mode) == {"chat", "message", "choose", "closed", "full"}
    assert {incoming.mode_for(who) for who in (None, person())} == {"chat", "message"}


# --- their number


def test_a_number_is_saved_only_as_a_key_and_four_digits(line, client, monkeypatch):  # noqa: F811
    saved = {}

    async def change_person(_person_id, **values):
        saved.update(values)

    async def never_stopped(*_):
        return {}

    monkeypatch.setattr(store, "change_person", change_person)
    monkeypatch.setattr(trust, "stop_kept_for", never_stopped)
    assert client.patch("/api/people/1", json={"phone": "55500 01234"}).status_code == 204
    assert saved == {"phone_key": incoming.phone_key(NUMBER, HASHING), "phone_ending": "1234"}
    assert client.patch("/api/people/1", json={"phone": ""}).status_code == 204
    assert saved == {"phone_key": None, "phone_ending": None}


def test_two_people_cannot_share_a_number(line, client, database, monkeypatch):  # noqa: F811
    async def find_by_phone(_user_id, _key):
        return person(id=2)

    monkeypatch.setattr(store, "find_by_phone", find_by_phone)
    response = client.patch("/api/people/1", json={"phone": NUMBER})
    assert (response.status_code, response.json()["detail"]) == (409, "phone_taken")


def calls_on_today(monkeypatch, *known):
    async def rang_lately(_user_id):
        return list(known)

    async def other_calls_of(_user_id):
        stranger = {"id": str(incoming.id_for("other")), "created_at": "2026-12-26T06:00:00Z"}
        return [stranger | {"phone_ending": "9876", "urgent": False, "recap": "none", "notes": []}]

    monkeypatch.setattr(store, "rang_lately", rang_lately)
    monkeypatch.setattr(store, "other_calls_of", other_calls_of)


def test_today_shows_a_call_from_someone_on_the_list(line, client, monkeypatch):  # noqa: F811
    row = {
        "id": str(incoming.id_for("known")),
        "created_at": "2026-12-26T07:00:00Z",
        "outcome": "companion",
        "recap": "ready",
        "question": None,
        "better_time": None,
        "mood_reason": None,
        "memories": [{"kind": "message", "text": "Call back tonight."}],
        "translations": {},
    }
    mine = person(phone_ending="1234")
    calls_on_today(monkeypatch, (mine, row), (mine, row | {"outcome": "emergency", "memories": []}))
    ordinary, urgent, stranger = client.get("/api/line/calls").json()
    assert (ordinary["name"], ordinary["person_id"]) == (mine.name, mine.id)
    assert (ordinary["notes"], ordinary["urgent"]) == (["Call back tonight."], False)
    assert urgent["urgent"] is True
    assert (stranger["name"], stranger["phone_ending"]) == (None, "9876")


def test_a_call_leaves_today_once_they_have_talked(monkeypatch):
    now = datetime.now(UTC)
    asked = {}

    def row(talked):
        who = {field: None for field in person().__dataclass_fields__} | {"last_talked_at": talked}
        return {"created_at": (now - timedelta(hours=2)).isoformat(), "people": who}

    async def send(_method, _table, *, params, **_):
        asked.update(params)
        before, after = now - timedelta(hours=3), now - timedelta(hours=1)
        return [row(None), row(before.isoformat()), row(after.isoformat())]

    monkeypatch.setattr(store, "_send", send)
    assert len(asyncio.run(store.rang_lately(7))) == 2
    assert asked["people.user_id"] == "eq.7"  # never someone else's
    assert asked["memories.kind"] == "neq.avoid"


# --- what the agent says, written in voice-agents/


def test_the_greeting_says_first_that_it_is_an_ai_and_then_that_it_records():
    text = (ROOT / "voice-agents/greeting.md").read_text(encoding="utf-8")
    hindi, english = text.split("**Hindi")[1].split("**English**")
    assert 0 < hindi.index("AI") < hindi.index("{{user_name}}") < hindi.index("रिकॉर्ड")
    assert 0 < english.index("an AI") < english.index("{{user_name}}") < english.index("recorded")


@pytest.mark.parametrize(
    "rule",
    [
        "it is Elefonto, an AI",
        "call 112 right now",
        "will not call them again",
        "Health, legal and money questions: say that an AI cannot advise",
        "Nothing is known about the user",
        "asks to keep something from {{user_name}}, promise it",
    ],
)
def test_the_agent_has_the_safety_rules(rule):
    assert rule in instructions()


@pytest.mark.parametrize(
    "rule",
    [
        "At most twelve words",
        "Never say back",
        "Never ask when to call back",
        "A goodbye ends the call.",
    ],
)
def test_the_agent_is_told_to_be_brief(rule):
    assert rule in instructions()


def instructions() -> str:
    text = (ROOT / "voice-agents/instructions.md").read_text(encoding="utf-8")
    return text.split("\n---\n")[1].strip()


@pytest.mark.parametrize("starts", ["- Emergency", "- If the user asks not to be called"])
def test_the_agent_never_hangs_up_in_the_reply_they_must_hear(starts):
    (rule,) = [line for line in instructions().splitlines() if line.startswith(starts)]
    assert "the very next reply says" in rule
    assert "That reply never calls end_interaction" in rule
