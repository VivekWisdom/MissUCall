"""A second opinion on the week's plan, from an agent at Sarvam (Managed Agents). Off unless
PLAN_AGENT_ID is set.

Code has already made a plan. The agent may only move calls to other times and callers that are free
too. It is told labels such as P1 and C2, never a name, a number, a note or a mood, and nobody under
18 is in a plan at all. `core/week.py` checks every line it gives. Whatever goes wrong here, the
code's own plan stands.

Written from docs.sarvam.ai/managed-agents and tried with made-up families on 26 December 2026.
"""

import asyncio
import json
import logging
import os
import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import uuid4

import httpx

from ..core import week
from ..core.today import days_since
from ..core.week import Line, Plan, Week

logger = logging.getLogger("missucall.planner")

BASE = "https://chat.sarvamclaw.sarvam.ai"
SECONDS = 25  # the user waits for all of it
POLL_SECONDS = 1.0
CHECKS = 4  # how often it may use `check_plan` in one turn
_LINE = {
    "type": "object",
    "properties": {
        "person": {"type": "string"},
        "caller": {"type": "string"},
        "day": {"type": "string", "description": "YYYY-MM-DD"},
        "time": {"type": ["string", "null"], "description": "2026-12-30T12:30Z, or null"},
    },
    "required": ["person", "caller", "day", "time"],
    "additionalProperties": False,
}
_LINES = {
    "type": "object",
    "properties": {"lines": {"type": "array", "items": _LINE}},
    "required": ["lines"],
    "additionalProperties": False,
}
INSTRUCTIONS = f"""You improve a plan that shares out phone calls in one week.

P1, P2 are the people to call. C1, C2 are those who call them. You know nothing else about them.
`could_be` lists every call that is possible: who, by whom, on which day, and from when to when. A
call without times has "time": null, because nobody knows yet what suits.
Start from `plan`, which already works. Change it only to share the calls out more evenly between
the callers, to spread one person's calls over the week, or to bring someone's call nearer to the
day it is due.
- Use only calls from `could_be`, starting inside their times.
- At most {week.MOST_CALLS} calls, and never two for one person on one day.
- Call each person exactly as often as `plan` does, never more: how often is not yours to change.
  Only someone in `people` who is not in `plan` may get one call.
- If you find nothing better, answer with `plan` as it is.
Call check_plan with your plan before you answer, and correct what it reports."""
# A new agent starts with every built-in tool on, web search too, and with an open model.
SETTINGS = {
    "version": 1,
    "model": "sarvam-105b",
    "reasoning": "none",  # with it a turn took 23 seconds, without it 4
    "temperature": 0.2,
    "max_output_tokens": 2000,
    "limits": {
        "max_turns": 2 * CHECKS,
        "max_tool_calls_per_turn": CHECKS,
        # Counts every step again, and Sarvam adds about 9,000 of its own to each. With 8,000 it
        # was stopped before it could check its plan once.
        "max_tokens_per_turn": 60_000,
    },
    "builtin_tools": {
        "web_search": False,
        "sandbox": False,
        "code_mode": False,
        "todo": False,
        "schedules": False,
        "clarify": False,
        "subagents": False,
    },
    "functions": [
        {
            "name": "check_plan",
            "description": "Says what is wrong with each line of a plan. An empty list is good.",
            "parameters": _LINES,
        }
    ],
    "function_timeout_seconds": 10,
    "output_schema": _LINES,
}


@dataclass(frozen=True)
class Improved:
    plan: Plan
    session_id: str


def agent_id() -> str | None:
    return os.environ.get("PLAN_AGENT_ID") or None


def _client() -> httpx.AsyncClient:
    headers = {
        "Authorization": f"Bearer {os.environ['SARVAM_API_KEY']}",
        "X-Panja-Origin": "managed_agents",
    }
    return httpx.AsyncClient(base_url=BASE, headers=headers, timeout=10)


