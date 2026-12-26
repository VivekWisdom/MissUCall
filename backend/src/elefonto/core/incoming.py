"""Calls to the phone line that Sarvam Voice Agents answers for the user. No network here."""

import hashlib
import hmac
import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import NAMESPACE_URL, UUID, uuid5

from .language import Language, in_language
from .lines import clean_name
from .recap import Kind, Recap
from .rules import Person

SIGNED_WITHIN = timedelta(minutes=5)  # Sarvam's own advice, so an old delivery can't be replayed


class Mode(StrEnum):
    CHAT = "chat"
    MESSAGE = "message"  # The AI only takes a message
    # Only for an agent that knows these too: see `Settings.closes` in phone_line.py.
    CHOOSE = "choose"  # they are on several lists, so the AI first asks who the call is for
    CLOSED = "closed"  # a fixed sentence, and nothing is kept
    FULL = "full"  # the same, because the day's limit is used up


def mode_for(person: Person | None) -> Mode:
    """The AI chats only with adults the user has added."""
    return Mode.CHAT if person and person.may_chat else Mode.MESSAGE


# What the greeting says after the AI's name and "This call is recorded." Fixed, so no model writes it.
# The agent speaks these two languages. It names who gets the message before the caller says a word,
# and everyone who is turned away hears the number for an emergency.
ONE, CHOOSE, SAVED_ONLY, ON_NO_LIST, UNCLEAR, FULL = (
    "one",
    "choose",
    "saved_only",
    "on_no_list",
    "unclear",
    "full",
)
SAYS = {
    Language.HINDI: {
        ONE: "{names} से अभी बात नहीं हो पाएगी। सार {names} को मिलेगा। बताइए, क्या कहना है?",
        CHOOSE: "यह फ़ोन किसके लिए है: {names}? सार सिर्फ़ उन्हीं को मिलेगा।",
        SAVED_ONLY: "यह नंबर सिर्फ़ सेव किए हुए लोगों के लिए है, इसलिए संदेश नहीं लिया जा सकता।",
        ON_NO_LIST: "आपका नंबर यहाँ किसी की सूची में नहीं है, इसलिए संदेश नहीं लिया जा सकता।",
        UNCLEAR: "यह पता नहीं चल पा रहा कि यह फ़ोन किसके लिए है, इसलिए संदेश नहीं लिया जा सकता।",
        FULL: "आज और संदेश नहीं लिए जा सकते। कल फिर फ़ोन कीजिए।",
    },
    Language.ENGLISH: {
        ONE: "{names} can't talk right now. {names} gets a summary. What would you like to say?",
        CHOOSE: "Who is this call for: {names}? Only they get a summary.",
        SAVED_ONLY: "This number is only for saved contacts, so I can't take a message.",
        ON_NO_LIST: "Your number isn't on anyone's list here, so I can't take a message.",
        UNCLEAR: "I can't tell who this call is for, so I can't take a message.",
        FULL: "I can't take more messages today. Please try again tomorrow.",
    },
}
IN_AN_EMERGENCY = {
    Language.HINDI: " इमरजेंसी हो, तो अभी एक एक दो पर फ़ोन कीजिए। नमस्ते।",
    Language.ENGLISH: " In an emergency, call one one two now. Goodbye.",
}
OR = {Language.HINDI: " या ", Language.ENGLISH: " or "}
MOST_CHOICES = 4  # more can't be kept in mind on the phone


def says(what: str, language: Language, names: Sequence[str] = ()) -> str:
    text = SAYS[language][what]
    if "{names}" not in text:
        return text + IN_AN_EMERGENCY[language]
    known = [first_name(in_language(name, language)) for name in names]
    return text.format(names=OR[language].join(filter(None, [", ".join(known[:-1]), known[-1]])))


def first_name(name: str) -> str:
    """All that a caller may hear of a user. A caller's number can be faked."""
    return clean_name(name).split()[0]


def choices(names: Sequence[str]) -> str:
    """As the agent gets them. It answers with a number, because it may spell a name another way."""
    return ", ".join(f"{at}: {first_name(name)}" for at, name in enumerate(names, 1))


def cannot_choose(names: Sequence[str]) -> bool:
    """Too many, or two that sound the same. Anyone can add a number to their list and call
    themselves what they like, so a message is lost rather than given to the wrong one."""
    sounds = {_sound(first_name(name)) for name in names}
    return len(names) > MOST_CHOICES or len(sounds) < len(names)


