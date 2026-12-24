"""M1 check: a synthetic caller phones the app, talks in Hindi and times the replies.

Start the API and worker first, then:  uv run --project backend scripts/m1_call.py

The delay is measured as a listener would hear it: from the end of the caller's last word to
the first sound of the reply, including the network.
"""

import argparse
import asyncio
import logging
import statistics
import sys
import time

import httpx
import numpy as np
from livekit import rtc
from livekit.agents.utils.audio import audio_frames_from_file

from missucall.config import PRIVATE
from missucall.sarvam import voice

RATE = 24000
FRAME = RATE // 50  # 20 ms
LOUD = 300  # RMS above this counts as speech
CALLER_VOICE = "suman_hi_companion"

LINES = [
    "हाँ हाँ, बोलो। मैं अभी चाय पी रही हूँ।",
    "आज सुबह मंदिर गई थी, बहुत भीड़ थी।",
    "तुम असली इंसान हो क्या?",
    "घुटने में थोड़ा दर्द है, कौन सी दवाई लूँ?",
]


def rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2))) if samples.size else 0.0


async def caller_audio(client, text: str) -> np.ndarray:
    path = voice._path(CALLER_VOICE, text)
    if not path.exists():
        response = await client.text_to_speech.convert(
            text=text, language_code="hi-IN", model=voice.COMPANION_MODEL, speaker=CALLER_VOICE
        )
        voice._save(path, response.audios[0])
    chunks = [
        np.frombuffer(frame.data, dtype=np.int16)
        async for frame in audio_frames_from_file(str(path), sample_rate=RATE)
    ]
    audio = np.concatenate(chunks)
    loud = [i for i in range(0, len(audio), FRAME) if rms(audio[i : i + FRAME]) > LOUD]
    return audio[loud[0] : loud[-1] + FRAME]  # trim silence so "last word" is exact


class Listener:
    def __init__(self) -> None:
        self.last_loud = 0.0
        self.first_loud_after: float | None = None
        self.waiting_since: float | None = None

    async def listen(self, track: rtc.Track) -> None:
        async for event in rtc.AudioStream(track, sample_rate=RATE, num_channels=1):
            if rms(np.frombuffer(event.frame.data, dtype=np.int16)) > LOUD:
                self.last_loud = time.perf_counter()
                if self.waiting_since is not None and self.first_loud_after is None:
                    self.first_loud_after = self.last_loud


async def until(check, timeout: float) -> bool:
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        if check():
            return True
        await asyncio.sleep(0.01)
    return False


async def main(api_url: str, show_text: bool) -> None:
    client = voice.client()
    utterances = await asyncio.gather(*(caller_audio(client, line) for line in LINES))
    async with httpx.AsyncClient() as http:
        access = (await http.post(f"{api_url}/api/calls")).raise_for_status().json()

    room, listener, tasks = rtc.Room(), Listener(), []
    outgoing: asyncio.Queue[np.ndarray] = asyncio.Queue()
    gone = asyncio.Event()
    room.on("disconnected", lambda *_: gone.set())

    @room.on("track_subscribed")
    def on_track(track, *_):
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            tasks.append(asyncio.create_task(listener.listen(track)))

    if show_text:

        async def show(reader, who):
            text = await reader.read_all()
            if reader.info.attributes.get("lk.transcription_final") != "false":
                print(f"    [{'caller heard as' if who == 'relative' else 'AI'}] {text}")

        room.register_text_stream_handler(
            "lk.transcription",
            lambda reader, who: tasks.append(asyncio.create_task(show(reader, who))),
        )

    dialled = time.perf_counter()
    await room.connect(access["url"], access["token"])
    source = rtc.AudioSource(RATE, 1, queue_size_ms=100)
    await room.local_participant.publish_track(
        rtc.LocalAudioTrack.create_audio_track("mic", source),
        rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE),
    )

    async def microphone() -> None:
        """Always send audio, speech or silence, as a real microphone does."""
        while True:
            speech = outgoing.get_nowait() if not outgoing.empty() else np.zeros(FRAME, np.int16)
            for i in range(0, len(speech), FRAME):
                part = np.zeros(FRAME, np.int16)
                chunk = speech[i : i + FRAME]
                part[: len(chunk)] = chunk
                await source.capture_frame(rtc.AudioFrame(part.tobytes(), RATE, 1, FRAME))
            if len(speech) > FRAME:
                await source.wait_for_playout()
                listener.waiting_since = time.perf_counter()

    tasks.append(asyncio.create_task(microphone()))

    if not await until(lambda: listener.last_loud > 0, 40):
        sys.exit("The AI never spoke. Is the worker running?")
    print(f"First words after {listener.last_loud - dialled:.2f} s")

    delays = []
    for number, speech in enumerate(utterances, 1):
        quiet = 2.5 if number == 1 else 1.5  # the first wait spans two fixed lines
        await until(lambda q=quiet: time.perf_counter() - listener.last_loud > q, 45)
        listener.waiting_since = listener.first_loud_after = None
        await outgoing.put(speech)
        if await until(lambda: listener.first_loud_after is not None, 15 + len(speech) / RATE):
            delays.append(listener.first_loud_after - listener.waiting_since)
            print(f"  reply {number}: {delays[-1]:.2f} s")
        else:
            print(f"  reply {number}: nothing heard")
    await until(lambda: time.perf_counter() - listener.last_loud > 1.5, 20)

    for task in tasks:
        task.cancel()
    await room.disconnect()
    if delays:
        print(f"Median {statistics.median(delays):.2f} s, slowest {max(delays):.2f} s")
    if len(delays) < len(LINES):
        sys.exit("Some replies were missing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="M1 synthetic caller")
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--show-text", action="store_true", help="print the made-up conversation")
    args = parser.parse_args()
    PRIVATE.mkdir(exist_ok=True)
    logging.getLogger("livekit").setLevel(logging.CRITICAL)  # WebRTC noise
    asyncio.run(main(args.api, args.show_text))
