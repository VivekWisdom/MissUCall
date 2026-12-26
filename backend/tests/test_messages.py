"""Messages in the user's own voice: only approved words are spoken, and an answer is checked."""

import asyncio
import io
import json
import wave
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from missucall import notify, store
from missucall.api import messages as module
from missucall.config import ROOT
from missucall.core import limits, message
from missucall.core.language import Language, code
from missucall.core.openings import Style, Voice
from missucall.core.words import CALL_WORDS
from missucall.sarvam import dictate, prism, translate, voice
from missucall.stores import messages as kept

from .test_api import client, database, room_state  # noqa: F401
from .test_rules import person
from .test_voice import wav

HINDI, TAMIL = Language.HINDI, Language.TAMIL
WARM = Voice(Style.WARM, "voice-1")
AGREED = "2026-12-01T10:00:00+00:00"
TEXT = "कल आपके लिए लड्डू लाऊँगा"
SAFE = {"stop": {"noul": 0.0}, "emergency": {"noul": 0.0}}
SMS = message.Message(1, TEXT, TEXT, HINDI, "voice-1")
NOW = datetime(2026, 12, 26, 6, tzinfo=UTC)  # 11:30 in India


@pytest.fixture
def world(monkeypatch, client, database):  # noqa: F811
    """The feature is on, the user has a voice, and nothing outside is reached."""
    monkeypatch.setenv("OWN_VOICE_MESSAGES", "1")
    monkeypatch.setattr(module, "why_not_call", lambda who, _now: module_refusal(who))
    database["user"] = store.User(1, "रोहन", (WARM,), AGREED, language="hi", is_owner=True)
    database["person"] = person()
    seen = {"rows": {}, "spoken": [], "told": [], "steps": [], "heard": "अच्छा लगा", "prism": SAFE}
    seen |= {"client": client, "database": database}

    async def add(made, key):
        seen["rows"][key] = kept.Sent(
            uuid4(),
            made,
            message.fingerprint(made),
            datetime.now(UTC),
            0,
            0,
            None,
            database["person"],
            database["user"],
        )

    async def find(key):
        row = seen["rows"].get(key)
        return row and replace(row, person=database["person"], user=database["user"])

    def change(sent, **values):
        for key, row in seen["rows"].items():
            if row.id == sent.id:
                seen["rows"][key] = replace(row, **values)

    async def take_open(sent):
        if sent.opens >= message.OPENS:
            return False
        change(sent, opens=sent.opens + 1)
        return True

    async def take_answer(sent):
        if sent.answers >= message.ANSWERS:
            return False
        change(sent, answers=sent.answers + 1)
        return True

    async def save_answer(sent, text, *, urgent):
        seen["steps"].append(("saved", text, urgent))

    async def save_translation(_sent, text):
        seen["steps"].append(("translated", text))

    for fake in (add, find, take_open, take_answer, save_answer, save_translation):
        monkeypatch.setattr(kept, fake.__name__, fake)

    async def companion_clip(_sarvam, text, language, pace):
        seen["spoken"].append(("jumbo", text, language))
        path = voice.CLIPS / "x.wav"
        return SimpleNamespace(path=SimpleNamespace(read_bytes=lambda: wav(1)), at=path)

    async def in_own_voice(_sarvam, wanted, _pace):
        seen["spoken"].append(("own", wanted.says, wanted.voice_id))
        return wav(2)

    async def write_down(_clip, _names, rules=None):
        return dictate.Written(seen["heard"], rough=False)

    async def ask_safely(*_given):
        return seen["prism"]

    async def tell(_user, note, **_given):
        seen["steps"].append(("told", note.kind))
        return True

    async def stop_calls(person_id):
        seen["steps"].append(("stopped", person_id))

    async def translated(_sarvam, source, target, said):
        return seen.get("translation", {}).get(target)

    monkeypatch.setattr(voice, "client", lambda: None)
    monkeypatch.setattr(voice, "companion_clip", companion_clip)
    monkeypatch.setattr(voice, "in_own_voice", in_own_voice)
    monkeypatch.setattr(dictate, "write_down", write_down)
    monkeypatch.setattr(prism, "ask_safely", ask_safely)
    monkeypatch.setattr(notify, "tell", tell)
    monkeypatch.setattr(store, "stop_calls", stop_calls)
    monkeypatch.setattr(translate, "message", translated)
    return seen


