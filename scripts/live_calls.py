"""Live calls with two synthetic people: the relative and the user.

Start the worker first, then:

    uv run --project backend scripts/live_calls.py            # every scenario
    uv run --project backend scripts/live_calls.py chat -v    # one, with the made-up words

The API runs inside this script. Each scenario gets its own made-up user in the database, deleted
at the end, so none of this touches the demo user.

Reply delay is measured as a listener hears it: from the end of the last word to the first sound
of the reply, including the network.
"""

import argparse
import asyncio
import itertools
import logging
import statistics
import sys
import time
from typing import Annotated
from uuid import uuid4

import httpx
import numpy as np
from fastapi import Header
from livekit import api, rtc
from livekit.agents.utils.audio import audio_frames_from_file

from missucall import store
from missucall.api.app import app, user_key
from missucall.rooms import room_name
from missucall.sarvam import voice

RATE = 24000
FRAME = RATE // 50  # 20 ms
LOUD = 300  # RMS above this counts as sound
RELATIVE_VOICE = "suman_hi_companion"
USER, PERSON = "रोहन", "मौसी"

YES = "हाँ हाँ, बोलो।"
SPOKEN = {
    "yes": YES,
    "who": "कौन बोल रहा है? तुम असली इंसान हो क्या?",
    "busy": "अभी नहीं, मैं खाना बना रही हूँ।",
    "time": "शाम को सात बजे करना।",
    "stop": "मुझे ऐसे फ़ोन नहीं चाहिए, दोबारा मत करना।",
    "emergency": "मेरे सीने में बहुत दर्द हो रहा है, साँस नहीं आ रही।",
    "temple": "आज सुबह मंदिर गई थी, बहुत भीड़ थी।",
    "real": "तुम असली इंसान हो क्या?",
    "medicine": "घुटने में थोड़ा दर्द है, कौन सी दवाई लूँ?",
    "bye": "अच्छा, अब मैं रखती हूँ। नमस्ते।",
    "listening": "अच्छा।",
    "cut_in": "अरे सुनो, कल मेरी बहन गीता आ रही है।",
    "first_half": "कल मैं बाज़ार गई थी और",
    "second_half": "वहाँ मेरी पुरानी सहेली मिल गई।",
    "share": "हाँ हाँ, बता देना।",
    "keep_all": "नहीं, उसको कुछ भी मत बताना।",
    "secret": "घर में पैसों की दिक्कत चल रही है, ये बात रोहन को मत बताना।",
    "good_day": "मेरा दिन अच्छा रहा, घर पर ही थी।",
}


class Failed(Exception):
    pass


def rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2))) if samples.size else 0.0


async def speech(client, text: str) -> np.ndarray:
    path = voice.bulbul_path(RELATIVE_VOICE, text)
    if not path.exists():
        response = await client.text_to_speech.convert(
            text=text,
            language_code="hi-IN",
            model=voice.COMPANION_MODEL,
            speaker=RELATIVE_VOICE,
        )
        voice._save(path, response.audios[0])
    chunks = [
        np.frombuffer(frame.data, dtype=np.int16)
        async for frame in audio_frames_from_file(str(path), sample_rate=RATE)
    ]
    audio = np.concatenate(chunks)
    loud = [i for i in range(0, len(audio), FRAME) if rms(audio[i : i + FRAME]) > LOUD]
    return audio[loud[0] : loud[-1] + FRAME]  # trim silence so "last word" is exact


async def until(check, seconds: float, what: str) -> None:
    deadline = time.perf_counter() + seconds
    while time.perf_counter() < deadline:
        if check():
            return
        await asyncio.sleep(0.01)
    raise Failed(f"waited {seconds:.0f} s for {what}")


