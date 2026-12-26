"""How calls end, what broke, and a stop that outlives a deleted person."""

from datetime import UTC, datetime, timedelta

from .. import store
from ..core.rules import Person

FAULTS_KEPT = timedelta(days=90)
WRITING_TAKES = timedelta(hours=1)  # far longer than any recap


# --- counts, for the owner only


async def how_calls_ended(last_days: int) -> list[dict]:
    """Each `outcome` with `practice`, `incoming` and how many `calls`. The database counts them, so
    nothing about a person gets here."""
    return await store._send("POST", "rpc/how_calls_ended", json={"last_days": last_days})


async def count_faults(last_days: int) -> dict[str, int]:
    rows = await store._send("POST", "rpc/count_faults", json={"last_days": last_days})
    return {row["kind"]: row["times"] for row in rows}


async def add_fault(kind: str) -> None:
    await store._send("POST", "faults", json={"kind": kind})


async def forget_old_faults() -> None:
    before = (datetime.now(UTC) - FAULTS_KEPT).isoformat()
    await store._send("DELETE", "faults", params={"created_at": f"lt.{before}"})


async def owner_to_tell(at_most_every: timedelta) -> store.User | None:
    """The owner, if nothing was sent to them for that long. Marks it as sent in the same step, so
    two faults at once can't both tell them."""
    before = (datetime.now(UTC) - at_most_every).isoformat()
    params = {
        "is_owner": "is.true",
        "or": f'(fault_told_at.is.null,fault_told_at.lt."{before}")',
        "select": "id",
    }
    rows = await store._send("PATCH", "users", params=params, json={"fault_told_at": store._now()})
    return await store.find_user_by_id(rows[0]["id"]) if rows else None


async def give_up_on_lost_recaps() -> int:
    """If the worker itself goes down, what was said is gone with it, and nobody marks the recap.
    Its page would say "being written" for good."""
    before = (datetime.now(UTC) - WRITING_TAKES).isoformat()
    lost = 0
    for table in ("calls", "other_calls"):
        params = {"recap": "eq.writing", "created_at": f"lt.{before}", "select": "id"}
        lost += len(await store._send("PATCH", table, params=params, json={"recap": "failed"}))
    return lost


# --- "stop calling me", after the person is deleted


async def remember_stop(person: Person) -> None:
    """Call it before they are deleted or their number changes. Without a number, nothing could
    tell that it is them again. The user plays the practice person, so theirs isn't kept."""
    if person.is_practice or not person.phone_ending:
        return
    params = {
        "id": f"eq.{person.id}",
        "phone_key": "not.is.null",
        "or": "(stopped_at.not.is.null,stop_heard_at.not.is.null)",
        "select": "user_id,phone_key,stopped_at,stop_heard_at",
    }
    if rows := await store._send("GET", "people", params=params):
        await store._send(
            "POST",
            "stopped_phones",
            prefer="resolution=merge-duplicates",
            params={"on_conflict": "user_id,phone_key"},
            json=rows,
        )


async def stop_kept_for(user_id: int, phone_key: str) -> dict:
    """What someone with this number asked for before, as values for their new row."""
    params = {
        "user_id": f"eq.{user_id}",
        "phone_key": f"eq.{phone_key}",
        "select": "stopped_at,stop_heard_at",
    }
    rows = await store._send("GET", "stopped_phones", params=params)
    return {key: at for key, at in rows[0].items() if at} if rows else {}


async def pause_is_on_their_row(user_id: int, phone_key: str) -> None:
    """Their new row now has a stop that was only heard, and a yes there ends it. A stop for good
    stays here."""
    params = {
        "user_id": f"eq.{user_id}",
        "phone_key": f"eq.{phone_key}",
        "stopped_at": "is.null",
    }
    await store._send("DELETE", "stopped_phones", params=params)
