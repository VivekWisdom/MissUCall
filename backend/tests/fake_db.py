"""A small stand-in for Supabase's Data API, so that tests run the real queries of the store.

It knows the filters and the embedded tables that our queries use, and raises on anything else: a
query it can't read must fail a test, not pass it.
"""

import re
from dataclasses import fields
from datetime import UTC, datetime
from itertools import count
from uuid import uuid4

from missucall.core.rules import Person

# Many to one: the column of a table, and what it points to. As in the migrations.
PARENTS = {
    ("people", "users"): ("user_id", "id"),
    ("voices", "users"): ("user_id", "id"),
    ("calls", "people"): ("person_id", "id"),
    ("memories", "calls"): ("call_id", "id"),
    ("memories", "people"): ("person_id", "id"),
    ("talks", "people"): ("person_id", "id"),
    ("moments", "people"): ("person_id", "id"),
    ("reminders", "people"): ("person_id", "id"),
    ("sessions", "users"): ("user_id", "id"),
    ("user_devices", "users"): ("user_id", "id"),
    ("user_devices", "sessions"): ("session_key", "key"),
    ("browsers", "users"): ("user_id", "id"),
    ("account_invites", "people"): ("person_id", "id"),
    ("circles", "users"): ("user_id", "id"),
    ("circle_people", "circles"): ("circle_id", "id"),
    ("circle_people", "people"): ("person_id", "id"),
    ("week_plans", "circles"): ("circle_id", "id"),
}

DEFAULTS = {
    "users": lambda: {
        "voice_consent_at": None,
        "expires_at": None,
        "setup_step": "how",
        "setup_paused": False,
        "language": "en",
        "is_owner": False,
        "auth_user_id": None,
        "ring_hours": None,
        "timezone": None,
        "help_in_quiet": True,
        "adult_said_at": None,
    },
    "people": lambda: {
        **dict.fromkeys(field.name for field in fields(Person) if not field.metadata),
        "relation": "",
        "timezone": "Asia/Kolkata",
        "language": "hi",
        "is_adult": True,
        "speak_slower": False,
        "wait_longer": False,
        "is_practice": False,
        "mood_enabled": True,
        "opening_style": "warm",
        "every_days": 7,
        "availability": {"usual": [], "once": [], "away": []},
        "translate_calls": False,
        "phone_key": None,
        "created_at": now(),
    },
    "calls": lambda: {
        "id": str(uuid4()),
        "created_at": now(),
        "ended_at": None,
        "outcome": None,
        "better_time": None,
        "suggested_at": None,
        "recap": "none",
        "mood": None,
        "mood_reason": None,
        "mood_probability": None,
        "question": None,
        "translations": {},
        "is_sample": False,
        "incoming": False,
        "answers": 0,
        "kind": "jumbo",
        "direct_id": None,
        "rings_until": None,
        "answered_at": None,
    },
    "reminders": lambda: {"set_at": now()},
    "week_plans": lambda: {
        "id": str(uuid4()),
        "in_use": False,
        "reminders": [],
        "session_id": None,
        "created_at": now(),
    },
    "moments": lambda: {"created_at": now(), "for_jumbo": None, "told_at": None},
}


def now() -> str:
    return datetime.now(UTC).isoformat()


def split(text: str) -> list[str]:
    """At the commas that aren't inside brackets or quotes."""
    parts, depth, quoted, start = [], 0, False, 0
    for at, letter in enumerate(text):
        if letter == '"':
            quoted = not quoted
        elif not quoted:
            depth += (letter == "(") - (letter == ")")
            if letter == "," and depth == 0:
                parts.append(text[start:at])
                start = at + 1
    return [*parts, text[start:]]


def _value(text: str, like):
    text = text.strip('"')
    if isinstance(like, bool):
        return text == "true"
    return type(like)(text) if isinstance(like, int) else text


def _compare(found, wanted: str) -> bool:
    operator, _, text = wanted.partition(".")
    if operator == "not":
        return not _compare(found, text)
    if operator == "is":
        return found is {"null": None, "true": True, "false": False}[text]
    if operator == "in":
        return str(found) in [one.strip('"') for one in text[1:-1].split(",")]
    if operator == "neq":
        return found != _value(text, found)
    if found is None:
        return False
    value = _value(text, found)
    if operator in ("gt", "gte", "lt", "lte") and re.match(r"\d{4}-", str(found)):
        found, value = datetime.fromisoformat(found), datetime.fromisoformat(value)
    return {
        "eq": lambda: found == value,
        "gt": lambda: found > value,
        "gte": lambda: found >= value,
        "lt": lambda: found < value,
        "lte": lambda: found <= value,
    }[operator]()


