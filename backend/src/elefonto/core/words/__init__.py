"""Everything a call needs written in its own language. Models never write these fixed lines.

A new language needs a file here, and a place in `core/language.py`.
"""

from ..language import Language
from . import bn, en, gu, hi, kn, ml, mr, od, pa, ta, te
from .shape import CallWords

CALL_WORDS: dict[Language, CallWords] = {
    Language.HINDI: hi.WORDS,
    Language.ENGLISH: en.WORDS,
    Language.BENGALI: bn.WORDS,
    Language.TAMIL: ta.WORDS,
    Language.TELUGU: te.WORDS,
    Language.KANNADA: kn.WORDS,
    Language.MALAYALAM: ml.WORDS,
    Language.MARATHI: mr.WORDS,
    Language.GUJARATI: gu.WORDS,
    Language.PUNJABI: pa.WORDS,
    Language.ODIA: od.WORDS,
}
