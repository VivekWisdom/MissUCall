"""Cuts the "How it works" video from what record.py filmed and narrate.py spoke.

It draws every frame in a browser, on the landing page's own styles, so the web app must be
running. `--at 12.5` draws only that moment.

    uv run --project backend --with playwright scripts/video/edit.py <folder>
"""

import argparse
import asyncio
import json
import subprocess
from bisect import bisect_right
from pathlib import Path

import numpy as np
from playwright.async_api import async_playwright
from script import BUSY, BUSY_WORDS, JOIN, JOIN_WORDS, LEFT_AT, NARRATION, WEEK

SITE = "http://localhost:3000"
REPO = Path(__file__).parents[2]
OUT = REPO / "web/public"
FPS, RATE, BROWSERS = 30, 48000, 5
GAP = 0.3
TAP_SECONDS = 0.6
EMPTY = 12_000  # bytes in a picture with nothing on it
POSTER_AT = 40.7


def sound(path: Path) -> np.ndarray:
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        path,
        "-ac",
        "1",
        "-ar",
        str(RATE),
        "-f",
        "f32le",
        "-",
    ]
    return np.frombuffer(
        subprocess.run(command, capture_output=True, check=True).stdout, np.float32
    )


class Film:
    """One phone's pictures, by the time on the call's clock."""

    def __init__(self, folder: Path, name: str, zero: float) -> None:
        notes = json.loads((folder / name / "notes.json").read_text())
        self.name = name
        self.frames = [when - zero for when in notes["frames"]]
        # Before the page opened there was only an empty window.
        shots = folder / name
        self.first = next(
            n for n in range(len(self.frames)) if (shots / f"{n:05}.jpg").stat().st_size > EMPTY
        )
        self.taps = [
            (when - zero, *map(float, what.split()[1:]))
            for when, what in notes["events"]
            if what.startswith("tap")
        ]
        self.marks = {what: when - zero for when, what in notes["events"]}

    def at(self, when: float) -> dict:
        frame = max(self.first, bisect_right(self.frames, when) - 1)
        shot = {"src": f"shots/{self.name}/{frame:05}.jpg"}
        for tapped, x, y in self.taps:
            if 0 <= when - tapped < TAP_SECONDS:
                shot["tap"] = [x, y, (when - tapped) / TAP_SECONDS]
        return shot


