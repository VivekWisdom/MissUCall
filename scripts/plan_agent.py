"""The agent that improves a week's plan (Sarvam Managed Agents): make it, and try it.

Usage:
    uv run --project backend scripts/plan_agent.py try --pretend    # calls nothing
    uv run --project backend scripts/plan_agent.py make             # new, or a new version
    uv run --project backend scripts/plan_agent.py try              # 5 made-up families

`make` and `try` reach Sarvam and `try` costs credits, so ask first. Each session is deleted, and
`try` then looks whether it has also left the agent's own list. See docs/plan.md, M27.
"""

import argparse
import asyncio
import logging
import time
from datetime import UTC, date, datetime, timedelta

from missucall.core import week
from missucall.core.language import Language
from missucall.core.openings import Style
from missucall.core.rules import Person
from missucall.core.week import Caller, Free, Kind, Week
from missucall.sarvam import planner

NOW = datetime(2026, 12, 26, 6, tzinfo=UTC)
INDIA, DUBAI, LONDON = "Asia/Kolkata", "Asia/Dubai", "Europe/London"
EVERY, WEEKEND = [0, 1, 2, 3, 4, 5, 6], [5, 6]


def _person(number: int, every: int, usual: list | None, zone: str = INDIA) -> Person:
    times = [{"days": days, "from": start, "to": end} for days, start, end in usual or []]
    return Person(
        id=number, name="", relation="mother", timezone=zone, language=Language.HINDI,
        is_adult=True, age_group=None, speak_slower=False, wait_longer=False, is_practice=False,
        consent_at=NOW.isoformat(), stopped_at=None, mood_enabled=False, mood_told_at=None,
        mood_refused_at=None, opening_style=Style.WARM, every_days=every,
        availability={"usual": times, "once": [], "away": []}, last_talked_at=None,
        snoozed_until=None, created_at=NOW.isoformat(),
    )  # fmt: skip


def _caller(number: int, usual: list, zone: str = INDIA) -> Caller:
    times = tuple(Free(**{"days": d, "from": start, "to": end}) for d, start, end in usual)
    return Caller(f"c{number}", "", zone, times)


# Two are across time zones, and in the last nobody is free.
FAMILIES: dict[str, tuple[list[Person], list[Caller]]] = {
    "both parents, two children": (
        [_person(1, 2, [(EVERY, "17:00", "20:00")]), _person(2, 3, [(EVERY, "10:00", "12:00")])],
        [
            _caller(1, [(EVERY, "18:00", "22:00"), (WEEKEND, "10:00", "13:00")]),
            _caller(2, [(EVERY, "09:00", "11:00")]),
        ],
    ),
    "a son in Dubai": (
        [_person(1, 2, [(EVERY, "18:00", "20:00")])],
        [_caller(1, [(EVERY, "17:00", "21:00")], DUBAI), _caller(2, [(WEEKEND, "18:00", "20:00")])],
    ),
    "three callers, one in London": (
        [_person(1, 1, [(EVERY, "16:00", "20:00")]), _person(2, 7, None)],
        [
            _caller(1, [(EVERY, "11:00", "14:00")], LONDON),
            _caller(2, [(EVERY, "17:00", "19:00")]),
            _caller(3, [([2, 4], "16:00", "20:00")]),
        ],
    ),
    "times that nobody has said": (
        [_person(1, 3, None), _person(2, 5, None)],
        [_caller(1, []), _caller(2, [(EVERY, "18:00", "20:00")])],
    ),
    "nobody free": (
        [_person(1, 2, [(EVERY, "10:00", "11:00")])],
        [_caller(1, [(EVERY, "20:00", "23:00")])],
    ),
}


async def make() -> None:
    """With PLAN_AGENT_ID set, that agent gets a new version. Otherwise a new one is made."""
    body = {
        "name": "week-plan",
        "instructions": planner.INSTRUCTIONS,
        "settings": planner.SETTINGS,
    }
    async with planner._client() as http:
        if made := planner.agent_id():
            told, path = {"data": planner.INSTRUCTIONS}, f"/v1/agents/{made}"
            await planner._send(http, "PUT", f"{path}/instructions", json=told)
            await planner._send(http, "PATCH", f"{path}/settings", json=planner.SETTINGS)
        else:
            made = (await planner._send(http, "POST", "/v2/agents", json=body))["id"]
        await planner._send(http, "POST", f"/v2/agents/{made}/versions", json={"note": "script"})
        await planner._send(http, "POST", f"/v2/agents/{made}/deploy", json={})
    print(f"PLAN_AGENT_ID={made}")


async def left_the_list(session: str) -> bool:
    async with planner._client() as http:
        path = f"/v1/agents/{planner.agent_id()}/conversations"
        return session not in str(await planner._send(http, "GET", path))


async def try_it(pretend: bool) -> None:
    useful = 0
    for name, (people, callers) in FAMILIES.items():
        starts = date(2026, 12, 27)
        about = Week(Kind.FAMILY, starts, NOW, tuple(people), tuple(callers))
        ours = week.make(about)
        print(f"{name}: {len(ours.lines)} calls, left out {list(ours.left_out)}")
        for line in ours.lines:
            when = f"{line.at + timedelta(hours=5.5):%H:%M}" if line.at else "ask them"
            print(f"  {line.day:%a %d} {when:8} {line.caller} calls {line.person_id}")
        if pretend or not ours.lines:
            continue
        started = time.perf_counter()
        found = await planner.improve(about, ours)
        print(
            f"  the agent: {'used' if found else 'not used'}, {time.perf_counter() - started:.1f} s"
        )
        if found:
            useful += 1
            gone = await planner.forget(found.session_id)
            print(
                f"  session deleted: {gone}, off the list: {await left_the_list(found.session_id)}"
            )
    if not pretend:
        print(f"useful: {useful} of {len(FAMILIES)}. See the cost on Sarvam's dashboard.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The agent for the week's plan")
    parser.add_argument("what", choices=["make", "try"])
    parser.add_argument("--pretend", action="store_true", help="only our own plans, no calls")
    chosen = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(make() if chosen.what == "make" else try_it(chosen.pretend))