def module_refusal(who):
    """The real rule, at an hour when calls are allowed."""
    from missucall.core.rules import why_not_call

    return why_not_call(who, NOW)


BASE = "/api/people/1/messages"


def hear(world, wrote=TEXT, says=TEXT):
    return world["client"].post(f"{BASE}/hear", json={"wrote": wrote, "says": says})


def send(world, approval, wrote=TEXT, says=TEXT):
    json = {"wrote": wrote, "says": says, "approval": approval}
    return world["client"].post(BASE, json=json)


def link(world):
    return send(world, hear(world).headers["X-Approval"]).json()["code"]


def listen(world, sent):
    return world["client"].post("/api/messages/listen", json={"code": sent})


def reply(world, sent):
    return world["client"].post("/api/messages/answer", content=wav(3), headers={"X-Code": sent})


# --- what may be spoken


def test_it_is_off_unless_switched_on(world, monkeypatch):
    sent = link(world)
    monkeypatch.delenv("OWN_VOICE_MESSAGES")
    assert world["client"].get("/api/me").json()["can_send_messages"] is False
    assert hear(world).status_code == send(world, "x").status_code == 404
    assert listen(world, sent).status_code == reply(world, sent).status_code == 404


def test_the_voice_says_exactly_what_was_approved(world):
    sent = link(world)
    world["spoken"].clear()
    assert listen(world, sent).status_code == 200
    assert world["spoken"][1:] == [("own", TEXT, "voice-1")]


def test_nothing_is_sent_that_was_not_heard(world):
    assert send(world, "").status_code == 409
    assert send(world, "9999999999.made-up").json()["detail"] == "hear_again"
    assert world["rows"] == {}


@pytest.mark.parametrize(
    "changed",
    [
        {"says": TEXT + "।"},
        {"wrote": TEXT + " ना"},
        {"language": TAMIL},
        {"voice_id": "voice-2"},
        {"person_id": 2},
    ],
)
def test_any_change_means_hearing_it_again(changed):
    approval = message.heard("secret", SMS, NOW)
    assert message.was_heard("secret", SMS, approval, NOW)
    assert not message.was_heard("secret", replace(SMS, **changed), approval, NOW)
    assert not message.was_heard("other", SMS, approval, NOW)
    assert not message.was_heard("secret", SMS, approval, NOW + timedelta(hours=2))


def test_changing_the_language_or_the_voice_before_sending_needs_hearing_again(world):
    approval = hear(world).headers["X-Approval"]
    world["database"]["person"] = person(language="ta")
    assert send(world, approval).json()["detail"] == "hear_again"
    world["database"]["person"] = person()
    user = replace(world["database"]["user"], voices=(Voice(Style.WARM, "voice-2"),))
    world["database"]["user"] = user
    assert send(world, approval).json()["detail"] == "hear_again"


def test_a_message_that_no_longer_matches_is_never_spoken(world):
    sent = link(world)
    [(key, row)] = world["rows"].items()
    world["rows"][key] = replace(row, message=replace(row.message, says="कुछ और"))
    world["spoken"].clear()
    assert listen(world, sent).status_code == 404
    assert world["spoken"] == []


def test_only_the_users_own_voice_speaks_it(world):
    world["database"]["user"] = replace(world["database"]["user"], voices=())
    assert hear(world).json()["detail"] == "no_voice"
    world["database"]["user"] = replace(
        world["database"]["user"], voices=(WARM,), voice_consent_at=None
    )
    assert hear(world).json()["detail"] == "no_voice"
    assert world["spoken"] == []


# --- the AI's line before it


@pytest.mark.parametrize("language", list(Language))
def test_the_line_before_it_says_that_it_is_an_ai_copy_in_every_language(language):
    said = message.before("Rohan", language)
    assert said.count("AI") == 2  # who speaks, and what the voice is
    assert said.count("Rohan") == 2
    assert CALL_WORDS[language].companion in said


