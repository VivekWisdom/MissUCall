"""Fixed lines. No model writes, rewrites or skips these. Only names are filled in."""

COMPANION_NAME = "मीरा"

_OPENING_CLONED = (
    "नमस्ते {person}। यह {user} का AI असिस्टेंट है, जो उन्हीं की आवाज़ में बोल रहा है। क्या आपके पास कुछ मिनट हैं?"
)
# Used when the cloned voice is unavailable, so it must not claim to be their voice.
_OPENING_PLAIN = "नमस्ते {person}। यह {user} का AI असिस्टेंट है। क्या आपके पास कुछ मिनट हैं?"

_COMPANION_INTRO = (
    "नमस्ते {person}, मेरा नाम {name} है। मैं भी एक AI हूँ, इंसान नहीं। जब तक {user} नहीं आते, हम थोड़ी बात करें?"
)

STILL_THERE = "हेलो? क्या मेरी आवाज़ आ रही है?"
GOODBYE = "अच्छा, अब मैं फ़ोन रखती हूँ। अपना ध्यान रखिएगा। नमस्ते।"
TECHNICAL_GOODBYE = "माफ़ कीजिए, लाइन में कुछ दिक्कत आ गई है। हम बाद में फिर बात करेंगे। नमस्ते।"


def _name(value: str) -> str:
    """Names are data. Keep them to one short line so they can't change the script."""
    cleaned = " ".join(value.split())
    if not cleaned or len(cleaned) > 40 or any(c in cleaned for c in "।.!?<>[]{}"):
        raise ValueError("a name must be 1 to 40 characters with no sentence punctuation")
    return cleaned


def opening(user: str, person: str, *, cloned: bool) -> str:
    template = _OPENING_CLONED if cloned else _OPENING_PLAIN
    return template.format(user=_name(user), person=_name(person))


def companion_intro(user: str, person: str) -> str:
    return _COMPANION_INTRO.format(user=_name(user), person=_name(person), name=COMPANION_NAME)
