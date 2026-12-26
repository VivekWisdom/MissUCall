"""Signing in from the phone app, and the user's own phones, which ring for them.

Not `app_devices`: those are the phones of the people they call.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from .. import store

CODE_LASTS = timedelta(minutes=2)


@dataclass(frozen=True)
class Waiting:
    """A sign-in that Google has confirmed, until the app comes for it."""

    challenge: str
    account: UUID
    language: str


async def keep_code(code_hash: str, waiting: Waiting) -> None:
    ends = (datetime.now(UTC) + CODE_LASTS).isoformat()
    row = {
        "code_hash": code_hash,
        "challenge": waiting.challenge,
        "auth_user_id": str(waiting.account),
        "language": waiting.language,
        "expires_at": ends,
    }
    await store._send("POST", "app_sign_ins", json=row)


async def take_code(code_hash: str) -> Waiting | None:
    """Looking uses it up, so a wrong verifier gets no second try."""
    params = {"code_hash": f"eq.{code_hash}"}
    rows = await store._send("DELETE", "app_sign_ins", params=params)
    if not rows or datetime.fromisoformat(rows[0]["expires_at"]) <= datetime.now(UTC):
        return None
    return Waiting(rows[0]["challenge"], UUID(rows[0]["auth_user_id"]), rows[0]["language"])


async def forget_old_codes() -> None:
    params = {"expires_at": f"lte.{store._now()}"}
    await store._send("DELETE", "app_sign_ins", params=params)


# --- the phones


def _still_signed_in() -> dict[str, str]:
    """A phone that signed out has no session, so it can't ring or answer, whatever else is left."""
    return {"sessions.expires_at": f"gt.{store._now()}"}


async def keep_phone(
    user_id: int, session_key: str, token_hash: str, platform: str, push_token: str
) -> None:
    """One phone for each sign-in, and one owner for each phone: the last to sign in there."""
    for column, value in (("push_token", push_token), ("session_key", session_key)):
        await store._send("DELETE", "user_devices", params={column: f"eq.{value}"})
    row = {
        "user_id": user_id,
        "session_key": session_key,
        "token_hash": token_hash,
        "platform": platform,
        "push_token": push_token,
    }
    await store._send("POST", "user_devices", json=row)


async def phones_of(user_id: int) -> list[store.Phone]:
    params = {
        "user_id": f"eq.{user_id}",
        "select": "id,platform,push_token,sessions!inner(expires_at)",
    } | _still_signed_in()
    rows = await store._send("GET", "user_devices", params=params)
    return [store._pick(store.Phone, row) for row in rows]


async def whose_phone(token_hash: str) -> store.User | None:
    params = {
        "token_hash": f"eq.{token_hash}",
        "select": f"sessions!inner(expires_at),user:users({store.USER_COLUMNS})",
    } | _still_signed_in()
    rows = await store._send("GET", "user_devices", params=params)
    user = store._user(rows[0]["user"]) if rows else None
    return None if user and user.expired else user


async def forget_phone(phone_id: int) -> None:
    await store._send("DELETE", "user_devices", params={"id": f"eq.{phone_id}"})