async def _send(http: httpx.AsyncClient, method: str, path: str, **request) -> dict:
    response = await http.request(method, path, **request)
    response.raise_for_status()
    # A tool result is answered with a stream of the rest of the reply. Reading it to its end is
    # enough: the status and the answer then say the same.
    is_json = "json" in response.headers.get("content-type", "")
    return response.json() if response.content and is_json else {}


# --- what it is told, and what it says


def _moment(at: datetime) -> str:
    return f"{at.astimezone(UTC):%Y-%m-%dT%H:%MZ}"


class Labels:
    def __init__(self, about: Week) -> None:
        people = [one for one in about.people if week.may_plan(one, about.now)]
        self.week = about
        self.people = {f"P{n}": one.id for n, one in enumerate(people, 1)}
        self.callers = {f"C{n}": one.key for n, one in enumerate(about.callers, 1)}

    def write(self, lines: Sequence[Line]) -> list[dict]:
        person = {who: label for label, who in self.people.items()}
        caller = {who: label for label, who in self.callers.items()}
        return [
            {
                "person": person[line.person_id],
                "caller": caller[line.caller],
                "day": line.day.isoformat(),
                "time": _moment(line.at) if line.at else None,
            }
            for line in lines
        ]

    def read(self, given: object) -> list[Line | None]:
        """None for a line that makes no sense."""
        rows = given.get("lines") if isinstance(given, dict) else None
        found: list[Line | None] = []
        for row in rows if isinstance(rows, list) else []:
            try:
                at = row["time"] and datetime.fromisoformat(row["time"])
                if at and at.tzinfo is None:
                    raise ValueError("no time zone")
                found.append(
                    Line(
                        self.people[row["person"]],
                        self.callers[row["caller"]],
                        date.fromisoformat(row["day"]),
                        at or None,
                    )
                )
            except (KeyError, TypeError, ValueError):
                found.append(None)
        return found

    def could_be(self) -> list[dict]:
        """Every call that is possible, in one clock, so that it needs nobody's time zone."""
        found = []
        for label, person_id in self.people.items():
            person = self.week.person(person_id)
            for caller_label, key in self.callers.items():
                caller = self.week.caller(key)
                for day in self.week.days():
                    line = Line(person_id, key, day, None)
                    if week.why_not(self.week, line):
                        continue
                    row = {"person": label, "caller": caller_label, "day": day.isoformat()}
                    both = week.together(self.week, person, caller, day)
                    if both is None:
                        found.append(row)
                    for slot in both or []:
                        start = max(slot.start, self.week.now)
                        if start < slot.end:
                            found.append(row | {"from": _moment(start), "to": _moment(slot.end)})
        return found


def told(labels: Labels, plan: Plan) -> dict:
    """Everything that Sarvam gets."""
    people = {label: labels.week.person(who) for label, who in labels.people.items()}
    return {
        "week": [day.isoformat() for day in labels.week.days()],
        "people": {
            label: {
                "every_days": person.every_days,
                "days_since_last_talk": days_since(person, labels.week.now),
            }
            for label, person in people.items()
        },
        "callers": list(labels.callers),
        "could_be": labels.could_be(),
        "plan": labels.write(plan.lines),
    }


def problems(labels: Labels, given: object) -> list[dict]:
    """What `check_plan` answers: only what is wrong with which line."""
    found, before = [], []
    for number, line in enumerate(labels.read(given), 1):
        reason = week.why_not(labels.week, line, before) if line else week.Problem.UNKNOWN
        if reason:
            found.append({"line": number, "problem": reason})
        else:
            before.append(line)
    return found


