"""The thread between the user and one person: a bead for each day the two of them talked.

Chats with the AI are not talks. A day without a talk changes nothing, and nothing is ever taken
off. What the user kept shows on the bead of the talk it came from.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

STILL_ABOUT_IT = timedelta(hours=6)  # a line kept after midnight is about the talk before it


@dataclass(frozen=True)
class Bead:
    day: date
    lines: tuple[str, ...] = ()


def beads(
    talks: Iterable[datetime], kept: Iterable[tuple[datetime, str]], zone: ZoneInfo
) -> list[Bead]:
    """Oldest first, by the user's own clock."""
    talks = sorted(talks)
    lines: dict[date, list[str]] = {when.astimezone(zone).date(): [] for when in talks}
    for when, text in sorted(kept):
        day = when.astimezone(zone).date()
        if day not in lines:
            before = [talk for talk in talks if timedelta(0) <= when - talk <= STILL_ABOUT_IT]
            if not before:
                continue
            day = before[-1].astimezone(zone).date()
        lines[day].append(text)
    return [Bead(day, tuple(found)) for day, found in lines.items()]
