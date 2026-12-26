"""Makes a phone ring, through Apple (APNs) or Google (FCM). Off unless their keys are set.

The only kind of push there is: `Ring`. Nothing here logs a token, a name or what was sent.
"""

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from functools import lru_cache
from typing import Protocol
from uuid import UUID

import httpx
import jwt

from .logs import quiet_http

logger = logging.getLogger("missucall.push")
quiet_http()

# A ring that can't be delivered at once is dropped. Apple advises this, because an iPhone must
# show a call for every such push, even one that comes too late.
WAITS_SECONDS = 10
ANSWERS_WITHIN = 4  # seconds, for Apple or Google
APPLE = "https://api.push.apple.com"
APPLE_SANDBOX = "https://api.sandbox.push.apple.com"  # for an app installed from Xcode
APPLE_KEY_LASTS = 40 * 60  # Apple wants a new one after 20 to 60 minutes
GOOGLE = "https://fcm.googleapis.com"
GOOGLE_SIGN_IN = "https://oauth2.googleapis.com/token"
GOOGLE_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"


class Platform(StrEnum):
    IOS = "ios"
    ANDROID = "android"


class Sent(StrEnum):
    YES = "yes"
    GONE = "gone"  # the app is no longer on that phone, so forget its token
    NO = "no"


@dataclass(frozen=True)
class Ring:
    call_id: UUID
    user_name: str
    language: str
    expires_at: datetime
    kind: str = "call"  # "direct": another account rings. "help": someone may need help

    def payload(self) -> dict[str, str]:
        """Everything a phone is told. Google takes only text, so both get the same."""
        found = {
            "type": "ring",
            "call_id": str(self.call_id),
            "user_name": self.user_name,
            "language": self.language,
            "expires_at": self.expires_at.astimezone(UTC).isoformat(timespec="seconds"),
        }
        return found if self.kind == "call" else found | {"kind": self.kind}


class Service(Protocol):
    async def send(self, http: httpx.AsyncClient, push_token: str, ring: Ring) -> Sent: ...


@lru_cache(maxsize=2)
def _apple_token(key: str, key_id: str, team: str, turn: int) -> str:
    """The same for a whole turn, because Apple refuses tokens that change too often."""
    claims = {"iss": team, "iat": turn * APPLE_KEY_LASTS}
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": key_id})


@dataclass(frozen=True, repr=False)
class Apple:
    key: str
    key_id: str
    team: str
    bundle: str
    address: str = APPLE

    async def send(self, http: httpx.AsyncClient, push_token: str, ring: Ring) -> Sent:
        now = int(time.time())
        token = _apple_token(self.key, self.key_id, self.team, now // APPLE_KEY_LASTS)
        response = await http.post(
            f"{self.address}/3/device/{push_token}",
            headers={
                "authorization": f"bearer {token}",
                "apns-push-type": "voip",
                "apns-topic": f"{self.bundle}.voip",
                "apns-priority": "10",
                "apns-expiration": str(now + WAITS_SECONDS),
            },
            json=ring.payload(),
        )
        if response.status_code == 200:
            return Sent.YES
        if response.status_code == 410:
            return Sent.GONE
        # Not GONE for "BadDeviceToken" either: a wrong setting here would unpair every phone.
        _note("Apple", response.status_code, _json(response).get("reason"))
        return Sent.NO


@dataclass(frozen=True, repr=False)
class Google:
    project: str
    email: str
    key: str

    async def send(self, http: httpx.AsyncClient, push_token: str, ring: Ring) -> Sent:
        message = {
            "token": push_token,
            "data": ring.payload(),
            "android": {"priority": "HIGH", "ttl": f"{WAITS_SECONDS}s"},
        }
        response = await http.post(
            f"{GOOGLE}/v1/projects/{self.project}/messages:send",
            headers={"authorization": f"Bearer {await self._access(http)}"},
            json={"message": message},
        )
        if response.status_code == 200:
            return Sent.YES
        details = (_json(response).get("error") or {}).get("details") or []
        reason = next((each["errorCode"] for each in details if "errorCode" in each), None)
        if reason == "UNREGISTERED":
            return Sent.GONE
        _note("Google", response.status_code, reason)
        return Sent.NO

    async def _access(self, http: httpx.AsyncClient) -> str:
        kept = _google_access.get(self.email)
        if kept and kept[1] > time.time():
            return kept[0]
        now = int(time.time())
        claims = {
            "iss": self.email,
            "scope": GOOGLE_SCOPE,
            "aud": GOOGLE_SIGN_IN,
            "iat": now,
            "exp": now + 3600,
        }
        form = {
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": jwt.encode(claims, self.key, algorithm="RS256"),
        }
        response = await http.post(GOOGLE_SIGN_IN, data=form)
        response.raise_for_status()
        found = response.json()
        ends = now + int(found["expires_in"]) - 300
        _google_access[self.email] = (found["access_token"], ends)
        return found["access_token"]


_google_access: dict[str, tuple[str, float]] = {}  # by account, with when to ask again


def _json(response: httpx.Response) -> dict:
    try:
        found = response.json()
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def _note(service: str, status: int, reason: object) -> None:
    """Their name for the problem, such as BadDeviceToken. Anything longer could hold more."""
    known = isinstance(reason, str) and reason.replace("_", "").isalpha() and len(reason) < 40
    logger.warning("%s refused a ring: HTTP %s %s", service, status, reason if known else "")


def _apple() -> Apple | None:
    names = ("APNS_KEY", "APNS_KEY_ID", "APPLE_TEAM_ID", "APPLE_BUNDLE_ID")
    key, *others = (os.environ.get(name, "").strip() for name in names)
    if not key or not all(others):
        return None
    address = APPLE_SANDBOX if os.environ.get("APNS_SANDBOX") == "1" else APPLE
    return Apple(key.replace("\\n", "\n"), *others, address=address)


def _google() -> Google | None:
    account = os.environ.get("FCM_SERVICE_ACCOUNT", "").strip()
    if not account:
        return None
    try:
        found = json.loads(account)
        return Google(found["project_id"], found["client_email"], found["private_key"])
    except (ValueError, KeyError, TypeError):
        logger.warning("FCM_SERVICE_ACCOUNT isn't the file that Google gives, so Android is off")
        return None


def services() -> dict[Platform, Service]:
    """The ones that are set up. None of them: the link works, and nothing rings."""
    found = {Platform.IOS: _apple(), Platform.ANDROID: _google()}
    return {platform: service for platform, service in found.items() if service}


def client() -> httpx.AsyncClient:
    """Apple speaks only HTTP/2."""
    return httpx.AsyncClient(http2=True, timeout=ANSWERS_WITHIN)


async def send(phones: list[tuple[Platform, str]], ring: Ring) -> list[Sent]:
    """One answer for each phone, in order. It never raises: a call goes on without a ring."""
    ready = services()

    async def one(http: httpx.AsyncClient, platform: Platform, push_token: str) -> Sent:
        if platform not in ready:
            return Sent.NO
        try:
            async with asyncio.timeout(ANSWERS_WITHIN):
                return await ready[platform].send(http, push_token, ring)
        except Exception as error:  # noqa: BLE001  a ring must never break the call
            # The kind only: its text can hold the address, and the token is in that.
            logger.warning("a ring for %s failed (%s)", platform, type(error).__name__)
            return Sent.NO

    async with client() as http:
        return list(await asyncio.gather(*(one(http, *phone) for phone in phones)))
