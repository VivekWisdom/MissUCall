"""The product name must come from app.config.json and never be hard-coded. The AI has the same name."""

import re
from pathlib import Path

import pytest

from missucall.config import app_name, app_site
from missucall.core.language import Language
from missucall.core.ring_out import opening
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


@pytest.mark.parametrize("address", ["elefonto.com", "vercel.app"])
def test_the_address_is_not_hard_coded(address):
    assert files_with(address) == []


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
    ]
    assert left == []
    for file in (ROOT / "README.md", *(ROOT / "voice-agents").glob("*.md")):
        assert not OLD_AI.search(file.read_text(encoding="utf-8")), file


def test_the_agent_on_the_phone_has_the_same_name():
    """Its words are copied by hand to the agent at Sarvam, so they are checked here."""
    hindi, english = CALL_WORDS[Language.HINDI].companion, app_name()
    greeting = (ROOT / "voice-agents/greeting.md").read_text(encoding="utf-8")
    assert f"नमस्ते! मैं {hindi} हूँ, एक AI।" in greeting
    assert f"Hello! I'm {english}, an AI." in greeting
    assert f"नमस्ते! मैं {hindi} हूँ, एक AI।" in opening("Asha", Language.HINDI)
    assert f"Hello! I'm {english}, an AI," in opening("Asha", Language.ENGLISH)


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


@pytest.mark.parametrize("file", ["README.md", "CITATION.cff", "docs/plan.md"])
def test_the_documents_have_the_main_address(file):
    text = (ROOT / file).read_text(encoding="utf-8")
    assert app_site() in text
    assert "missucall.vercel.app" not in text
    assert "VivekWisdom/MissUCall" not in text
