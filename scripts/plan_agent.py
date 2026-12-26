"""The agent that understands a change to the week's plan (Sarvam Managed Agents, in Cowork).

Usage:
    uv run --project backend scripts/plan_agent.py try --pretend    # calls nothing
    uv run --project backend scripts/plan_agent.py look             # only reads
    uv run --project backend scripts/plan_agent.py make             # a new version
    uv run --project backend scripts/plan_agent.py tidy             # deletes every session of it
    uv run --project backend scripts/plan_agent.py try --half tune  # then `--half report`
    uv run --project backend scripts/plan_agent.py compare          # `try` with each way to set it up

Without PLAN_AGENT_ID in .env, they use your only agent called week-plan.
All but the first reach Sarvam. `make`, `tidy` and `compare` change something there, and `try` and
`compare` cost credits, so ask first. Never run `tidy` while the agent is on: it also ends what users have just begun.

`try` says the made-up sentences in `backend/evals/week_changes.json`. Tune the instructions on one
half only, and report the other. Each session is deleted afterwards. See docs/plan.md, M27.
"""

import argparse
import asyncio
import json
import logging
import os
import statistics
import time
from collections import Counter
from contextvars import ContextVar
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

import missucall.config  # noqa: F401  loads .env
from missucall.core import names, week
from missucall.core.language import Language
from missucall.core.openings import Style
from missucall.core.rules import Person
from missucall.core.week import Caller, Change, Free, Kind, Week
from missucall.sarvam import planner

SENTENCES = Path(__file__).parent.parent / "backend/evals/week_changes.json"
NOW = datetime(2026, 12, 26, 6, tzinfo=UTC)  # a Saturday. The sentences count on it
STARTS = date(2026, 12, 27)
INDIA, EVERY = "Asia/Kolkata", [0, 1, 2, 3, 4, 5, 6]
PEOPLE = {"Mammi": "mother", "Papa": "father", "Nani": "grandmother"}
CALLERS = {"you": week.YOU, "Kavya": "c1", "Arjun": "c2"}
NAME = "week-plan"
AT_ONCE = 3  # Sarvam limits requests a minute
RIGHT, ASKED, WRONG, MISSED = "right", "asked instead", "WRONG", "no answer"


# --- a made-up family


def _person(number: int, name: str, relation: str) -> Person:
    good = [{"days": EVERY, "from": "09:00", "to": "20:00"}]
    return Person(
        id=number, name=name, relation=relation, timezone=INDIA, language=Language.HINDI,
        is_adult=True, age_group=None, speak_slower=False, wait_longer=False, is_practice=False,
        consent_at=NOW.isoformat(), stopped_at=None, mood_enabled=False, mood_told_at=None,
        mood_refused_at=None, opening_style=Style.WARM, every_days=2,
        availability={"usual": good, "once": [], "away": []}, last_talked_at=None,
        snoozed_until=None, created_at=NOW.isoformat(),
    )  # fmt: skip


def family(called: dict[str, str]) -> Week:
    """`called` has the names as that language writes them."""
    free = (Free(**{"days": EVERY, "from": "08:00", "to": "22:00"}),)
    people = [_person(n, called[one], PEOPLE[one]) for n, one in enumerate(PEOPLE, 1)]
    callers = [Caller(key, called.get(one, "Vivek"), INDIA, free) for one, key in CALLERS.items()]
    return Week(Kind.FAMILY, STARTS, NOW, tuple(people), tuple(callers))


def as_change(row: dict) -> Change:
    """One from the file, with names and weekdays."""
    on = {f"{day:%A}": day for day in family({one: one for one in PEOPLE}).days()}
    who, days = row["who"], tuple(on[day] for day in row.get("days", []))
    until = on[row["until"]] if "until" in row else None if days else max(on.values())
    person = [*PEOPLE].index(who) + 1 if who in PEOPLE else None
    part = week.Part(row["part"]) if "part" in row else None
    to = CALLERS[row["to"]] if "to" in row else None
    return Change(until, person, None if person else CALLERS[who], days, part, to)


