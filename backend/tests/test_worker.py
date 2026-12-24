"""Session settings that privacy and safety depend on, and how the worker treats speech."""

import asyncio

import pytest

from missucall import stops
from missucall.core.flow import Event, Flow, State
from missucall.worker import agent


@pytest.fixture
def call(monkeypatch, tmp_path):
    """A call with no room or models: just the parts that decide."""
    monkeypatch.setattr(stops, "STOPS", tmp_path / "stopped.json")
    made = agent.Call.__new__(agent.Call)
    made.flow, made.last_said, made.note, made.left = Flow(), "", None, False
    made.sarvam, made.timers, made.action = None, [], None
    made.disclosed = asyncio.Event()

    async def perform(_move):
        pass

    made.perform = perform
    return made


def prism_says(monkeypatch, event):
    async def understand(*_args):
        return event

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
