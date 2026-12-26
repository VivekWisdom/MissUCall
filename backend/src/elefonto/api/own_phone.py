"""Signing in from the phone app, and the phone that then rings for the user.

Google refuses to sign anyone in inside an app's own web view. So the app opens the phone's
browser, and gets back a code that works once. The app proves that it was the one that asked with
a secret it never sends before (PKCE, RFC 7636).
"""

import base64
import hashlib
import hmac
import re
import secrets
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .. import push, store
from ..stores import own_phones
from . import phone

router = APIRouter()

CHALLENGE = re.compile(r"[A-Za-z0-9_-]{43}")  # a SHA-256 in base64url


class Back(BaseModel, extra="forbid"):
    code: Annotated[str, Field(max_length=200)]
    verifier: Annotated[str, Field(max_length=200)]


class MyPhone(BaseModel, extra="forbid"):
    platform: push.Platform
    push_token: str


class DeviceToken(BaseModel):
    device_token: str


async def code_for(waiting: own_phones.Waiting) -> str:
    code = secrets.token_urlsafe(32)
    await own_phones.keep_code(phone.fingerprint(code), waiting)
    return code


def matches(verifier: str, challenge: str) -> bool:
    digest = hashlib.sha256(verifier.encode()).digest()
    made = base64.urlsafe_b64encode(digest).rstrip(b"=")
    return hmac.compare_digest(made, challenge.encode())


@router.post("/api/app/enter", status_code=204)
async def enter(
    request: Request,
    response: Response,
    back: Back,
    space: Annotated[str | None, Cookie()] = None,
) -> None:
    """The app is back from Google. Its web view gets the space, as a browser would."""
    from . import app

    waiting = await own_phones.take_code(phone.fingerprint(back.code))
    if waiting is None or not matches(back.verifier, waiting.challenge):
        raise HTTPException(404, "This sign-in doesn't work any more")
    user = await store.find_user(app.key_of(space)) if space else None
    try:
        token = await app.open_kept_space(waiting.account, user, waiting.language)
    except app.sign_in.SignInFailed:
        raise HTTPException(429, "Too many new spaces today") from None
    app.give_cookie(request, response, app.COOKIE, token, app.SIGNED_IN_FOR)


@router.put("/api/me/phone")
async def this_is_my_phone(
    mine: MyPhone, space: Annotated[str | None, Cookie()] = None
) -> DeviceToken:
    """Only for an account. The phone belongs to this sign-in, and goes when that ends."""
    from . import app

    key = app.key_of(space) if space else ""
    user = await store.find_user(key) if key.startswith(store.SIGNED_IN) else None
    if user is None:
        raise HTTPException(403, "Sign in first")
    phone.check(mine.platform, mine.push_token)
    token = secrets.token_urlsafe(32)
    await own_phones.keep_phone(
        user.id, key, phone.fingerprint(token), mine.platform, mine.push_token
    )
    return DeviceToken(device_token=token)
