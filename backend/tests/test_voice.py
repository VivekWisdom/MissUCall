"""If cloning fails, the call opens in Bulbul and no longer claims to be the user's voice."""

import asyncio
import base64
import io
import wave
from types import SimpleNamespace

import pytest
from sarvamai.core.api_error import ApiError

from missucall.core import lines
from missucall.core.language import Language
from missucall.core.openings import Style, Voice
from missucall.sarvam import voice


def wav(seconds: float) -> bytes:
    made = io.BytesIO()
    with wave.open(made, "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(8000)
        clip.writeframes(bytes(int(seconds * 8000) * 2))
    return made.getvalue()


AUDIO = base64.b64encode(b"audio").decode()


class FakeSarvam:
    def __init__(self, clone_works: bool):
        self.clone_works = clone_works
        self.said: list[tuple[str, str]] = []
        self.spoke: list[tuple[str, str | None]] = []  # language and speaker
        self.hears = SimpleNamespace(transcript="", language_code="hi-IN")
        self.created: list[str] = []  # the language each clone was made from
        self.delete_fails: int | None = None
        self.deleted: list[str] = []
        self.voice_cloning = SimpleNamespace(
            convert=self._clone, delete_voice=self._delete, create_voice=self._create
        )
        self.speech_to_text = SimpleNamespace(transcribe=self._hear)
        self.text_to_speech = SimpleNamespace(convert=self._bulbul)

    async def _hear(self, *, language_code, **_):
        assert language_code == "unknown"
        return self.hears

    async def _create(self, *, language, **_):
        self.created.append(language)
        return SimpleNamespace(data=SimpleNamespace(voice_id="svc-new"))

    async def _clone(self, *, text, language_code, **_):
        if not self.clone_works:
            raise ApiError(status_code=503)
        self.spoke.append((language_code, None))
        self.said.append(("clone", text))
        return SimpleNamespace(audio_b64=AUDIO, audio=None)

    async def _delete(self, voice_id):
        self.deleted.append(voice_id)
        if self.delete_fails:
            raise ApiError(status_code=self.delete_fails)

    async def _bulbul(self, *, text, language_code, speaker, **_):
        self.spoke.append((language_code, speaker))
        self.said.append(("bulbul", text))
        return SimpleNamespace(audios=[AUDIO])


@pytest.fixture(autouse=True)
def clips(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "CLIPS", tmp_path)


WARM, HAPPY = Voice(Style.WARM, "svc-warm"), Voice(Style.HAPPY, "svc-happy")


HINDI, ENGLISH, BENGALI = Language.HINDI, Language.ENGLISH, Language.BENGALI


def render(sarvam, voices=(WARM,), style=Style.WARM, language=HINDI):
    return asyncio.run(voice.opening_clip(sarvam, "रोहन", "मम्मी", voices, style, language))


def test_cloned_opening_is_rendered_once_and_reused():
    sarvam = FakeSarvam(clone_works=True)
    assert render(sarvam) == render(sarvam)
    assert [who for who, _ in sarvam.said] == ["clone"]


@pytest.mark.parametrize(("works", "voices"), [(False, (WARM,)), (True, ())])
def test_fallback_does_not_claim_their_voice(works, voices):
    sarvam = FakeSarvam(clone_works=works)
    clip = render(sarvam, voices)
    assert [who for who, _ in sarvam.said] == ["bulbul"]
    assert "AI असिस्टेंट" in clip.text
    assert "आवाज़" not in clip.text


def test_the_wording_follows_the_voice_that_speaks():
    clip = render(FakeSarvam(clone_works=True), (HAPPY,), Style.SAD)
    assert clip.text == lines.opening("रोहन", "मम्मी", HINDI, Style.HAPPY, cloned=True)


@pytest.mark.parametrize("status", [None, 404])
def test_deleting_a_voice_deletes_it_at_sarvam_and_all_it_said(status):
    sarvam = FakeSarvam(clone_works=True)
    path = render(sarvam).path
    sarvam.delete_fails = status
    asyncio.run(voice.forget(sarvam, WARM.voice_id))
    assert sarvam.deleted == [WARM.voice_id]
    assert not path.exists()


def test_a_voice_sarvam_did_not_delete_is_not_reported_as_gone():
    sarvam = FakeSarvam(clone_works=True)
    sarvam.delete_fails = 503
    with pytest.raises(ApiError):
        asyncio.run(voice.forget(sarvam, WARM.voice_id))


@pytest.mark.parametrize("seconds", [2, 40])
def test_recordings_of_the_wrong_length_are_refused(seconds):
    with pytest.raises(voice.BadRecording):
        voice.check_recording(wav(seconds))
    voice.check_recording(wav(12))


def test_a_file_that_is_not_a_recording_is_refused():
    with pytest.raises(voice.BadRecording):
        voice.check_recording(b"not audio")


def test_on_a_host_the_cloned_opening_is_deleted_after_use(monkeypatch):
    monkeypatch.setattr(voice.config, "HOSTED", True)
    sarvam = FakeSarvam(clone_works=True)
    one, two = (
        asyncio.run(voice.cloned_opening(sarvam, "रोहन", "मम्मी", WARM, HINDI)) for _ in range(2)
    )
    assert one.path != two.path  # one call ending can't cut off another
    voice.drop(one)
    assert not one.path.exists() and two.path.exists()


@pytest.mark.parametrize(
    ("language", "code", "speaker"),
    [
        (HINDI, "hi-IN", "roopa_hi_companion"),
        (ENGLISH, "en-IN", "roopa_en_conversational"),
        (BENGALI, "bn-IN", "roopa_bn_conversational"),
        (Language.TAMIL, "ta-IN", "roopa_hi_companion"),
        (Language.ODIA, "od-IN", "roopa_hi_companion"),
    ],
)
def test_every_clip_is_spoken_in_the_language_of_the_call(language, code, speaker):
    sarvam = FakeSarvam(clone_works=True)
    render(sarvam, language=language)
    render(sarvam, voices=(), language=language)
    asyncio.run(voice.companion_clip(sarvam, "same words", language))
    assert sarvam.spoke == [(code, None), (code, speaker), (code, speaker)]


def test_a_clip_is_never_reused_in_another_language():
    sarvam = FakeSarvam(clone_works=True)
    clips = [asyncio.run(voice.companion_clip(sarvam, "AI", each)) for each in Language]
    clips += [render(sarvam, language=each) for each in Language]
    assert len({clip.path for clip in clips}) == 2 * len(Language)


@pytest.mark.parametrize(
    ("heard", "told"), [("bn-IN", "bn-IN"), ("en-IN", "en-IN"), ("ur-IN", "hi-IN"), (None, "hi-IN")]
)
def test_a_voice_is_saved_with_the_language_it_was_recorded_in(heard, told):
    sarvam = FakeSarvam(clone_works=True)
    sarvam.hears.language_code = heard
    assert asyncio.run(voice.clone(sarvam, wav(12), Style.WARM)) == "svc-new"
    assert sarvam.created == [told]