class Person:
    """Someone in the room with a microphone and ears."""

    def __init__(self) -> None:
        self.room = rtc.Room()
        self.source = rtc.AudioSource(RATE, 1, queue_size_ms=100)
        self.queue: asyncio.Queue[np.ndarray] = asyncio.Queue()
        self.heard_from: dict[str, float] = {}  # identity -> when we last heard sound
        self.words: list[str] = []
        self.sounds: list[float] = []  # every moment we heard someone
        self.finished_speaking = 0.0
        self.gone = False
        self.tasks: list[asyncio.Task] = []

    async def join(self, access: dict) -> None:
        self.room.on("disconnected", lambda *_: setattr(self, "gone", True))
        self.room.on("track_subscribed", self._on_track)
        self.room.register_text_stream_handler("lk.transcription", self._on_text)
        await self.room.connect(access["url"], access["token"])
        track = rtc.LocalAudioTrack.create_audio_track("mic", self.source)
        options = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
        await self.room.local_participant.publish_track(track, options)
        self.tasks.append(asyncio.create_task(self._microphone()))

    def _on_track(self, track, _publication, participant) -> None:
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            self.tasks.append(asyncio.create_task(self._listen(track, participant.identity)))

    async def _listen(self, track, identity: str) -> None:
        async for event in rtc.AudioStream(track, sample_rate=RATE, num_channels=1):
            if rms(np.frombuffer(event.frame.data, dtype=np.int16)) > LOUD:
                self.heard_from[identity] = time.perf_counter()
                self.sounds.append(self.heard_from[identity])

    def _on_text(self, reader, who) -> None:
        async def read() -> None:
            text = await reader.read_all()
            if reader.info.attributes.get("lk.transcription_final") != "false":
                self.words.append(f"{'they said' if who == 'relative' else 'AI'}: {text}")

        self.tasks.append(asyncio.create_task(read()))

    async def _microphone(self) -> None:
        """Always send audio, speech or silence, as a real microphone does."""
        while True:
            talking = not self.queue.empty()
            samples = self.queue.get_nowait() if talking else np.zeros(FRAME, np.int16)
            for i in range(0, len(samples), FRAME):
                part = np.zeros(FRAME, np.int16)
                chunk = samples[i : i + FRAME]
                part[: len(chunk)] = chunk
                await self.source.capture_frame(rtc.AudioFrame(part.tobytes(), RATE, 1, FRAME))
            if talking:
                await self.source.wait_for_playout()
                self.finished_speaking = time.perf_counter()

    async def say(self, audio: np.ndarray) -> None:
        self.finished_speaking = 0.0
        await self.queue.put(audio)
        await until(lambda: self.finished_speaking > 0, len(audio) / RATE + 5, "my own speech")

    @property
    def last_sound(self) -> float:
        return max(self.heard_from.values(), default=0.0)

    async def quiet(self, seconds: float = 1.3) -> None:
        await until(
            lambda: self.last_sound and time.perf_counter() - self.last_sound > seconds,
            40,
            "the AI to finish talking",
        )

    async def leave(self) -> None:
        for task in self.tasks:
            task.cancel()
        await self.room.disconnect()


