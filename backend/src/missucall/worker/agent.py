"""The voice worker. It carries out the moves that core/flow.py decides."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import datetime
from functools import partial
from uuid import UUID
from zoneinfo import ZoneInfo

import aiohttp
from livekit import api, rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    AutoSubscribe,
    JobContext,
    StopResponse,
    room_io,
    stt,
)
from livekit.agents.utils.audio import audio_frames_from_file
from livekit.plugins import sarvam

from .. import faults, notify, store
from ..config import agent_name
from ..core import age, companion, interpreter, limits, lines
from ..core.flow import Event, Flow, Line, Move, Outcome, State
from ..core.language import Language, code, in_language, live_code
from ..core.rules import Person, may_leave_message, why_not_call
from ..logs import protect_logs
from ..rooms import (
    ANSWER_TOPIC,
    DECLINE,
    HOST,
    NO_TRANSLATION,
    RELATIVE,
    CallStatus,
    call_id,
)
from ..sarvam import prism, recap, voice
from ..store import StoreError
from ..stores import direct
from .clips import Clips, NoClip
from .interpreter import Interpreter, Side

logger = logging.getLogger("missucall.worker")

JOIN_SECONDS = 25
STILL_HOLDING_AFTER = 13
CHAT_LIMIT_SECONDS = 10 * 60
VISITOR_CHAT_LIMIT_SECONDS = limits.CHAT_MINUTES * 60
MAX_SILENCE_PROMPTS = 2
AFTER_LINE_SECONDS = 0.3  # gap before answering something said over a fixed line
OVERLAPPED_ANSWER_SECONDS = 1.0  # a "हाँ" this close to the end of our question answers it
LAST_WORDS_SECONDS = 8  # how long our goodbye waits for them to finish a sentence
LAST_SENTENCE_SECONDS = 1.5  # for the end of what they said as they hung up
SAVE_TRIES = 5
PUBLISH_SECONDS = 1.5  # speech waits for this, so a slow answer is given up on
PUBLISH_TRIES = 2
SAMPLE_RATE = 24000
# People switch to Hindi on a Bengali call. Without these, Saaras heard "don't phone" as nonsense.
LISTEN_FOR = {
    Language.BENGALI: [
        "फ़ोन मत करना",
        "फ़ोन मत करो",
        "फ़ोन मत कीजिए",
        "मत किया करो",
        "दोबारा मत करना",
        "बंद करो",
    ],
}

# States where we are waiting for the relative to speak.
LISTENING = {State.CHECKING_THEM, State.COMPANION, State.SHARING, State.WRAP_UP}
# States whose words go into the recap.
CHATTING = {State.COMPANION, State.SHARING}
# Questions they may answer early. Every other fixed line plays to the end.
INTERRUPTIBLE = {
    Line.ASK_AGAIN,
    Line.WHO_I_AM,
    Line.ASK_TIME,
    Line.STILL_THERE,
    Line.ASK_SHARE,
    Line.ASK_SHARE_AGAIN,
}

# No call starts without these: the disclosure, and the lines for a stop, an emergency, a fault and a
# goodbye. Each one more makes them wait longer after they answer.
SPOKEN_FIRST = (
    Line.OPENING,
    Line.STOP_CONFIRMED,
    Line.EMERGENCY,
    Line.TECHNICAL,
    Line.GOODBYE,
)
# Made next, in the six seconds or so that the opening plays. Then all the others.
SPOKEN_NEXT = (
    Line.HOLD,
    Line.ASK_AGAIN,
    Line.WHO_I_AM,
    Line.ASK_TIME,
    Line.WRONG_PERSON,
    Line.ANOTHER_TIME,
    Line.HANDOVER,
    Line.STILL_HOLDING,
    Line.COMPANION_INTRO,
)

server = AgentServer()


def build_session(
    language: Language, waits: age.Waits = age.USUAL_WAITS, pace: float = age.USUAL_PACE
) -> AgentSession:
    return AgentSession(
        stt=sarvam.STTRealtime(
            model="saaras:v4",
            language=live_code(language),
            mode="codemix",  # keeps the English words people mix in
            stream_type="fast",
            vad_min_silence_ms=waits.end_of_turn_ms,
            keyterms=LISTEN_FOR.get(language),
        ),
        # Reasoning off: with it on, the first word can take seconds.
        llm=sarvam.LLM(model="sarvam-105b", reasoning_effort="none", max_tokens=200),
        tts=sarvam.TTS(
            model=voice.COMPANION_MODEL,
            target_language_code=code(language),
            speaker=voice.COMPANION_VOICE[language],
            pace=pace,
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
        said = new_message.text_content or ""
        self._call.turns.append(said)
        quiet = await self._call.check(said)
        if self._call.took_back:
            # LiveKit copied the instructions before the check, and may have begun a reply with
            # them. A changed copy makes it start again, without what the user kept.
            turn_ctx.items = self.chat_ctx.copy().items
        if quiet:
            # LiveKit forgets a turn that gets no reply. Keep it, so she never asks about it again.
            self._call.turns.remove(said)
            history = self.chat_ctx.copy()
            history.items.append(new_message)
            await self.update_chat_ctx(history)
            raise StopResponse()

    async def stt_node(self, audio, model_settings):
        """Leave out "हाँ" and "अच्छा" said while she talks, so that she carries on."""
        async for event in Agent.default.stt_node(self, audio, model_settings):
            if isinstance(event, stt.SpeechEvent) and await self._call.is_only_listening(event):
                continue
            yield event


class Call:
    ended_well = notify.Kind.CHATTED  # what the user is told after a chat

    def __init__(
        self,
        ctx: JobContext,
        record: store.Call,
        memories: list,
        kept: list[store.Allowed],
        person: Person | None = None,
    ) -> None:
        self.ctx = ctx
        self.record = record
        # Who is on the line. The user may know them by another name: that is `record.person`.
        self.person, self.user = person or record.person, record.user
        self.language = Language(self.person.language)
        self.user_name = in_language(self.user.name, self.language)
        self.memories = memories  # from earlier calls, never anything private
        self.kept = kept  # what the user kept and lets the AI bring up
        self.took_back = False  # they may not know the user, so none of it is for them
        self.companion: Companion | None = None
        self.mood_wanted = self.person.mood_allowed
        self.mood_told = self.person.mood_told_at is not None
        self.talk: list[recap.Turn] = []  # the companion chat, kept only until the recap is written
        self.saves: set[asyncio.Task] = set()
        self.sarvam = voice.client()
        self.translates = interpreter.wanted(self.person, self.user.language)
        self.flow = Flow(may_chat=self.person.may_chat, translate=self.translates)
        self.interpreter: Interpreter | None = None  # in place of the session, once they talk
        self.interpreter_lines: list[tuple[str, Line]] = []  # who hears it, and which
        self.interpreter_clips: dict[Line, dict[str, voice.Clip]] = {}  # by who hears it
        self.waits = age.waits(self.person.wait_longer)
        self.pace = age.pace(self.person.speak_slower)
        self.session = build_session(self.language, self.waits, self.pace)
        self.clips = Clips({})
        self.last_said = ""
        self.note: str | None = None
        self.last_activity = time.monotonic()
        self.silence_prompts = 0
        self.action: asyncio.Task | None = None
        self.timers: list[asyncio.Task] = []
        self.watcher: asyncio.Task | None = None
        self.left = False
        self.turns: list[str] = []  # turns that came through the agent's own hook
        self.owed: asyncio.Task | None = None  # a reply waiting for them to finish
        self.listening_sound = ("", 0.0)  # the last one, and when
        self.checks: set[asyncio.Task] = set()  # turns Prism is reading
        self.disclosed = asyncio.Event()  # set once the opening has played in full

    # --- setup

    async def run(self) -> None:
        try:
            await self.prepare_lines()
        except NoClip:
            await self.give_up()
            return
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
        self.companion = Companion(self, self.instructions())
        await self.session.start(
            agent=self.companion,
            room=room,
            room_options=room_io.RoomOptions(
                participant_identity=RELATIVE, close_on_disconnect=False
            ),
            record=False,  # never upload audio, transcripts or traces
        )
        self.watcher = asyncio.create_task(self.watch_silence())
        self.action = asyncio.create_task(self.open())

    def instructions(self) -> str:
        return companion.instructions(
            self.user_name,
            self.person.name,
            self.language,
            self.memories,
            self.local_time(),
            self.person.relation,
            self.person.age_group,
            () if self.took_back else [one.text for one in self.kept],
        )

    async def take_back(self, said: str) -> None:
        """Someone who doesn't know the user mustn't hear what the user kept. In tests the prompt
        alone let it out twice in nine chats, so it is taken away, for the rest of the call."""
        if not self.kept or self.took_back:
            return
        if await prism.knows_user(self.sarvam, said, self.last_said, self.user_name, self.language):
            return
        self.took_back = True
        await self.companion.update_instructions(self.instructions())

    def lines_to_speak(self) -> Clips:
        """Every fixed line of this call, in the order they are likely to be needed."""
        texts = lines.companion_lines(
            self.user_name,
            self.language,
            tell_mood=self.mood_wanted and not self.mood_told,
            returning=bool(self.memories),
        )
        makers = {
            Line.OPENING: partial(
                voice.opening_clip,
                self.sarvam,
                self.user_name,
                self.person.name,
                self.user.voices,
                self.person.opening_style,
                self.language,
                self.pace,
            )
        }
        order = [*SPOKEN_FIRST[1:], *SPOKEN_NEXT, *texts]
        for line in dict.fromkeys(order):
            makers[line] = partial(
                voice.companion_clip, self.sarvam, texts[line], self.language, self.pace
            )
        if self.translates:
            theirs = Language(self.user.language)
            to_them, to_me = lines.interpreter_lines(self.user_name, self.language, theirs)
            for who, said, language, pace in (
                (RELATIVE, to_them, self.language, self.pace),
                (HOST, to_me, theirs, age.USUAL_PACE),
            ):
                for line, text in said.items():
                    makers[who, line] = partial(
                        voice.companion_clip, self.sarvam, text, language, pace
                    )
                    self.interpreter_lines.append((who, line))
        return Clips(makers)

    async def prepare_lines(self) -> None:
        """No call starts without the disclosure and the lines for a stop, an emergency or a fault.
        The rest are made while the opening plays. Raises NoClip."""
        self.clips = self.lines_to_speak()
        started = time.perf_counter()

        def log(which: str) -> None:
            seconds = time.perf_counter() - started
            made = (len(self.clips.ready), self.clips.new)
            logger.info("%s lines ready in %.2f s: %d, of which %d new", which, seconds, *made)

        await self.clips.prepare(SPOKEN_FIRST)
        log("first")
        self.clips.prepare_rest().add_done_callback(lambda rest: rest.cancelled() or log("all"))

    async def give_up(self) -> None:
        """The call can't start. Say so on both screens, instead of leaving them waiting."""
        logger.error("no call without its first lines")
        self.left = True
        self.flow.handle(Event.SERVICE_ERROR)
        await self.publish(CallStatus(self.flow.state, self.flow.outcome))
        room = self.ctx.job.room.name
        leaving = api.RoomParticipantIdentity(room=room, identity=RELATIVE)
        try:
            await self.ctx.api.room.remove_participant(leaving)
        except (aiohttp.ClientError, api.ServerError) as error:  # they may have gone already
            logger.warning("hang up hit %s", type(error).__name__)
        self.ctx.shutdown(reason="the call could not start")

    # --- carrying out moves

    def dispatch(self, event: Event) -> bool:
        """Give the event to the state machine and carry out its move. False if ignored."""
        if event is Event.STOP:
            # First, whatever else is going on.
            self.save(lambda: store.stop_calls(self.person.id))
        move = self.flow.handle(event)
        if move is None or self.left:
            return False
        logger.info("%s -> %s", event, move.state)
        if event is Event.EMERGENCY:
            self.tell(notify.Kind.EMERGENCY)  # now, not once the call is over
        if move.state in (State.CONNECTED, State.HELP, State.TRANSLATING) and not self.interpreter:
            self.session.input.set_audio_enabled(False)  # stop listening at this moment
        for timer in self.timers:
            timer.cancel()
        self.timers.clear()
        self.cancel_owed_reply()
        if self.action and self.action is not asyncio.current_task():
            self.action.cancel()
        self.action = asyncio.create_task(self.perform(move))
        return True

    async def open(self) -> None:
        await self.publish(CallStatus(State.OPENING))
        try:
            await self.play(Line.OPENING)  # can't be talked over or skipped
        except (RuntimeError, TimeoutError) as error:
            # Nobody may be asked anything before the disclosure, so say sorry and hang up.
            logger.warning("the opening hit %s", type(error).__name__)
            self.dispatch(Event.SERVICE_ERROR)
        else:
            self.dispatch(Event.OPENING_DONE)
        self.disclosed.set()

    async def perform(self, move: Move) -> None:
        if move.state is State.TRANSLATING or self.interpreter:
            await self.perform_translating(move)
            return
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
                visiting = self.user.is_visitor
                limit = VISITOR_CHAT_LIMIT_SECONDS if visiting else CHAT_LIMIT_SECONDS
                self.after(limit, Event.TIME_LIMIT)
            if move.line and RELATIVE in self.ctx.room.remote_participants:
                try:
                    await self.play(move.line)
                except NoClip:
                    if await self.go_on_without(move):
                        return
                if move.line is Line.COMPANION_INTRO:
                    self.introduced()
            if move.state is State.ENDED:
                await self.catch_last_words()
        except (RuntimeError, TimeoutError, api.ServerError) as error:
            logger.warning("move to %s hit %s", move.state, type(error).__name__)
        self.touch()
        here = RELATIVE in self.ctx.room.remote_participants
        if move.outcome is Outcome.EMERGENCY and here and self.dispatch(Event.TOLD_112):
            return  # The AI goes, but the line stays open for the user
        if move.state in (State.CONNECTED, State.HELP, State.ENDED):
            await self.leave(hang_up=move.state is State.ENDED)

    async def go_on_without(self, move: Move) -> bool:
        """Sarvam couldn't speak this line, even when asked again. True if the call ends now."""
        if move.state is State.ENDED:
            await self.play(Line.GOODBYE)
        elif move.state is not State.CONNECTED:
            # An unanswered silence, or a chat without its introduction, is worse than an apology.
            self.dispatch(Event.SERVICE_ERROR)
            return True
        elif Line.HANDOVER in self.clips.ready:
            await self.play(Line.HANDOVER)
        return False

    async def perform_translating(self, move: Move) -> None:
        """Moves from the moment the user joins, when the interpreter stays."""
        try:
            await self.publish(CallStatus(move.state, move.outcome))
            if move.state is State.TRANSLATING:
                await self.start_translating()
                minutes = limits.CHAT_MINUTES if self.user.is_visitor else interpreter.MINUTES
                self.after(minutes * 60, Event.TIME_LIMIT)
                await self.interpreter.say(self.interpreter_clips[Line.TRANSLATING])
                if self.flow.state is State.TRANSLATING:  # they may have stopped it meanwhile
                    self.interpreter.begin()
            elif move.line:
                here = self.ctx.room.remote_participants
                clips = self.interpreter_clips.get(move.line, {})
                await self.interpreter.say({who: clips[who] for who in clips if who in here})
        except (RuntimeError, TimeoutError, rtc.participant.PublishTrackError) as error:
            logger.warning("translating, %s hit %s", move.state, type(error).__name__)
            if move.state is State.TRANSLATING:
                self.dispatch(Event.SERVICE_ERROR)
        if move.state is State.ENDED:
            await asyncio.sleep(LAST_SENTENCE_SECONDS)
        if move.state is not State.TRANSLATING:
            if self.checks:
                await asyncio.wait(self.checks, timeout=2)
            await self.leave(hang_up=move.state is State.ENDED)

    async def start_translating(self) -> None:
        # All of them first: a stop or an emergency can come at any moment. Without them, the two
        # are simply connected.
        for who, line in self.interpreter_lines:
            self.interpreter_clips.setdefault(line, {})[who] = await self.clips.get((who, line))
        them = Side(RELATIVE, self.language, False, self.pace, self.waits.end_of_turn_ms)
        me = Side(HOST, Language(self.user.language), True)
        self.interpreter = Interpreter(
            self.ctx.room,
            self.sarvam,
            (them, me),
            self.person.relation,
            self.said_while_translating,
            lambda: self.dispatch(Event.SERVICE_ERROR),
            self.interpreter_clips[Line.SAY_AGAIN],
        )
        # `dispatch` already switched off the companion's hearing, so nothing they say can reach it
        # or the recap. Closing it takes 2 seconds, and they shouldn't have to wait for that.
        self.session.interrupt(force=True)
        self.closing = asyncio.create_task(self.session.aclose())
        await self.interpreter.start()

    def said_while_translating(self, side: Side, said: str) -> None:
        """A stop request or an emergency still counts. Nothing else is looked at or kept."""

        async def check() -> bool:
            if side.identity != RELATIVE:
                return True
            reading = await prism.understand(
                self.sarvam, State.TRANSLATING, said, "", self.language
            )
            self.keep_stop(reading)
            if reading.event in (Event.STOP, Event.EMERGENCY):
                self.dispatch(reading.event)
            return True

        task = asyncio.create_task(check())
        self.checks.add(task)
        task.add_done_callback(self.checks.discard)

    def introduced(self) -> None:
        """The introduction has played in full."""
        if self.mood_wanted and not self.mood_told:
            self.mood_told = True
            self.save(lambda: store.told_about_mood(self.person.id))
        # Unless they are already talking, begin with something they told her before.
        waiting = self.owed or self.checks or self.session.user_state == "speaking"
        if self.memories and not waiting:
            self.session.generate_reply(instructions=companion.recall(self.language))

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
        clip = await self.clips.get(line)
        frames = audio_frames_from_file(str(clip.path), sample_rate=SAMPLE_RATE)
        speech = self.session.say(
            clip.text, audio=frames, allow_interruptions=line in INTERRUPTIBLE
        )
        await asyncio.wait_for(speech.wait_for_playout(), timeout=25)

    async def publish(self, status: CallStatus) -> None:
        """Tell the user's page. Never raises: the person on the line comes first."""
        room = self.ctx.job.room.name  # ctx.room has no name until the AI has joined
        wanted = api.UpdateRoomMetadataRequest(room=room, metadata=status.dump())
        for attempt in range(PUBLISH_TRIES):
            try:
                update = self.ctx.api.room.update_room_metadata(wanted)
                await asyncio.wait_for(update, timeout=PUBLISH_SECONDS)
                return
            except (TimeoutError, aiohttp.ClientError, api.ServerError) as error:
                name = type(error).__name__
                logger.warning("status %s, attempt %d hit %s", status.state, attempt + 1, name)

    async def leave(self, *, hang_up: bool = True) -> None:
        """The AI goes. When connecting two people, their call carries on without it."""
        if self.left:
            return
        self.left = True
        if self.watcher:
            self.watcher.cancel()
        self.cancel_owed_reply()
        try:
            if self.interpreter:
                await self.interpreter.aclose()
                await asyncio.wait({self.closing}, timeout=1)  # it hears nothing by now
            else:
                await self.session.aclose()
            if hang_up and RELATIVE in self.ctx.room.remote_participants:
                await self.ctx.api.room.remove_participant(
                    api.RoomParticipantIdentity(room=self.ctx.room.name, identity=RELATIVE)
                )
        except api.ServerError as error:
            logger.warning("hang up hit %s", type(error).__name__)
        finally:
            self.ctx.shutdown(reason="AI left the call")

    # --- the database

    def local_time(self) -> datetime:
        return datetime.now(ZoneInfo(self.person.timezone))

    def tell(self, kind: notify.Kind) -> asyncio.Task[bool]:
        """A notification for the user, in the background. The worker waits for it at the end."""
        note = notify.Note(kind, self.record.person, str(self.record.id))
        task = asyncio.create_task(notify.tell(self.record.user, note))
        self.saves.add(task)
        task.add_done_callback(self.saves.discard)
        return task

    def count(self, fault: faults.Fault) -> None:
        """In the background: writing the recap can't wait for it."""
        task = asyncio.create_task(faults.note(fault))
        self.saves.add(task)
        task.add_done_callback(self.saves.discard)

    def save(self, write: Callable[[], Awaitable[None]]) -> asyncio.Task[bool]:
        """Save in the background, trying again if the database doesn't answer."""

        async def attempts() -> bool:
            for attempt in range(SAVE_TRIES):
                try:
                    await write()
                    return True
                except StoreError as error:
                    logger.warning("save failed, attempt %d (%s)", attempt + 1, error)
                    await asyncio.sleep(2**attempt / 2)
            logger.error("gave up on a save")
            await faults.note(faults.Fault.SAVE)
            return False

        task = asyncio.create_task(attempts())
        self.saves.add(task)
        task.add_done_callback(self.saves.discard)
        return task

    async def finish(self) -> None:
        """After the AI has left the call: save how it went, then write the recap."""
        outcome = self.flow.outcome or Outcome.FAILED
        worth_a_recap = outcome in (Outcome.COMPANION, Outcome.CONNECTED, Outcome.FAILED)
        chatted = worth_a_recap and any(turn.by_person for turn in self.talk)
        values: dict = {"recap": "writing" if chatted else "none"}
        if self.note:
            values["better_time"] = self.note
        await self.save(lambda: store.finish_call(self.record.id, outcome, **values))
        if outcome is Outcome.FAILED:
            self.count(faults.Fault.CALL)
        if outcome is Outcome.CONNECTED:
            self.save(lambda: store.they_talked(self.person.id))
        if self.note:
            when = await recap.when_to_call(
                self.sarvam, self.note, self.local_time(), self.language
            )
            if when:
                suggested = when.isoformat()
                self.save(
                    lambda: store.finish_call(self.record.id, outcome, suggested_at=suggested)
                )
        await self.note_what_was_told()
        if chatted:
            await self.write_recap()
        self.talk.clear()
        if self.saves:
            await asyncio.wait(self.saves)
        # Last, so that what they open is already there.
        if outcome is Outcome.COMPANION and chatted:
            await self.tell(self.ended_well)
        elif outcome is Outcome.BUSY and self.note:
            await self.tell(notify.Kind.ASKED)

    async def note_what_was_told(self) -> None:
        """So that a later call doesn't tell it again."""
        said = [turn.text for turn in self.talk if not turn.by_person]
        if not self.kept or not said:
            return
        notes = [one.text for one in self.kept]
        found = await prism.which_were_told(self.sarvam, notes, said)
        if ids := [self.kept[at].id for at in found]:
            self.save(lambda: store.told(self.person.id, ids))

    def shown(self, found: recap.Recap) -> recap.Recap:
        """What of a recap the user gets."""
        return found

    async def write_recap(self) -> None:
        if self.flow.keep_all:
            found = recap.Recap()  # not even a mood: they were promised nothing would be passed on
        else:
            talk = recap.Talk(
                user=self.user_name,
                person=self.record.person.name,
                turns=self.talk,
                now=self.local_time(),
                language=self.language,
                known=[
                    *(memory.text for memory in self.memories),
                    *(one.text for one in self.kept),
                ],
                mood=self.mood_wanted and self.mood_told,
                rang=self.ended_well is notify.Kind.RANG,
            )
            try:
                found = self.shown(await recap.write(self.sarvam, talk))
            except recap.RecapError:
                self.save(lambda: store.recap_failed(self.record.id))
                self.count(faults.Fault.RECAP)
                return
        # Two saves, so that trying one again can't store the notes twice.
        if await self.save(lambda: store.save_notes(self.record, found)):
            self.save(lambda: store.save_recap(self.record, found))
        else:
            self.save(lambda: store.recap_failed(self.record.id))

    # --- timers

    def after(self, seconds: float, event: Event) -> None:
        async def wait() -> None:
            await asyncio.sleep(seconds)
            self.timers.remove(asyncio.current_task())
            self.dispatch(event)

        self.timers.append(asyncio.create_task(wait()))

    async def keep_holding(self) -> None:
        await asyncio.sleep(STILL_HOLDING_AFTER)
        try:
            await self.play(Line.STILL_HOLDING)
        except (RuntimeError, TimeoutError) as error:
            logger.warning("the wait hit %s", type(error).__name__)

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
            elif time.monotonic() - self.last_activity >= self.waits.silence:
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
        self.cancel_owed_reply()  # they went on, so one reply will cover it all
        # "Hello?" said over the opening isn't an answer to its question.
        safety_only = over_line and not self.disclosed.is_set()
        await self.disclosed.wait()  # nothing cuts the AI disclosure short
        state = self.flow.state
        started = time.perf_counter()
        if state in CHATTING:
            self.talk.append(recap.Turn(True, said.strip()))
        reading, _ = await asyncio.gather(
            prism.understand(self.sarvam, state, said, self.last_said, self.language),
            self.take_back(said),
        )
        event, unfinished, refuses_mood, _ = reading
        logger.info("Prism %.2f s in %s: %s", time.perf_counter() - started, state, event)
        self.keep_stop(reading)
        if refuses_mood and self.mood_wanted:
            self.mood_wanted = False
            self.save(lambda: store.refuse_mood(self.person.id))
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
        if state is not State.COMPANION:
            return True
        if over_line:
            self.owe_reply(AFTER_LINE_SECONDS)
        elif unfinished or self.session.user_state == "speaking":
            self.owe_reply(self.waits.mid_sentence)
            return True
        return False

    def keep_stop(self, reading: prism.Reading) -> None:
        """ "Stop calling me" in the same breath as an emergency. Only the emergency decides what the
        AI does next, but no later call may come from us."""
        if reading.stops and reading.event is Event.EMERGENCY:
            self.save(lambda: store.stop_calls(self.person.id))

    def owe_reply(self, quiet_for: float) -> None:
        """Answer once nobody has spoken for a moment, unless another turn arrives first."""

        async def wait() -> None:
            quiet_since = time.monotonic()
            while time.monotonic() - quiet_since < quiet_for:
                await asyncio.sleep(0.05)
                if "speaking" in (self.session.user_state, self.session.agent_state):
                    quiet_since = time.monotonic()
            self.owed = None
            if self.flow.state is State.COMPANION and not self.left:
                self.session.generate_reply()

        self.cancel_owed_reply()
        self.owed = asyncio.create_task(wait())

    def cancel_owed_reply(self) -> None:
        if self.owed:
            self.owed.cancel()
            self.owed = None

    async def is_only_listening(self, event: stt.SpeechEvent) -> bool:
        """Whether these words, said while the companion talks, are just "हाँ" or "अच्छा"."""
        words = (
            stt.SpeechEventType.INTERIM_TRANSCRIPT,
            stt.SpeechEventType.PREFLIGHT_TRANSCRIPT,
            stt.SpeechEventType.FINAL_TRANSCRIPT,
        )
        if event.type not in words or not event.alternatives:
            return False
        said = event.alternatives[0].text.strip()
        speech = self.session.current_speech
        talking = self.session.agent_state == "speaking" and speech and speech.allow_interruptions
        if not said or not talking or self.flow.state is not State.COMPANION:
            return False
        if not await prism.is_only_listening(self.sarvam, said, self.language):
            return False
        if event.type == stt.SpeechEventType.FINAL_TRANSCRIPT:
            logger.info("listening sound, carrying on")
            self.listening_sound = (said, time.monotonic())
            if self.session.agent_state != "speaking":  # she finished while Prism was reading
                self.answer_overlap()
        return True

    def answer_overlap(self) -> None:
        said, when = self.listening_sound
        self.listening_sound = ("", 0.0)
        recent = time.monotonic() - when < OVERLAPPED_ANSWER_SECONDS
        if said and recent and self.flow.state is State.COMPANION and not self.left:
            self.turns.append(said)
            self.talk.append(recap.Turn(True, said))
            self.session.generate_reply(user_input=said)

    def on_item(self, event) -> None:
        item = event.item
        role = getattr(item, "role", None)
        if role == "assistant":
            self.last_said = item.text_content or ""
            if self.flow.state in CHATTING and self.last_said:
                self.talk.append(recap.Turn(False, self.last_said))
        elif role == "user":
            said = item.text_content or ""
            if said in self.turns:  # already read. LiveKit may give the message a new ID
                self.turns.remove(said)
            else:
                # Spoken over a line that can't be interrupted, so it skipped the agent's hook.
                self.check(said, over_line=True)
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

    def on_agent_state(self, event) -> None:
        self.touch()
        if event.old_state == "speaking" and self.session.user_state != "speaking":
            self.answer_overlap()

    def on_error(self, event) -> None:
        if self.interpreter:
            return  # the session is closing, and the interpreter reports its own trouble
        logger.warning("%s error", type(event.source).__name__)
        if not getattr(event.error, "recoverable", False):
            self.dispatch(Event.SERVICE_ERROR)

    def on_track(self, publication, participant) -> None:
        # The user's microphone is heard only to translate it, and only once both were told.
        if participant.identity == RELATIVE or (participant.identity == HOST and self.interpreter):
            publication.set_subscribed(True)

    def on_participant(self, participant: rtc.RemoteParticipant) -> None:
        if participant.identity == HOST:
            self.dispatch(Event.I_JOINED)

    def on_participant_left(self, participant: rtc.RemoteParticipant) -> None:
        if participant.identity == RELATIVE:
            self.dispatch(Event.HUNG_UP)
        elif participant.identity == HOST:
            self.dispatch(Event.I_LEFT)

    def on_data(self, packet: rtc.DataPacket) -> None:
        # Browsers can't publish data, so only our API can send this.
        if packet.participant is None and packet.topic == ANSWER_TOPIC:
            if packet.data == DECLINE:
                self.dispatch(Event.I_DECLINED)
            elif packet.data == NO_TRANSLATION:
                self.dispatch(Event.NO_TRANSLATION)


