"""The product name must come from app.config.json and never be hard-coded."""

from pathlib import Path

from missucall.config import app_name

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    ROOT / "backend" / "src": {".py"},
    ROOT / "web" / "app": {".ts", ".tsx"},
    ROOT / "web" / "components": {".ts", ".tsx"},
    ROOT / "web" / "lib": {".ts", ".tsx"},
}


def test_name_is_configured():
    assert app_name().strip()


def test_name_is_not_hard_coded():
    offenders = [
        str(path.relative_to(ROOT))
        for folder, suffixes in SOURCES.items()
        for path in folder.rglob("*")
        if path.suffix in suffixes and app_name() in path.read_text(encoding="utf-8")
    ]
    assert offenders == []