class Edit:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.scenes: list[tuple[float, float, callable]] = []
        self.now = 0.0
        self.said: list[tuple[float, np.ndarray, float]] = []  # when, sound, loudness
        self.cues: list[tuple[float, float, str]] = []
        self.music: list[tuple[float, float]] = []
        self.voices = {name: sound(folder / f"say-{name}.wav") for name in NARRATION}

    def length(self, name: str) -> float:
        return len(self.voices[name]) / RATE

    def narrate(self, name: str, after: float) -> float:
        """Speak it this long into the coming scene. Returns when it ends."""
        self.said.append((self.now + after, self.voices[name], 1.0))
        ends = after + self.length(name)
        self.cues.append((self.now + after, self.now + ends, NARRATION[name]))
        return ends

    def scene(self, seconds: float, draw, music: bool) -> None:
        self.scenes.append((self.now, self.now + seconds, draw))
        if music:
            self.music.append((self.now, self.now + seconds))
        self.now += seconds

    def build(self) -> None:
        ends = self.narrate("week", 0.5)
        each = (ends + 0.5) / len(WEEK)
        week = {"scene": "week", "days": [[day, at * each] for at, day in enumerate(WEEK)]}
        self.scene(ends + 0.5, lambda t: week | {"t": t}, True)

        ends = self.narrate("hello", 0.5)
        hello = {"scene": "hello", "text": "Call the ones you miss.", "textAt": 1.4}
        self.scene(ends + 0.6, lambda t: hello | {"t": t}, True)

        free = self.narrate("link", 0.2) + GAP
        busy = self.narrate("free", free) + GAP
        ends = self.narrate("busy", busy)
        story = {
            "scene": "story",
            "at": [0, free, busy],
            "texts": ["You send a link", "Both free? You talk.", "Busy? It keeps them company."],
        }
        self.scene(ends + 0.3, lambda t: story | {"t": t}, True)

        self.build_setup()
        self.build_call("join", JOIN, JOIN_WORDS)
        self.build_call("busy", BUSY, BUSY_WORDS)

        ends = self.narrate("recap", 0.2)
        film, last = self.films["busy-me"], self.films["busy-me"].frames[-1]
        recap = {
            "scene": "recap",
            "steps": [
                {"at": 1.6, "text": "How she seems"},
                {"at": 2.9, "text": "What she shared"},
                {"at": 4.1, "text": "What to ask next time"},
            ],
        }
        self.scene(ends + 0.6, lambda t: recap | {"t": t, "shot": film.at(last)}, True)

        ends = self.narrate("end", 0.3)
        end = {
            "scene": "end",
            "text": "Call the ones you miss.",
            "textAt": 3.3,
            "small": "Real practice calls, cut short. The names are made up, and every voice is a stock AI voice.",
        }
        self.scene(ends + 1.3, lambda t: end | {"t": t}, True)

    def build_setup(self) -> None:
        consent = self.narrate("setup", 0.2) + 0.25
        ends = self.narrate("consent", consent)
        film = self.films["setup"]
        # When each thing is said, and what the phone shows then.
        said = [0, 1.7, 2.7, 4.7, consent, consent + 2.6, ends + 0.6]
        titles = ["What do they call you?", "Open calls in your own voice", "Add someone"]
        titles += ["Ask नानी first", "Try a call"]
        shown = [0.6, *(film.marks[title] + 0.2 for title in titles), film.frames[-1]]
        steps = [
            {"at": said[1], "text": "Your name"},
            {"at": said[2], "text": "Your voice, or an AI voice"},
            {"at": said[3], "text": "Someone you miss"},
            {"at": said[4], "text": "Their yes"},
            {"at": said[5], "text": "A practice call"},
        ]

        def draw(t: float) -> dict:
            shot = film.at(float(np.interp(t, said, shown)))
            return {"scene": "setup", "t": t, "steps": steps, "shot": shot}

        self.scene(ends + 0.6, draw, True)

    def build_call(self, kind: str, parts, words) -> None:
        me, them = self.films[f"{kind}-me"], self.films[f"{kind}-them"]
        heard = sound(self.folder / f"{kind}-them" / "sound.webm")
        joins = kind == "join"

        def show(starts: float, title: str = "", hold: bool = False):
            def draw(t: float) -> dict:
                when = starts + (0 if hold else t)
                line = next(([who, text] for a, b, who, text in words if a <= when < b), None)
                if title:
                    line = ["", title]
                alone = max(0, when - LEFT_AT) + (t if hold else 0) if joins else 0
                shots = {"me": me.at(when), "them": them.at(when)}
                return {"scene": "call", "t": t, "alone": alone, "words": line, **shots}

            return draw

        title = "Rohan rings. Mammi taps the link." if joins else "Rohan can’t talk now."
        self.narrate("ring" if joins else "cannot", 0.1)
        for at, (starts, ends) in enumerate(parts):
            if at:  # under the first part someone is telling what happens
                piece = heard[int(starts * RATE) : int(ends * RATE)].copy()
                fade = int(0.04 * RATE)
                piece[:fade] *= np.linspace(0, 1, fade)
                piece[-fade:] *= np.linspace(1, 0, fade)
                self.said.append((self.now, piece, 1.0))
            self.scene(ends - starts, show(starts, "" if at else title), at == 0)
        if joins:
            ends = self.narrate("alone", 0.2)
            self.scene(ends + 0.4, show(parts[-1][1], "Just the two of them.", hold=True), True)

    # --- sound

    def pluck(self, note: float, seconds: float = 1.6) -> np.ndarray:
        """A plucked string: noise going round a loop that softens it."""
        size = int(RATE / note)
        loop = np.random.default_rng(7).uniform(-1, 1, size)
        loop = (loop + np.roll(loop, 1) + np.roll(loop, 2)) / 3
        rounds = []
        for _ in range(int(seconds * note)):
            rounds.append(loop)
            loop = 0.496 * (loop + np.roll(loop, 1))
        wave = np.concatenate(rounds)
        return wave * np.linspace(1, 0, len(wave)) ** 0.5

    def mix(self) -> Path:
        track = np.zeros(int((self.now + 0.1) * RATE), np.float32)

        def add(when: float, wave: np.ndarray, loud: float) -> None:
            start = int(when * RATE)
            wave = wave[: len(track) - start]
            track[start : start + len(wave)] += wave * loud

        for when, wave, loud in self.said:
            level = np.sqrt(np.mean(wave[np.abs(wave) > 0.02] ** 2))
            add(when, wave, loud * 0.13 / level)
        # A quiet tune on one string, only where nobody in a call is speaking.
        music = np.zeros_like(track)
        tune = [261.6, 392.0, 329.6, 440.0, 392.0, 523.3, 329.6, 392.0]
        tune += [220.0, 329.6, 293.7, 440.0, 392.0, 329.6, 293.7, 392.0]
        notes = [self.pluck(note) for note in tune]
        track, voices = music, track
        for at in range(int(self.now / 0.26)):
            add(at * 0.26, notes[at % len(tune)], 0.06 if at % 4 else 0.1)
        loud = np.zeros_like(music)
        for starts, ends in self.music:
            loud[int(starts * RATE) : int(ends * RATE)] = 1
        smooth = int(0.35 * RATE)
        loud = np.convolve(loud, np.ones(smooth) / smooth, "same")
        loud[-RATE:] *= np.linspace(1, 0, RATE)
        path = self.folder / "mix.f32"
        (voices + music * loud * 0.45).astype(np.float32).tofile(path)
        return path

    def captions(self) -> str:
        """Only what the narrator says. The words of the calls are in the picture, in its lower half,
        so these are shown at the top."""

        def clock(t: float) -> str:
            return f"00:{int(t // 60):02}:{t % 60:06.3f}"

        cues = []
        for starts, ends, text in self.cues:
            parts = [
                part.strip() for part in text.replace("? ", "?|").replace(". ", ".|").split("|")
            ]
            each = (ends - starts) / len(text)
            for part in parts:
                stops = min(ends, starts + each * (len(part) + 1))
                cues.append(f"{clock(starts)} --> {clock(stops)} line:4%\n{part}")
                starts = stops
        return "WEBVTT\n\n" + "\n\n".join(cues).replace("'", "’") + "\n"

    def at(self, when: float) -> dict:
        starts, _, draw = next(one for one in self.scenes if when < one[1])
        return draw(when - starts)

    def load(self) -> None:
        self.films = {}
        for kind in ("join", "busy"):
            zero = json.loads((self.folder / f"{kind}-them/notes.json").read_text())["sound"]
            for side in ("me", "them"):
                self.films[f"{kind}-{side}"] = Film(self.folder, f"{kind}-{side}", zero)
        zero = json.loads((self.folder / "setup/notes.json").read_text())["frames"][0]
        self.films["setup"] = Film(self.folder, "setup", zero)


