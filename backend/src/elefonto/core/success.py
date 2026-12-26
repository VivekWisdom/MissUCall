"""Whether the app gets people talking: counts of how calls ended. No network here, and no names."""

from collections.abc import Sequence

from pydantic import BaseModel

from .flow import Outcome

UNANSWERED = "unanswered"  # nobody opened the link, or the call broke off without a word to us
PERIODS = (7, 28)  # days


class Ended(BaseModel):
    outcome: str
    calls: int


class Counts(BaseModel):
    """Of calls that somebody answered, how many ended with the two people talking."""

    talked: int
    answered: int
    ended: list[Ended]  # the most common first


def counts(rows: Sequence[dict], *, practice: bool) -> Counts:
    """Only calls that this app started. Someone who rings the AI's number can't reach the user."""
    found: dict[str, int] = {}
    for row in rows:
        if row["practice"] is practice and not row["incoming"]:
            found[row["outcome"]] = found.get(row["outcome"], 0) + row["calls"]
    ended = sorted(found.items(), key=lambda one: (-one[1], one[0]))
    return Counts(
        talked=found.get(Outcome.CONNECTED, 0),
        answered=sum(calls for outcome, calls in ended if outcome != UNANSWERED),
        ended=[Ended(outcome=outcome, calls=calls) for outcome, calls in ended],
    )


def rang(rows: Sequence[dict]) -> int:
    return sum(row["calls"] for row in rows if row["incoming"] and not row["practice"])
