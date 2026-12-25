"""Hears two people and says to each what the other said, in their language.

It replaces the companion's session once the two are talking. Each person gets a track of their
own, and LiveKit lets nobody else hear it. Nothing said is kept or logged.
"""

import asyncio
import json
import logging
import time
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from livekit import rtc
from livekit.agents import APIError, stt
from livekit.agents.utils.audio import audio_frames_from_file
from livekit.plugins import sarvam as models
from sarvamai import AsyncSarvamAI

from ..core import interpreter
from ..core.age import USUAL_PACE
from ..core.language import Language, code, live_code
from ..rooms import CAPTION_TOPIC
from ..sarvam import translate, voice

logger = logging.getLogger("missucall.interpreter")

SAMPLE_RATE = 24000
LISTEN_RATE = 16000
MAX_FAILURES = 3  # in a row, before the two are told that they are on their own
PLAY_SECONDS = 25
CLOSE_SECONDS = 1  # Sarvam can take 10 to confirm the end of a connection


@dataclass
class Side:
    """One of the two people."""

    identity: str
    language: Language
    is_user: bool
    pace: float = USUAL_PACE
    end_of_turn_ms: int = interpreter.END_OF_TURN_MS
    source: rtc.AudioSource = field(init=False)
    stt: models.STTRealtime = field(init=False)
    tts: models.TTS = field(init=False)
    said: asyncio.Queue[str] = field(default_factory=asyncio.Queue)  # not translated yet
    played: deque[tuple[str, float]] = field(default_factory=lambda: deque(maxlen=6))
    speaking: asyncio.Lock = field(default_factory=asyncio.Lock)
    listener: asyncio.Task | None = None

    def __post_init__(self) -> None:
        self.source = rtc.AudioSource(SAMPLE_RATE, 1)
        self.stt = models.STTRealtime(
            model="saaras:v4",
            language=live_code(self.language),
            mode="codemix",
            stream_type="fast",
            vad_min_silence_ms=self.end_of_turn_ms,
        )
        self.tts = models.TTS(
            model=voice.COMPANION_MODEL,
            target_language_code=code(self.language),
            speaker=voice.COMPANION_VOICE[self.language],
            pace=self.pace,
            speech_sample_rate=SAMPLE_RATE,
        )


