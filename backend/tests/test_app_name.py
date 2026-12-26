"""The product name must come from app.config.json and never be hard-coded. The AI has the same name."""

import re
import subprocess
from pathlib import Path

import pytest

from elefonto.config import app_name, app_site
from elefonto.core.language import Language
from elefonto.core.ring_out import opening
from elefonto.core.words import CALL_WORDS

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
# What the app was called first, however it is written.
OLD_NAME = re.compile(r"miss[ _-]?u[ _?-]*call|\bMiss U\b", re.IGNORECASE)
# The only places where it may still stand. Each file, with what those lines contain and why.
OLD_NAME_STAYS = {
    # Installed phone apps, both stores, Firebase and expo.dev know the app by it.
    "app.config.json": ['"phoneId": "missucall"'],
    "backend/tests/test_config.py": ['"phoneId": "missucall"', '"missucall://', "phone_id() == "],
    "mobile/src/app-config.test.ts": ['const known = "missucall"'],
    # The address of the project at LiveKit, which can't be renamed.
    "backend/livekit.toml": ["subdomain = "],
    # Names the database on your own computer. With another one, what is in it would seem gone.
    "supabase/config.toml": ["project_id = "],
}

# What the AI was called before, in every script and however it was spelled. Joined to other letters it
# is a hidden name, such as the column `for_jumbo`, and those stay.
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
    """The film's narrator says it, so its captions do too. After a new name they no longer match
    `script.py`, and a test in test_interpreter.py fails until the film is made again."""
    assert files_with(app_name()) == ["web/public/how-it-works.vtt"]


@pytest.mark.parametrize("address", ["elefonto.com", "vercel.app"])
def test_the_address_is_not_hard_coded(address):
    assert files_with(address) == []


def tracked() -> list[str]:
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    ours = str(Path(__file__).relative_to(ROOT))
    return [file for file in listed.stdout.split("\0") if file and file != ours]


def text_of(file: str) -> str:
    """Empty for a picture or a film."""
    try:
        return (ROOT / file).read_text(encoding="utf-8")
    except (UnicodeDecodeError, FileNotFoundError):  # deleted, but not committed yet
        return ""


def test_the_old_name_is_gone_from_the_whole_repo():
    files = tracked()
    assert len(files) > 300
    left = [file for file in files if OLD_NAME.search(file)]
    left += [
        f"{file}:{number}"
        for file in files
        for number, line in enumerate(text_of(file).splitlines(), 1)
        if OLD_NAME.search(line) and not any(part in line for part in OLD_NAME_STAYS.get(file, []))
    ]
    assert left == []


def test_the_old_name_is_excused_only_where_it_stands():
    for file, parts in OLD_NAME_STAYS.items():
        lines = [line for line in text_of(file).splitlines() if OLD_NAME.search(line)]
        assert all(any(part in line for line in lines) for part in parts), file


@pytest.mark.parametrize(
    "text",
    ["MissUCall", "missucall", "miss-u-call", "MISS_U_CALL", "Miss U? Call.", "app.missucall"],
)
def test_the_old_name_is_found_however_it_is_written(text):
    assert OLD_NAME.search(text)
    assert not OLD_NAME.search("a missed call")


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
    assert "vercel.app" not in text
