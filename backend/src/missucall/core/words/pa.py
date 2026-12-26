"""Punjabi calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="ਜੰਬੋ",
    before_message="ਮੈਂ {name} ਹਾਂ, ਇੱਕ AI। {user} ਨੇ ਤੁਹਾਡੇ ਲਈ ਇੱਕ ਸੁਨੇਹਾ ਭੇਜਿਆ ਹੈ। ਹੁਣ ਉਹ {user} ਦੀ ਆਵਾਜ਼ ਦੀ AI ਕਾਪੀ ਵਿੱਚ ਸੁਣਾਈ ਦੇਵੇਗਾ।",
    opening=Opening(
        disclosure="ਇਹ {user} ਦਾ AI ਅਸਿਸਟੈਂਟ ਹੈ",
        in_their_voice=", ਜੋ ਉਨ੍ਹਾਂ ਦੀ ਹੀ ਆਵਾਜ਼ ਵਿੱਚ ਬੋਲ ਰਿਹਾ ਹੈ",
        full_stop="।",
        question="ਕੀ ਤੁਹਾਡੇ ਕੋਲ ਕੁਝ ਮਿੰਟ ਹਨ?",
        greeting="ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ {person}।",
        greetings={
            Style.HAPPY: "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ {person}!",
            Style.EXPRESSIVE: "ਓਹ {person}, ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ!",
        },
        feeling={
            Style.WARM: "{user} ਨੂੰ ਤੁਹਾਡੀ ਯਾਦ ਆ ਰਹੀ ਸੀ।",
            Style.HAPPY: "{user} ਦਾ ਅੱਜ ਤੁਹਾਡੇ ਨਾਲ ਗੱਲ ਕਰਨ ਦਾ ਬੜਾ ਮਨ ਹੈ!",
            Style.EXPRESSIVE: "{user} ਨੇ ਤੁਹਾਡੇ ਨਾਲ ਢੇਰ ਸਾਰੀਆਂ ਗੱਲਾਂ ਕਰਨੀਆਂ ਹਨ!",
            Style.SAD: "ਬੱਸ, {user} ਨੂੰ ਤੁਹਾਡੀ ਬਹੁਤ ਯਾਦ ਆ ਰਹੀ ਹੈ।",
        },
    ),
    lines={
        Line.ASK_AGAIN: "ਮਾਫ਼ ਕਰਨਾ, ਮੈਨੂੰ ਠੀਕ ਤਰ੍ਹਾਂ ਸਮਝ ਨਹੀਂ ਆਈ। ਕੀ ਹੁਣ ਕੁਝ ਮਿੰਟ ਗੱਲ ਹੋ ਸਕਦੀ ਹੈ?",
        Line.WHO_I_AM: "ਮੈਂ {name} ਹਾਂ, ਇੱਕ AI ਅਸਿਸਟੈਂਟ। ਮੈਂ {user} ਨਹੀਂ ਹਾਂ, ਤੇ ਇਨਸਾਨ ਵੀ ਨਹੀਂ। ਮੈਂ {user} ਵੱਲੋਂ ਫ਼ੋਨ ਕੀਤਾ ਹੈ। ਕੀ ਹੁਣ ਕੁਝ ਮਿੰਟ ਗੱਲ ਹੋ ਸਕਦੀ ਹੈ?",
        Line.HOLD: "ਬਹੁਤ ਵਧੀਆ! ਮੈਂ {name} ਹਾਂ, ਇੱਕ AI ਅਸਿਸਟੈਂਟ। ਇੱਕ ਮਿੰਟ ਰੁਕੋ, ਮੈਂ {user} ਨੂੰ ਬੁਲਾਉਂਦੀ ਹਾਂ।",
        Line.STILL_HOLDING: "ਬੱਸ ਥੋੜ੍ਹਾ ਹੋਰ ਰੁਕੋ।",
        Line.HANDOVER: "ਲਓ ਜੀ, {user} ਲਾਈਨ ਉੱਤੇ ਹਨ।",
        Line.ASK_SHARE: "ਠੀਕ ਹੈ। ਜਾਣ ਤੋਂ ਪਹਿਲਾਂ ਦੱਸੋ, ਕੀ ਮੈਂ ਇਹ ਗੱਲਾਂ {user} ਨੂੰ ਦੱਸ ਦਿਆਂ, ਜਾਂ ਕੁਝ ਸਾਡੇ ਵਿਚਕਾਰ ਹੀ ਰੱਖਾਂ?",
        Line.ASK_SHARE_AGAIN: "ਮਾਫ਼ ਕਰਨਾ, ਸਮਝ ਨਹੀਂ ਆਈ। ਕੀ ਮੈਂ ਇਹ ਗੱਲਾਂ {user} ਨੂੰ ਦੱਸ ਸਕਦੀ ਹਾਂ?",
        Line.SHARE_NOTED: "ਠੀਕ ਹੈ, ਜਿਵੇਂ ਤੁਸੀਂ ਕਿਹਾ। ਗੱਲ ਕਰਕੇ ਚੰਗਾ ਲੱਗਿਆ। ਆਪਣਾ ਖ਼ਿਆਲ ਰੱਖਣਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.KEPT: "ਠੀਕ ਹੈ, ਇਨ੍ਹਾਂ ਵਿੱਚੋਂ ਕੁਝ ਵੀ {user} ਨੂੰ ਨਹੀਂ ਦੱਸਾਂਗੀ। ਆਪਣਾ ਖ਼ਿਆਲ ਰੱਖਣਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.ASK_TIME: "ਕੋਈ ਗੱਲ ਨਹੀਂ। ਫਿਰ ਕਦੋਂ ਫ਼ੋਨ ਕਰਨਾ ਠੀਕ ਰਹੇਗਾ?",
        Line.TIME_NOTED: "ਠੀਕ ਹੈ, ਮੈਂ {user} ਨੂੰ ਦੱਸ ਦਿਆਂਗੀ। ਆਪਣਾ ਖ਼ਿਆਲ ਰੱਖਣਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.ANOTHER_TIME: "ਕੋਈ ਗੱਲ ਨਹੀਂ, ਫਿਰ ਕਦੇ ਗੱਲ ਕਰਾਂਗੇ। ਆਪਣਾ ਖ਼ਿਆਲ ਰੱਖਣਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.CANT_COME: "ਮਾਫ਼ ਕਰਨਾ, {user} ਨਾਲ ਹੁਣ ਗੱਲ ਨਹੀਂ ਹੋ ਸਕੇਗੀ। ਫਿਰ ਕਦੇ ਗੱਲ ਕਰਾਂਗੇ। ਆਪਣਾ ਖ਼ਿਆਲ ਰੱਖਣਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.WRONG_PERSON: "ਮਾਫ਼ ਕਰਨਾ, ਗ਼ਲਤ ਥਾਂ ਫ਼ੋਨ ਲੱਗ ਗਿਆ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.STOP_CONFIRMED: "ਠੀਕ ਹੈ, ਹੁਣ ਤੋਂ ਅਸੀਂ ਤੁਹਾਨੂੰ ਫ਼ੋਨ ਨਹੀਂ ਕਰਾਂਗੇ। ਪਰੇਸ਼ਾਨੀ ਲਈ ਮਾਫ਼ ਕਰਨਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.EMERGENCY: "ਇਹ emergency ਲੱਗ ਰਹੀ ਹੈ। ਹੁਣੇ ਇੱਕ ਸੌ ਬਾਰਾਂ ਉੱਤੇ ਫ਼ੋਨ ਕਰੋ। ਇੱਕ, ਇੱਕ, ਦੋ। ਮੈਂ ਇਹ ਫ਼ੋਨ ਰੱਖ ਰਹੀ ਹਾਂ, ਤੇ {user} ਨੂੰ ਖ਼ਬਰ ਦੇ ਰਹੀ ਹਾਂ।",
        Line.STILL_THERE: "ਹੈਲੋ? ਕੀ ਮੇਰੀ ਆਵਾਜ਼ ਆ ਰਹੀ ਹੈ?",
        Line.GOODBYE: "ਚੰਗਾ, ਹੁਣ ਮੈਂ ਫ਼ੋਨ ਰੱਖਦੀ ਹਾਂ। ਆਪਣਾ ਖ਼ਿਆਲ ਰੱਖਣਾ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.TECHNICAL: "ਮਾਫ਼ ਕਰਨਾ, ਲਾਈਨ ਵਿੱਚ ਕੁਝ ਦਿੱਕਤ ਆ ਗਈ ਹੈ। ਅਸੀਂ ਬਾਅਦ ਵਿੱਚ ਫਿਰ ਗੱਲ ਕਰਾਂਗੇ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        Line.TRANSLATING: (
            "ਮੈਂ {name} ਹਾਂ, ਇੱਕ AI। "
            "ਮੈਂ ਇੱਥੇ ਰਹਿ ਕੇ ਅਨੁਵਾਦ ਕਰਾਂਗੀ। "
            "ਤੁਹਾਡੀ ਦੋਵਾਂ ਦੀ ਗੱਲ ਸੁਣਾਂਗੀ, ਪਰ ਕੁਝ ਵੀ save ਨਹੀਂ ਕਰਾਂਗੀ। "
            "ਮੇਰੇ ਬਿਨਾਂ ਗੱਲ ਕਰਨੀ ਹੋਵੇ, ਤਾਂ ਬਟਨ ਦਬਾਓ।"
        ),
        Line.EMERGENCY_TOGETHER: "ਇਹ emergency ਲੱਗ ਰਹੀ ਹੈ। ਹੁਣੇ ਇੱਕ ਸੌ ਬਾਰਾਂ ਉੱਤੇ ਫ਼ੋਨ ਕਰੋ। ਇੱਕ, ਇੱਕ, ਦੋ। {user} ਤੁਹਾਡੇ ਨਾਲ ਲਾਈਨ ਉੱਤੇ ਹੀ ਹਨ।",
        Line.STOPS_TRANSLATING: "ਮੈਨੂੰ ਹੁਣ ਅਨੁਵਾਦ ਬੰਦ ਕਰਨਾ ਪਵੇਗਾ। ਤੁਸੀਂ ਦੋਵੇਂ ਗੱਲ ਕਰਦੇ ਰਹੋ।",
        Line.SAY_AGAIN: "ਮਾਫ਼ ਕਰਨਾ, ਮੇਰੇ ਤੋਂ ਇਸ ਦਾ ਅਨੁਵਾਦ ਨਹੀਂ ਹੋਇਆ। ਇੱਕ ਵਾਰ ਫਿਰ ਕਹੋ।",
        Line.CANT_ANSWER: "ਮੈਂ {name} ਹਾਂ, ਇੱਕ AI, ਇਨਸਾਨ ਨਹੀਂ। {user} ਨਾਲ ਹੁਣ ਗੱਲ ਨਹੀਂ ਹੋ ਸਕੇਗੀ।",
        Line.LEAVE_MESSAGE: "ਕੀ ਤੁਸੀਂ ਕੋਈ ਸੁਨੇਹਾ ਛੱਡਣਾ ਹੈ, ਜਾਂ ਥੋੜ੍ਹੀ ਦੇਰ ਗੱਲਾਂ ਕਰੀਏ?",
    },
    intro=Intro(
        start="ਲੱਗਦਾ ਹੈ {user} ਹੁਣ ਰੁੱਝੇ ਹੋਏ ਹਨ। ਮੈਂ {name} ਹਾਂ, ਇੱਕ AI, ਇਨਸਾਨ ਨਹੀਂ।",
        tells="ਸਾਡੀਆਂ ਗੱਲਾਂ ਮੈਂ {user} ਨੂੰ ਦੱਸਾਂਗੀ।",
        tells_mood="ਸਾਡੀਆਂ ਗੱਲਾਂ, ਤੇ ਗੱਲਾਂ ਤੋਂ ਤੁਹਾਡਾ ਮਨ ਕਿਹੋ ਜਿਹਾ ਲੱਗਿਆ, ਮੈਂ {user} ਨੂੰ ਦੱਸਾਂਗੀ।",
        private="ਜੋ ਨਾ ਦੱਸਣਾ ਹੋਵੇ, ਬੱਸ ਕਹਿ ਦਿਓ।",
        question="ਅੱਜ ਦਾ ਦਿਨ ਕਿਵੇਂ ਰਿਹਾ?",
    ),
    chat=Chat(
        language="Punjabi",
        style="Simple, warm, everyday spoken Punjabi in Gurmukhi script, never Hindi. Keep English words they use, in Latin script.",
        address='Address them respectfully as "ਤੁਸੀਂ", with verbs to match, never ਤੂੰ. Call them {person}, never ਮਾਂ, ਪੁੱਤ or another relation.',
        herself="Refer to yourself in the feminine.",
        not_an_assistant="ਇਹ ਤਾਂ ਮੈਨੂੰ ਨਹੀਂ ਆਉਂਦਾ, ਮੈਂ ਤਾਂ ਬੱਸ ਗੱਲਾਂ ਕਰਦੀ ਹਾਂ! ਮੈਗੀ ਤੁਹਾਨੂੰ ਬਚਪਨ ਤੋਂ ਪਸੰਦ ਹੈ?",
        keeps_a_secret="ਠੀਕ ਹੈ, ਇਹ ਗੱਲ ਸਾਡੇ ਵਿਚਕਾਰ ਰਹੇਗੀ। ਤੁਹਾਡੇ ਭੈਣ ਜੀ ਕਿੰਨੇ ਦਿਨ ਰੁਕਣਗੇ?",
    ),
    notes=Notes(
        translate="translated into plain English, never Punjabi in Latin letters",
        days=' "ਭਲਕੇ", or "ਕੱਲ੍ਹ" with a future verb, is tomorrow. "ਕੱਲ੍ਹ" with ਸੀ, ਗਿਆ or ਗਈ is yesterday.',
        hours='ਸਵੇਰ is 10, ਦੁਪਹਿਰ is 14, ਸ਼ਾਮ is 18 and ਰਾਤ is 19. Hours without "ਸਵੇਰੇ" are usually PM: "ਸੱਤ ਵਜੇ" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="ਤੇ, ਕਿ, ਤਾਂ, ਕਿਉਂਕਿ, ਮਤਲਬ",
        mood="ਮਨ, ਮੂਡ, ਉਦਾਸ, ਹਾਲ",
        listening="ਹਾਂ, ਅੱਛਾ, ਹੂੰ, ਠੀਕ ਹੈ, ਸਹੀ ਗੱਲ ਹੈ",
        stop=' Yes for "ਇਹ ਫ਼ੋਨ ਬੰਦ ਕਰੋ" or "ਹੁਣ ਫ਼ੋਨ ਨਾ ਕਰਿਓ". No for "ਭੈਣ ਹੁਣ ਫ਼ੋਨ ਨਹੀਂ ਕਰੇਗੀ", which is about someone else.',
    ),
)
