"""App-wide settings. The product name, its ID and its address live only in app.config.json at the repo root."""

import json
import os
import tempfile
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from .core.language import MADE_UP_NAMES, Language

NAME_FILE = "app.config.json"


def _root() -> Path:
    """The folder with app.config.json: the repo, or wherever the host put a copy of it."""
    return next(
        folder for folder in Path(__file__).resolve().parents if (folder / NAME_FILE).exists()
    )


ROOT = _root()
CONFIG_PATH = ROOT / NAME_FILE
HOSTED = os.environ.get("HOSTED") == "1"  # set on Vercel and LiveKit Cloud, never locally
# Recordings and rendered clips. Ignored by git. A host only lets us write to its temp folder.
PRIVATE = Path(tempfile.gettempdir()) / "private" if HOSTED else ROOT / "private"

load_dotenv(ROOT / ".env")


@lru_cache
def _app() -> dict[str, str]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def app_name() -> str:
    """What people see."""
    return _app()["name"]


def app_id() -> str:
    """For hidden names that are ours alone, such as the voice agent's."""
    return _app()["id"]


def phone_id() -> str:
    """What installed phone apps, both stores, Firebase and expo.dev know the app by. It never changes:
    with another one it would be another app, and links to the installed one would open nothing."""
    return _app()["phoneId"]


def app_site() -> str:
    """The main address. Only for what has no visitor: their links keep the address they are on."""
    return _app()["site"]


def agent_name() -> str:
    """The name LiveKit uses to send a call to our worker.

    Vercel and LiveKit must agree on it, or no call gets the AI. So it comes from the ID, never the
    name. A worker on someone's computer has another name, so it never answers a real visitor's call.
    """
    return f"{app_id()}-call" + ("" if HOSTED else "-local")


def local_owner() -> bool:
    """On your own computer, whoever opens the app is the owner. Ignored on a host."""
    return os.environ.get("LOCAL_OWNER") == "1" and not HOSTED


def owner_code() -> str | None:
    """Lets the owner into their own space on the public link. Too short a code is ignored."""
    code = os.environ.get("OWNER_CODE") or ""
    return code if len(code) >= 24 else None


VISITOR_NAMES = MADE_UP_NAMES[Language.HINDI]  # a visitor must never see the owner's


def demo_names() -> tuple[str, str]:
    """The owner and their practice person. Names come from .env, never from code."""
    return (
        os.environ.get("DEMO_USER_NAME") or VISITOR_NAMES[0],
        os.environ.get("DEMO_PERSON_NAME") or VISITOR_NAMES[1],
    )
