"""Two people with an account each, connected.

Each keeps their own row about the other, with everything that hangs on it. What is read here from
the other one's space is only what decides whether they may be rung.
"""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from .. import store
from ..core.rules import Person, TheirSide

INVITE_LASTS = timedelta(days=7)


async def with_their_side(user_id: int, people: list[Person]) -> list[Person]:
    """Someone whose answer is missing keeps no side, and `why_not_call` then refuses."""
    linked = [str(one.linked_user_id) for one in people if one.linked_user_id]
    if not linked:
        return people
    params = {
        "user_id": f"in.({','.join(linked)})",
        "linked_user_id": f"eq.{user_id}",
        "select": "user_id,stopped_at,consent_at,users(ring_hours,timezone)",
    }
    sides = {
        row["user_id"]: TheirSide(
            agreed=bool(row["consent_at"]) and not row["stopped_at"], **row["users"]
        )
        for row in await store._send("GET", "people", params=params)
    }
    return [replace(one, their_side=sides.get(one.linked_user_id)) for one in people]


async def find_linked(user_id: int, linked_user_id: int) -> Person | None:
    """This user's own row about that account."""
    params = {"user_id": f"eq.{user_id}", "linked_user_id": f"eq.{linked_user_id}"}
    rows = await store._send("GET", "people", params=params)
    if not rows:
        return None
    return (await with_their_side(user_id, [store._pick(Person, rows[0])]))[0]


async def has_any(user_id: int) -> bool:
    """Whether this user is connected with anyone, as far as their own rows tell."""
    params = {
        "user_id": f"eq.{user_id}",
        "linked_user_id": "not.is.null",
        "stopped_at": "is.null",
        "select": "id",
        "limit": 1,
    }
    return bool(await store._send("GET", "people", params=params))


async def link(person_id: int, linked_user_id: int) -> None:
    """They both said yes just now, which also takes back an earlier ending. Only for a row that
    is about nobody else's account."""
    params = {
        "id": f"eq.{person_id}",
        "or": f"(linked_user_id.is.null,linked_user_id.eq.{linked_user_id})",
    }
    values = {
        "linked_user_id": linked_user_id,
        "consent_at": store._now(),
        "stopped_at": None,
        "stop_heard_at": None,
    }
    if not await store._send("PATCH", "people", params=params, json=values):
        raise store.StoreError("this person has another account")


async def end(user_id: int, other_id: int) -> None:
    """For both, and for good: only a new invite that is accepted brings it back."""
    mine = f"and(user_id.eq.{user_id},linked_user_id.eq.{other_id})"
    theirs = f"and(user_id.eq.{other_id},linked_user_id.eq.{user_id})"
    params = {"or": f"({mine},{theirs})", "stopped_at": "is.null"}
    await store._send("PATCH", "people", params=params, json={"stopped_at": store._now()})


async def leave_all(user_id: int) -> None:
    """Their account goes. For the others it is as if they never had one, and nobody rings them
    before they are asked again."""
    params = {"linked_user_id": f"eq.{user_id}"}
    values = {"linked_user_id": None, "consent_at": None}
    await store._send("PATCH", "people", params=params, json=values)


# --- invites


async def save_invite(person_id: int, code_hash: str) -> None:
    """Replaces the one before, so only the newest works."""
    ends = (datetime.now(UTC) + INVITE_LASTS).isoformat()
    row = {"person_id": person_id, "code_hash": code_hash, "expires_at": ends}
    await store._send(
        "POST",
        "account_invites",
        prefer="resolution=merge-duplicates",
        params={"on_conflict": "person_id"},
        json=row,
    )


async def find_invite(code_hash: str) -> store.Paired | None:
    """Who sent it, and which of their people it is for. Looking doesn't use it."""
    still = f"gt.{store._now()}"
    row = await store._by_hash("account_invites", "code_hash", code_hash, expires_at=still)
    return store.Paired(**store._paired(row)) if row else None


async def take_invite(code_hash: str) -> bool:
    """Uses it up. False if someone was first."""
    params = {"code_hash": f"eq.{code_hash}", "expires_at": f"gt.{store._now()}"}
    return bool(await store._send("DELETE", "account_invites", params=params))


async def forget_invite(person_id: int) -> None:
    await store._send("DELETE", "account_invites", params={"person_id": f"eq.{person_id}"})


async def forget_old_invites() -> None:
    params = {"expires_at": f"lte.{store._now()}"}
    await store._send("DELETE", "account_invites", params=params)
