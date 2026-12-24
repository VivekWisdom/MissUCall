"""App-wide settings. The product name lives only in app.config.json at the repo root."""

import json
from functools import lru_cache
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parents[3] / "app.config.json"


@lru_cache
def app_name() -> str:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["name"]
