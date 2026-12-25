"""Times, dates and amounts must survive a translation. No network here.

Both translation models get "a quarter to nine" wrong far more often than "8:45". Saaras already
writes digits in the Indian languages, but leaves English in words. So English is put into digits
before it is translated, and then plain code compares the digits and the weekdays on both sides.
"""

import re
import unicodedata

from .language import Language

_SMALL = {
    word: value
    for value, word in enumerate(
        [
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
        ],
        1,
    )
}
_TENS = {
    word: value
    for value, word in enumerate(
        ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"], 2
    )
}
_TENS = {word: value * 10 for word, value in _TENS.items()}
_BIG = {"hundred": 100, "thousand": 1000, "lakh": 100_000, "crore": 10_000_000}
_ORDINAL = {
    word: value
    for value, word in enumerate(
        [
            "first",
            "second",
            "third",
            "fourth",
            "fifth",
            "sixth",
            "seventh",
            "eighth",
            "ninth",
            "tenth",
            "eleventh",
            "twelfth",
            "thirteenth",
            "fourteenth",
            "fifteenth",
            "sixteenth",
            "seventeenth",
            "eighteenth",
            "nineteenth",
        ],
        1,
    )
} | {"twentieth": 20, "thirtieth": 30}

_HOURS = list(_SMALL)[:12]
_HOUR = rf"(?P<hour>{'|'.join(sorted(_HOURS, key=len, reverse=True))}|1[0-2]|[1-9])\b"
_PAST = {"quarter": 15, "half": 30, "five": 5, "ten": 10, "twenty": 20, "twenty five": 25}
_QUARTERS = re.compile(
    rf"\b(?:an? )?(?P<part>quarter|half) (?P<way>past|to) {_HOUR}", re.IGNORECASE
)
# "Five to ten people" is not a time, so the minutes need a sign that it is one.
_MINUTES_TO = re.compile(
    rf"(?:(?P<at>\bat )(?P<part>five|ten|twenty(?:[ -]five)?)"
    rf"|\b(?P<said>five|ten|twenty(?:[ -]five)?) minutes) (?P<way>past|to) {_HOUR}",
    re.IGNORECASE,
)
_MONEY = r"(?! ?(?:rupees?|percent|per cent|hundred|thousand|lakh|crore|kilos?|people)\b)"
_HOUR_MINUTES = re.compile(
    rf"\b{_HOUR} (?P<part>fifteen|thirty|forty[ -]five)\b{_MONEY}", re.IGNORECASE
)
_O_CLOCK = re.compile(rf"\b{_HOUR}(?= o'?clock\b| ?[ap]\.?m\b)", re.IGNORECASE)
_AT_HOUR = re.compile(
    rf"(?P<at>\b(?:at|by|till|until|around|before|after) ){_HOUR}"
    r"(?=\s*[.,?!]|\s*$| (?:in the|at night|tonight|tomorrow|today|on|every|sharp|and)\b)",
    re.IGNORECASE,
)

_WORD = re.compile(r"[A-Za-z]+")
_LEAVE = 13  # "two of us" and "ten minutes" come through a translation well as words
_ROW = 4  # this many single digits in a row are a phone number or a code

# Saaras sometimes leaves a quarter or a half in words. It means a time only before "o'clock".
_CLOCK_WORDS: dict[Language, tuple[dict[str, tuple[int, int]], str, dict[str, str], str]] = {
    # prefixes (hours to add, minutes), the hours from one to twelve, whole words, "o'clock"
    Language.HINDI: (
        {"पौने": (-1, 45), "सवा": (0, 15), "साढ़े": (0, 30)},
        "एक दो तीन चार पाँच|पांच छह|छः|छे सात आठ नौ दस ग्यारह बारह",
        {"डेढ़": "1:30", "ढाई": "2:30"},
        " बज",
    ),
    Language.MARATHI: (
        {"पावणे": (-1, 45), "सव्वा": (0, 15), "साडे": (0, 30)},
        "एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा",
        {"दीड": "1:30", "अडीच": "2:30"},
        " वाज",
    ),
    Language.GUJARATI: (
        {"પોણા": (-1, 45), "સવા": (0, 15), "સાડા": (0, 30)},
        "એક બે ત્રણ ચાર પાંચ છ સાત આઠ નવ દસ અગિયાર બાર",
        {"દોઢ": "1:30", "અઢી": "2:30"},
        " વાગ",
    ),
    Language.PUNJABI: (
        {"ਪੌਣੇ": (-1, 45), "ਸਵਾ": (0, 15), "ਸਾਢੇ": (0, 30)},
        "ਇੱਕ ਦੋ ਤਿੰਨ ਚਾਰ ਪੰਜ ਛੇ ਸੱਤ ਅੱਠ ਨੌਂ ਦਸ ਗਿਆਰਾਂ ਬਾਰਾਂ",
        {"ਡੇਢ": "1:30", "ਢਾਈ": "2:30"},
        " ਵਜ",
    ),
    Language.BENGALI: (
        {"পৌনে": (-1, 45), "সোয়া": (0, 15), "সাড়ে": (0, 30)},
        "এক দুই|দু তিন চার পাঁচ ছয়|ছ সাত আট নয়|ন দশ এগারো|এগারোটা বারো",
        {"দেড়": "1:30", "আড়াই": "2:30"},
        "ট",
    ),
    Language.ODIA: (
        {"ପୌଣେ": (-1, 45), "ସୱା": (0, 15), "ସାଢ଼େ": (0, 30)},
        "ଏକ|ଗୋଟିଏ ଦୁଇ ତିନି ଚାରି ପାଞ୍ଚ ଛଅ ସାତ ଆଠ ନଅ ଦଶ ଏଗାର ବାର",
        {"ଦେଢ଼": "1:30", "ଅଢ଼େଇ": "2:30"},
        "ଟା",
    ),
}