def means(changes) -> set[tuple]:
    """The same for "until Tuesday" and for each day up to it."""
    days = family({one: one for one in PEOPLE}).days()
    return {
        (*one.about, one.part, one.to, tuple(day for day in days if one.covers(day)))
        for one in changes
    }


# --- the sentences


def sentences(half: str | None) -> list[dict]:
    given = json.loads(SENTENCES.read_text())
    return [
        one | {"names": given["names"][one["language"]]}
        for one in given["sentences"]
        if half in (None, one["half"])
    ]


def hidden(one: dict, about: Week) -> tuple[planner.Labels, names.Hidden]:
    """As `say_a_change` in the API does it."""
    labels = planner.Labels(about)
    known = [
        names.Known(label, person.name, person.relation)
        for label, who in labels.people.items()
        if (person := about.person(who))
    ]
    known += [
        names.Known(label, caller.name)
        for label, key in labels.callers.items()
        if (caller := about.caller(key))
    ]
    return labels, names.hide(one["said"], known)


SAID: ContextVar[list] = ContextVar("said")  # what the agent wrote, for one sentence


def listen() -> None:
    """Keeps what the agent writes before our code reads it, to see why an answer isn't right."""
    turn, tried, checked = planner._turn, planner.tried, planner.checked

    def _turn(*given):
        try:
            return turn(*given)
        except Exception as error:
            SAID.get().append(f"{type(error).__name__}: {error}"[:200])
            raise

    def _tried(labels, try_it, given):
        SAID.get().append({"tried": given})
        return tried(labels, try_it, given)

    def _checked(labels, given):
        SAID.get().append(given)
        return checked(labels, given)

    planner._turn, planner.tried, planner.checked = _turn, _tried, _checked


async def ask(one: dict, room: asyncio.Semaphore) -> tuple[str, str, float]:
    """How it went, what came back, and how long it took."""
    about = family(one["names"])
    about = replace(about, changes=tuple(as_change(row) for row in one.get("before", [])))
    first = week.make(replace(about, changes=()))

    def make(changes) -> week.Plan:
        return week.make(replace(about, changes=changes), first.lines)

    _, found = hidden(one, about)
    if found.unclear:
        return ASKED, f"who is {found.unclear}?", 0.0
    async with room:
        wrote: list = []
        SAID.set(wrote)
        started = time.perf_counter()
        said = await planner.understand(about, make(about.changes), make, found.text)
        took = time.perf_counter() - started
        if said is None:
            return MISSED, _short(wrote), took
        gone = await planner.forget(said.session_id)
    back = str(said.question or [planner.Labels(about).write(change) for change in said.changes])
    back += "" if gone else "  SESSION NOT DELETED"
    back += f"\n    wrote {_short(wrote)}"
    wanted = one["means"]
    if said.question:
        same = said.question == wanted
        fair = said.question is not planner.Question.CANNOT
        return RIGHT if same else ASKED if fair or isinstance(wanted, str) else WRONG, back, took
    if isinstance(wanted, str):
        return WRONG, back, took
    right = means(said.changes) == means(as_change(row) for row in wanted)
    return RIGHT if right else WRONG, back, took


def _short(wrote: list) -> str:
    return " | ".join(json.dumps(one, ensure_ascii=False) for one in wrote)


