"""Calls to the phone line that Sarvam Voice Agents answers for the user. No network here."""

import hashlib
import hmac
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import NAMESPACE_URL, UUID, uuid5

from .language import Language
from .recap import Kind, Recap
from .rules import Person

SIGNED_WITHIN = timedelta(minutes=5)  # Sarvam's own advice, so an old delivery can't be replayed


class Mode(StrEnum):
    CHAT = "chat"
    MESSAGE = "message"  # Jumbo only takes a message


def mode_for(person: Person | None) -> Mode:
    """Jumbo chats only with adults the user has added."""
    return Mode.CHAT if person and person.may_chat else Mode.MESSAGE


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
