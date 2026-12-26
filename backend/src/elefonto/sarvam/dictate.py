"""Sarvam Dictate: what the user says becomes finished text, and fills in a form.

The recording goes there and nowhere else. The SDK has no method for it yet, so this is plain HTTP.
"""

import asyncio
import json
import os
from collections.abc import Iterable
from dataclasses import dataclass

import httpx

URL = "https://api.sarvam.ai/v2/dictate"
SECONDS = 20
RETRY_AFTER = 1.0  # seconds; what its page says to wait when it is busy
BUSY = {429, 503}


@dataclass(frozen=True)
class Written:
    text: str  # empty if nobody spoke
    rough: bool  # it couldn't be tidied up, so this is exactly what was heard
    form: str | None = None  # JSON, still to be checked


async def write_down(clip: bytes, names: Iterable[str], rules: str | None = None) -> Written:
    """`names` are the people the user has, so that they are spelled the same way."""
    fields = {}
    if words := [{"word": name} for name in dict.fromkeys(names)]:
        fields["vocabulary"] = json.dumps(words, ensure_ascii=False)
    if rules:
        fields["output_rules"] = rules
    headers = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
    async with httpx.AsyncClient(headers=headers, timeout=SECONDS) as http:
        for last in (False, True):
            response = await http.post(
                URL, data=fields, files={"file": ("said.wav", clip, "audio/wav")}
            )
            if response.status_code not in BUSY or last:
                break
            await asyncio.sleep(RETRY_AFTER)
    response.raise_for_status()
    found = response.json()
    output = found.get("output") or {}
    return Written(
        text=(found.get("text") or "").strip(),
        rough=found.get("degraded") is not None,
        form=None if output.get("degraded") else output.get("text"),
    )
