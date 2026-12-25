"""The languages a call can be in. The screens have their own setting, on the user."""

from enum import StrEnum


class Language(StrEnum):
    HINDI = "hi"
    ENGLISH = "en"
    BENGALI = "bn"


# The switch. A language missing here can't be chosen, and nobody is called in it. A language stays
# off while scripts/eval_prism.py misses any stop request or emergency in it. Bengali is off: a stop
# said in Hindi on a Bengali call can be missed.
OFFERED = (Language.HINDI, Language.ENGLISH)

# A visitor's made-up names, the user's then the practice person's: they must never see the owner's.
MADE_UP_NAMES = {
    Language.HINDI: ("रोहन", "मौसी"),
    Language.ENGLISH: ("Rohan", "Mausi"),
    Language.BENGALI: ("রোহন", "মাসি"),
}


def code(language: Language) -> str:
    """What Sarvam calls it."""
    return f"{Language(language)}-IN"


def in_language(name: str, language: Language) -> str:
    """A made-up name as this language writes it. Any other name stays as it was typed."""
    for names in MADE_UP_NAMES.values():
        if name in names:
            return MADE_UP_NAMES[language][names.index(name)]
    return name
