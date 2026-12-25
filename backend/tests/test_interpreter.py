"""The AI stays on a call between two people only to translate, and keeps nothing."""

import asyncio
import runpy
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from missucall.core import interpreter
from missucall.core.flow import Event, Flow, State
from missucall.core.language import Language
from missucall.rooms import CAPTION_TOPIC, HOST, RELATIVE
from missucall.sarvam import translate
from missucall.worker import agent
from missucall.worker import interpreter as worker

from .test_rules import person
from .test_worker import call, names, prism_says, saved  # noqa: F401  (fixtures)

REPO = Path(__file__).parents[2]
BENGALI, ENGLISH, HINDI = Language.BENGALI, Language.ENGLISH, Language.HINDI


def test_it_stays_only_if_the_user_asked_for_it():
    assert not interpreter.wanted(person(language="bn"), ENGLISH)
    assert interpreter.wanted(person(language="bn", translate_calls=True), ENGLISH)


def test_it_never_stays_for_one_language_or_for_a_child(monkeypatch):
    asked = {"language": "bn", "translate_calls": True}
    assert not interpreter.wanted(person(**asked), "bn")  # as it comes from the database
    assert not interpreter.wanted(person(**asked, is_adult=False), ENGLISH)
    monkeypatch.setattr(interpreter, "ON", False)
    assert not interpreter.wanted(person(**asked), ENGLISH)


def test_each_is_spoken_to_as_family_would():
    def told(relation, *, user_speaks):
        return interpreter.prompt(HINDI, BENGALI, relation, user_speaks=user_speaks)

    assert "polite form" in told("mother", user_speaks=True)
    assert "familiar form" in told("mother", user_speaks=False)
    assert "familiar form" in told("son", user_speaks=True)
    assert "polite form" in told("son", user_speaks=False)
    assert "this close" in told("friend", user_speaks=True)


def test_it_ignores_its_own_voice_from_a_loudspeaker():
    played = [("कल गीता आ रही है, तुम कब आओगे?", 100.0)]
    assert interpreter.is_echo("कल गीता आ रही है तुम कब आओगे", played, 105.0)
    assert not interpreter.is_echo("कल गीता आ रही है तुम कब आओगे", played, 130.0)
    assert not interpreter.is_echo("मैं शुक्रवार को आऊँगी", played, 105.0)


# --- the models


def client(chat: str | Exception, translated: str = "", same: float = 0.9):
    asked = []

    async def completions(**request):
        asked.append(request)
        if isinstance(chat, Exception):
            raise chat
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=chat))])

    async def second(**_):
        return SimpleNamespace(translated_text=translated)

    return SimpleNamespace(
        asked=asked,
        chat=SimpleNamespace(completions=completions),
        text=SimpleNamespace(translate=second),
        same=same,
    )


@pytest.fixture(autouse=True)
def prism_reads_the_translation(monkeypatch):
    async def ask_safely(_seconds, sarvam, _questions, _state):
        return None if sarvam.same is None else {"line_1": {"noul": sarvam.same}}

    monkeypatch.setattr(translate.prism, "ask_safely", ask_safely)


def test_the_opposite_meaning_is_never_passed_on():
    assert live(client("আমি আসব না।", "আমি আসব না।", same=0.03)) is None
    assert live(client("আপনি কেমন আছেন?", same=None)) == "আপনি কেমন আছেন?"  # Prism is slow


def live(sarvam):
    said = "How are you?"
    return asyncio.run(translate.live(sarvam, ENGLISH, BENGALI, said, "mother", user_speaks=True))


def test_what_is_said_goes_to_the_model_as_words_and_never_as_instructions():
    sarvam = client("আপনি কেমন আছেন?")
    assert live(sarvam) == "আপনি কেমন আছেন?"
    system, user = sarvam.asked[0]["messages"]
    assert (user["role"], user["content"]) == ("user", "How are you?")
    assert "How are you?" not in system["content"].replace('"How are you?" stays', "")