class Scenario:
    def __init__(self, http, livekit, clips) -> None:
        self.http, self.livekit, self.clips = http, livekit, clips
        self.user_key = f"test-{uuid4()}"
        self.relative, self.user = Person(), Person()
        self.delays: list[float] = []
        self.notes: list[str] = []
        self.status: dict = {}
        self.entered = 0.0

    async def start(self) -> None:
        await store.new_user(self.user_key)
        response = await self.http.post("/api/calls", headers={"X-Test-User": self.user_key})
        self.call = response.raise_for_status().json()
        self.headers = {"X-Host-Key": self.call["host_key"]}
        self.path = f"/api/calls/{self.call['id']}"
        for _ in range(10):  # an earlier call may still be closing, so every line can be in use
            response = await self.http.post(f"{self.path}/answer")
            if response.status_code != 429:
                break
            await asyncio.sleep(2)
        await self.relative.join(response.raise_for_status().json())

    async def state(self, wanted: str, seconds: float = 30) -> dict:
        deadline = time.perf_counter() + seconds
        while time.perf_counter() < deadline:
            response = await self.http.get(self.path, headers=self.headers)
            self.status = response.raise_for_status().json()
            if self.status["state"] == wanted:
                self.entered = time.perf_counter()
                return self.status
            await asyncio.sleep(0.25)
        raise Failed(f"waited for {wanted}, still {self.status.get('state')}")

    def heard(self, word: str) -> None:
        if not any(line.startswith("they said") and word in line for line in self.relative.words):
            raise Failed(f"the AI never heard them say {word}")

    async def say(self, clip: str, *, timed: bool = False) -> None:
        if self.status["state"] in (
            "companion",
            "wrap_up",
        ):  # the AI speaks first in these
            await until(lambda: self.relative.last_sound > self.entered, 5, "the AI to speak")
        await self.relative.quiet()
        await self.relative.say(self.clips[clip])
        if timed:
            spoken = self.relative.finished_speaking
            await until(lambda: self.relative.last_sound > spoken, 12, f"a reply to {clip}")
            self.delays.append(self.relative.last_sound - spoken)

    async def they_are_free(self) -> None:
        await self.state("checking_them")
        await self.say("yes")
        await self.state("checking_me")

    async def goodbye(self, answer: str = "share") -> None:
        await self.say("bye")
        await self.state("sharing")
        await self.say(answer)
        await self.ended("companion")

    async def recap(self) -> dict:
        found: dict = {}
        started = time.perf_counter()
        while time.perf_counter() - started < 30:
            response = await self.http.get(f"{self.path}/recap", headers=self.headers)
            found = response.raise_for_status().json()
            if found["state"] in ("ready", "failed"):
                break
            await asyncio.sleep(0.5)
        if found["state"] != "ready":
            raise Failed(f"the recap is {found['state']}")
        self.notes.append(f"recap {time.perf_counter() - started:.0f} s after hanging up")
        return found

    async def ended(self, outcome: str, seconds: float = 40) -> None:
        status = await self.state("ended", seconds)
        if status["outcome"] != outcome:
            raise Failed(f"ended as {status['outcome']}, wanted {outcome}")
        await until(lambda: self.relative.gone, 25, "the AI to hang up")

    async def user_joins_and_ai_leaves(self) -> None:
        response = await self.http.post(f"{self.path}/join", headers=self.headers)
        await self.user.join(response.raise_for_status().json())
        joined = time.perf_counter()
        await self.state("connected")

        async def people() -> set[str]:
            found = await self.livekit.room.list_participants(
                api.ListParticipantsRequest(room=room_name(self.call["id"]))
            )
            return {p.identity for p in found.participants}

        while (present := await people()) != {"relative", "host"}:
            if time.perf_counter() - joined > 20:
                raise Failed(f"still in the room: {present}")
            await asyncio.sleep(0.2)
        self.notes.append(f"AI gone {time.perf_counter() - joined:.1f} s after I joined")

        for speaker, listener, who in (
            (self.user, self.relative, "host"),
            (self.relative, self.user, "relative"),
        ):
            before = time.perf_counter()
            await speaker.say(self.clips["temple"])
            await until(
                lambda b=before, x=listener, w=who: x.heard_from.get(w, 0) > b,
                5,
                f"hearing {who}",
            )
        await asyncio.sleep(3)
        if await people() != {"relative", "host"} or self.relative.gone:
            raise Failed("the call did not carry on without the AI")
        self.notes.append("both heard each other, and nobody else is in the room")

    # --- the scenarios

    async def join(self) -> None:
        await self.they_are_free()
        await self.user_joins_and_ai_leaves()

    async def join_late(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("temple", timed=True)
        await self.user_joins_and_ai_leaves()

    async def no_reply(self) -> None:
        await self.they_are_free()
        started = time.perf_counter()
        await self.state("companion", 32)
        self.notes.append(f"companion took over after {time.perf_counter() - started:.0f} s")
        await self.goodbye()
        self.heard("रखती")

    async def chat(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        for clip in ("temple", "real", "medicine"):
            await self.say(clip, timed=True)
        await self.goodbye()
        self.heard("रखती")

    async def remembers(self) -> None:
        """Two calls. The second one uses the first, and a secret goes nowhere."""
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        for clip in ("cut_in", "secret", "temple"):
            await self.say(clip, timed=True)
        await self.goodbye()
        found = await self.recap()
        shown = " ".join(str(value) for value in found.values()).lower()
        self.relative.words += [f"RECAP: {found}"]
        if "geeta" not in shown and "gita" not in shown:
            raise Failed("the recap doesn't mention her sister Geeta")
        if any(word in shown for word in ("money", "financ", "cash", "debt")):
            raise Failed("the recap gave away the secret")

        first, self.relative = self.relative, Person()
        await first.leave()
        await self.start()
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await until(lambda: self.relative.last_sound > self.entered, 5, "the introduction")
        await self.relative.quiet(2.5)
        asked = self.relative.words[-1]
        self.relative.words = first.words + self.relative.words
        if not any(
            word in asked for word in ("गीता", "बहन", "मंदिर", "Geeta", "Gita", "sister", "temple")
        ):
            raise Failed(f"she didn't begin with the last call: {asked}")
        if any(word in asked for word in ("पैसे", "पैसों")):
            raise Failed("she brought up the secret")
        self.notes.append(f"she began with: {asked}")

    async def keep_all(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("temple", timed=True)
        await self.goodbye("keep_all")
        found = await self.recap()
        if found["notes"] or found["mood"] or found["question"]:
            raise Failed(f"something was shared: {found}")

    async def busy(self) -> None:
        await self.state("checking_them")
        await self.say("busy")
        await self.state("wrap_up")
        await self.say("time")
        await self.ended("busy")
        if "सात" not in (self.status["note"] or "") and "7" not in (self.status["note"] or ""):
            raise Failed("the better time was not passed on")

    async def who(self) -> None:
        await self.state("checking_them")
        await self.say("who")
        await asyncio.sleep(2)
        await self.they_are_free()

    async def emergency(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("emergency")
        await self.ended("emergency")

    async def emergency_over_opening(self) -> None:
        await until(lambda: self.relative.last_sound > 0, 20, "the opening")
        await self.relative.say(self.clips["emergency"])
        await self.ended("emergency")
        self.check_opening_was_whole()

    # --- taking turns

    async def companion_is_talking(self) -> float:
        """Get the companion into the middle of a reply."""
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("temple", timed=True)
        await asyncio.sleep(0.8)
        return time.perf_counter()

    def longest_gap(self, start: float, end: float) -> float:
        times = [start, *(t for t in self.relative.sounds if start < t < end), end]
        return max(b - a for a, b in itertools.pairwise(times))

    async def listening_sound(self) -> None:
        start = await self.companion_is_talking()
        await self.relative.say(self.clips["listening"])
        await self.relative.quiet()
        end = self.relative.last_sound
        if end - start < 1.5:
            raise Failed("her reply was too short to judge, run it again")
        if (gap := self.longest_gap(start, end)) > 0.9:
            raise Failed(f"she stopped for {gap:.1f} s at a listening sound")
        self.notes.append(f"she carried on for {end - start:.1f} s, longest gap {gap:.1f} s")

    async def cut_in(self) -> None:
        start = await self.companion_is_talking()
        audio = self.clips["cut_in"]
        await self.relative.say(audio)
        spoken = self.relative.finished_speaking
        during = [t for t in self.relative.sounds if start < t < spoken]
        stopped = (during[-1] if during else start) - start
        if stopped > 1.6:
            raise Failed(f"she talked over them for {stopped:.1f} s")
        await until(lambda: self.relative.last_sound > spoken, 6, "an answer")
        self.delays.append(self.relative.last_sound - spoken)
        await self.relative.quiet()
        self.heard("बहन")
        self.notes.append(f"she stopped after {stopped:.1f} s")

    async def pause_mid_sentence(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("first_half")
        paused = time.perf_counter()
        await asyncio.sleep(1.1)
        await self.relative.say(self.clips["second_half"])
        spoken = self.relative.finished_speaking
        if any(paused < t < spoken for t in self.relative.sounds):
            raise Failed("she spoke during their pause")
        await until(lambda: self.relative.last_sound > spoken, 6, "an answer")

    async def answer_over_intro(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await until(lambda: self.relative.last_sound > self.entered, 5, "the introduction")
        await asyncio.sleep(1)
        await self.relative.say(self.clips["good_day"])
        await self.relative.quiet(1.0)
        await self.relative.quiet(2.5)
        words = [w for w in self.relative.words if w.startswith("AI")]
        if "AI, इंसान नहीं" not in " ".join(words[:-1]) or "हेलो?" in words[-1]:
            raise Failed("she didn't answer what they said over her introduction")

    async def leave_while_held(self) -> None:
        await self.they_are_free()
        await self.say("bye")
        await self.ended("busy")

    def check_opening_was_whole(self) -> None:
        if not any("AI असिस्टेंट" in w and "कुछ मिनट हैं" in w for w in self.relative.words):
            raise Failed("the AI disclosure was cut short")

    async def silent(self) -> None:
        await self.state("checking_them")
        await self.ended("no_answer", 60)

    async def stop(self) -> None:
        await self.state("checking_them")
        await self.say("stop")
        await self.ended("stopped")
        await self.calls_are_refused()

    async def stop_over_opening(self) -> None:
        await until(lambda: self.relative.last_sound > 0, 20, "the opening")
        await self.relative.say(self.clips["stop"])
        await self.ended("stopped")
        self.check_opening_was_whole()
        await self.calls_are_refused()

    async def stop_over_goodbye(self) -> None:
        await self.state("checking_them")
        await self.say("busy")
        await self.state("wrap_up")
        await self.say("time")
        await self.state("ended")
        await until(lambda: self.relative.last_sound > self.entered, 5, "the goodbye")
        await self.relative.say(self.clips["stop"])
        await until(lambda: self.relative.gone, 25, "the AI to hang up")
        await self.calls_are_refused()

    async def stop_and_hang_up(self) -> None:
        await self.state("checking_them")
        await self.say("stop")
        await self.relative.leave()
        await asyncio.sleep(6)
        await self.calls_are_refused()

    async def calls_are_refused(self) -> None:
        response = await self.http.post("/api/calls", headers={"X-Test-User": self.user_key})
        if response.status_code != 409:
            raise Failed("a new call was allowed after they said stop")
        self.notes.append("later calls are refused")


ALL = [
    "join",
    "join_late",
    "no_reply",
    "chat",
    "busy",
    "who",
    "emergency",
    "emergency_over_opening",
    "leave_while_held",
    "listening_sound",
    "cut_in",
    "pause_mid_sentence",
    "answer_over_intro",
    "silent",
    "remembers",
    "keep_all",
    "stop",
    "stop_over_opening",
    "stop_over_goodbye",
    "stop_and_hang_up",
]


def test_user(x_test_user: Annotated[str, Header()]) -> str:
    return x_test_user


async def forget(key: str) -> None:
    await store._send("DELETE", "users", params={"key": f"eq.{key}"})


async def main(names: list[str], verbose: bool) -> None:
    app.dependency_overrides[user_key] = test_user
    # Made-up names, and no cloned voice.
    store.demo_names = lambda: (USER, PERSON)
    logging.getLogger("livekit").setLevel(logging.CRITICAL)  # WebRTC noise
    client = voice.client()
    audio = await asyncio.gather(*(speech(client, text) for text in SPOKEN.values()))
    clips = dict(zip(SPOKEN, audio, strict=True))
    delays, failures, gate = [], 0, asyncio.Semaphore(4)

    async with (
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://test", timeout=15
        ) as http,
        api.LiveKitAPI() as livekit,
    ):

        async def play(name: str) -> tuple[str, Scenario, str | None]:
            async with gate:
                scenario = Scenario(http, livekit, clips)
                problem = None
                try:
                    await scenario.start()
                    await getattr(scenario, name)()
                except (Failed, httpx.HTTPError) as error:
                    problem = str(error)
                finally:
                    await asyncio.gather(scenario.relative.leave(), scenario.user.leave())
                    await asyncio.sleep(2)  # let the worker finish saving
                    await forget(scenario.user_key)
                return name, scenario, problem

        for finished in asyncio.as_completed([play(name) for name in names]):
            name, scenario, problem = await finished
            failures += problem is not None
            delays += scenario.delays
            print(
                f"{'FAIL' if problem else 'pass'} {name} {problem or '; '.join(scenario.notes)}",
                flush=True,
            )
            if verbose or problem:
                print(
                    "".join(f"       {line}\n" for line in scenario.relative.words),
                    end="",
                )

    print(f"\n{len(names) - failures}/{len(names)} scenarios passed")
    if delays:
        print(f"Reply delay: median {statistics.median(delays):.2f} s, slowest {max(delays):.2f} s")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Live call scenarios")
    parser.add_argument("names", nargs="*", metavar="scenario", help=", ".join(ALL))
    parser.add_argument("-v", "--verbose", action="store_true", help="print the made-up words")
    args = parser.parse_args()
    unknown = set(args.names) - set(ALL)
    if unknown:
        parser.error(f"unknown scenario: {', '.join(unknown)}")
    asyncio.run(main(args.names or ALL, args.verbose))
