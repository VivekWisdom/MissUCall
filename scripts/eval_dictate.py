"""Does a spoken reminder fill in the form correctly? Made-up people and sentences, 11 languages.

Bulbul says each sentence, and Sarvam Dictate writes it down with the app's own rules.

Usage: uv run --project backend scripts/eval_dictate.py
Not during live calls: Sarvam limits requests.
"""

import asyncio
from datetime import datetime
from types import SimpleNamespace

from missucall.core import reminders
from missucall.core.language import Language
from missucall.sarvam import dictate, voice

AT_ONCE = 4
NOW = datetime(2026, 12, 26, 11, 0)  # a Saturday
PEOPLE = [
    SimpleNamespace(id=1, name="मम्मी", relation="mother"),
    SimpleNamespace(id=2, name="Nani", relation="grandmother"),
    SimpleNamespace(id=3, name="Ravi", relation="friend"),
]
# What is said, then the person, day, time and repeat, and whether there is a note.
CASES = [
    (
        "en",
        "Remind me to call Nani on Sunday at six in the evening and ask about her knee.",
        (2, "2026-12-27", "18:00", None),
        True,
    ),
    (
        "en",
        "Call Ravi every Tuesday at half past seven in the evening.",
        (3, "2026-12-29", "19:30", "weekly"),
        False,
    ),
    (
        "en",
        "Remind me to call Sunita tomorrow.",
        (None, "2026-12-27", None, None),
        False,
    ),
    (
        "en",
        "Call Nani on the tenth of January in the morning.",
        (2, "2027-01-10", "10:00", None),
        False,
    ),
    (
        "hi",
        "रविवार शाम को पौने सात बजे मम्मी को फ़ोन करना है, घुटने का हाल पूछना है।",
        (1, "2026-12-27", "18:45", None),
        True,
    ),
    (
        "hi",
        "रोज़ रात नौ बजे मम्मी को कॉल करना याद दिलाना।",
        (1, "2026-12-26", "21:00", "daily"),
        False,
    ),
    (
        "hi",
        "परसों नानी से बात करनी है।",
        (2, "2026-12-28", None, None),
        False,
    ),
    (
        "bn",
        "সোমবার সন্ধ্যা সাড়ে সাতটায় মাকে ফোন করার কথা মনে করিয়ে দিও।",
        (1, "2026-12-28", "19:30", None),
        False,
    ),
    (
        "bn",
        "কাল বিকেল পাঁচটায় রবিকে ফোন করব, চাকরির কথা জিজ্ঞেস করব।",
        (3, "2026-12-27", "17:00", None),
        True,
    ),
    (
        "ta",
        "ஞாயிற்றுக்கிழமை சாயங்காலம் ஆறு மணிக்கு நானிக்கு போன் பண்ணணும்.",
        (2, "2026-12-27", "18:00", None),
        False,
    ),
    (
        "ta",
        "நாளைக்கு காலையில பத்தரை மணிக்கு ரவிக்கு போன் பண்ண ஞாபகப்படுத்து.",
        (3, "2026-12-27", "10:30", None),
        False,
    ),
    (
        "te",
        "బుధవారం సాయంత్రం ఐదు గంటలకు రవికి ఫోన్ చేయాలి.",
        (3, "2026-12-30", "17:00", None),
        False,
    ),
    (
        "od",
        "କାଲି ସନ୍ଧ୍ୟା ଛଅଟାରେ ନାନୀଙ୍କୁ ଫୋନ କରିବାକୁ ମନେ ପକାଇଦିଅ।",
        (2, "2026-12-27", "18:00", None),
        False,
    ),
    (
        "gu",
        "રવિવારે સાંજે સાડા છ વાગ્યે નાનીને ફોન કરવાનું યાદ કરાવજો.",
        (2, "2026-12-27", "18:30", None),
        False,
    ),
    (
        "gu",
        "કાલે સવારે દસ વાગ્યે રવિને ફોન કરવો છે, નોકરી વિશે પૂછવું છે.",
        (3, "2026-12-27", "10:00", None),
        True,
    ),
    (
        "mr",
        "उद्या संध्याकाळी साडेसात वाजता रवीला फोन करायचा आहे.",
        (3, "2026-12-27", "19:30", None),
        False,
    ),
    (
        "mr",
        "दर रविवारी सकाळी दहा वाजता नानीला फोन करायची आठवण कर.",
        (2, "2026-12-27", "10:00", "weekly"),
        False,
    ),
    (
        "pa",
        "ਸੋਮਵਾਰ ਸ਼ਾਮ ਛੇ ਵਜੇ ਨਾਨੀ ਨੂੰ ਫ਼ੋਨ ਕਰਨਾ ਹੈ।",
        (2, "2026-12-28", "18:00", None),
        False,
    ),
    (
        "pa",
        "ਕੱਲ੍ਹ ਸਵੇਰੇ ਸਾਢੇ ਦਸ ਵਜੇ ਰਵੀ ਨੂੰ ਫ਼ੋਨ ਕਰਨਾ ਯਾਦ ਕਰਾ ਦੇਣਾ।",
        (3, "2026-12-27", "10:30", None),
        False,
    ),
    (
        "kn",
        "ಭಾನುವಾರ ಸಂಜೆ ಆರು ಗಂಟೆಗೆ ನಾನಿಗೆ ಫೋನ್ ಮಾಡಬೇಕು.",
        (2, "2026-12-27", "18:00", None),
        False,
    ),
    (
        "kn",
        "ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಹತ್ತೂವರೆಗೆ ರವಿಗೆ ಫೋನ್ ಮಾಡೋದು ನೆನಪಿಸು.",
        (3, "2026-12-27", "10:30", None),
        False,
    ),
    (
        "ml",
        "ഞായറാഴ്ച വൈകുന്നേരം ആറ് മണിക്ക് നാനിയെ വിളിക്കണം.",
        (2, "2026-12-27", "18:00", None),
        False,
    ),
    (
        "ml",
        "നാളെ രാവിലെ പത്തരയ്ക്ക് രവിയെ വിളിക്കാൻ ഓർമ്മിപ്പിക്കൂ.",
        (3, "2026-12-27", "10:30", None),
        False,
    ),
]


async def check(sarvam, language: str, said: str, expected: tuple, has_note: bool) -> bool:
    clip = await voice.companion_clip(sarvam, said, Language(language), 1.0)
    names = [person.name for person in PEOPLE]
    written = await dictate.write_down(
        clip.path.read_bytes(), names, reminders.form_rules(PEOPLE, NOW)
    )
    draft = reminders.read_form(written.form, PEOPLE, NOW)
    day = draft.on_date and draft.on_date.isoformat()
    at = draft.at_time and f"{draft.at_time:%H:%M}"
    found = (draft.person_id, day, at, draft.repeat)
    right = found == expected and bool(draft.note) == has_note
    print(f"{'ok   ' if right else 'WRONG'} {language} {written.text}")
    if not right:
        print(f"      got {found}, note {draft.note!r}\n      expected {expected}")
    return right


async def main() -> None:
    sarvam, gate = voice.client(), asyncio.Semaphore(AT_ONCE)

    async def one(case: tuple) -> bool:
        async with gate:
            return await check(sarvam, *case)

    right = await asyncio.gather(*(one(case) for case in CASES))
    print(f"\n{sum(right)} of {len(right)} right")


asyncio.run(main())
