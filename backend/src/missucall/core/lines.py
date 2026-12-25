"""Fixed lines. No model writes, rewrites or skips these. Only names are filled in.

Wording avoids gendered verbs for the user, because we don't know their gender.
"""

from dataclasses import dataclass

from . import openings
from .flow import Line
from .language import Language
from .openings import Style

COMPANION_NAME = {Language.HINDI: "जंबो", Language.ENGLISH: "Jumbo", Language.BENGALI: "জাম্বো"}

# Everything after the opening is spoken by the companion, never in the cloned voice.
COMPANION = {
    Language.HINDI: {
        Line.ASK_AGAIN: "माफ़ कीजिए, मैं ठीक से समझ नहीं पाई। क्या अभी कुछ मिनट बात हो सकती है?",
        Line.WHO_I_AM: (
            "मैं {name} हूँ, एक AI असिस्टेंट। मैं {user} नहीं हूँ, और इंसान भी नहीं। "
            "मैंने {user} की तरफ़ से फ़ोन किया है। क्या अभी कुछ मिनट बात हो सकती है?"
        ),
        Line.HOLD: ("बहुत अच्छा! मैं {name} हूँ, एक AI असिस्टेंट। एक मिनट रुकिए, मैं {user} को बुलाती हूँ।"),
        Line.STILL_HOLDING: "बस थोड़ा और रुकिए।",
        # Short, because two people are waiting to talk.
        Line.HANDOVER: "लीजिए, {user} लाइन पर हैं।",
        Line.ASK_SHARE: (
            "ठीक है। जाने से पहले बताइए, क्या मैं ये बातें {user} को बता दूँ, या कुछ हमारे बीच ही रखूँ?"
        ),
        Line.ASK_SHARE_AGAIN: "माफ़ कीजिए, समझ नहीं पाई। क्या मैं ये बातें {user} को बता सकती हूँ?",
        Line.SHARE_NOTED: "ठीक है, जैसा आपने कहा। बात करके अच्छा लगा। अपना ध्यान रखिएगा। नमस्ते।",
        Line.KEPT: "ठीक है, {user} को इनमें से कुछ नहीं बताऊँगी। अपना ध्यान रखिएगा। नमस्ते।",
        Line.ASK_TIME: "कोई बात नहीं। फिर कब फ़ोन करना ठीक रहेगा?",
        Line.TIME_NOTED: "ठीक है, मैं {user} को बता दूँगी। अपना ध्यान रखिएगा। नमस्ते।",
        Line.ANOTHER_TIME: "कोई बात नहीं, फिर कभी बात करेंगे। अपना ध्यान रखिएगा। नमस्ते।",
        Line.CANT_COME: (
            "माफ़ कीजिए, {user} से अभी बात नहीं हो पाएगी। फिर कभी बात करेंगे। अपना ध्यान रखिएगा। नमस्ते।"
        ),
        Line.WRONG_PERSON: "माफ़ कीजिए, गलत जगह फ़ोन लग गया। नमस्ते।",
        Line.STOP_CONFIRMED: ("ठीक है, अब हम आपको फ़ोन नहीं करेंगे। परेशानी के लिए माफ़ कीजिए। नमस्ते।"),
        Line.EMERGENCY: (
            "यह emergency लग रही है। अभी एक सौ बारह पर फ़ोन कीजिए। एक, एक, दो। "
            "मैं यह फ़ोन रख रही हूँ, और {user} को ख़बर दे रही हूँ।"
        ),
        Line.STILL_THERE: "हेलो? क्या मेरी आवाज़ आ रही है?",
        Line.GOODBYE: "अच्छा, अब मैं फ़ोन रखती हूँ। अपना ध्यान रखिएगा। नमस्ते।",
        Line.TECHNICAL: "माफ़ कीजिए, लाइन में कुछ दिक्कत आ गई है। हम बाद में फिर बात करेंगे। नमस्ते।",
    },
    Language.ENGLISH: {
        Line.ASK_AGAIN: "Sorry, I didn't quite get that. Can you talk for a few minutes now?",
        Line.WHO_I_AM: (
            "I'm {name}, an AI assistant. I'm not {user}, and I'm not a human either. "
            "I'm calling on behalf of {user}. Can you talk for a few minutes now?"
        ),
        Line.HOLD: (
            "Lovely! I'm {name}, an AI assistant. Please hold on for a minute, I'll get {user}."
        ),
        Line.STILL_HOLDING: "Just a little longer, please.",
        Line.HANDOVER: "Here you go, {user} is on the line.",
        Line.ASK_SHARE: (
            "All right. Before you go, tell me, shall I pass on what we talked about to {user}, "
            "or keep some of it just between us?"
        ),
        Line.ASK_SHARE_AGAIN: "Sorry, I didn't get that. May I tell {user} about these things?",
        Line.SHARE_NOTED: (
            "All right, just as you said. It was nice talking to you. Do take care. Bye bye."
        ),
        Line.KEPT: "All right, I won't tell {user} any of this. Do take care. Bye bye.",
        Line.ASK_TIME: "No problem. When would be a good time to call?",
        Line.TIME_NOTED: "All right, I'll let {user} know. Do take care. Bye bye.",
        Line.ANOTHER_TIME: "No problem, we'll talk some other time. Do take care. Bye bye.",
        Line.CANT_COME: (
            "Sorry, {user} can't come to the phone right now. We'll talk some other time. "
            "Do take care. Bye bye."
        ),
        Line.WRONG_PERSON: "Sorry, this call came to the wrong place. Bye.",
        Line.STOP_CONFIRMED: "All right, we won't call you again. Sorry for the trouble. Bye.",
        Line.EMERGENCY: (
            "This sounds like an emergency. Please call one one two right now. One, one, two. "
            "I'm ending this call, and I'm letting {user} know."
        ),
        Line.STILL_THERE: "Hello? Can you hear me?",
        Line.GOODBYE: "All right, I'll hang up now. Do take care. Bye bye.",
        Line.TECHNICAL: (
            "Sorry, there's some problem with the line. We'll talk again later. Bye bye."
        ),
    },
    Language.BENGALI: {
        Line.ASK_AGAIN: ("মাফ করবেন, আমি ঠিক বুঝতে পারিনি। এখন কি কয়েক মিনিট কথা বলা যাবে?"),
        Line.WHO_I_AM: (
            "আমি {name}, একটা AI অ্যাসিস্ট্যান্ট। আমি {user} নই, মানুষও নই। "
            "{user}-এর তরফ থেকে ফোন করেছি। এখন কি কয়েক মিনিট কথা বলা যাবে?"
        ),
        Line.HOLD: ("খুব ভালো! আমি {name}, একটা AI অ্যাসিস্ট্যান্ট। এক মিনিট ধরুন, আমি {user}-কে ডাকছি।"),
        Line.STILL_HOLDING: "আর একটু ধরুন।",
        Line.HANDOVER: "নিন, {user} লাইনে আছেন।",
        Line.ASK_SHARE: (
            "ঠিক আছে। যাওয়ার আগে বলুন, আমি কি এই কথাগুলো {user}-কে জানাব, নাকি কিছু কথা আমাদের মধ্যেই রাখব?"
        ),
        Line.ASK_SHARE_AGAIN: ("মাফ করবেন, বুঝতে পারিনি। আমি কি এই কথাগুলো {user}-কে জানাতে পারি?"),
        Line.SHARE_NOTED: ("ঠিক আছে, আপনি যেমন বললেন। কথা বলে ভালো লাগল। নিজের খেয়াল রাখবেন। নমস্কার।"),
        Line.KEPT: "ঠিক আছে, এসবের কিছুই {user}-কে জানাব না। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.ASK_TIME: "কোনো অসুবিধা নেই। তাহলে কখন ফোন করলে ভালো হয়?",
        Line.TIME_NOTED: "ঠিক আছে, আমি {user}-কে জানিয়ে দেব। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.ANOTHER_TIME: ("কোনো অসুবিধা নেই, অন্য কোনো সময় কথা হবে। নিজের খেয়াল রাখবেন। নমস্কার।"),
        Line.CANT_COME: (
            "মাফ করবেন, {user}-এর সঙ্গে এখন কথা বলা যাবে না। অন্য কোনো সময় কথা হবে। "
            "নিজের খেয়াল রাখবেন। নমস্কার।"
        ),
        Line.WRONG_PERSON: "মাফ করবেন, ভুল জায়গায় ফোন চলে গেছে। নমস্কার।",
        Line.STOP_CONFIRMED: ("ঠিক আছে, আমরা আপনাকে আর ফোন করব না। অসুবিধার জন্য মাফ করবেন। নমস্কার।"),
        Line.EMERGENCY: (
            "এটা emergency বলে মনে হচ্ছে। এখনই একশো বারো নম্বরে ফোন করুন। এক, এক, দুই। "
            "আমি এই ফোনটা রাখছি, আর {user}-কে খবর দিচ্ছি।"
        ),
        Line.STILL_THERE: "হ্যালো? আমার কথা শুনতে পাচ্ছেন?",
        Line.GOODBYE: "আচ্ছা, আমি এখন ফোন রাখছি। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.TECHNICAL: ("মাফ করবেন, লাইনে একটু অসুবিধা হচ্ছে। আমরা পরে আবার কথা বলব। নমস্কার।"),
    },
}