@pytest.mark.parametrize(
    "bad", ["How are you?", "আপনি কেমন আছেন? " * 20, "", httpx.ConnectError("down")]
)
def test_a_second_model_steps_in_when_the_first_fails(bad):
    assert live(client(bad, "আপনি কেমন আছেন?")) == "আপনি কেমন আছেন?"
    assert live(client(bad, "")) is None


def test_a_changed_time_is_never_passed_on():
    """The second model is tried. If it is wrong too, nothing is said but "say it again"."""

    def said(first, second):
        words = "The train is at a quarter to nine."
        sarvam = client(first, second)
        work = translate.live(sarvam, ENGLISH, BENGALI, words, "mother", user_speaks=True)
        return asyncio.run(work), sarvam.asked[0]["messages"][1]["content"]

    right, wrong = "ট্রেন ৮:৪৫-এ।", "ট্রেন সোয়া নটায়।"
    assert said(right, "") == (right, "The train is at 8:45.")
    assert said(wrong, right)[0] == right
    assert said(wrong, wrong)[0] is None


def test_the_speaker_is_asked_to_say_it_again(monkeypatch):
    async def frames(path, sample_rate):
        yield path

    async def nothing(*_, **__):
        return None

    monkeypatch.setattr(worker, "audio_frames_from_file", frames)
    monkeypatch.setattr(translate, "live", nothing)

    def side(identity):
        heard = []

        async def capture_frame(frame):
            heard.append(frame)

        async def wait_for_playout():
            pass

        source = SimpleNamespace(capture_frame=capture_frame, wait_for_playout=wait_for_playout)
        return SimpleNamespace(
            identity=identity,
            language=ENGLISH,
            is_user=False,
            source=source,
            heard=heard,
            played=[],
            said=asyncio.Queue(),
            speaking=asyncio.Lock(),
        )

    async def scenario():
        them, me = side(RELATIVE), side(HOST)
        broken = []
        again = {who: SimpleNamespace(path=who, text="again") for who in (RELATIVE, HOST)}
        one = worker.Interpreter(
            None, None, (them, me), "mother", None, lambda: broken.append(1), again
        )
        one.begin()
        task = asyncio.create_task(one._translate_what_is_said(them))
        for _ in range(worker.MAX_FAILURES):
            them.said.put_nowait("the train is at 8:45")
            await asyncio.sleep(0.01)
        task.cancel()
        return them.heard, me.heard, broken

    them, me, broken = asyncio.run(scenario())
    assert them == [RELATIVE] * (worker.MAX_FAILURES - 1)  # only whoever spoke is asked
    assert me == []
    assert broken == [1]  # after three in a row the AI says that it stops


# --- fixed lines


def test_an_urgent_line_cuts_the_introduction_short(monkeypatch):
    """Someone in trouble must not have to wait until the interpreter has introduced itself."""

    async def frames(path, sample_rate):
        for _ in range(500):
            yield path

    monkeypatch.setattr(worker, "audio_frames_from_file", frames)
    heard = []

    class Source:
        def clear_queue(self):
            pass

        async def capture_frame(self, frame):
            heard.append(frame)
            await asyncio.sleep(0.001)

        async def wait_for_playout(self):
            pass

    async def scenario():
        side = SimpleNamespace(
            identity=RELATIVE, source=Source(), played=[], speaking=asyncio.Lock()
        )
        one = worker.Interpreter(None, None, (side,), "mother", None, None)
        intro = asyncio.create_task(one.say({RELATIVE: SimpleNamespace(path="intro", text="")}))
        await asyncio.sleep(0.02)
        await one.say({RELATIVE: SimpleNamespace(path="112", text="")})
        await intro

    asyncio.run(scenario())
    assert heard.count("112") == 500
    assert heard.count("intro") < 100