def test_the_line_comes_first_in_the_same_clip_so_it_cannot_be_skipped(world):
    sent = link(world)
    world["spoken"].clear()
    found = listen(world, sent)
    assert [who for who, *_ in world["spoken"]] == ["jumbo", "own"]
    assert world["spoken"][0][1:] == (message.before("रोहन", HINDI), HINDI)
    with wave.open(io.BytesIO(found.content)) as clip:
        assert clip.getnframes() / clip.getframerate() == pytest.approx(3 + voice.GAP_SECONDS)
    assert found.headers["cache-control"] == "no-store"


def test_two_sample_rates_become_one_clip():
    made = io.BytesIO()
    with wave.open(made, "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(24000)
        clip.writeframes(bytes(2 * 24000))
    with wave.open(io.BytesIO(voice.joined(wav(1), made.getvalue()))) as clip:
        assert clip.getframerate() == 24000
        assert clip.getnframes() / 24000 == pytest.approx(2 + voice.GAP_SECONDS, abs=0.01)


def test_the_cloned_voice_gets_the_words_and_no_clip_is_written(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "CLIPS", tmp_path)
    asked = {}

    async def convert(**given):
        asked.update(given)
        return SimpleNamespace(audio_b64="YXVkaW8=", audio=None)

    sarvam = SimpleNamespace(voice_cloning=SimpleNamespace(convert=convert))
    assert asyncio.run(voice.in_own_voice(sarvam, SMS, 1.0)) == b"audio"
    assert (asked["text"], asked["voice_id"]) == (TEXT, "voice-1")
    assert asked["language_code"] == code(HINDI)
    assert list(tmp_path.iterdir()) == []


# --- who may get one


@pytest.mark.parametrize(
    ("changed", "reason"),
    [
        ({"consent_at": None}, "no_consent"),
        ({"stopped_at": AGREED}, "stopped"),
        ({"stop_heard_at": AGREED}, "may_have_stopped"),
    ],
)
def test_only_people_who_agreed_and_never_after_a_stop(world, changed, reason):
    sent = link(world)
    approval = hear(world).headers["X-Approval"]
    world["spoken"].clear()
    world["database"]["person"] = person(**changed)
    draft = world["client"].post(f"{BASE}/draft", json={"text": TEXT})
    for refused in (draft, hear(world), send(world, approval), listen(world, sent)):
        assert (refused.status_code, refused.json()["detail"]) == (409, reason)
    assert reply(world, sent).json()["detail"] == reason
    assert world["spoken"] == [] and world["steps"] == []


def test_it_is_sent_only_in_calling_hours_but_can_be_opened_at_any(world, monkeypatch):
    sent, approval = link(world), hear(world).headers["X-Approval"]
    night = datetime(2026, 12, 26, 20, tzinfo=UTC)  # 1:30 in India
    from missucall.core import rules

    monkeypatch.setattr(module, "why_not_call", lambda who, _now: rules.why_not_call(who, night))
    monkeypatch.setattr(module, "why_not_reach", lambda who, _now: rules.why_not_reach(who, night))
    assert send(world, approval).json()["detail"] == "outside_hours"
    assert listen(world, sent).status_code == 200


def test_a_link_ends_and_is_spoken_only_a_few_times(world):
    sent = link(world)
    assert [listen(world, sent).status_code for _ in range(6)] == [200] * 5 + [429]
    [(key, row)] = world["rows"].items()
    old = datetime.now(UTC) - message.LINK_LASTS - timedelta(minutes=1)
    world["rows"][key] = replace(row, created_at=old, opens=0)
    assert listen(world, sent).status_code == 404
    assert listen(world, "made-up").status_code == 404


def test_each_message_counts_for_a_visitor(world, monkeypatch):
    asked = []

    async def use(kind, _user):
        asked.append(kind)
        return limits.TooMany.YOURS if len(asked) > 1 else None

    monkeypatch.setattr(store, "use", use)
    world["database"]["user"] = replace(world["database"]["user"], is_owner=False)
    assert hear(world).status_code == 200
    assert hear(world).status_code == 429
    assert asked == [limits.Kind.MESSAGE] * 2


# --- in another language


def test_a_translation_is_shown_back_before_it_is_heard(world):
    world["database"]["person"] = person(language="ta")
    world["translation"] = {TAMIL: "நாளைக்கு லட்டு கொண்டு வரேன்", HINDI: "कल लड्डू लाऊँगा"}
    found = world["client"].post(f"{BASE}/draft", json={"text": TEXT}).json()
    assert found == {
        "wrote": TEXT,
        "says": world["translation"][TAMIL],
        "language": "ta",
        "back": "कल लड्डू लाऊँगा",
    }


@pytest.mark.parametrize("missing", [TAMIL, HINDI])
def test_nothing_goes_on_when_it_cannot_be_translated_or_shown_back(world, missing):
    world["database"]["person"] = person(language="ta")
    both = {TAMIL: "நாளைக்கு", HINDI: "कल"}
    world["translation"] = {key: text for key, text in both.items() if key is not missing}
    found = world["client"].post(f"{BASE}/draft", json={"text": TEXT})
    assert (found.status_code, found.json()["detail"]) == (422, "not_translated")


def test_the_same_language_is_left_as_it_was_written(world):
    found = world["client"].post(f"{BASE}/draft", json={"text": f"  {TEXT}\n"}).json()
    assert (found["says"], found["back"]) == (TEXT, None)
    empty = world["client"].post(f"{BASE}/draft", json={"text": " <> "})
    assert empty.status_code == 422


# --- the answer


def test_an_answer_reaches_the_user_and_its_sound_is_not_kept(world):
    found = reply(world, link(world))
    assert found.json() == {"text": "अच्छा लगा", "emergency": False, "stopped": False}
    assert world["steps"] == [("saved", "अच्छा लगा", False), ("told", "answered")]


def test_an_emergency_in_an_answer_is_told_before_anything_is_saved(world):
    world["prism"] = {"stop": {"noul": 0.0}, "emergency": {"noul": 0.99}}
    assert reply(world, link(world)).json()["emergency"] is True
    assert world["steps"] == [("told", "emergency"), ("saved", "अच्छा लगा", True)]


def test_a_stop_in_an_answer_blocks_everything_also_beside_an_emergency(world):
    world["prism"] = {"stop": {"noul": 0.99}, "emergency": {"noul": 0.99}}
    found = reply(world, link(world)).json()
    assert found["emergency"] and found["stopped"]
    assert world["steps"][:2] == [("told", "emergency"), ("stopped", 1)]


def test_an_answer_that_could_not_be_checked_goes_nowhere(world):
    world["prism"] = None
    assert reply(world, link(world)).status_code == 502
    assert world["steps"] == []


def test_the_user_reads_the_answer_in_their_own_language(world):
    world["database"]["user"] = replace(world["database"]["user"], language="en")
    world["translation"] = {Language.ENGLISH: "It was lovely"}
    reply(world, link(world))
    assert world["steps"][-1] == ("translated", "It was lovely")


def test_no_code_is_ever_stored(world):
    sent = link(world)
    assert sent not in world["rows"] and len(world["rows"]) == 1


# --- the database


def test_deleting_or_replacing_a_voice_deletes_its_messages():
    """The database does it, so no path in the code can forget to."""
    made = (ROOT / "supabase/migrations/20261227093000_family.sql").read_text("utf-8")
    assert "references public.voices (voice_id) on delete cascade" in made
    assert "before update of voice_id on public.voices" in made
    assert "delete from public.messages where voice_id = old.voice_id" in made


@pytest.mark.parametrize("table", ["messages", "circles", "circle_people", "week_plans"])
def test_no_browser_can_reach_the_new_tables(table):
    made = (ROOT / "supabase/migrations/20261227093000_family.sql").read_text("utf-8")
    assert f"alter table public.{table} enable row level security" in made
    revoked = made.split("revoke all on ")[1].split("from anon, authenticated")[0]
    assert f"public.{table}" in revoked and "create policy" not in made


def test_an_emergency_in_an_answer_opens_the_person_and_not_a_call_to_join():
    note = notify.Note(notify.Kind.EMERGENCY, person(), str(uuid4()), joinable=False)
    assert json.loads(note.payload("en"))["open"] == "/people/1"
