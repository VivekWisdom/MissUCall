"""Can people hear the numbers the AI says? Five made-up lines in each language.

The AI's own voice and pace speak a time, a date and amounts. Saaras writes down what it hears, and
plain code compares. What doesn't match is saved to listen to: Saaras may be the one that is wrong.

Usage: uv run --project backend scripts/eval_spoken_numbers.py [--language ta] [--show] [--pretend]
About 110 short Sarvam requests for all languages, 10 for one, so ask first. Not during live calls.
`--pretend` calls nothing: it only shows that the script and its report work.
"""

import argparse
import asyncio
import logging
import shutil
from pathlib import Path

from eval_numbers import ENGLISH, EXPECTED, OTHERS

from missucall.config import PRIVATE
from missucall.core.language import Language, code
from missucall.core.numbers import days_in, found_in, in_digits
from missucall.sarvam import voice

APART = 0.6  # seconds between lines
CHOSEN = (0, 2, 3, 6, 8)  # 8:45, Monday at 10:30, the 14th, ₹1200 on the 21st, 72 on Sunday
SAVED = PRIVATE / "spoken_numbers"  # never in git


def lines_in(language: Language) -> list[str]:
    lines = ENGLISH if language is Language.ENGLISH else OTHERS[language].splitlines()
    return [lines[at] for at in CHOSEN]


def judge(heard: str, language: Language, numbers: set[str], day: int | None) -> str:
    """ "in words" is for the reader: no digits doesn't mean that it was said wrong."""
    found, days = found_in(in_digits(heard, language)), days_in(heard, language)
    if day is not None and days and days != {day}:
        return "WRONG"
    if not found:
        return "in words" if heard.strip() else "nothing heard"
    return "right" if found == numbers else "WRONG"


class Sarvam:
    def __init__(self) -> None:
        self.client = voice.client()

    async def speak(self, line: str, language: Language) -> Path:
        return (await voice.companion_clip(self.client, line, language)).path

    async def hear(self, clip: Path, language: Language, _line: str) -> str:
        response = await self.client.speech_to_text.transcribe(
            file=(clip.name, clip.read_bytes(), "audio/wav"),
            model="saaras:v4",
            language_code=code(language),
        )
        return response.transcript or ""


class Pretend:
    """Hears each line as it is, but the last one with another number."""

    async def speak(self, _line: str, _language: Language) -> None:
        return None

    async def hear(self, _clip: None, _language: Language, line: str) -> str:
        return line.replace("72", "27").replace("seventy two", "twenty seven")


async def main(languages: list[Language], show: bool, sarvam: Sarvam | Pretend) -> None:
    totals: dict[str, int] = {}
    for language in languages:
        counts: dict[str, int] = {}
        for at, line in zip(CHOSEN, lines_in(language), strict=True):
            clip = await sarvam.speak(line, language)
            heard = await sarvam.hear(clip, language, line)
            result = judge(heard, language, *EXPECTED[at])
            counts[result] = counts.get(result, 0) + 1
            totals[result] = totals.get(result, 0) + 1
            if show or result != "right":
                print(f"  {language} {result}: {line} -> {heard}")
            if clip and result != "right":
                SAVED.mkdir(parents=True, exist_ok=True)
                shutil.copy(clip, SAVED / f"{language}-{at}.wav")
            if clip:
                await asyncio.sleep(APART)
        print(f"{language}: {counts}")
    print(f"all: {totals}")
    if SAVED.exists():
        print(f"to listen to: {SAVED}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="How spoken numbers sound")
    parser.add_argument("--language", type=Language, choices=list(Language))
    parser.add_argument("--show", action="store_true", help="print every line")
    parser.add_argument("--pretend", action="store_true", help="call nothing")
    chosen = parser.parse_args()
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(
        main(
            [chosen.language] if chosen.language else list(Language),
            chosen.show,
            Pretend() if chosen.pretend else Sarvam(),
        )
    )