def _any(row: dict, text: str) -> bool:
    """`(a.eq.1,and(b.eq.2,c.is.null))`"""
    return any(_one(row, part) for part in split(text[1:-1]))


def _one(row: dict, part: str) -> bool:
    if part.startswith("and("):
        return all(_one(row, inner) for inner in split(part[4:-1]))
    column, _, wanted = part.partition(".")
    return _compare(row[column], wanted)


class FakeDb:
    def __init__(self) -> None:
        self.tables: dict[str, list[dict]] = {}
        self.ids = count(1)
        self.log: list[tuple[str, str]] = []

    def rows(self, table: str) -> list[dict]:
        return self.tables.setdefault(table, [])

    async def send(self, method, table, *, prefer="", params=None, json=None) -> list[dict]:
        self.log.append((method, table))
        params = dict(params or {})
        if method == "POST":
            new = json if isinstance(json, list) else [json]
            return [
                dict(row) for row in (self._add(table, one, prefer, params) for one in new) if row
            ]
        embeds = params.pop("select", "*")
        order, limit = params.pop("order", None), params.pop("limit", None)
        found = [row for row in self.rows(table) if self._fits(table, row, embeds, params)]
        for part in reversed(order.split(",") if order else []):
            column, _, way = part.partition(".")
            found.sort(key=lambda row: row[column], reverse=way == "desc")
        found = found[: int(limit)] if limit else found
        if method == "PATCH":
            for row in found:
                assert set(json) <= set(row), (table, set(json) - set(row))
                row |= json
        shown = [self._show(table, row, embeds, params) for row in found]
        if method == "DELETE":
            self._remove(table, found)
        return shown

    def _add(self, table, given, prefer, params) -> dict | None:
        row = DEFAULTS.get(table, lambda: {"created_at": now()})() | given
        if "id" not in row or row["id"] is None:
            row["id"] = next(self.ids)
        for column in filter(None, params.get("on_conflict", "").split(",")[:1]):
            columns = params["on_conflict"].split(",")
            same = [r for r in self.rows(table) if all(r[c] == row[c] for c in columns)]
            if same and "ignore-duplicates" in prefer:
                return None
            if same:
                same[0].update(given)
                return same[0]
        self.rows(table).append(row)
        return row

    def _remove(self, table: str, gone: list[dict]) -> None:
        self.tables[table] = [row for row in self.rows(table) if row not in gone]
        for (child, parent), (column, key) in PARENTS.items():
            if parent == table and gone:
                keys = {row.get(key) for row in gone}
                self._remove(child, [row for row in self.rows(child) if row[column] in keys])

    def _embeds(self, select: str):
        for part in split(select):
            if found := re.fullmatch(r"(?:(\w+):)?(\w+)(!inner)?\((.*)\)", part):
                alias, table, inner, columns = found.groups()
                yield alias or table, table, bool(inner), columns

    def _related(self, table: str, row: dict, other: str) -> tuple[bool, list[dict]]:
        if (table, other) in PARENTS:
            column, key = PARENTS[table, other]
            return True, [one for one in self.rows(other) if one.get(key) == row[column]]
        column, key = PARENTS[other, table]
        return False, [one for one in self.rows(other) if one[column] == row.get(key)]

    def _inner(self, params: dict, name: str) -> dict:
        start = f"{name}."
        skip = ("order", "limit")
        inner = {k.removeprefix(start): v for k, v in params.items() if k.startswith(start)}
        return {k: v for k, v in inner.items() if k not in skip}

    def _fits(self, table, row, select, params) -> bool:
        for name, wanted in params.items():
            if name == "or":
                if not _any(row, wanted):
                    return False
            elif "." not in name and not _compare(row[name], wanted):
                return False
        for name, other, inner, _ in self._embeds(select):
            if inner:
                _, found = self._related(table, row, other)
                wanted = self._inner(params, name)
                if not any(all(_compare(o[c], w) for c, w in wanted.items()) for o in found):
                    return False
        return True

    def _show(self, table, row, select, params) -> dict:
        shown = {}
        for part in split(select):
            if part == "*":
                shown |= row
            elif "(" not in part:
                shown[part] = row[part]
        for name, other, _, columns in self._embeds(select):
            single, found = self._related(table, row, other)
            wanted = self._inner(params, name)
            found = [o for o in found if all(_compare(o[c], w) for c, w in wanted.items())]
            inside = [self._show(other, one, columns, {}) for one in found]
            shown[name] = (inside[0] if inside else None) if single else inside
        return shown
