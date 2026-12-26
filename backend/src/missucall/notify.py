"""Tells the user something at once, in their own browsers (Web Push). Off unless its key is set.

What is sent says only what happened and with whom, never what was said: it shows on a locked
screen. It is locked with the browser's own keys (RFC 8291), so Google, Apple and Mozilla pass it
on without being able to read it. Nothing here logs an address, a name or what was sent.
"""

import asyncio
import base64
import json
import logging
import os
import time
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
from urllib.parse import urlsplit

import httpx
import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from . import rings, store
from .config import app_name
from .core.rules import Person
from .logs import quiet_http

logger = logging.getLogger("missucall.notify")
quiet_http()

SITE = "https://missucall.vercel.app"  # says who sends, as the standard asks. No email address
BROWSERS = 10  # of one user
ANSWERS_WITHIN = 5  # seconds
WAITS_SECONDS = 24 * 60 * 60  # for a phone that is off. After a day it is on Today anyway
RINGS_SECONDS = 30
KEY_LASTS = 12 * 60 * 60  # the standard allows a day at most
RECORD = 4096
CURVE = ec.SECP256R1()

# The address comes from a browser, so without this list anyone could make our server call any
# other. These are the services behind Chrome, Firefox, Safari and Edge.
SERVICES = ("fcm.googleapis.com", "web.push.apple.com", "updates.push.services.mozilla.com")
SERVICE_ENDINGS = (".push.apple.com", ".push.services.mozilla.com", ".notify.windows.com")


class Kind(StrEnum):
    """The wording is in the user's language, in `notify.says` of `web/lib/words`."""

    EMERGENCY = "emergency"
    RANG = "rang"  # they rang, and the AI answered
    CHATTED = "chatted"  # the user rang, and the AI kept them company
    DIRECT = "direct"  # another account is ringing right now
    ASKED = "asked"  # they were busy and named a better time
    ANSWERED = "answered"  # they answered a message in the user's voice
    TEST = "test"
    BROKEN = "broken"  # only for the owner; see faults.py


@dataclass(frozen=True)
class Note:
    kind: Kind
    person: Person | None = None  # None: a number that isn't on the user's list
    call_id: str = ""  # a later one about the same call replaces it
    joinable: bool = True  # False when it wasn't said on a call, so there is no line to join

    def payload(self, language: str) -> bytes:
        """Everything a browser is told."""
        about_us = self.kind is Kind.BROKEN
        found = {
            "kind": self.kind,
            "name": app_name() if about_us else self.person.name if self.person else None,
            "language": language,
            "open": self._page(),
            # An emergency stays, whatever else comes about the same call.
            "tag": f"{self.call_id}{self.kind}" if self.kind is Kind.EMERGENCY else self.call_id,
        }
        return json.dumps(found, ensure_ascii=False).encode()

    def _page(self) -> str:
        # After the #, so that a call's ID reaches no server log.
        if self.kind is Kind.DIRECT:
            return f"/talk#{self.call_id}"
        if self.kind is Kind.EMERGENCY and self.call_id and self.joinable:
            return f"/help#{self.call_id}"
        if self.kind is Kind.BROKEN:
            return "/numbers"
        return f"/people/{self.person.id}" if self.person else "/"

    @property
    def waits(self) -> int:
        """Seconds. Being rung is no news once it is over."""
        return RINGS_SECONDS if self.kind is Kind.DIRECT else WAITS_SECONDS


def is_service(endpoint: str) -> bool:
    """Whether this is an address at one of the known push services."""
    try:
        parts = urlsplit(endpoint)
        plain = parts.scheme == "https" and parts.port is None and "@" not in parts.netloc
    except ValueError:
        return False
    host = parts.hostname or ""
    return plain and (host in SERVICES or host.endswith(SERVICE_ENDINGS))


