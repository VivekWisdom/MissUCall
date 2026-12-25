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


def demo_names() -> tuple[str, str]:
    """The user and the practice person. Names come from .env, never from code."""
    return (
        os.environ.get("DEMO_USER_NAME") or "रोहन",
        os.environ.get("DEMO_PERSON_NAME") or "मौसी",
    )
