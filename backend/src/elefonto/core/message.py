"""A message in the user's own cloned voice: what may be sent, and that only approved words are
spoken. No network here.

The user hears the message before sending it. What they heard is tied to a key made from the text,
the language and the voice, so changing any of them means hearing it again.
"""

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta

from .language import Language
from .lines import clean_name
from .words import CALL_WORDS

LONGEST = 300  # letters; about 25 seconds
LINK_LASTS = timedelta(days=7)
KEPT = timedelta(days=30)  # then the daily clean-up takes it, with its answer
APPROVAL_LASTS = timedelta(hours=1)
OPENS = 5  # each one is spoken anew, because the sound is never kept
ANSWERS = 3
_MARKUP = str.maketrans("", "", "<>[]{}")  # a voice could take these as instructions


@dataclass(frozen=True)
class Message:
    """What the user typed, and what the voice says: the same, or its translation."""

    person_id: int
    wrote: str
    says: str
    language: Language  # of `says`
    voice_id: str


def clean(text: str) -> str:
    """One line. It happens before the user sees and hears it, so nothing changes afterwards."""
    return " ".join(text.translate(_MARKUP).split())


def before(user: str, language: Language) -> str:
    """What the AI says first: it is an AI, and this is a copy of the user's voice."""
    words = CALL_WORDS[language]
    return words.before_message.format(user=clean_name(user), name=words.companion)


def fingerprint(message: Message) -> str:
    parts = (str(message.person_id), message.wrote, message.says, message.language)
    return hashlib.sha256("\n".join((*parts, message.voice_id)).encode()).hexdigest()


def _seal(secret: str, message: Message, until: int) -> str:
    signed = f"message:{until}:{fingerprint(message)}"
    return hmac.new(secret.encode(), signed.encode(), hashlib.sha256).hexdigest()


def heard(secret: str, message: Message, now: datetime) -> str:
    """Goes out with the sound. Only it lets this message be sent."""
    until = int((now + APPROVAL_LASTS).timestamp())
    return f"{until}.{_seal(secret, message, until)}"


def was_heard(secret: str, message: Message, approval: str, now: datetime) -> bool:
    until, _, seal = approval.partition(".")
    if not (until.isascii() and until.isdecimal()) or int(until) < now.timestamp():
        return False
    return hmac.compare_digest(seal.encode(), _seal(secret, message, int(until)).encode())
