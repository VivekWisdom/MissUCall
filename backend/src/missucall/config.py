"""App-wide settings. The product name lives only in app.config.json at the repo root."""

import json
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = ROOT / "app.config.json"
PRIVATE = ROOT / "private"  # recordings and rendered clips; ignored by git

load_dotenv(ROOT / ".env")


@lru_cache
def app_name() -> str:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["name"]


def agent_name() -> str:
    """The name LiveKit uses to send a call to our worker."""
    return f"{app_name().lower()}-call"


def local_owner() -> bool:
    """On your own computer, whoever opens the app is the owner. Never set this on a server."""
    return os.environ.get("LOCAL_OWNER") == "1"


def owner_code() -> str | None:
    """Lets the owner into their own space on the public link. Too short a code is ignored."""
    code = os.environ.get("OWNER_CODE") or ""
    return code if len(code) >= 24 else None


VISITOR_NAMES = ("रोहन", "मौसी")  # made up: a visitor must never see the owner's


def demo_names() -> tuple[str, str]:
    """The owner and their practice person. Names come from .env, never from code."""
    return (
        os.environ.get("DEMO_USER_NAME") or VISITOR_NAMES[0],
        os.environ.get("DEMO_PERSON_NAME") or VISITOR_NAMES[1],
    )
