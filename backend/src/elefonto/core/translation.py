"""What the user reads after a call, in the language of their screens. No network here.

Notes are kept in English. Only what the user may already see is translated, after every privacy
check, so a translation can't bring back something private.
"""

import re
from collections.abc import Iterable, Mapping, Sequence

from . import numbers, recap
from .language import Language

SAME = 0.8  # Prism's yes to "is it correct?"; below this the user sees the original
# While two people talk, a lower bar: on 26 December 2026 right ones got 0.73 or more, and ones
# with the opposite meaning 0.08 or less.
SAME_LIVE = 0.5
AT_ONCE = 8  # lines in one request
LONGEST = 3  # times the original: models sometimes explain themselves instead

# What the reader is called, and a verb about someone else. The notes have no subject, so the
# model sometimes made them the person's own words: "I went to the temple."
WORDING: dict[Language, tuple[str, str]] = {
    Language.HINDI: ("आप, never तुम", '"गई थीं" or "गए थे", never "गई थी", "गया था" or "रही हूँ"'),
    Language.BENGALI: ("আপনি, never তুমি", '"গিয়েছিলেন", never "গিয়েছিলাম" or "গেলাম"'),
    Language.TAMIL: ("நீங்க", '"போனாங்க", never "போனேன்"'),
    Language.TELUGU: ("మీరు", '"వెళ్ళారు", never "వెళ్ళాను"'),
    Language.KANNADA: ("ನೀವು", '"ಹೋಗಿದ್ದರು", never "ಹೋಗಿದ್ದೆ"'),
    Language.MALAYALAM: ("നിങ്ങൾ", '"പോയിരുന്നു", never "ഞാൻ പോയി"'),
    Language.MARATHI: ("तुम्ही, never तू", '"करतात", never "करते" or "करतो"'),
    Language.GUJARATI: ("તમે", '"કરે છે", never "કરું છું"'),
    Language.PUNJABI: ("ਤੁਸੀਂ", '"ਕਰਦੇ ਹਨ", never "ਕਰਦੀ ਹਾਂ" or "ਕਰਦਾ ਹਾਂ"'),
    Language.ODIA: ("ଆପଣ", '"ଯାଇଥିଲେ", never "ଯାଇଥିଲି"'),
}

# Words and endings that only someone speaking about themselves would use. Not every language
# shows it, and Prism missed some of these.
_I_SAID: dict[Language, tuple[set[str], tuple[str, ...]]] = {
    Language.ENGLISH: ({"i", "me", "my"}, ()),
    Language.HINDI: ({"मैं", "मैंने", "मुझे", "मेरा", "मेरी", "मेरे", "हूँ", "हूं"}, ()),
    Language.BENGALI: ({"আমি", "আমার", "আমাকে"}, ("লাম", "লুম", "েছি", "চ্ছি")),
    Language.TAMIL: ({"நான்", "எனக்கு", "என்னோட"}, ("றேன்", "டேன்", "தேன்", "னேன்", "வேன்", "ட்டேன்")),
    Language.TELUGU: ({"నేను", "నాకు", "నా"}, ("ాను",)),
    Language.KANNADA: ({"ನಾನು", "ನನಗೆ", "ನನ್ನ"}, ("ದ್ದೆ", "ತ್ತೇನೆ")),
    Language.MALAYALAM: ({"ഞാൻ", "എനിക്ക്", "എന്റെ"}, ()),
    Language.MARATHI: ({"मी", "मला", "माझा", "माझी", "माझे", "माझ्या"}, ()),
    Language.GUJARATI: ({"હું", "મને", "મારા", "મારી", "મારું", "મારો"}, ("છું",)),
    Language.PUNJABI: ({"ਮੈਂ", "ਮੈਨੂੰ", "ਮੇਰਾ", "ਮੇਰੀ", "ਮੇਰੇ", "ਹਾਂ"}, ()),
    Language.ODIA: ({"ମୁଁ", "ମୋତେ", "ମୋର"}, ("ଥିଲି",)),
}
_LOOKS_LIKE_I = {"தேன்", "తాను", "ನಿದ್ದೆ"}  # honey, they, sleep

# "The day after tomorrow". Prism took it for "tomorrow" in Tamil and Odia.
_DAY_AFTER = re.compile(
    "day after tomorrow|परसों|পরশু|நாளன்னைக்கு|நாளை மறு|நாளான்னைக்கு|ఎల్లుండి|ನಾಡಿದ್ದು|മറ്റന്നാൾ|परवा|પરમ દિવસ"
    "|પરમદિવસ|ਪਰਸੋਂ|ପଅରଦିନ|ପରଦିନ",
    re.IGNORECASE,
)

