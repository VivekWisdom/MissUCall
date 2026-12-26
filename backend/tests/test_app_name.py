"""The product name must come from app.config.json and never be hard-coded."""

from pathlib import Path

import pytest

from missucall.config import app_name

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


@pytest.mark.parametrize("file", ["README.md", "CITATION.cff"])
def test_the_documents_have_the_name(file):
    lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
    assert {f"# {app_name()}", f"title: {app_name()}"} & set(lines)