# Monday to Sunday. The beginnings are enough, because the endings change.
_DAYS: dict[Language, str] = {
    Language.ENGLISH: "monday tuesday wednesday thursday friday saturday sunday",
    Language.HINDI: "सोमवार मंगलवार बुधवार गुरुवार|गुरूवार|बृहस्पतिवार शुक्रवार शनिवार रविवार|इतवार",
    Language.MARATHI: "सोमवार मंगळवार बुधवार गुरुवार|गुरूवार शुक्रवार शनिवार रविवार",
    Language.BENGALI: "সোমবার মঙ্গলবার বুধবার বৃহস্পতিবার|বেস্পতিবার শুক্রবার শনিবার রবিবার",
    Language.GUJARATI: "સોમવાર મંગળવાર બુધવાર ગુરુવાર|ગુરૂવાર શુક્રવાર શનિવાર રવિવાર",
    Language.PUNJABI: "ਸੋਮਵਾਰ ਮੰਗਲਵਾਰ ਬੁੱਧਵਾਰ ਵੀਰਵਾਰ ਸ਼ੁੱਕਰਵਾਰ ਸ਼ਨੀਵਾਰ|ਸ਼ਨਿੱਚਰਵਾਰ|ਸ਼ਨੀਚਰਵਾਰ ਐਤਵਾਰ",
    Language.ODIA: "ସୋମବାର ମଙ୍ଗଳବାର ବୁଧବାର ଗୁରୁବାର ଶୁକ୍ରବାର ଶନିବାର ରବିବାର",
    Language.TAMIL: "திங்கள்|திங்கட் செவ்வாய் புதன் வியாழ வெள்ளிக் சனிக் ஞாயிற்று|ஞாயிறு|ஞாயித்து",
    Language.TELUGU: "సోమవార మంగళవార బుధవార గురువార శుక్రవార శనివార ఆదివార",
    Language.KANNADA: "ಸೋಮವಾರ ಮಂಗಳವಾರ ಬುಧವಾರ ಗುರುವಾರ ಶುಕ್ರವಾರ ಶನಿವಾರ ಭಾನುವಾರ",
    Language.MALAYALAM: "തിങ്കളാ ചൊവ്വാ ബുധനാ വ്യാഴാ വെള്ളിയാ ശനിയാ ഞായറാ",
}


# Parts of the day. The models like to add one: "until 6:30" became "until 6:30 in the morning".
_PARTS: dict[Language, str] = {
    Language.ENGLISH: "morning|afternoon|evening|night|midnight|tonight|noon",
    Language.HINDI: "सुबह|सवेरे|दोपहर|शाम|रात",
    Language.MARATHI: "सकाळ|दुपार|संध्याकाळ|सायंकाळ|रात्र",
    Language.BENGALI: "সকাল|ভোর|দুপুর|বিকেল|বিকাল|সন্ধ্যা|সন্ধে|রাত",
    Language.GUJARATI: "સવાર|બપોર|સાંજ|રાત",
    Language.PUNJABI: "ਸਵੇਰ|ਦੁਪਹਿਰ|ਸ਼ਾਮ|ਰਾਤ",
    Language.ODIA: "ସକାଳ|ଦ୍ୱିପ୍ରହର|ଖରାବେଳ|ସନ୍ଧ୍ୟା|ରାତି",
    Language.TAMIL: "காலை|மதிய|சாயங்கால|மாலை|ராத்திரி|இரவு",
    Language.TELUGU: "ఉదయ|పొద్దున|మధ్యాహ్న|సాయంత్ర|రాత్రి",
    Language.KANNADA: "ಬೆಳಿಗ್ಗೆ|ಬೆಳಗ್ಗೆ|ಮಧ್ಯಾಹ್ನ|ಸಂಜೆ|ಸಾಯಂಕಾಲ|ರಾತ್ರಿ",
    Language.MALAYALAM: "രാവിലെ|ഉച്ച|വൈകുന്നേര|വൈകിട്ട്|രാത്രി",
}