def _sound(name: str) -> str:
    """Its consonants, so that "Rohan", "Rohaan" and "रोहन" are one name. Unicode calls the letters of every
    Indian alphabet by their sound: "DEVANAGARI LETTER RA"."""
    letters = []
    for letter in name:
        if letter.isascii():
            letters.append(letter.upper())
        elif " LETTER " in (called := unicodedata.name(letter, "")):
            letters.append(called.split(" LETTER ")[1])
    text = "".join(letters)
    starts = "A" if text[:1] in "AEIOU" else ""
    return starts + re.sub(r"(.)\1+", r"\1", re.sub(r"[^A-Z]|[AEIOU]", "", text))


def chosen(names: Sequence[str], told: Mapping[str, object]) -> int | None:
    """Which of them gets the message, from what the agent was told and wrote down. None: nobody can
    be sure. The lists can change during a call, so what it was told must still be true."""
    mode = told.get("mode")
    if mode in (Mode.CLOSED, Mode.FULL) or not names:
        return None
    if len(names) == 1 and mode != Mode.CHOOSE:
        greeted = told.get("user_name")
        return 0 if not greeted or greeted == first_name(names[0]) else None
    if cannot_choose(names) or told.get("choices") != choices(names):
        return None
    picked = str(told.get("for_whom") or "").strip()
    return int(picked) - 1 if picked.isdecimal() and 1 <= int(picked) <= len(names) else None


def clean_phone(text: str) -> str:
    """One way of writing a number, such as +919876543210. Without a country it is Indian."""
    digits = re.sub(r"[\s().-]", "", text)
    if re.fullmatch(r"0?[1-9]\d{9}", digits):
        digits = "+91" + digits[-10:]
    elif re.fullmatch(r"(?:00|91)[1-9]\d{9,12}", digits):
        digits = "+" + digits.removeprefix("00")
    if not re.fullmatch(r"\+[1-9]\d{7,14}", digits):
        raise ValueError("not a phone number")
    return digits


def ending(phone: str) -> str:
    """The last four digits, all that is ever kept to show."""
    return "".join(letter for letter in phone if letter in "0123456789")[-4:]


def phone_key(phone: str, secret: str) -> str:
    """Numbers are easy to guess from a plain hash, so this one needs our key."""
    return hmac.new(secret.encode(), clean_phone(phone).encode(), hashlib.sha256).hexdigest()


def is_signed(body: bytes, signature: str, timestamp: str, secret: str, now: datetime) -> bool:
    if not re.fullmatch(r"\d{1,12}", timestamp):
        return False
    if abs(now.timestamp() - int(timestamp)) > SIGNED_WITHIN.total_seconds():
        return False
    signed = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256)
    return hmac.compare_digest(f"sha256={signed.hexdigest()}".encode(), signature.encode())


def id_for(interaction: str) -> UUID:
    """The same call always gets the same ID, so one delivered twice is saved once."""
    return uuid5(NAMESPACE_URL, f"sarvam:{interaction}")


_ALPHABETS = {
    0x0900: Language.HINDI,
    0x0980: Language.BENGALI,
    0x0A00: Language.PUNJABI,
    0x0A80: Language.GUJARATI,
    0x0B00: Language.ODIA,
    0x0B80: Language.TAMIL,
    0x0C00: Language.TELUGU,
    0x0C80: Language.KANNADA,
    0x0D00: Language.MALAYALAM,
}


def language_of(text: str, usual: Language | None = None) -> Language:
    """From the alphabet. `usual` settles the one that Hindi and Marathi share."""
    letters = [ord(letter) & ~0x7F for letter in text if ord(letter) & ~0x7F in _ALPHABETS]
    if not letters:
        return Language.ENGLISH
    found = _ALPHABETS[max(set(letters), key=letters.count)]
    if found is Language.HINDI and usual is Language.MARATHI:
        return usual
    return found


@dataclass(frozen=True)
class Finished:
    """A call that is over. What was said is dropped once the recap is written."""

    id: UUID
    phone: str
    at: datetime
    turns: Sequence[tuple[bool, str]]  # whether the caller said it, and the words
    by_us: bool = False  # The AI rang them, because the user pressed for it


def may_see(found: Recap, person: Person | None) -> Recap:
    """From someone under 18, only what they asked to pass on. Never a mood from this line."""
    notes = found.notes
    if person and not person.may_chat:
        notes = tuple(note for note in notes if note.kind is Kind.MESSAGE)
    chatted = mode_for(person) is Mode.CHAT
    return Recap(
        notes=notes,
        question=found.question if chatted else None,
        suggested_at=found.suggested_at,
    )
