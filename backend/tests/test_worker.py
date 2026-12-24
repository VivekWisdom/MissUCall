"""Session settings that privacy and safety depend on, and how the worker treats speech."""

import asyncio
from types import SimpleNamespace

import pytest
from livekit.agents import StopResponse, llm

from missucall import stops
from missucall.core.flow import Event, Flow, State
from missucall.sarvam import prism
from missucall.worker import agent


@pytest.fixture
def call(monkeypatch, tmp_path):
    """A call with no room or models: just the parts that decide."""
    monkeypatch.setattr(stops, "STOPS", tmp_path / "stopped.json")
    made = agent.Call.__new__(agent.Call)
    made.flow, made.last_said, made.note, made.left = Flow(), "", None, False
    made.sarvam, made.timers, made.action, made.owed = None, [], None, None
    made.disclosed = asyncio.Event()

    async def perform(_move):
        pass

    made.perform = perform
    return made


def prism_says(monkeypatch, event):
    async def understand(*_args):
        return prism.Reading(event)

    monkeypatch.setattr(agent.prism, "understand", understand)


def test_the_caller_is_never_muted_and_only_sarvam_models_run(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test")

    async def options():
        return agent.build_session().options

    found = asyncio.run(options())
    assert found.interruption["discard_audio_if_uninterruptible"] is False
    assert found.interruption["mode"] == "vad"
    assert found.aec_warmup_duration is None


def test_stop_said_over_the_opening_waits_for_the_disclosure_then_blocks(call, monkeypatch):
    prism_says(monkeypatch, Event.STOP)

    async def scenario():
        check = asyncio.create_task(call.heard("फिर कभी फ़ोन मत करना", over_line=True))
        await asyncio.sleep(0)
        assert not check.done()
        assert not stops.calls_are_stopped()
        call.dispatch(Event.OPENING_DONE)
        call.disclosed.set()
        await check

    asyncio.run(scenario())
    assert call.flow.state is State.ENDED
    assert stops.calls_are_stopped()


def test_hello_over_the_opening_is_not_taken_as_a_yes(call, monkeypatch):
    prism_says(monkeypatch, Event.THEY_ARE_FREE)

    async def scenario():
        check = asyncio.create_task(call.heard("हाँ, हेलो?", over_line=True))
        await asyncio.sleep(0)
        call.dispatch(Event.OPENING_DONE)
        call.disclosed.set()
        await check

    asyncio.run(scenario())
    assert call.flow.state is State.CHECKING_THEM


@pytest.mark.parametrize("quiet", [True, False])
def test_a_turn_without_a_reply_is_still_remembered(quiet):
    """LiveKit drops these turns, which would make her ask the same thing again."""

    class FakeCall:
        turns: list[str] = []  # noqa: RUF012

        async def check(self, _said):
            return quiet

    async def scenario():
        companion = agent.Companion(FakeCall(), "instructions")
        said = llm.ChatMessage(role="user", content=["मैं किसी रोहन को नहीं जानती"])
        if quiet:
            with pytest.raises(StopResponse):
                await companion.on_user_turn_completed(None, new_message=said)
        else:  # LiveKit adds the turn itself when it replies
            await companion.on_user_turn_completed(None, new_message=said)
        return [item.text_content for item in companion.chat_ctx.items if item.role == "user"]

    assert asyncio.run(scenario()) == (["मैं किसी रोहन को नहीं जानती"] if quiet else [])


@pytest.mark.parametrize(
    ("unfinished", "user_state", "replies_now"),
    [(False, "listening", True), (True, "listening", False), (False, "speaking", False)],
)
def test_she_waits_when_they_have_more_to_say(
    call, monkeypatch, unfinished, user_state, replies_now
):
    async def understand(*_args):
        return prism.Reading(None, unfinished)

    monkeypatch.setattr(agent.prism, "understand", understand)
    monkeypatch.setattr(agent, "PATIENCE_SECONDS", 0.05)
    replies = []
    call.session = SimpleNamespace(
        user_state=user_state,
        agent_state="listening",
        generate_reply=lambda **_: replies.append(1),
    )
    call.flow.state = State.COMPANION

    async def scenario():
        call.disclosed.set()
        assert await call.heard("कल मैं बाज़ार गई थी और") is not replies_now
        assert replies == []
        call.session.user_state = "listening"
        await asyncio.sleep(0.3)

    asyncio.run(scenario())
    assert len(replies) == (0 if replies_now else 1)  # never silent, never twice