def _same_letters(text: str) -> str:
    """Letters such as ढ़ can be typed in two ways that look the same."""
    return unicodedata.normalize("NFC", text)


# --- into digits


def _clock(hour: str, minutes: int, *, before: bool = False) -> str:
    value = _SMALL.get(hour.lower()) or int(hour)
    if before:
        value, minutes = value - 1 or 12, 60 - minutes
    return f"{value}:{minutes:02}"


def _english_times(text: str) -> str:
    def past(match: re.Match) -> str:
        said = match.groupdict()
        part = (said.get("part") or said.get("said")).lower().replace("-", " ")
        before = said["way"].lower() == "to"
        return (said.get("at") or "") + _clock(said["hour"], _PAST[part], before=before)

    def together(match: re.Match) -> str:
        minutes = {"fifteen": 15, "thirty": 30}.get(match["part"].lower(), 45)
        return _clock(match["hour"], minutes)

    def alone(match: re.Match) -> str:
        return (match.groupdict().get("at") or "") + str(
            _SMALL.get(match["hour"].lower(), match["hour"])
        )

    for pattern, digits in (
        (_QUARTERS, past),
        (_MINUTES_TO, past),
        (_HOUR_MINUTES, together),
        (_O_CLOCK, alone),
        (_AT_HOUR, alone),
    ):
        text = pattern.sub(digits, text)
    return text


def _value(words: list[str]) -> int:
    total = part = 0
    for word in words:
        if word == "hundred":
            part = (part or 1) * 100
        elif word in _BIG:
            total, part = total + (part or 1) * _BIG[word], 0
        else:
            value = _SMALL.get(word) or _TENS.get(word) or _ORDINAL.get(word) or 0
            # "Nineteen eighty four" and "twenty twenty six" are years.
            part = part * 100 + value if part in (19, 20) and value >= 10 else part + value
    return total + part


def _goes_on(words: list[str], word: str) -> bool:
    """Whether a number word belongs to the number before it: "eight" after "twenty", not "two"."""
    last = words[-1]
    if last in _ORDINAL:
        return False
    if word in _BIG or last in _BIG:
        return True
    if last in _TENS:
        return (_SMALL.get(word) or _ORDINAL.get(word) or 99) < 10 or (
            words == ["twenty"] and (word in _TENS or word in _SMALL)
        )
    return words == ["nineteen"] and word in _TENS


def _english_amounts(text: str) -> str:
    found = list(_WORD.finditer(text))
    known = _SMALL.keys() | _TENS.keys() | _BIG.keys() | _ORDINAL.keys()
    pieces, done, at = [], 0, 0
    while at < len(found):
        words, end = [], at
        while end < len(found):
            word = found[end].group().lower()
            between = text[found[end - 1].end() : found[end].start()] if end > at else ""
            joins = word == "and" and words and words[-1] in _BIG and between == " "
            after = found[end + 1].group().lower() if end + 1 < len(found) else ""
            if joins and after in known - _BIG.keys():
                end += 1
                continue
            if word not in known or (words and between not in (" ", "-")):
                break
            if words and not _goes_on(words, word):
                break
            words.append(word)
            end += 1
        if not words:
            at += 1
            continue
        start = found[at].start()
        value = _value(words)
        exact = words[-1] not in _ORDINAL
        rest = text[found[end - 1].end() :].lower()
        money = re.match(r" (?:rupees?|percent|per cent)\b", rest)
        half = rest.startswith((" and a half", " and a quarter"))
        if (value >= (_LEAVE if exact else 4) or money) and not half:
            if words[0] in _BIG and re.search(r"\ba $", text[done:start], re.IGNORECASE):
                start -= 2
            ending = "" if exact else "th"
            if not exact and value % 100 not in (11, 12, 13):
                ending = {1: "st", 2: "nd", 3: "rd"}.get(value % 10, "th")
            pieces += [text[done:start], f"{value}{ending}"]
            done = found[end - 1].end()
        at = end
    return "".join([*pieces, text[done:]])


