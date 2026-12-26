"""When the user's own phone may ring."""

from dataclasses import dataclass

from .. import store


@dataclass(frozen=True)
class MyHours:
    ring_hours: dict | None  # read it through core/hours.py. None: not chosen
    timezone: str | None
    help_in_quiet: bool  # someone who may need help rings through the quiet hours too


async def read(user_id: int) -> MyHours:
    params = {"id": f"eq.{user_id}", "select": "ring_hours,timezone,help_in_quiet"}
    rows = await store._send("GET", "users", params=params)
    if not rows:
        raise store.StoreError("the user is gone")
    return store._pick(MyHours, rows[0])


async def save(user_id: int, **values) -> None:
    await store.change_user(user_id, **values)