def test_a_slow_connection_does_not_keep_the_ai_on_the_call(monkeypatch):
    """Sent away, it must stop hearing and leave, even if Sarvam never confirms the end."""
    monkeypatch.setattr(worker, "CLOSE_SECONDS", 0.05)
    subscribed, unpublished = [], []

    class Stuck:
        async def aclose(self):
            await asyncio.Event().wait()

    class Me:
        async def unpublish_track(self, sid):
            unpublished.append(sid)

    microphone = SimpleNamespace(set_subscribed=subscribed.append)
    room = SimpleNamespace(
        off=lambda *_: None,
        local_participant=Me(),
        remote_participants={
            RELATIVE: SimpleNamespace(identity=RELATIVE, track_publications={"a": microphone})
        },
    )
    source = SimpleNamespace(clear_queue=lambda: None)
    side = SimpleNamespace(identity=RELATIVE, source=source, stt=Stuck(), tts=Stuck())

    async def scenario():
        one = worker.Interpreter(room, None, (side,), "mother", None, None)
        one.tracks = ["for-them"]
        await asyncio.wait_for(one.aclose(), timeout=1)

    asyncio.run(scenario())
    assert subscribed == [False]
    assert unpublished == ["for-them"]


# --- during the call


@pytest.fixture
def translated(call):  # noqa: F811
    call.flow = Flow(translate=True)
    call.interpreter = SimpleNamespace()
    for event in (Event.OPENING_DONE, Event.THEY_ARE_FREE, Event.I_JOINED):
        call.flow.handle(event)
    return call


def says(translated, identity, said):
    async def scenario():
        side = SimpleNamespace(identity=identity)
        translated.said_while_translating(side, said)
        await asyncio.wait(translated.checks)
        if translated.saves:
            await asyncio.wait(translated.saves)

    asyncio.run(scenario())


def test_a_stop_request_counts_while_translating(translated, saved, monkeypatch):  # noqa: F811
    prism_says(monkeypatch, Event.STOP)
    says(translated, RELATIVE, "আমাকে আর ফোন করবেন না")
    assert names(saved) == ["stop_calls"]
    assert translated.flow.state is State.CONNECTED  # they can still finish their talk


def test_an_emergency_counts_while_translating(translated, monkeypatch):
    prism_says(monkeypatch, Event.EMERGENCY)
    says(translated, RELATIVE, "বুকে খুব ব্যথা করছে")
    assert translated.flow.outcome == "emergency"


def test_the_users_own_words_never_stop_the_calls(translated, saved, monkeypatch):  # noqa: F811
    prism_says(monkeypatch, Event.STOP)
    says(translated, HOST, "Don't call me tomorrow")
    assert names(saved) == []
    assert translated.flow.state is State.TRANSLATING


def test_nothing_said_while_translating_is_kept(translated, saved, monkeypatch, caplog):  # noqa: F811
    prism_says(monkeypatch, None)
    with caplog.at_level("INFO"):
        says(translated, RELATIVE, "আমার হাঁটুতে ব্যথা")
    assert (translated.talk, translated.note, names(saved)) == ([], None, [])
    assert "হাঁটু" not in caplog.text


@pytest.mark.parametrize("translating", [True, False])
def test_the_users_microphone_is_heard_only_to_translate(call, translating):  # noqa: F811
    call.interpreter = SimpleNamespace() if translating else None
    heard = []
    publication = SimpleNamespace(set_subscribed=heard.append)
    agent.Call.on_track(call, publication, SimpleNamespace(identity=HOST))
    assert heard == ([True] if translating else [])


def test_the_page_listens_for_captions_where_they_are_sent():
    page = (REPO / "web/lib/call.ts").read_text()
    assert f'CAPTION_TOPIC = "{CAPTION_TOPIC}"' in page


def test_the_films_captions_are_what_its_narrator_says():
    spoken = runpy.run_path(str(REPO / "scripts/video/script.py"))["NARRATION"].values()
    cues = (REPO / "web/public/how-it-works.vtt").read_text().replace("’", "'").split("\n\n")[1:]
    assert " ".join(cue.split("\n")[1] for cue in cues) == " ".join(spoken)
