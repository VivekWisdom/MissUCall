"""The languages a call can be in. The screens have their own setting, on the user."""

from enum import StrEnum


class Language(StrEnum):
    """Every language Sarvam can hear, speak and chat in. `core/words` has what each one says."""

    HINDI = "hi"
    ENGLISH = "en"
    BENGALI = "bn"
    TAMIL = "ta"
    TELUGU = "te"
    KANNADA = "kn"
    MALAYALAM = "ml"
    MARATHI = "mr"
    GUJARATI = "gu"
    PUNJABI = "pa"
    ODIA = "od"  # as most of Sarvam writes it


# The switch. A language missing here can't be chosen, and nobody is called in it. A language stays
# off while scripts/eval_prism.py misses any stop request or emergency in it.
OFFERED = tuple(Language)

# A visitor's made-up names, the user's then the practice person's: they must never see the owner's.
MADE_UP_NAMES = {
    Language.HINDI: ("रोहन", "मम्मी"),
    Language.ENGLISH: ("Rohan", "Mammi"),
    Language.BENGALI: ("রোহন", "মাম্মি"),
    Language.TAMIL: ("ரோஹன்", "மம்மி"),
    Language.TELUGU: ("రోహన్", "మమ్మీ"),
    Language.KANNADA: ("ರೋಹನ್", "ಮಮ್ಮಿ"),
    Language.MALAYALAM: ("രോഹൻ", "മമ്മി"),
    Language.MARATHI: ("रोहन", "मम्मी"),
    Language.GUJARATI: ("રોહન", "મમ્મી"),
    Language.PUNJABI: ("ਰੋਹਨ", "ਮੰਮੀ"),
    Language.ODIA: ("ରୋହନ", "ମମ୍ମୀ"),
}


def code(language: Language) -> str:
    """What Sarvam calls it."""
    return f"{Language(language)}-IN"


def live_code(language: Language) -> str:
    """What Sarvam's live listening calls it. Only Odia differs."""
    return "or-IN" if language == Language.ODIA else code(language)


def is_made_up(name: str) -> bool:
    """Whether a user still has the name we gave them, and hasn't said their own."""
    return any(name == user for user, _ in MADE_UP_NAMES.values())


def in_language(name: str, language: Language) -> str:
    """A made-up name as this language writes it. Any other name stays as it was typed."""
    for names in MADE_UP_NAMES.values():
        if name in names:
            return MADE_UP_NAMES[language][names.index(name)]
    return name
