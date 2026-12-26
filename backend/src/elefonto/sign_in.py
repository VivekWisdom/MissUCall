"""Signing in with Google, through Supabase Auth, all on the server.

The browser never gets Supabase's tokens. We ask who signed in, keep their ID and at most their
first name, and give the browser a cookie of our own. The proof key (PKCE) ties a sign-in to the browser that started it.
"""

import base64
import hashlib
import os
import secrets
from urllib.parse import urlencode
from uuid import UUID

import httpx

from .core.lines import clean_name

SECONDS = 8
NAME_SECONDS = 3  # someone is waiting to get in, and it works without a name


class SignInFailed(Exception):
    """Supabase or Google said no, or didn't answer. The words are never shown or logged."""


def _auth(path: str) -> str:
    return f"{os.environ['SUPABASE_URL'].rstrip('/')}/auth/v1/{path}"


def _headers() -> dict[str, str]:
    return {"apikey": os.environ["SUPABASE_SECRET_KEY"]}


def new_proof() -> str:
    return secrets.token_urlsafe(48)


def google_address(proof: str, back_to: str) -> str:
    """Where to send the browser. Google asks which account, then sends it to `back_to`."""
    digest = hashlib.sha256(proof.encode()).digest()
    query = {
        "provider": "google",
        "redirect_to": back_to,
        "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
        "code_challenge_method": "s256",
        "prompt": "select_account",
    }
    return f"{_auth('authorize')}?{urlencode(query)}"


async def who_signed_in(code: str, proof: str) -> UUID:
    """Trades the code from the address for the ID of the account. Works once."""
    try:
        async with httpx.AsyncClient(headers=_headers(), timeout=SECONDS) as http:
            response = await http.post(
                _auth("token"),
                params={"grant_type": "pkce"},
                json={"auth_code": code, "code_verifier": proof},
            )
            response.raise_for_status()
            return UUID(response.json()["user"]["id"])
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
        raise SignInFailed(type(error).__name__) from None


def _first_of(full: str) -> str | None:
    """The first word that is a name, not an initial or a title. Few use the rest at home."""
    first = next((word for word in full.split() if len(word) > 1 and word[-1] != "."), "")
    try:
        return clean_name(first)
    except ValueError:
        return None


async def first_name(account: UUID) -> str | None:
    """What Google calls them. None if that isn't known: a name must never stop a sign-in."""
    try:
        async with httpx.AsyncClient(headers=_headers(), timeout=NAME_SECONDS) as http:
            response = await http.get(_auth(f"admin/users/{account}"))
            response.raise_for_status()
            return _first_of(response.json()["user_metadata"]["full_name"])
    except (httpx.HTTPError, AttributeError, KeyError, TypeError, ValueError):
        return None


async def forget_account(auth_user_id: str) -> None:
    """Deletes the account, with the email address and name that Google gave to Supabase."""
    try:
        async with httpx.AsyncClient(headers=_headers(), timeout=SECONDS) as http:
            response = await http.delete(_auth(f"admin/users/{UUID(auth_user_id)}"))
            if response.status_code != httpx.codes.NOT_FOUND:
                response.raise_for_status()
    except httpx.HTTPError as error:
        raise SignInFailed(type(error).__name__) from None