@dataclass(frozen=True)
class Intro:
    """Says what the user will be told, before they say anything."""

    start: str
    tells: str
    tells_mood: str
    private: str
    question: str


INTRO = {
    Language.HINDI: Intro(
        start="लगता है {user} अभी व्यस्त हैं। मैं {name} हूँ, एक AI, इंसान नहीं।",
        tells="हमारी बातें मैं {user} को बताऊँगी।",
        tells_mood="हमारी बातें, और बातों से आपका मन कैसा लगा, मैं {user} को बताऊँगी।",
        private="जो न बताना हो, बस कह दीजिए।",
        question="आज का दिन कैसा रहा?",
    ),
    Language.ENGLISH: Intro(
        start="It looks like {user} is busy right now. I'm {name}, an AI, not a human.",
        tells="I'll tell {user} what we talk about.",
        tells_mood="I'll tell {user} what we talk about, and how you seem to feel from your words.",
        private="If you don't want something passed on, just say so.",
        question="How was your day today?",
    ),
    Language.BENGALI: Intro(
        start="মনে হচ্ছে {user} এখন ব্যস্ত আছেন। আমি {name}, একটা AI, মানুষ নই।",
        tells="আমাদের কথাগুলো আমি {user}-কে জানাব।",
        tells_mood="আমাদের কথাগুলো, আর আপনার কথা থেকে আপনার মন কেমন মনে হয়, দুটোই আমি {user}-কে জানাব।",
        private="কোনো কথা {user}-কে জানাতে না চাইলে, আমাকে শুধু বলে দেবেন।",
        question="আজকের দিনটা কেমন কাটল?",
    ),
}


def clean_name(value: str) -> str:
    """Names are data. Keep them to one short line so they can't change the script."""
    cleaned = " ".join(value.split())
    if not cleaned or len(cleaned) > 40 or any(c in cleaned for c in "।.!?<>[]{}"):
        raise ValueError("a name must be 1 to 40 characters with no sentence punctuation")
    return cleaned


def opening(
    user: str, person: str, language: Language, style: Style = Style.WARM, *, cloned: bool
) -> str:
    text = openings.template(style, language, cloned=cloned)
    return text.format(user=clean_name(user), person=clean_name(person))


def companion_lines(
    user: str, language: Language, *, tell_mood: bool = True, returning: bool = False
) -> dict[Line, str]:
    """Every fixed line except the opening.

    `tell_mood` adds that the user gets a mood note. When she is `returning`, she asks about
    something from an earlier call instead of the usual first question.
    """
    values = {"user": clean_name(user), "name": COMPANION_NAME[language]}
    words = INTRO[language]
    intro = [words.start, words.tells_mood if tell_mood else words.tells, words.private]
    if not returning:
        intro.append(words.question)
    texts = COMPANION[language] | {Line.COMPANION_INTRO: " ".join(intro)}
    return {line: text.format(**values) for line, text in texts.items()}
