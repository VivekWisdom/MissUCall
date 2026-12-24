"""Clips rendered before they are needed. The cloned voice can only say the fixed opening."""

import base64
import hashlib
import logging
import os
from dataclasses import dataclass
from pathlib import Path

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from ..config import PRIVATE
from ..core import lines

logger = logging.getLogger("missucall.voice")

LANGUAGE = "hi-IN"
COMPANION_MODEL = "bulbul:v4-flash"
COMPANION_VOICE = "roopa_hi_companion"
CLIPS = PRIVATE / "clips"


@dataclass(frozen=True)
class Clip:
    text: str
    path: Path


def client() -> AsyncSarvamAI:
    return AsyncSarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], timeout=20)


def _path(voice: str, text: str) -> Path:
    digest = hashlib.sha256(f"{voice}\n{text}".encode()).hexdigest()[:24]
    return CLIPS / f"{digest}.wav"


def _save(path: Path, audio: str) -> None:
    CLIPS.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(f".{os.getpid()}.tmp")
    partial.write_bytes(base64.b64decode(audio))
    partial.replace(path)


async def companion_clip(sarvam: AsyncSarvamAI, text: str) -> Clip:
    path = _path(COMPANION_VOICE, text)
    if not path.exists():
        response = await sarvam.text_to_speech.convert(
            text=text, language_code=LANGUAGE, model=COMPANION_MODEL, speaker=COMPANION_VOICE
        )
        _save(path, response.audios[0])
    return Clip(text, path)


async def opening_clip(sarvam: AsyncSarvamAI, user: str, person: str, voice_id: str | None) -> Clip:
    """The opening in the user's cloned voice, or in Bulbul with wording that fits."""
    if voice_id:
        text = lines.opening(user, person, cloned=True)
        path = _path(voice_id, text)
        if path.exists():
            return Clip(text, path)
        try:
            response = await sarvam.voice_cloning.convert(
                voice_id=voice_id, text=text, language_code=LANGUAGE, enable_qc=True
            )
            _save(path, response.audio_b64 or response.audio)
            return Clip(text, path)
        except (ApiError, httpx.HTTPError) as error:
            logger.warning("cloned opening failed (%s), using Bulbul", type(error).__name__)
    return await companion_clip(sarvam, lines.opening(user, person, cloned=False))
