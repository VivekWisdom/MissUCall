"""M0 risk test: clone your own voice, speak the opening in Hindi, time the first audio.

    uv run --project backend scripts/m0_voice.py record
    uv run --project backend scripts/m0_voice.py run --user रोहन --person मम्मी
    uv run --project backend scripts/m0_voice.py delete

Audio and the voice ID stay in private/, which git ignores.
"""

import argparse
import asyncio
import base64
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
from sarvamai import AsyncSarvamAI, AudioOutput
from sarvamai.core.api_error import ApiError
from sarvamai.types.flush_signal import FlushSignal
from sarvamai.types.voice_cloning_configure_connection import (
    VoiceCloningConfigureConnection,
    VoiceCloningConfigureConnectionData,
)
from sarvamai.types.voice_cloning_send_text import VoiceCloningSendText, VoiceCloningSendTextData
from websockets.exceptions import WebSocketException

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private"
STATE = PRIVATE / "m0.json"
CONSENT_CLIP = PRIVATE / "consent.wav"
REFERENCE_CLIP = PRIVATE / "reference.wav"
LANGUAGE = "hi-IN"
SAMPLE_RATE = 24000

# Fixed text. Only the two names change. It must always say this is an AI.
OPENING = (
    "नमस्ते {person}। यह {user} का AI असिस्टेंट है, जो उन्हीं की आवाज़ में बोल रहा है। क्या आपके पास कुछ मिनट हैं?"
)


def load_env() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def load_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def save_state(state: dict) -> None:
    PRIVATE.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def describe(error: ApiError) -> str:
    """Status, code and any clip-quality reasons. Never the request text or the key."""
    body = error.body if isinstance(error.body, dict) else {}
    detail = body.get("error") if isinstance(body.get("error"), dict) else {}
    reasons = "; ".join(detail.get("failure_reasons") or [])
    return " ".join(filter(None, [f"HTTP {error.status_code}", detail.get("code"), reasons]))


def capture(path: Path, seconds: int) -> None:
    input("Press Enter to start recording.")
    print(f"Recording for {seconds} seconds. Speak now.")
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "avfoundation"]
    command += ["-i", ":default", "-t", str(seconds), "-ac", "1", "-ar", "24000", str(path)]
    subprocess.run(command, check=True)
    subprocess.run(["afplay", str(path)], check=False)


def record() -> None:
    PRIVATE.mkdir(exist_ok=True)
    print("You may clone only your own voice.")
    if input("Type YES if this is your own voice and you agree to clone it: ").strip() != "YES":
        sys.exit("Stopped. Nothing was recorded.")

    print('\n1 of 2. Say: "This is my own voice, and I agree to clone it for this app."')
    capture(CONSENT_CLIP, 7)
    print(
        "\n2 of 2. Talk for the whole 14 seconds, warmly, as if to a relative you like."
        "\nThe clone copies your pace and mood. Use a quiet room."
    )
    capture(REFERENCE_CLIP, 14)

    state = load_state()
    state["consent_at"] = datetime.now(UTC).isoformat()
    save_state(state)
    print("\nSaved. If either clip sounded wrong, run this again. Next: the run command.")


async def first_audio_http(client: AsyncSarvamAI, voice_id: str, text: str) -> float:
    start = time.perf_counter()
    first = None
    async for chunk in client.voice_cloning.convert_stream(
        voice_id=voice_id,
        text=text,
        language_code=LANGUAGE,
        output_audio_codec="linear16",
        speech_sample_rate=SAMPLE_RATE,
    ):
        if chunk and first is None:
            first = time.perf_counter() - start
    if first is None:
        raise RuntimeError("no audio returned")
    return first


async def first_audio_ws(client: AsyncSarvamAI, voice_id: str, text: str) -> tuple[float, float]:
    """Seconds from connecting, and from sending the text, to the first audio."""
    connecting = time.perf_counter()
    async with client.voice_cloning_streaming.connect() as ws:
        settings = VoiceCloningConfigureConnectionData(
            voice_id=voice_id,
            target_language_code=LANGUAGE,
            output_audio_codec="linear16",
            speech_sample_rate=SAMPLE_RATE,
        )
        await ws.configure(VoiceCloningConfigureConnection(data=settings))
        sending = time.perf_counter()
        await ws.convert(VoiceCloningSendText(data=VoiceCloningSendTextData(text=text)))
        await ws.flush(FlushSignal())
        while True:
            message = await asyncio.wait_for(ws.recv(), timeout=15)
            if isinstance(message, AudioOutput) and base64.b64decode(message.data.audio):
                now = time.perf_counter()
                return now - connecting, now - sending