async def try_them(half: str | None, pretend: bool = False) -> str:
    chosen = sentences(half)
    if pretend:
        for one in chosen:
            _, found = hidden(one, family(one["names"]))
            print(f"{one['id']:7} {found.unclear or found.text}\n        {one['means']}")
        return ""
    room = asyncio.Semaphore(AT_ONCE)
    results = await asyncio.gather(*(ask(one, room) for one in chosen))
    for one, (how, back, took) in zip(chosen, results, strict=True):
        if how != RIGHT:
            print(f"{how}: {one['id']} {one['said']}\n    wanted {one['means']}\n    got {back}")
    for name, group in (
        ("everyday", [n for n, one in enumerate(chosen) if "hard" not in one]),
        ("difficult", [n for n, one in enumerate(chosen) if "hard" in one]),
    ):
        count = Counter(results[n][0] for n in group)
        print(f"{name}: {len(group)} sentences, {dict(count)}")
    took = [each for *_, each in results if each]
    good = sum(how in (RIGHT, ASKED) for how, *_ in results)
    print(f"right or a question: {good} of {len(results)}. It has to be 9 of 10, and no WRONG")
    print("one may be unsafe: read each WRONG above.")
    if took:
        print(f"seconds: {statistics.median(took):.1f} in the middle, {max(took):.1f} at most")
    print("See the cost on Sarvam's dashboard.")
    count = Counter(how for how, *_ in results)
    slow = f"{statistics.median(took):.1f} s, {max(took):.1f} s at most" if took else ""
    return f"{dict(count)}, {slow}"


# --- the agent itself


def _extras(sarvam, agent: str) -> dict[str, list]:
    """What Sarvam attached by itself. A list can also name what could be attached."""
    apps = sarvam.agents.apps.list(agent).data
    skills = sarvam.agents.skills.list(agent).data
    return {
        "apps": [one for one in apps if one.bound_to_agent],
        "skills": [one for one in skills if one.bound_to_agent],
    }


def _has(given: object, wanted: object) -> bool:
    """Sarvam may add its own defaults beside ours."""
    if isinstance(wanted, dict):
        return isinstance(given, dict) and all(_has(given.get(k), v) for k, v in wanted.items())
    if isinstance(wanted, list) and isinstance(given, list):
        return len(given) == len(wanted) and all(map(_has, given, wanted))
    return given == wanted


def find() -> None:
    """Without PLAN_AGENT_ID in .env, use the one agent of that name in the user's own account."""
    if planner.agent_id():
        return
    with planner.client() as sarvam:
        every = sarvam.agents.list(q=NAME)
        found = [one.id for one in every if one.name == NAME and one.is_owned_by_me is not False]
    if len(found) > 1:
        raise SystemExit(f"{len(found)} agents are called {NAME}. Set PLAN_AGENT_ID in .env.")
    if found:
        os.environ["PLAN_AGENT_ID"] = found[0]
        print(f"PLAN_AGENT_ID isn't set, so this uses your only agent called {NAME}.")


def _needed_agent() -> str:
    if not (agent := planner.agent_id()):
        raise SystemExit(f"I found no agent called {NAME}. `make --new` makes one, after a yes.")
    return agent


def look() -> bool:
    """Whether what is live is ours, with nothing extra."""
    agent = _needed_agent()
    with planner.client() as sarvam:
        about = sarvam.agents.get(agent)
        live = sarvam.agents.settings.get(agent).model_dump(by_alias=True, mode="json")
        told = sarvam.agents.instructions.get(agent).data
        extras = _extras(sarvam, agent)
        sessions = [one.id for one in sarvam.agents.session_log.list(agent)]
        saved = [one.version for one in sarvam.agents.versions.list(agent)]
    given = live.get("settings", live)
    other = [key for key, value in planner.SETTINGS.items() if not _has(given.get(key), value)]
    newest = max(saved, default=None)
    print(f"live version: {about.live_version} ({about.deploy_state}), newest saved: {newest}")
    print(f"instructions are ours: {told == planner.INSTRUCTIONS}")
    print(f"settings that differ: {other or 'none'}")
    for key in other:
        print(f"  {key}: {given.get(key)}")
    for kind, found in extras.items():
        print(f"{kind} attached: {[one.name for one in found] or 'none'}")
    print(f"sessions: {len(sessions)}")
    fine = about.live_version == newest and told == planner.INSTRUCTIONS
    return fine and not other and not any(extras.values())