class Interpreter:
    def __init__(
        self,
        room: rtc.Room,
        client: AsyncSarvamAI,
        sides: tuple[Side, Side],
        relation: str,
        on_said: Callable[[Side, str], None],
        on_broken: Callable[[], None],
        say_again: Mapping[str, voice.Clip] | None = None,
    ) -> None:
        self.room, self.client, self.relation = room, client, relation
        self.sides = {side.identity: side for side in sides}
        self.on_said, self.on_broken = on_said, on_broken
        self.say_again = say_again or {}  # by who hears it
        self.tasks: set[asyncio.Task] = set()
        self.closing: asyncio.Task | None = None
        self.failures = 0
        self.quiet = True  # nothing is translated until both have been told that it will be
        self.tracks: list[str] = []
        self.line = 0  # which fixed line is playing: a newer one cuts it short

    def other(self, side: Side) -> Side:
        return next(one for one in self.sides.values() if one is not side)

    # --- the room

    async def start(self) -> None:
        me = self.room.local_participant
        me.set_track_subscription_permissions(allow_all_participants=False)
        allowed = []
        for side in self.sides.values():
            track = rtc.LocalAudioTrack.create_audio_track(f"for-{side.identity}", side.source)
            options = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
            published = await me.publish_track(track, options)
            self.tracks.append(published.sid)
            allowed.append(
                rtc.ParticipantTrackPermission(
                    participant_identity=side.identity, allowed_track_sids=[published.sid]
                )
            )
        me.set_track_subscription_permissions(
            allow_all_participants=False, participant_permissions=allowed
        )
        self.room.on("track_subscribed", self._on_track)
        for person in self.room.remote_participants.values():
            for publication in person.track_publications.values():
                if person.identity in self.sides:
                    publication.set_subscribed(True)
                if publication.track:
                    self._on_track(publication.track, publication, person)
        for side in self.sides.values():
            self._run(self._translate_what_is_said(side))

    async def aclose(self) -> None:
        """Stop hearing and speaking at once. A slow connection must not keep the AI on the call."""
        self.quiet = True
        self.room.off("track_subscribed", self._on_track)
        for person in self.room.remote_participants.values():
            for publication in person.track_publications.values():
                publication.set_subscribed(False)
        for side in self.sides.values():
            side.source.clear_queue()
        for task in self.tasks:
            task.cancel()
        self.closing = asyncio.create_task(self._close_connections(list(self.tasks)))
        for sid in self.tracks:
            await self.room.local_participant.unpublish_track(sid)
        self.tracks.clear()
        done, _ = await asyncio.wait({self.closing}, timeout=CLOSE_SECONDS)
        if not done:
            logger.warning("leaving before every connection has closed")

    async def _close_connections(self, tasks: list[asyncio.Task]) -> None:
        await asyncio.gather(*tasks, return_exceptions=True)
        both = [one for side in self.sides.values() for one in (side.stt, side.tts)]
        await asyncio.gather(*(one.aclose() for one in both), return_exceptions=True)
        for side in self.sides.values():
            await side.source.aclose()

    def _run(self, work) -> asyncio.Task:
        task = asyncio.create_task(work)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    def _on_track(self, track, _publication, person) -> None:
        side = self.sides.get(person.identity)
        if side is None or track.kind != rtc.TrackKind.KIND_AUDIO:
            return
        if side.listener:
            side.listener.cancel()
        side.listener = self._run(self._listen(side, track))

    # --- hearing

    async def _listen(self, side: Side, track: rtc.Track) -> None:
        audio = rtc.AudioStream(track, sample_rate=LISTEN_RATE, num_channels=1)
        try:
            async with side.stt.stream() as heard:

                async def feed() -> None:
                    async for event in audio:
                        heard.push_frame(event.frame)
                    # They hung up. Saaras needs silence to end their last sentence, which may
                    # be "don't call me again".
                    silence = rtc.AudioFrame.create(LISTEN_RATE, 1, LISTEN_RATE)
                    heard.push_frame(silence)
                    heard.end_input()

                feeding = self._run(feed())
                try:
                    async for event in heard:
                        if event.type is stt.SpeechEventType.FINAL_TRANSCRIPT:
                            self._heard(side, event.alternatives[0].text.strip())
                finally:
                    feeding.cancel()
        except APIError as error:
            logger.warning("listening failed (%s)", type(error).__name__)
            self.on_broken()
        finally:
            await audio.aclose()

    def _heard(self, side: Side, said: str) -> None:
        if not said:
            return
        if interpreter.is_echo(said, side.played, time.monotonic()):
            logger.info("heard ourselves, ignored")
            return
        self.on_said(side, said)  # safety comes first, whatever we are doing
        if not self.quiet:
            side.said.put_nowait(said)

    # --- translating

    async def _translate_what_is_said(self, speaker: Side) -> None:
        listener = self.other(speaker)
        while True:
            said = await speaker.said.get()
            started = time.perf_counter()
            # They may have gone on while the last one was being said.
            while not speaker.said.empty():
                said = f"{said} {speaker.said.get_nowait()}"
            text = await translate.live(
                self.client,
                speaker.language,
                listener.language,
                said,
                self.relation,
                user_speaks=speaker.is_user,
            )
            translated = time.perf_counter() - started
            if text is None:
                self._failed()
                if self.failures < MAX_FAILURES:
                    await self._ask_again(speaker)
                continue
            try:
                await self._caption(listener, text)
                await self._speak(listener, text, started, translated)
            except (APIError, RuntimeError) as error:
                logger.warning("speaking failed (%s)", type(error).__name__)
                self._failed()
            else:
                self.failures = 0

    def _failed(self) -> None:
        self.failures += 1
        if self.failures >= MAX_FAILURES:
            self.on_broken()

    async def _caption(self, listener: Side, text: str) -> None:
        await self.room.local_participant.publish_data(
            json.dumps({"text": text}, ensure_ascii=False),
            destination_identities=[listener.identity],
            topic=CAPTION_TOPIC,
        )

    async def _speak(self, listener: Side, text: str, started: float, translated: float) -> None:
        async with listener.speaking:
            first = None
            async with listener.tts.synthesize(text) as speech:
                async for event in speech:
                    if self.quiet:
                        return
                    if first is None:
                        first = time.perf_counter() - started
                        listener.played.append((text, time.monotonic()))
                    await listener.source.capture_frame(event.frame)
            await listener.source.wait_for_playout()
            listener.played.append((text, time.monotonic()))  # an echo can come at the end too
            logger.info("translated in %.2f s, spoken after %.2f s", translated, first or 0)

    async def _ask_again(self, speaker: Side) -> None:
        """Better than passing on a wrong time, and better than leaving them to wonder."""
        clip = self.say_again.get(speaker.identity)
        if clip and not self.quiet:
            async with speaker.speaking:
                await self._play(speaker, clip, lambda: not self.quiet)

    # --- fixed lines

    async def _play(self, side: Side, clip: voice.Clip, go_on: Callable[[], bool]) -> None:
        side.played.append((clip.text, time.monotonic()))
        async for frame in audio_frames_from_file(str(clip.path), sample_rate=SAMPLE_RATE):
            if not go_on():
                return
            await side.source.capture_frame(frame)
        await side.source.wait_for_playout()
        side.played.append((clip.text, time.monotonic()))

    async def say(self, clips: Mapping[str, voice.Clip]) -> None:
        """Play a line to each person named, cutting short anything we were saying to them."""
        self.quiet = True
        self.line += 1
        line = self.line

        async def play(side: Side, clip: voice.Clip) -> None:
            side.source.clear_queue()
            async with side.speaking:
                side.source.clear_queue()
                await self._play(side, clip, lambda: line == self.line)

        plays = (play(self.sides[who], clip) for who, clip in clips.items())
        await asyncio.wait_for(asyncio.gather(*plays), timeout=PLAY_SECONDS)

    def begin(self) -> None:
        """Both have been told, so what they say from now on is translated."""
        self.quiet = False