# Where each script starts in Unicode. All of these are 128 characters long.
_SCRIPT = {
    Language.HINDI: 0x900,
    Language.MARATHI: 0x900,
    Language.BENGALI: 0x980,
    Language.PUNJABI: 0xA00,
    Language.GUJARATI: 0xA80,
    Language.ODIA: 0xB00,
    Language.TAMIL: 0xB80,
    Language.TELUGU: 0xC00,
    Language.KANNADA: 0xC80,
    Language.MALAYALAM: 0xD00,
}


def _notes(row: Mapping) -> list[str]:
    return [note["text"] for note in row.get("memories", ())]


def lines_in(row: Mapping, reader: Language) -> list[str]:
    """The English lines in a call's row that need translating."""
    if reader is Language.ENGLISH:
        return []
    found = [*_notes(row), row.get("question")]
    reason = row.get("mood_reason")
    if reason and not recap.fixed_reason(reason):
        # Usually it is one or two of the notes, which are here already.
        rest = reason
        for note in _notes(row):
            rest = rest.replace(note, "")
        found += [reason] if rest.strip() else []
    return list(dict.fromkeys(filter(None, found)))


def said_in(row: Mapping, reader: Language, spoken: Language) -> list[str]:
    """What is kept in their own words, in the language of the call: a better time."""
    said = row.get("better_time")
    return [said] if said and reader is not spoken else []


def put_into(row: Mapping, words: Mapping[str, str]) -> dict:
    """The row with every line we have words for. The others stay as they were."""
    new = dict(row)
    for field in ("question", "better_time", "mood_reason"):
        if row.get(field):
            new[field] = words.get(row[field], row[field])
    if "memories" in row:
        new["memories"] = [
            note | {"text": words.get(note["text"], note["text"])} for note in row["memories"]
        ]
    if row.get("mood_reason") and row["mood_reason"] not in words:
        # The screen leaves out a note that the reason already shows, so both must read the same.
        for note in sorted(_notes(row), key=len, reverse=True):
            new["mood_reason"] = new["mood_reason"].replace(note, words.get(note, note))
    return new


def in_script(text: str, language: Language) -> bool:
    """In the right letters. A few Latin ones are fine, as people write "phone" and "BP"."""
    letters = [char for char in text if char.isalpha()]
    if language is Language.ENGLISH:
        return bool(letters) and all(ord(char) < 0x250 for char in letters)
    start = _SCRIPT[language]
    own = [char for char in letters if start <= ord(char) < start + 0x80]
    latin = [char for char in letters if ord(char) < 0x250]
    return len(own) + len(latin) == len(letters) and len(own) > len(latin)


def as_the_speaker(text: str, language: Language) -> bool:
    words, endings = _I_SAID[language]
    said = set(re.split(r"[\s.,!?;:।\"'()-]+", text.casefold())) - _LOOKS_LIKE_I
    return bool(said & words) or any(word.endswith(endings) for word in said if endings)


def _wrong_day(original: str, text: str) -> bool:
    return bool(_DAY_AFTER.search(text)) and not _DAY_AFTER.search(original)


def same_questions(count: int) -> dict:
    """The same question about each line, so that one request covers them all."""
    instructions = (
        "`translated_{n}` is a translation of `original_{n}`. Is the translation correct? The "
        "person it is about may be left out in both. No if a fact, a name, a day or a number is "
        "different, or if yes has become no."
    )
    return {
        f"line_{n}": {"type": "noul", "instructions": instructions.format(n=n)}
        for n in range(1, count + 1)
    }


def is_good(
    original: str,
    text: str,
    language: Language,
    answer: Mapping | None,
    *,
    own_words: bool = False,
) -> bool:
    """A failed check keeps the original. Only their own words may say "I"."""
    return (
        in_script(text, language)
        and len(text) <= LONGEST * max(len(original), 20)
        and (recap.is_plain(text) or not recap.is_plain(original))
        and (own_words or not as_the_speaker(text, language))
        and (own_words or numbers.survive(original, text, Language.ENGLISH, language, strict=False))
        and not ("tomorrow" in original.casefold() and _wrong_day(original, text))
        and answer is not None
        and answer["noul"] >= SAME
    )


def in_batches(lines: Iterable[str]) -> list[Sequence[str]]:
    every = list(lines)
    return [every[at : at + AT_ONCE] for at in range(0, len(every), AT_ONCE)]