async def draw(edit: Edit, moments: list[float], names: list[Path]) -> None:
    async def serve(route) -> None:
        path = route.request.url.split("/film/")[1]
        root = REPO / "brand" if path.startswith("brand/") else edit.folder
        await route.fulfill(path=root / path.split("/", 1)[1])

    async with async_playwright() as play:

        async def work(first: int) -> None:
            browser = await play.chromium.launch(channel="chrome")
            page = await browser.new_page(viewport={"width": 1920, "height": 1080})
            await page.route("**/*.js*", lambda route: route.abort())
            await page.route("**/film/**", serve)
            await page.goto(f"{SITE}/welcome")
            await page.add_script_tag(content=(Path(__file__).parent / "stage.js").read_text())
            await page.evaluate(
                "async () => { for (const f of document.fonts) if (/baloo|mukta/i.test(f.family)) "
                "await f.load().catch(() => 0) }"
            )
            share = len(moments) / BROWSERS
            for at in range(int(first * share), int((first + 1) * share)):
                await page.evaluate("(now) => window.draw(now)", edit.at(moments[at]))
                await page.screenshot(path=names[at], type="jpeg", quality=96)
            await browser.close()

        await asyncio.gather(*(work(first) for first in range(BROWSERS)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut the video")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--at", type=float, nargs="+", help="draw only these moments")
    args = parser.parse_args()
    folder = args.folder.resolve()
    edit = Edit(folder)
    edit.load()
    edit.build()
    print(f"{edit.now:.1f} s:", ", ".join(f"{start:.1f}" for start, *_ in edit.scenes))
    if args.at:
        names = [folder / f"at-{when:05.1f}.jpg" for when in args.at]
        asyncio.run(draw(edit, args.at, names))
        return
    drawn = folder / "drawn"
    drawn.mkdir(exist_ok=True)
    for old in drawn.glob("*.jpg"):
        old.unlink()
    count = int(edit.now * FPS)
    asyncio.run(
        draw(edit, [n / FPS for n in range(count)], [drawn / f"{n:05}.jpg" for n in range(count)])
    )
    (OUT / "how-it-works.vtt").write_text(edit.captions())
    command = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", drawn / "%05d.jpg"]
    command += ["-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", edit.mix()]
    command += ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(RATE)]
    command += ["-c:v", "libx264", "-preset", "slow", "-crf", "25", "-tune", "animation"]
    command += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-ac", "1", "-shortest"]
    command += ["-map_metadata", "-1", "-movflags", "+faststart", OUT / "how-it-works.mp4"]
    subprocess.run(command, check=True)
    poster = ["ffmpeg", "-v", "error", "-y", "-i", drawn / f"{int(POSTER_AT * FPS):05}.jpg"]
    subprocess.run(
        [*poster, "-vf", "scale=1280:-1", "-q:v", "4", OUT / "how-it-works.jpg"], check=True
    )


if __name__ == "__main__":
    main()
