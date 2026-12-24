"""Remembers "stop calling me". A small local file until the database exists (M3)."""

import json
from datetime import UTC, datetime

from .config import PRIVATE

STOPS = PRIVATE / "stopped.json"


def calls_are_stopped() -> bool:
    return STOPS.exists()


def stop_calls() -> None:
    STOPS.parent.mkdir(exist_ok=True)
    STOPS.write_text(json.dumps({"stopped_at": datetime.now(UTC).isoformat()}), encoding="utf-8")
