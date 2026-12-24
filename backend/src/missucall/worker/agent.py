"""The voice worker. It carries out the moves that core/flow.py decides."""

import asyncio
import logging
import time

from livekit import api, rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    AutoSubscribe,
    JobContext,
    StopResponse,
    room_io,
)
from livekit.agents.utils.audio import audio_frames_from_file
from livekit.plugins import sarvam

from ..config import agent_name, demo_call
from ..core import companion, lines
from ..core.flow import Event, Flow, Line, Move, State
from ..logs import protect_logs
from ..rooms import ANSWER_TOPIC, DECLINE, HOST, RELATIVE, CallStatus
from ..sarvam import prism, voice
from ..stops import calls_are_stopped, stop_calls

logger = logging.getLogger("missucall.worker")

JOIN_SECONDS = 25
STILL_HOLDING_AFTER = 13
CHAT_LIMIT_SECONDS = 10 * 60
SILENCE_SECONDS = 9
MAX_SILENCE_PROMPTS = 2
LAST_WORDS_SECONDS = 8  # how long our goodbye waits for them to finish a sentence
SAMPLE_RATE = 24000
# Silence that ends a turn. Saaras waits 1000 ms by default, which was over half the delay the
# caller heard. Lower is faster still, but cuts off people who pause mid-sentence.
END_OF_TURN_MS = 500

# States where we are waiting for the relative to speak.
LISTENING = {State.CHECKING_THEM, State.COMPANION, State.WRAP_UP}
# Questions they may answer early. Every other fixed line plays to the end.
INTERRUPTIBLE = {Line.ASK_AGAIN, Line.WHO_I_AM, Line.ASK_TIME, Line.STILL_THERE}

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
            # By default LiveKit mutes the caller during lines that can't be interrupted. We need to
            # hear "stop calling me" or an emergency at any time.
            "interruption": {"mode": "vad", "discard_audio_if_uninterruptible": False},
        },
        aec_warmup_duration=None,  # this also mutes the caller, at the start of the call
        user_away_timeout=None,  # Call.watch_silence does this
    )


class Companion(Agent):
    def __init__(self, call: "Call", instructions: str) -> None:
        super().__init__(instructions=instructions)
        self._call = call

    async def on_user_turn_completed(self, turn_ctx, new_message) -> None:
        """Prism reads every turn first. The chat model answers only in the companion state."""
        self._call.turns.add(new_message.id)
        if await self._call.check(new_message.text_content or ""):
            raise StopResponse()