running: dict[str, Call] = {}  # by job ID


async def after_call(ctx: JobContext) -> None:
    """LiveKit allows five minutes here, long after the people have gone."""
    call = running.pop(ctx.job.id, None)
    await ctx.room.disconnect()  # the AI is out of the room before any of this work
    if call:
        call.clips.stop()
        if opening := call.clips.ready.get(Line.OPENING):
            voice.drop(opening)
        await call.finish()


async def message_call(ctx: JobContext, record: store.Call) -> Call | None:
    """For someone who rang another account and got no answer. None if it may not go ahead."""
    from .message import MessageCall, on_the_line

    try:
        rang = await direct.for_message(record.id)
    except StoreError as error:
        logger.error("no message without the database (%s)", error)
        return None
    if rang is None or not may_leave_message(record.person, datetime.now().astimezone()):
        return None
    person = on_the_line(rang.caller.user, rang.caller.person, record.person)
    return MessageCall(ctx, record, person)


@server.rtc_session(agent_name=agent_name(), on_session_end=after_call)
async def call(ctx: JobContext) -> None:
    protect_logs()
    try:
        record = await store.find_call(UUID(call_id(ctx.job.room.name)))
        memories, kept = [], []
        if record:
            memories, kept = await asyncio.gather(
                store.remembered(record.person.id), store.for_jumbo(record.person.id)
            )
    except StoreError as error:
        logger.error("no call without the database (%s)", error)
        record = None
    if record and record.kind == "direct":
        made = await message_call(ctx, record)
    elif record and not why_not_call(record.person, datetime.now().astimezone()):
        made = Call(ctx, record, memories, kept)
    else:
        made = None
    # The API refuses these too, but a stop can arrive after the link was opened.
    if made is None:
        await ctx.api.room.delete_room(api.DeleteRoomRequest(room=ctx.job.room.name))
        ctx.shutdown(reason="this call is not allowed")
        return
    running[ctx.job.id] = made
    await running[ctx.job.id].run()