def _text(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _raw(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _point(key: ec.EllipticCurvePublicKey) -> bytes:
    form = serialization.PublicFormat.UncompressedPoint
    return key.public_bytes(serialization.Encoding.X962, form)


def are_keys(p256dh: str, auth: str) -> bool:
    try:
        ec.EllipticCurvePublicKey.from_encoded_point(CURVE, _raw(p256dh))
        return len(_raw(auth)) == 16
    except ValueError:
        return False


@lru_cache(maxsize=2)
def _read_key(text: str) -> ec.EllipticCurvePrivateKey | None:
    try:
        return ec.derive_private_key(int.from_bytes(_raw(text)), CURVE)
    except ValueError:
        logger.warning("WEB_PUSH_KEY isn't a key, so there are no notifications")
        return None


def _key() -> ec.EllipticCurvePrivateKey | None:
    text = os.environ.get("WEB_PUSH_KEY", "").strip()
    return _read_key(text) if text else None


def public_key() -> str | None:
    """What a browser needs to accept our notifications. None: they are off."""
    key = _key()
    return _text(_point(key.public_key())) if key else None


def _derive(salt: bytes, secret: bytes, info: bytes, length: int) -> bytes:
    return HKDF(hashes.SHA256(), length, salt, info).derive(secret)


def lock(
    text: bytes, p256dh: str, auth: str, *, once: ec.EllipticCurvePrivateKey, salt: bytes
) -> bytes:
    """RFC 8291: only the browser that made these keys can open it."""
    theirs = _raw(p256dh)
    ours = _point(once.public_key())
    shared = once.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(CURVE, theirs))
    secret = _derive(_raw(auth), shared, b"WebPush: info\0" + theirs + ours, 32)
    key = _derive(salt, secret, b"Content-Encoding: aes128gcm\0", 16)
    nonce = _derive(salt, secret, b"Content-Encoding: nonce\0", 12)
    head = salt + RECORD.to_bytes(4) + bytes([len(ours)]) + ours
    return head + AESGCM(key).encrypt(nonce, text + b"\x02", None)


async def _send(
    http: httpx.AsyncClient, browser: store.Browser, body: bytes, waits: int = WAITS_SECONDS
) -> bool | None:
    """Whether the service took it. None for a browser that no longer wants any: it is forgotten."""
    key = _key()
    if key is None or not is_service(browser.endpoint):
        return None
    parts = urlsplit(browser.endpoint)
    claims = {
        "aud": f"{parts.scheme}://{parts.netloc}",
        "exp": int(time.time()) + KEY_LASTS,
        "sub": SITE,
    }
    locked = lock(
        body,
        browser.p256dh,
        browser.auth,
        once=ec.generate_private_key(CURVE),
        salt=os.urandom(16),
    )
    try:
        async with asyncio.timeout(ANSWERS_WITHIN):
            response = await http.post(
                browser.endpoint,
                content=locked,
                headers={
                    "authorization": f"vapid t={jwt.encode(claims, key, algorithm='ES256')}, "
                    f"k={public_key()}",
                    "content-encoding": "aes128gcm",
                    "content-type": "application/octet-stream",
                    "ttl": str(waits),
                    "urgency": "high",
                },
            )
        if response.status_code in (404, 410):
            await store.forget_browser(browser.user_id, browser.endpoint)
            return None
    except Exception as error:  # noqa: BLE001  a notification must never break what it is about
        logger.warning("a notification failed (%s)", type(error).__name__)
        return False
    if not response.is_success:
        logger.warning("a notification was refused: HTTP %d", response.status_code)
    return response.is_success


async def send(user: store.User, note: Note, *, only: str | None = None) -> list[bool | None]:
    """One answer for each of the user's browsers, or for one. Never raises."""
    if public_key() is None:
        return []
    try:
        browsers = await store.browsers_of(user.id)
    except store.StoreError as error:
        logger.warning("no notification without the database (%s)", type(error).__name__)
        return []
    body = note.payload(user.language)
    wanted = [each for each in browsers if only in (None, each.endpoint)]
    async with httpx.AsyncClient(timeout=ANSWERS_WITHIN, follow_redirects=False) as http:
        sending = (_send(http, each, body, note.waits) for each in wanted)
        return list(await asyncio.gather(*sending))


async def tell(user: store.User, note: Note, *, only: str | None = None) -> bool:
    """Tell all of the user's browsers, or one. In an emergency their own phones ring too. Whether
    at least one was reached. Never raises."""
    if note.kind is not Kind.EMERGENCY:
        return await _tell_browsers(user, note, only)
    both = _tell_browsers(user, note, only), rings.for_help(user, note.person, note.call_id)
    return any(await asyncio.gather(*both))


async def _tell_browsers(user: store.User, note: Note, only: str | None) -> bool:
    from . import faults  # it uses this file

    answers = await send(user, note, only=only)
    if failed := answers.count(False):
        await faults.note(faults.Fault.NOTIFICATION, failed)
    return any(answers)