def ways() -> dict[str, tuple[str, dict]]:
    """Ways to set it up: as in `planner.py`, thinking first, or answering without our function."""
    tools = planner.SETTINGS["tool_policy"]
    final = [rule for rule in tools["rules"] if rule["match"] == "final_answer"]
    return {
        "as it is": (planner.INSTRUCTIONS, planner.SETTINGS),
        "thinks first": (
            planner.INSTRUCTIONS,
            planner.SETTINGS | {"reasoning": "low", "max_output_tokens": 3000},
        ),
        "without trying": (
            planner._WITHOUT_TRYING,
            planner.SETTINGS | {"functions": [], "tool_policy": tools | {"rules": final}},
        ),
    }


def compare(half: str) -> None:
    """Each way goes live, one after the other, and tries the same sentences. Ours is live at the end.
    Never while the agent is on in the app."""
    from sarvam_managed_agents import SarvamError

    came = {}
    try:
        for name, (instructions, settings) in ways().items():
            print(f"\n=== {name}")
            try:
                make(False, instructions, settings)
                came[name] = asyncio.run(try_them(half))
            except SarvamError as error:
                came[name] = f"Sarvam refused it: {error}"[:300]
    finally:
        print("\n=== and back to ours")
        make(False)
    for name, line in came.items():
        print(f"{name}: {line}")


def make(
    new: bool, instructions: str = planner.INSTRUCTIONS, settings: dict = planner.SETTINGS
) -> None:
    """The agent there gets a new version. Only `--new` makes another, so there is never one too many."""
    with planner.client() as sarvam:
        if not new:
            agent = _needed_agent()
            sarvam.agents.instructions.replace(agent, data=instructions)
            sarvam.agents.settings.update(agent, body=settings)
        else:
            made = sarvam.agents.create(name=NAME, instructions=instructions, settings=settings)
            agent = made.id
        extras = _extras(sarvam, agent)
        for one in extras["apps"]:
            sarvam.agents.apps.detach(agent, one.mcp_id)
        for one in extras["skills"]:
            sarvam.agents.skills.detach(agent, one.id)
        if any(left := _extras(sarvam, agent).values()):
            raise SystemExit(f"Still attached, so nothing was deployed: {[*left]}")
        version = sarvam.agents.versions.save(agent, note="scripts/plan_agent.py").version
        sarvam.agents.deploy(agent, version=version)
    print(f"version {version} is live. Its PLAN_AGENT_ID is {agent}. Now run `look`.")


def tidy() -> None:
    agent = _needed_agent()
    with planner.client() as sarvam:
        every = [one.id for one in sarvam.agents.session_log.list(agent)]
        gone = sum(planner._forget(sarvam, one) for one in every)
        left = len(list(sarvam.agents.session_log.list(agent)))
    print(f"deleted {gone} of {len(every)}, still listed: {left}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The agent for changes to the week's plan")
    parser.add_argument("what", choices=["look", "make", "tidy", "try", "compare"])
    parser.add_argument("--half", choices=["tune", "report"], help="which sentences (default: all)")
    parser.add_argument("--pretend", action="store_true", help="only what it would be sent")
    parser.add_argument("--new", action="store_true", help="with `make`: make another agent")
    chosen = parser.parse_args()
    if chosen.new and chosen.what != "make":
        parser.error("--new is only for `make`")
    logging.basicConfig(level=logging.WARNING)
    if not chosen.pretend and not chosen.new:
        find()
    if chosen.what in ("try", "compare"):
        listen()
    if chosen.what == "try":
        if not chosen.pretend:
            _needed_agent()
        asyncio.run(try_them(chosen.half, chosen.pretend))
    elif chosen.what == "compare":
        compare(chosen.half or "tune")
    elif chosen.what == "look":
        raise SystemExit(0 if look() else "Not as it should be: run `make` after a yes.")
    elif chosen.what == "make":
        make(chosen.new)
    else:
        tidy()