class Call:
    def __init__(self, ctx: JobContext) -> None:
        self.ctx = ctx
        self.demo = demo_call()
        self.sarvam = voice.client()
        self.flow = Flow()
        self.session = build_session()
        self.clips: dict[Line, voice.Clip] = {}
        self.last_said = ""
        self.note: str | None = None
        self.last_activity = time.monotonic()
        self.silence_prompts = 0
        self.action: asyncio.Task | None = None
        self.timers: list[asyncio.Task] = []
        self.watcher: asyncio.Task | None = None
        self.left = False
        self.turns: set[str] = set()  # turns that came through the agent's own hook
        self.checks: set[asyncio.Task] = set()  # turns Prism is reading
        self.disclosed = asyncio.Event()  # set once the opening has played in full

    # --- setup

    async def run(self) -> None:
        await self.render()
        room = self.ctx.room
        room.on("track_published", self.on_track)
        room.on("participant_connected", self.on_participant)
        room.on("participant_disconnected", self.on_participant_left)
        room.on("data_received", self.on_data)
        # Subscribe to nothing by default, so the AI never receives the user's microphone.
        await self.ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_NONE)
        relative = await self.ctx.wait_for_participant(identity=RELATIVE)
        for publication in relative.track_publications.values():
            self.on_track(publication, relative)

        self.session.on("conversation_item_added", self.on_item)
        self.session.on("user_state_changed", self.on_user_state)
        self.session.on("agent_state_changed", self.on_agent_state)
        self.session.on("error", self.on_error)
        await self.session.start(
            agent=Companion(self, companion.instructions(self.demo.user, self.demo.person)),
            room=room,
            room_options=room_io.RoomOptions(
                participant_identity=RELATIVE, close_on_disconnect=False
            ),
            record=False,  # never upload audio, transcripts or traces
        )
        if calls_are_stopped():  # the API refuses these too
            await self.leave()
            return
        self.watcher = asyncio.create_task(self.watch_silence())
        self.action = asyncio.create_task(self.open())

    async def render(self) -> None:
        """Prepare every fixed line first, so a later failure can't leave dead air."""
        started = time.perf_counter()
        texts = lines.companion_lines(self.demo.user)
        opening, *rest = await asyncio.gather(
            voice.opening_clip(self.sarvam, self.demo.user, self.demo.person, self.demo.voice_id),
            *(voice.companion_clip(self.sarvam, text) for text in texts.values()),
        )
        self.clips = {Line.OPENING: opening} | dict(zip(texts, rest, strict=True))
        logger.info("clips ready in %.2f s", time.perf_counter() - started)

    # --- carrying out moves

    def dispatch(self, event: Event) -> bool:
        """Give the event to the state machine and carry out its move. False if ignored."""
        if event is Event.STOP:
            stop_calls()  # first, whatever else is going on
        move = self.flow.handle(event)
        if move is None or self.left:
            return False
        logger.info("%s -> %s", event, move.state)
        if move.state is State.CONNECTED:
            self.session.input.set_audio_enabled(False)  # stop listening at this moment
        for timer in self.timers:
            timer.cancel()
        self.timers.clear()
        if self.action and self.action is not asyncio.current_task():
            self.action.cancel()
        self.action = asyncio.create_task(self.perform(move))
        return True

    async def open(self) -> None:
        await self.publish(CallStatus(State.OPENING))
        await self.play(Line.OPENING)  # can't be talked over or skipped
        self.dispatch(Event.OPENING_DONE)
        self.disclosed.set()

    async def perform(self, move: Move) -> None:
        try:
            await self.session.interrupt(force=True)
            if move.state is State.CHECKING_ME:
                join_by = time.time() + JOIN_SECONDS
                await self.publish(CallStatus(move.state, join_by=join_by))
                self.after(JOIN_SECONDS, Event.I_TIMED_OUT)
                self.timers.append(asyncio.create_task(self.keep_holding()))
            else:
                await self.publish(CallStatus(move.state, move.outcome, self.note))
            if move.state is State.COMPANION:
                self.after(CHAT_LIMIT_SECONDS, Event.TIME_LIMIT)
            if move.line and RELATIVE in self.ctx.room.remote_participants:
                await self.play(move.line)
            if move.state is State.ENDED:
                await self.catch_last_words()
        except (RuntimeError, TimeoutError, api.ServerError) as error:
            logger.warning("move to %s hit %s", move.state, type(error).__name__)
        self.touch()
        if move.state in (State.CONNECTED, State.ENDED):
            await self.leave(hang_up=move.state is State.ENDED)

    async def catch_last_words(self) -> None:
        """Someone may say "don't call me again" over our goodbye, or say it and hang up."""
        if RELATIVE in self.ctx.room.remote_participants:
            deadline = time.monotonic() + LAST_WORDS_SECONDS
            while self.session.user_state == "speaking" and time.monotonic() < deadline:
                await asyncio.sleep(0.1)
            await asyncio.sleep(0.5)  # the transcript follows the end of speech
        else:
            # With no more audio coming, Saaras needs silence to end the turn. LiveKit adds it only
            # once the input is off.
            self.session.input.set_audio_enabled(False)
            said = await self.session.commit_user_turn(
                transcript_timeout=2, stt_flush_duration=1.0, skip_reply=True
            )
            self.check(said)
        if self.checks:
            await asyncio.wait(self.checks, timeout=2)

    async def play(self, line: Line) -> None:
        clip = self.clips[line]
        frames = audio_frames_from_file(str(clip.path), sample_rate=SAMPLE_RATE)
        speech = self.session.say(
            clip.text, audio=frames, allow_interruptions=line in INTERRUPTIBLE
        )
        await asyncio.wait_for(speech.wait_for_playout(), timeout=25)

    async def publish(self, status: CallStatus) -> None:
        await self.ctx.api.room.update_room_metadata(
            api.UpdateRoomMetadataRequest(room=self.ctx.room.name, metadata=status.dump())
        )

    async def leave(self, *, hang_up: bool = True) -> None:
        """The AI goes. When connecting two people, their call carries on without it."""
        if self.left:
            return
        self.left = True
        if self.watcher:
            self.watcher.cancel()
        try:
            await self.session.aclose()
            if hang_up and RELATIVE in self.ctx.room.remote_participants:
                await self.ctx.api.room.remove_participant(
                    api.RoomParticipantIdentity(room=self.ctx.room.name, identity=RELATIVE)
                )
        except api.ServerError as error:
            logger.warning("hang up hit %s", type(error).__name__)
        finally:
            self.ctx.shutdown(reason="AI left the call")

    # --- timers

    def after(self, seconds: float, event: Event) -> None:
        async def wait() -> None:
            await asyncio.sleep(seconds)
            self.timers.remove(asyncio.current_task())
            self.dispatch(event)

        self.timers.append(asyncio.create_task(wait()))

    async def keep_holding(self) -> None:
        await asyncio.sleep(STILL_HOLDING_AFTER)
        await self.play(Line.STILL_HOLDING)

    def touch(self) -> None:
        self.last_activity = time.monotonic()

    async def watch_silence(self) -> None:
        """Ask if they are still there, then hang up. Never leave the line open in silence."""
        while True:
            await asyncio.sleep(0.5)
            talking = self.session.user_state == "speaking" or self.session.agent_state in (
                "speaking",
                "thinking",
            )
            if talking or self.flow.state not in LISTENING:
                self.touch()
            elif time.monotonic() - self.last_activity >= SILENCE_SECONDS:
                self.touch()
                if self.silence_prompts >= MAX_SILENCE_PROMPTS:
                    self.dispatch(Event.NO_ANSWER)
                else:
                    self.silence_prompts += 1
                    try:
                        await self.play(Line.STILL_THERE)
                    except (RuntimeError, TimeoutError) as error:
                        logger.warning("silence prompt hit %s", type(error).__name__)

    # --- what happens around us

    def check(self, said: str, *, over_line: bool = False) -> asyncio.Task[bool]:
        """Start reading a turn, and keep track of it so that we never leave halfway."""
        task = asyncio.create_task(self.heard(said, over_line=over_line))
        self.checks.add(task)
        task.add_done_callback(self.checks.discard)
        return task

    async def heard(self, said: str, *, over_line: bool = False) -> bool:
        """Work out what a turn means. True if the chat model should stay quiet."""
        if not said.strip():
            return True
        # "Hello?" said over the opening isn't an answer to its question.
        safety_only = over_line and not self.disclosed.is_set()
        await self.disclosed.wait()  # nothing cuts the AI disclosure short
        state = self.flow.state
        started = time.perf_counter()
        event = await prism.understand(self.sarvam, state, said, self.last_said)
        logger.info("Prism %.2f s in %s: %s", time.perf_counter() - started, state, event)
        if safety_only or self.flow.state is not state:
            # Not an answer, or the call moved on while Prism was reading. Only safety matters.
            if event in (Event.STOP, Event.EMERGENCY):
                self.dispatch(event)
            return True
        if state is State.WRAP_UP and event is None:
            self.note = said.strip()[:200]
            event = Event.GAVE_TIME
        if event and self.dispatch(event):
            return True
        return state is not State.COMPANION

    def on_item(self, event) -> None:
        item = event.item
        role = getattr(item, "role", None)
        if role == "assistant":
            self.last_said = item.text_content or ""
        elif role == "user" and item.id not in self.turns:
            # Spoken over a line that can't be interrupted, so it skipped the agent's hook.
            self.check(item.text_content or "", over_line=True)
        metrics = getattr(item, "metrics", None) or {}
        if "e2e_latency" in metrics:
            logger.info(
                "reply %.2f s (first word %.2f, first audio %.2f)",
                metrics["e2e_latency"],
                metrics.get("llm_node_ttft", 0),
                metrics.get("tts_node_ttfb", 0),
            )

    def on_user_state(self, event) -> None:
        self.touch()
        if event.new_state == "speaking":
            self.silence_prompts = 0

    def on_agent_state(self, _event) -> None:
        self.touch()

    def on_error(self, event) -> None:
        logger.warning("%s error", type(event.source).__name__)
        if not getattr(event.error, "recoverable", False):
            self.dispatch(Event.SERVICE_ERROR)

    def on_track(self, publication, participant) -> None:
        if participant.identity == RELATIVE:
            publication.set_subscribed(True)

    def on_participant(self, participant: rtc.RemoteParticipant) -> None:
        if participant.identity == HOST:
            self.dispatch(Event.I_JOINED)

    def on_participant_left(self, participant: rtc.RemoteParticipant) -> None:
        if participant.identity == RELATIVE:
            self.dispatch(Event.HUNG_UP)

    def on_data(self, packet: rtc.DataPacket) -> None:
        # Browsers can't publish data, so only our API can send this.
        if packet.participant is None and packet.topic == ANSWER_TOPIC and packet.data == DECLINE:
            self.dispatch(Event.I_DECLINED)


@server.rtc_session(agent_name=agent_name())
async def call(ctx: JobContext) -> None:
    protect_logs()
    await Call(ctx).run()
