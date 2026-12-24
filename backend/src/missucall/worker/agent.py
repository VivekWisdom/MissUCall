"""The voice worker. M1: opening in the cloned voice, then the companion chats."""

import asyncio
import logging
import time

from livekit.agents import Agent, AgentServer, AgentSession, JobContext
from livekit.agents.utils.audio import audio_frames_from_file
from livekit.plugins import sarvam

from ..config import agent_name, demo_call
from ..core import companion, lines
from ..logs import protect_logs
from ..sarvam import voice

logger = logging.getLogger("missucall.worker")

CHAT_LIMIT_SECONDS = 10 * 60
SILENCE_SECONDS = 9
MAX_SILENCE_PROMPTS = 2
SAMPLE_RATE = 24000
# Silence that ends a turn. Saaras waits 1000 ms by default, which was over half the delay the
# caller heard. Lower is faster still, but cuts off people who pause mid-sentence.
END_OF_TURN_MS = 500

server = AgentServer()


def build_session() -> AgentSession:
    return AgentSession(
        stt=sarvam.STTRealtime(
            model="saaras:v4",
            language=voice.LANGUAGE,
            mode="codemix",
            stream_type="fast",
            vad_min_silence_ms=END_OF_TURN_MS,
        ),
        # Reasoning off: with it on, the first word can take seconds.
        llm=sarvam.LLM(model="sarvam-105b", reasoning_effort="none", max_tokens=200),
        tts=sarvam.TTS(
            model=voice.COMPANION_MODEL,
            target_language_code=voice.LANGUAGE,
            speaker=voice.COMPANION_VOICE,
        ),
        vad=None,  # Saaras detects speech itself
        turn_handling={
            "turn_detection": "stt",
            "endpointing": {"min_delay": 0.2},
            # "vad" keeps LiveKit's own interruption model off: Sarvam models only.
            "interruption": {"mode": "vad"},
        },
        user_away_timeout=SILENCE_SECONDS,
    )


@server.rtc_session(agent_name=agent_name())
async def call(ctx: JobContext) -> None:
    protect_logs()
    started = time.perf_counter()
    demo = demo_call()
    client = voice.client()

    # Render every fixed line first, so a later failure can never leave dead air.
    opening, intro, still_there, goodbye, technical = await asyncio.gather(
        voice.opening_clip(client, demo.user, demo.person, demo.voice_id),
        voice.companion_clip(client, lines.companion_intro(demo.user, demo.person)),
        voice.companion_clip(client, lines.STILL_THERE),
        voice.companion_clip(client, lines.GOODBYE),
        voice.companion_clip(client, lines.TECHNICAL_GOODBYE),
    )
    logger.info("clips ready in %.2f s", time.perf_counter() - started)

    session = build_session()
    ending: asyncio.Task | None = None
    silence: asyncio.Task | None = None
    chatting = False

    async def play(clip: voice.Clip, *, interruptible: bool) -> None:
        frames = audio_frames_from_file(str(clip.path), sample_rate=SAMPLE_RATE)
        await session.say(clip.text, audio=frames, allow_interruptions=interruptible)

    async def end_with(clip: voice.Clip) -> None:
        try:
            await session.interrupt(force=True)
            await asyncio.wait_for(play(clip, interruptible=False), timeout=15)
        except (RuntimeError, TimeoutError) as error:
            logger.warning("goodbye not played (%s)", type(error).__name__)
        finally:
            await session.aclose()
            await ctx.delete_room()
            ctx.shutdown(reason="call ended")

    def end(clip: voice.Clip, reason: str) -> None:
        nonlocal ending
        if ending is None:
            logger.info("ending call: %s", reason)
            ending = asyncio.create_task(end_with(clip))

    @session.on("conversation_item_added")
    def on_item(event) -> None:
        metrics = getattr(event.item, "metrics", None) or {}
        if "e2e_latency" in metrics:
            logger.info(
                "reply %.2f s (first word %.2f, first audio %.2f)",
                metrics["e2e_latency"],
                metrics.get("llm_node_ttft", 0),
                metrics.get("tts_node_ttfb", 0),
            )

    async def wait_out_silence() -> None:
        """LiveKit reports "away" once, so ask again and then hang up on our own timer."""
        for _ in range(MAX_SILENCE_PROMPTS):
            await play(still_there, interruptible=True)
            await asyncio.sleep(SILENCE_SECONDS)
        end(goodbye, "no answer")

    @session.on("user_state_changed")
    def on_user_state(event) -> None:
        nonlocal silence
        if silence is not None:
            silence.cancel()
            silence = None
        if event.new_state == "away" and chatting and ending is None:
            silence = asyncio.create_task(wait_out_silence())

    @session.on("error")
    def on_error(event) -> None:
        logger.warning("%s error", type(event.source).__name__)
        if not getattr(event.error, "recoverable", False):
            end(technical, "service error")

    await ctx.connect()
    await ctx.wait_for_participant()
    await session.start(
        agent=Agent(instructions=companion.instructions(demo.user, demo.person)),
        room=ctx.room,
        record=False,  # never upload audio, transcripts or traces
    )

    # The disclosure can't be talked over or skipped.
    await play(opening, interruptible=False)
    await play(intro, interruptible=False)
    chatting = True

    async def limit() -> None:
        await asyncio.sleep(CHAT_LIMIT_SECONDS)
        end(goodbye, "time limit")

    limiter = asyncio.create_task(limit())

    async def stop_timers() -> None:
        limiter.cancel()
        if silence is not None:
            silence.cancel()

    ctx.add_shutdown_callback(stop_timers)
