"""The product name must come from app.config.json and never be hard-coded. The AI has the same name."""

import re
from pathlib import Path

import pytest

from missucall.config import app_name
from missucall.core.language import Language
from missucall.core.words import CALL_WORDS

ROOT = Path(__file__).resolve().parents[2]
CODE = {".ts", ".tsx"}
SOURCES = {
    ROOT / "backend" / "src": {".py"},
    ROOT / "web" / "app": CODE,
    ROOT / "web" / "components": CODE,
    ROOT / "web" / "lib": {*CODE, ".json"},
    ROOT / "web" / "public": {".vtt"},
    ROOT / "mobile" / "src": CODE,
}
# "missucall" in small letters stays: it is the ID, which nobody sees.
OLD_NAMES = ["MissUCall", "Miss U"]

# What the AI was called before, in every script and however it was spelled. Joined to other letters it
# is a hidden name, such as `for_jumbo` or `ForJumbo`, and those stay.
OLD_AI = re.compile(
    r"(?<![A-Za-z_])Jumbo(?![A-Za-z_])"
    "|जंबो|जम्बो|জাম্ব|জম্ব|জাম্‌ব|જંબો|જમ્બો|ਜੰਬੋ|ਜੰਬ|ଜମ୍ବ|ଜଂବ|ஜம்ப|జంబ|జమ్బ|ಜಂಬ|ಜಮ್ಬ|ജംബ|ജമ്പ"
)
# The agent at Sarvam speaks these, and calls itself Jumbo for the rest of the call. They change
# together with it: see voice-agents/. Each file, with what those lines contain.
STILL_JUMBO = {
    "backend/src/missucall/core/ring_out.py": [
        "मैं जंबो हूँ, एक AI",
        "I'm Jumbo, an AI, calling for",
        "# The agent at Sarvam calls itself Jumbo",
    ],
    "backend/src/missucall/core/incoming.py": ["What the greeting says after \"I'm Jumbo, an AI."],
}


def files_with(text: str) -> list[str]:
    return [
        str(path.relative_to(ROOT))
        for folder, suffixes in SOURCES.items()
        for path in folder.rglob("*")
        if path.suffix in suffixes and text in path.read_text(encoding="utf-8")
    ]


def test_name_is_configured():
    assert app_name().strip()


def test_every_folder_is_looked_through():
    assert all(folder.is_dir() for folder in SOURCES)


def test_name_is_not_hard_coded():
    assert files_with(app_name()) == []


@pytest.mark.parametrize("old", OLD_NAMES)
def test_the_old_name_is_gone(old):
    assert old not in app_name()
    assert files_with(old) == []


def test_the_ais_old_name_is_gone():
    left = [
        f"{path.relative_to(ROOT)}:{number}"
        for folder, suffixes in SOURCES.items()
        for path in folder.rglob("*")
        if path.suffix in suffixes
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if OLD_AI.search(line)
        and not any(part in line for part in STILL_JUMBO.get(str(path.relative_to(ROOT)), []))
    ]
    assert left == []
    assert not OLD_AI.search((ROOT / "README.md").read_text(encoding="utf-8"))


def test_nothing_is_excused_for_no_reason():
    for file, parts in STILL_JUMBO.items():
        text = (ROOT / file).read_text(encoding="utf-8")
        assert all(part in text and OLD_AI.search(part) for part in parts), file


@pytest.mark.parametrize("language", Language)
def test_the_ai_is_called_the_same_wherever_people_meet_it(language):
    """On calls, on the user's screens, and on the page and in the app of the person called."""
    name = CALL_WORDS[language].companion
    assert not OLD_AI.search(name)
    if language is Language.ENGLISH:
        assert name == app_name()  # and the English screens take it from app.config.json too
        return
    code = language.value.split("-")[0]
    screens = "bn.ts" if code == "bn" else f"more/{code}.json"
    for file in (f"web/lib/words/{screens}", "web/lib/to-them.ts", "mobile/src/words.ts"):
        assert name in (ROOT / file).read_text(encoding="utf-8"), file


@pytest.mark.parametrize("file", ["README.md", "CITATION.cff"])
def test_the_documents_have_the_name(file):
    lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
    assert {f"# {app_name()}", f"title: {app_name()}"} & set(lines)