def better(labels: Labels, plan: Plan, given: object) -> Plan | None:
    """The agent's plan, if it is allowed and really better. Nobody is called more or less often
    than in ours: the user chose how often. Only someone we had to leave out may get a call."""
    lines = week.keep_good(labels.week, [line for line in labels.read(given) if line])
    ours, theirs = (Counter(one.person_id for one in each) for each in (plan.lines, lines))
    reached = {who for who in plan.left_out if theirs[who] == 1}
    if theirs != ours + Counter(reached):
        return None
    if not reached and week.cost(labels.week, lines) >= week.cost(labels.week, plan.lines):
        return None
    left = tuple(who for who in plan.left_out if who not in reached)
    return Plan(week.in_order(labels.week, lines), left)


# --- the conversation


def _pick(found: dict, *names: str):
    return next((found[name] for name in names if found.get(name) is not None), None)


async def _answer_checks(
    http: httpx.AsyncClient, labels: Labels, session: str, status: dict
) -> None:
    waiting: dict[str, list[dict]] = {}
    for action in _pick(status, "requiredActions", "required_actions") or []:
        given = action.get("arguments")
        try:
            given = json.loads(given) if isinstance(given, str) else given
        except ValueError:
            given = None
        known = action.get("name") == "check_plan"
        waiting.setdefault(_pick(action, "requestId", "request_id"), []).append(
            {
                "toolCallId": _pick(action, "toolCallId", "tool_call_id"),
                "output": json.dumps(problems(labels, given) if known else "no such tool"),
                "isError": not known,
            }
        )
    if not waiting:
        raise ValueError("it waits for something we don't know")
    for request, results in waiting.items():
        await _send(
            http,
            "POST",
            f"/v1/conversations/{session}/tool-results",
            headers={"Idempotency-Key": request},
            json={"requestId": request, "results": results},
        )


async def _turn(http: httpx.AsyncClient, labels: Labels, session: str, text: str) -> object:
    message = {"id": str(uuid4()), "role": "user", "parts": [{"type": "text", "text": text}]}
    body = {"id": session, "stream": False, "message": message}
    response = _pick(await _send(http, "POST", "/v1/responses", json=body), "responseId")
    path = f"/v1/conversations/{session}/responses/{response}"
    while True:
        status = await _send(http, "GET", f"{path}/status")
        state = status.get("status")
        if state == "requires_action":
            await _answer_checks(http, labels, session, status)
        elif state == "completed":
            done = await _send(http, "GET", path)
            return _pick(done, "structuredOutput", "structured_output")
        elif state != "in_progress":
            # Also when its answer had the wrong shape twice: `schema_mismatch`.
            raise ValueError("the turn failed")
        await asyncio.sleep(POLL_SECONDS)


async def improve(about: Week, plan: Plan, session: str | None = None) -> Improved | None:
    """None whenever there is nothing better, for any reason. A session that is of no more use is
    deleted at once. `session` goes on with an earlier one, after the user changed something."""
    if not (agent := agent_id()) or not plan.lines:
        if session:
            await forget(session)
        return None
    labels, started = Labels(about), time.perf_counter()
    found = None
    try:
        async with asyncio.timeout(SECONDS), _client() as http:
            if session is None:
                made = await _send(http, "POST", "/v1/conversations", json={"agentId": agent})
                session = made["id"]
            given = await _turn(http, labels, session, json.dumps(told(labels, plan)))
            found = better(labels, plan, given)
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError) as error:
        logger.warning("the agent gave no plan (%s)", type(error).__name__)
    logger.info("the agent took %.1f s, useful: %s", time.perf_counter() - started, bool(found))
    if found:
        return Improved(found, session)
    if session:
        await forget(session)
    return None


async def forget(session: str) -> bool:
    """Deletes the conversation at Sarvam. False if it may still be there."""
    try:
        async with _client() as http:
            response = await http.delete(f"/v1/conversations/{session}")
        gone = response.is_success or response.status_code == 404
    except httpx.HTTPError as error:
        logger.warning("a session is still at Sarvam (%s)", type(error).__name__)
        return False
    if not gone:
        logger.warning("a session is still at Sarvam (HTTP %d)", response.status_code)
    return gone
