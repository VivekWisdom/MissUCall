"""If cloning fails, the call opens in Bulbul and no longer claims to be the user's voice."""

import asyncio
import base64
from types import SimpleNamespace

import pytest
from sarvamai.core.api_error import ApiError

from missucall.sarvam import voice

AUDIO = base64.b64encode(b"audio").decode()


class FakeSarvam:
    def __init__(self, clone_works: bool):
        self.clone_works = clone_works
        self.said: list[tuple[str, str]] = []
        self.voice_cloning = SimpleNamespace(convert=self._clone)
        self.text_to_speech = SimpleNamespace(convert=self._bulbul)

    async def _clone(self, *, text, **_):
        if not self.clone_works:
            raise ApiError(status_code=503)
        self.said.append(("clone", text))
        return SimpleNamespace(audio_b64=AUDIO, audio=None)

    async def _bulbul(self, *, text, **_):
        self.said.append(("bulbul", text))
        return SimpleNamespace(audios=[AUDIO])


@pytest.fixture(autouse=True)
def clips(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "CLIPS", tmp_path)


def render(sarvam, voice_id="svc-1"):
    return asyncio.run(voice.opening_clip(sarvam, "रोहन", "मौसी", voice_id))


def test_cloned_opening_is_rendered_once_and_reused():
    sarvam = FakeSarvam(clone_works=True)
    assert render(sarvam) == render(sarvam)
    assert [who for who, _ in sarvam.said] == ["clone"]


@pytest.mark.parametrize(("works", "voice_id"), [(False, "svc-1"), (True, None)])
def test_fallback_does_not_claim_their_voice(works, voice_id):
    sarvam = FakeSarvam(clone_works=works)
    clip = render(sarvam, voice_id)
    assert [who for who, _ in sarvam.said] == ["bulbul"]
    assert "AI असिस्टेंट" in clip.text
    assert "आवाज़" not in clip.text
