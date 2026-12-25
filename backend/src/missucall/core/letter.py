"""A letter or a recipe from home, read from a photo. No network here.

The photo is never kept. The user checks the text, and nothing is saved until they press Save.
"""

import re
from collections.abc import Iterable, Mapping
from enum import StrEnum

LONGEST = 4000  # letters of text, more than one page of handwriting holds
LARGEST_PHOTO = 4_000_000  # bytes. The browser makes it smaller; Vercel refuses 4.5 MB
JPEG = b"\xff\xd8\xff"


class Problem(StrEnum):
    PHOTO = "photo"  # not a photo we can read
    EMPTY = "empty"  # no writing found
    PAPER = "paper"  # medical, bank or identity: never kept
    FAILED = "failed"


class Refused(Exception):
    def __init__(self, problem: Problem) -> None:
        super().__init__(problem)
        self.problem = problem


PAPER_QUESTION = {
    "paper": {
        "type": "noul",
        "instructions": (
            "`page` is the text of a page that someone photographed. Is the page itself an "
            "official or confidential paper: a prescription, a medical report or bill, a bank "
            "statement or passbook, an insurance or tax paper, an identity card, or a list of "
            "passwords or account numbers? No if it is a personal letter, a recipe, a home "
            "remedy, a poem or an ordinary note, even if it mentions a doctor, an illness, a "
            "bank or money."
        ),
    }
}
PAPER = 0.5


def is_paper(answers: Mapping | None) -> bool | None:
    """None when Prism didn't answer. The page is refused then too."""
    return answers["paper"]["noul"] >= PAPER if answers else None


# For these Document AI writes a description of its own, which nobody at home wrote.
DESCRIBED = {"image", "photograph", "chart", "diagram", "advertisement", "signature", "figure"}


def text_of(blocks: Iterable[tuple[str | None, int | None, str | None]]) -> str:
    """The tag, the place in the reading order and the text of each part of the page."""
    written = [one for one in blocks if one[2] and not DESCRIBED & set((one[0] or "").split("-"))]
    return "\n".join(text for _, _, text in sorted(written, key=lambda one: one[1] or 0))


def clean(text: str) -> str:
    """Keeps the lines of the letter, without the marks that Markdown and tables add."""
    text = re.sub(r"<br\s*/?>|</tr>", "\n", text)
    text = re.sub(r"</?[a-z][^>]*>", " ", text)
    lines = [re.sub(r"^\s*#+\s+|\*\*", "", line) for line in text.splitlines()]
    joined = "\n".join(" ".join(line.split()) for line in lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()[:LONGEST].strip()
