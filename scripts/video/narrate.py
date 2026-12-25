"""Speaks the narration in one of Sarvam's stock voices.

uv run --project backend scripts/video/narrate.py <folder>
"""

import asyncio
import sys
from pathlib import Path

from script import NARRATION

from missucall.core.language import Language, code
from missucall.sarvam import voice

NARRATOR, PACE = "shubh_en_narration", 1.2


async def main(folder: Path) -> None:
    client = voice.client()

    async def speak(name: str, text: str) -> None:
        path = voice.bulbul_path(NARRATOR, Language.ENGLISH, text, PACE)
        if not path.exists():
            made = await client.text_to_speech.convert(
                text=text,
                language_code=code(Language.ENGLISH),
                model=voice.COMPANION_MODEL,
                speaker=NARRATOR,
                pace=PACE,
            )
            voice._save(path, made.audios[0])
        (folder / f"say-{name}{path.suffix}").write_bytes(path.read_bytes())

    await asyncio.gather(*(speak(name, text) for name, text in NARRATION.items()))


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
