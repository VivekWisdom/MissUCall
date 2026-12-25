"""Fixed lines. No model writes, rewrites or skips these. Only names are filled in.

Wording avoids gendered verbs for the user, because we don't know their gender.
"""

from .flow import Line

COMPANION_NAME = "मीरा"

_OPENING_CLONED = (
    "नमस्ते {person}। यह {user} का AI असिस्टेंट है, जो उन्हीं की आवाज़ में बोल रहा है। क्या आपके पास कुछ मिनट हैं?"
)
# Used when the cloned voice is unavailable, so it must not claim to be their voice.
_OPENING_PLAIN = "नमस्ते {person}। यह {user} का AI असिस्टेंट है। क्या आपके पास कुछ मिनट हैं?"

# Everything after the opening is spoken by the companion, never in the cloned voice.
_COMPANION = {
    Line.ASK_AGAIN: "माफ़ कीजिए, मैं ठीक से समझ नहीं पाई। क्या अभी कुछ मिनट बात हो सकती है?",
    Line.WHO_I_AM: (
        "मैं {name} हूँ, एक AI असिस्टेंट। मैं {user} नहीं हूँ, और इंसान भी नहीं। "
        "मैंने {user} की तरफ़ से फ़ोन किया है। क्या अभी कुछ मिनट बात हो सकती है?"
    ),
    Line.HOLD: ("बहुत अच्छा! मैं {name} हूँ, एक AI असिस्टेंट। एक मिनट रुकिए, मैं {user} को बुलाती हूँ।"),
    Line.STILL_HOLDING: "बस थोड़ा और रुकिए।",
    # Short, because two people are waiting to talk.
    Line.HANDOVER: "लीजिए, {user} लाइन पर हैं।",
    Line.ASK_SHARE: ("ठीक है। जाने से पहले बताइए, क्या मैं ये बातें {user} को बता दूँ, या कुछ हमारे बीच ही रखूँ?"),
    Line.ASK_SHARE_AGAIN: "माफ़ कीजिए, समझ नहीं पाई। क्या मैं ये बातें {user} को बता सकती हूँ?",
    Line.SHARE_NOTED: "ठीक है, जैसा आपने कहा। बात करके अच्छा लगा। अपना ध्यान रखिएगा। नमस्ते।",
    Line.KEPT: "ठीक है, {user} को इनमें से कुछ नहीं बताऊँगी। अपना ध्यान रखिएगा। नमस्ते।",
    Line.ASK_TIME: "कोई बात नहीं। फिर कब फ़ोन करना ठीक रहेगा?",
    Line.TIME_NOTED: "ठीक है, मैं {user} को बता दूँगी। अपना ध्यान रखिएगा। नमस्ते।",
    Line.ANOTHER_TIME: "कोई बात नहीं, फिर कभी बात करेंगे। अपना ध्यान रखिएगा। नमस्ते।",
    Line.WRONG_PERSON: "माफ़ कीजिए, गलत जगह फ़ोन लग गया। नमस्ते।",
    Line.STOP_CONFIRMED: ("ठीक है, अब हम आपको फ़ोन नहीं करेंगे। परेशानी के लिए माफ़ कीजिए। नमस्ते।"),
    Line.EMERGENCY: (
        "यह emergency लग रही है। अभी एक सौ बारह पर फ़ोन कीजिए। एक, एक, दो। "
        "मैं यह फ़ोन रख रही हूँ, और {user} को ख़बर दे रही हूँ।"
    ),
    Line.STILL_THERE: "हेलो? क्या मेरी आवाज़ आ रही है?",
    Line.GOODBYE: "अच्छा, अब मैं फ़ोन रखती हूँ। अपना ध्यान रखिएगा। नमस्ते।",
    Line.TECHNICAL: "माफ़ कीजिए, लाइन में कुछ दिक्कत आ गई है। हम बाद में फिर बात करेंगे। नमस्ते।",
}


# The introduction says what the user will be told, before they say anything.
_INTRO = "लगता है {user} अभी व्यस्त हैं। मैं {name} हूँ, एक AI, इंसान नहीं। "
_INTRO_TELLS = "हमारी बातें मैं {user} को बताऊँगी। "
_INTRO_TELLS_MOOD = "हमारी बातें, और बातों से आपका मन कैसा लगा, मैं {user} को बताऊँगी। "
_INTRO_PRIVATE = "जो न बताना हो, बस कह दीजिए।"
_INTRO_QUESTION = " आज का दिन कैसा रहा?"


def _name(value: str) -> str:
    """Names are data. Keep them to one short line so they can't change the script."""
    cleaned = " ".join(value.split())
    if not cleaned or len(cleaned) > 40 or any(c in cleaned for c in "।.!?<>[]{}"):
        raise ValueError("a name must be 1 to 40 characters with no sentence punctuation")
    return cleaned


def opening(user: str, person: str, *, cloned: bool) -> str:
    template = _OPENING_CLONED if cloned else _OPENING_PLAIN
    return template.format(user=_name(user), person=_name(person))


def companion_lines(
    user: str, *, tell_mood: bool = True, returning: bool = False
) -> dict[Line, str]:
    """Every fixed line except the opening.

    `tell_mood` adds that the user gets a mood note. When she is `returning`, she asks about
    something from an earlier call instead of the usual first question.
    """
    values = {"user": _name(user), "name": COMPANION_NAME}
    intro = _INTRO + (_INTRO_TELLS_MOOD if tell_mood else _INTRO_TELLS) + _INTRO_PRIVATE
    if not returning:
        intro += _INTRO_QUESTION
    texts = _COMPANION | {Line.COMPANION_INTRO: intro}
    return {line: text.format(**values) for line, text in texts.items()}