def _english_rows(text: str) -> str:
    """Phone numbers, said one digit at a time."""
    digit = "|".join(["zero", "oh", *list(_SMALL)[:9]])

    def join(match: re.Match) -> str:
        return "".join(str(_SMALL.get(word.lower(), 0)) for word in match.group().split())

    return re.sub(
        rf"\b(?:{digit})(?: (?:{digit})\b){{{_ROW - 1},}}", join, text, flags=re.IGNORECASE
    )


def _indian_times(text: str, language: Language) -> str:
    prefixes, hours, whole, clock = _CLOCK_WORDS[language]
    text = _same_letters(text)
    for prefix, (add, minutes) in prefixes.items():
        for hour, names in enumerate(hours.split(), 1):
            digits = f"{hour + add or 12}:{minutes}"
            pattern = rf"{_same_letters(prefix)}\s+(?:{_same_letters(names)})(?={clock})"
            text = re.sub(pattern, digits, text)
    for word, digits in whole.items():
        text = re.sub(rf"{_same_letters(word)}(?={clock})", digits, text)
    return text


def in_digits(text: str, language: Language) -> str:
    """The same words, with times, dates and larger amounts written as digits."""
    if language is Language.ENGLISH:
        return _english_amounts(_english_times(_english_rows(text)))
    return _indian_times(text, language) if language in _CLOCK_WORDS else text


# --- comparing


def found_in(text: str) -> set[str]:
    """The numbers in a text, whatever digits it uses. "7:00" is the same as "7"."""
    plain = "".join(str(unicodedata.digit(char)) if char.isdecimal() else char for char in text)
    plain = re.sub(r"(?<=\d),(?=\d{2,3}(?!\d))", "", plain)
    plain = re.sub(r"(?<=\d)[:.]00(?!\d)", "", plain)
    return {number.lstrip("0") or "0" for number in re.findall(r"\d+", plain)}


def days_in(text: str, language: Language) -> set[int]:
    text = _same_letters(text).casefold()
    return {
        day
        for day, names in enumerate(_DAYS[language].split())
        if any(_same_letters(name) in text for name in names.split("|"))
    }


def names_part_of_day(text: str, language: Language) -> bool:
    names = _same_letters(_PARTS[language])
    if language is Language.ENGLISH:
        names = rf"\b(?:{names})\b|\d ?[ap]\.?m\b"  # "8 am", but not "I am"
    return bool(re.search(names, _same_letters(text).casefold()))


# "Half past", "quarter to" and so on, which can stand between the part of the day and the hour.
_PARTLY = "साढ़|साडे|पौन|पावण|सवा|সাড়ে|পৌনে|সোয়া|સાડા|પોણા|સવા|ਸਾਢ|ਪੌਣ|ਸਵਾ|ସାଢ|ପୌଣ|ସୱା"


def without_added_part(original: str, text: str, source: Language, target: Language) -> str:
    """Takes out a part of the day next to a time when nobody said it. Models like to add one.

    Elsewhere it stays: in Hindi, dinner is "the night's food".
    """
    if not found_in(in_digits(original, source)) or names_part_of_day(original, source):
        return text
    text = _same_letters(text)
    if target is Language.ENGLISH:
        parts = "morning|afternoon|evening|night"
        added = (
            rf"(?<=\d) ?(?:[ap]\.?m\b|(?:in the|at) (?:{parts})\b|tonight\b)"
            rf"| (?:{parts})(?= at \d)"
        )
    else:
        names = _same_letters(_PARTS[target])
        added = rf"(?<!\S)(?:{names})[^\s\d,।.?!]*\s+(?=\d|{_same_letters(_PARTLY)})"
    return re.sub(added, "", text, flags=re.IGNORECASE)


def survive(
    original: str, text: str, source: Language, target: Language, *, strict: bool = True
) -> bool:
    """Whether a translation kept every number and weekday, and added no part of the day.

    When not `strict`, a number may also have become a word, which only a reader can check.
    """
    before = found_in(in_digits(original, source))
    after = found_in(in_digits(text, target))
    days, translated = days_in(original, source), days_in(text, target)
    if days and translated and days != translated:
        return False
    if not before or (not after and not strict):
        return True
    same = without_added_part(original, text, source, target) == _same_letters(text)
    return before == after and same