async def check_expressive_model(key: str) -> None:
    """Is Sarvam's latest TTS model enabled? Its ID is confidential, so never print it."""
    model = os.environ.get("SARVAM_EXPRESSIVE_TTS_MODEL")
    if not model:
        print("Latest TTS model: not checked (SARVAM_EXPRESSIVE_TTS_MODEL is empty)")
        return
    body = {
        "model": model,
        "text": "<happy>नमस्ते! आप कैसी हैं?",
        "language_code": LANGUAGE,
        "speaker": "roopa_hi_companion",
    }
    async with httpx.AsyncClient(timeout=90) as http:
        start = time.perf_counter()
        response = await http.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": key},
            json=body,
        )
        seconds = time.perf_counter() - start
    if response.status_code == 200:
        out = PRIVATE / "expressive.wav"
        out.write_bytes(base64.b64decode(response.json()["audios"][0]))
        print(f"Latest TTS model: enabled, {seconds:.2f} s for a full clip, saved to {out}")
    elif response.status_code == 422:
        print("Latest TTS model: HTTP 422, probably not enabled. Ask your Sarvam contact.")
    else:
        print(f"Latest TTS model: failed with HTTP {response.status_code}")


async def run(user: str, person: str, tries: int) -> None:
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        sys.exit("SARVAM_API_KEY is missing. Add it to .env.")
    state = load_state()
    if not state.get("consent_at") or not REFERENCE_CLIP.exists():
        sys.exit("No recorded consent. Run the record command first.")

    client = AsyncSarvamAI(api_subscription_key=key, timeout=60)
    if not state.get("voice_id"):
        try:
            created = await client.voice_cloning.create_voice(
                file=(REFERENCE_CLIP.name, REFERENCE_CLIP.read_bytes(), "audio/wav"),
                name="m0-test",
                language=LANGUAGE,
            )
        except ApiError as error:
            sys.exit(f"Cloning failed: {describe(error)}")
        state["voice_id"] = created.data.voice_id
        save_state(state)
    print("Voice cloning: enabled, voice ready")

    text = OPENING.format(user=user, person=person)
    failed = False

    try:
        start = time.perf_counter()
        response = await client.voice_cloning.convert(
            voice_id=state["voice_id"],
            text=text,
            language_code=LANGUAGE,
            enable_qc=True,
            enable_cached_responses=False,
        )
        seconds = time.perf_counter() - start
        out = PRIVATE / "opening.wav"
        out.write_bytes(base64.b64decode(response.audio_b64 or response.audio))
        print(f"Full clip with quality check: {seconds:.2f} s, saved to {out}")
    except ApiError as error:
        failed = True
        print(f"Full clip failed: {describe(error)}")

    http_times, ws_cold, ws_warm = [], [], []
    for _ in range(tries):
        try:
            http_times.append(await first_audio_http(client, state["voice_id"], text))
            cold, warm = await first_audio_ws(client, state["voice_id"], text)
            ws_cold.append(cold)
            ws_warm.append(warm)
        except ApiError as error:
            failed = True
            print(f"Streaming attempt failed: {describe(error)}")
        except (RuntimeError, TimeoutError, httpx.HTTPError, WebSocketException) as error:
            failed = True
            print(f"Streaming attempt failed: {type(error).__name__}")

    print(f"\nTime to first audio, {tries} attempts each:")
    for label, values in (
        ("HTTP stream", http_times),
        ("WebSocket, including connecting", ws_cold),
        ("WebSocket, already connected", ws_warm),
    ):
        if values:
            each = ", ".join(f"{v:.2f}" for v in values)
            print(f"  {label}: median {statistics.median(values):.2f} s ({each})")
        else:
            print(f"  {label}: no successful attempts")

    print()
    try:
        await check_expressive_model(key)
    except httpx.HTTPError as error:
        print(f"Latest TTS model: failed, {type(error).__name__}")
    if failed:
        sys.exit("\nSome steps failed. See above.")


async def delete() -> None:
    state = load_state()
    if not state.get("voice_id"):
        sys.exit("There is no saved voice to delete.")
    client = AsyncSarvamAI(api_subscription_key=os.environ.get("SARVAM_API_KEY", ""))
    try:
        await client.voice_cloning.delete_voice(state["voice_id"])
    except ApiError as error:
        sys.exit(f"Delete failed: {describe(error)}")
    del state["voice_id"]
    save_state(state)
    print("Deleted the cloned voice at Sarvam. Your recordings are still in private/.")


def main() -> None:
    parser = argparse.ArgumentParser(description="M0 voice cloning risk test")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("record", help="record consent and a reference clip")
    run_parser = commands.add_parser("run", help="clone, speak the opening, measure")
    run_parser.add_argument("--user", default="रोहन", help="your name, in Devanagari")
    run_parser.add_argument("--person", default="मम्मी", help="their name, in Devanagari")
    run_parser.add_argument("--tries", type=int, default=3)
    commands.add_parser("delete", help="delete the cloned voice at Sarvam")
    args = parser.parse_args()

    load_env()
    if args.command == "record":
        record()
    elif args.command == "run":
        asyncio.run(run(args.user, args.person, args.tries))
    else:
        asyncio.run(delete())


if __name__ == "__main__":
    main()
