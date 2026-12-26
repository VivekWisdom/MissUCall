"""What the public page plays and quotes is what the app really says, in a stock voice."""

import re
import subprocess
from pathlib import Path

from missucall.config import VISITOR_NAMES
from missucall.core import lines
from missucall.core.language import MADE_UP_NAMES, OFFERED, Language

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = "web/public/example-opening.mp3"
AUDIO = ["wav", "mp3", "m4a", "ogg", "opus", "flac", "webm", "aac", "pcm"]


def test_the_example_opening_is_the_one_a_call_uses():
    words = (ROOT / "web/components/landing/words.ts").read_text(encoding="utf-8")
    shown = re.search(r"OPENING: .*?= \[(.*?)\n\];", words, re.DOTALL)[1]
    hindi = re.findall(r'\["(.+?)", ', shown)
    assert " ".join(hindi) == lines.opening(*VISITOR_NAMES, Language.HINDI, cloned=False)


def test_the_web_app_names_the_same_languages_and_made_up_people():
    words = (ROOT / "web/lib/call-languages.ts").read_text(encoding="utf-8")
    shown = re.findall(
        r'^  (\w\w): \{.*?you: "(.+?)",\s+them: "(.+?)"', words, re.DOTALL | re.MULTILINE
    )
    assert {Language(code): (you, them) for code, you, them in shown} == MADE_UP_NAMES
    assert set(OFFERED) == set(MADE_UP_NAMES)  # the landing page says that all of them work


def test_no_other_audio_is_in_git():
    listed = subprocess.run(
        ["git", "ls-files", *(f"*.{kind}" for kind in AUDIO)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert listed.stdout.split() == [EXAMPLE]


def test_every_line_of_the_example_has_a_start():
    words = (ROOT / "web/components/landing/words.ts").read_text(encoding="utf-8")
    starts = [float(n) for n in re.search(r"STARTS = \[(.*?)\]", words)[1].split(",")]
    opening = re.search(r"OPENING: .*?= \[(.*?)\n\];", words, re.DOTALL)[1]
    assert starts == sorted(starts) and starts[0] == 0
    assert len(starts) == opening.count("\n  [")
