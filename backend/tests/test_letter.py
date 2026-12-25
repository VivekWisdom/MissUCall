"""A letter from home: what is read, what is refused, and what is kept."""

import asyncio
from types import SimpleNamespace as Made

import pytest

from missucall import store
from missucall.core import letter, limits, month
from missucall.core.language import Language
from missucall.core.letter import Problem, Refused
from missucall.sarvam import letter as reader
from missucall.sarvam import prism

from .test_api import client, database  # noqa: F401

READ = "/api/people/1/letters/read?language=hi"
PHOTO = letter.JPEG + b"a made-up page"


def block(text, order=1, tag="paragraph"):
    return Made(layout_tag=tag, reading_order=order, text=text)


class DocumentAI:
    """Stands in for Sarvam. It remembers what it was sent."""

    def __init__(self, *blocks, states=("running", "completed")):
        self.blocks, self.states, self.sent = blocks, list(states), []
        self.doc_ai = self

    async def parse(self, **request):
        self.sent.append(request)
        return Made(job_id="1")

    async def get_status(self, job_id):
        return Made(status=self.states.pop(0) if len(self.states) > 1 else self.states[0])

    async def get_results(self, job_id):
        return Made(documents=[Made(pages=[Made(blocks=self.blocks)])])


@pytest.fixture
def prism_says(monkeypatch):
    data = {"answer": {"paper": {"noul": 0.02}}, "asked": []}

    async def ask_safely(_seconds, _sarvam, _questions, state):
        data["asked"].append(state)
        return data["answer"]

    monkeypatch.setattr(prism, "ask_safely", ask_safely)
    monkeypatch.setattr(reader, "ASK_AGAIN", 0)
    return data


def read(sarvam):
    return asyncio.run(reader.read(sarvam, PHOTO, Language.HINDI))


def test_a_page_is_read_in_order(prism_says):
    sarvam = DocumentAI(block("तुम्हारी माँ", 2), block("## प्यारे बेटे,", 1))
    assert read(sarvam) == "प्यारे बेटे,\nतुम्हारी माँ"
    [sent] = sarvam.sent
    assert (sent["language"], sent["content_type"]) == ("hi-IN", "handwritten")
    assert sent["file"][0][0] == "page.jpg"  # never the name of the user's file


def test_a_description_of_a_picture_is_not_the_letter(prism_says):
    drawn = [block("A woman smiling", tag=tag) for tag in ("image", "photograph", "signature")]
    assert read(DocumentAI(*drawn, block("Dear Meera"))) == "Dear Meera"


@pytest.mark.parametrize(
    ("answer", "problem"),
    [({"paper": {"noul": 0.94}}, Problem.PAPER), (None, Problem.FAILED)],
)
def test_a_private_paper_is_refused_and_so_is_one_that_was_not_checked(prism_says, answer, problem):
    prism_says["answer"] = answer
    with pytest.raises(Refused) as refused:
        read(DocumentAI(block("Rx")))
    assert refused.value.problem is problem
    assert "Rx" not in str(refused.value)


def test_an_empty_page_and_a_failed_job_say_so(prism_says):
    for sarvam, problem in (
        (DocumentAI(), Problem.EMPTY),
        (DocumentAI(block("x"), states=["failed"]), Problem.FAILED),
    ):
        with pytest.raises(Refused) as refused:
            read(sarvam)
        assert refused.value.problem is problem
    assert prism_says["asked"] == []


def test_it_gives_up_when_a_page_takes_too_long(prism_says, monkeypatch):
    monkeypatch.setattr(reader, "SECONDS", 0.01)
    with pytest.raises(Refused) as refused:
        read(DocumentAI(block("x"), states=["running"]))
    assert refused.value.problem is Problem.FAILED


def test_tables_and_marks_become_plain_lines():
    table = (
        "<table><tr><td>Besan</td><td>2 cups</td></tr><tr><td>Ghee</td><td>1 cup</td></tr></table>"
    )
    assert letter.clean(table) == "Besan 2 cups\nGhee 1 cup"
    assert letter.clean("**Dear**  Meera\n\n\n\nLove <3") == "Dear Meera\n\nLove <3"
    assert len(letter.clean("x" * 9000)) == letter.LONGEST


# --- the API


@pytest.fixture
def page(monkeypatch, client, database):  # noqa: F811
    """What reading answers, and everything that was saved."""
    data = {"text": "Dear Meera", "asked": [], "saved": []}

    async def fake(_sarvam, photo, language):
        data["asked"].append((photo, language))
        if isinstance(data["text"], Exception):
            raise data["text"]
        return data["text"]

    async def keep_moment(*given):
        data["saved"].append(given)

    async def moments_of(_person_id):
        return []

    monkeypatch.setattr(reader, "read", fake)
    monkeypatch.setattr(store, "keep_moment", keep_moment)
    monkeypatch.setattr(store, "moments_of", moments_of)
    return data


def test_reading_a_letter_saves_nothing(client, page):  # noqa: F811
    assert client.post(READ, content=PHOTO).json() == {"text": "Dear Meera"}
    assert page["asked"] == [(PHOTO, Language.HINDI)]
    assert page["saved"] == []


def test_a_refused_page_never_comes_back(client, page):  # noqa: F811
    page["text"] = Refused(Problem.PAPER)
    answer = client.post(READ, content=PHOTO)
    assert (answer.status_code, answer.json()) == (422, {"code": "paper"})


def test_only_a_photo_of_a_sensible_size_is_sent(client, page):  # noqa: F811
    assert client.post(READ, content=b"%PDF-1.7").json() == {"code": "photo"}
    assert client.post(READ, content=PHOTO + bytes(letter.LARGEST_PHOTO)).status_code == 413
    assert client.post(READ.replace("/1/", "/2/"), content=PHOTO).status_code == 404
    assert page["asked"] == []


def test_a_visitor_has_a_daily_limit(client, database, page, monkeypatch):  # noqa: F811
    used = []

    async def use(kind, _user):
        used.append(kind)
        return limits.TooMany.YOURS

    monkeypatch.setattr(store, "use", use)
    database["user"] = store.User(2, "रोहन")
    assert client.post(READ, content=PHOTO).status_code == 429
    assert used == [limits.Kind.LETTER] and page["asked"] == []


def test_a_letter_keeps_its_lines_and_may_be_long(client, page):  # noqa: F811
    text = "Dear Meera,\n" + "a long day " * 60
    kept = {"text": text, "is_letter": True}
    assert client.post("/api/people/1/moments", json=kept).status_code == 204
    assert page["saved"] == [(1, text.strip(), True)]
    assert client.post("/api/people/1/moments", json={"text": text}).status_code == 422


def test_the_open_model_gets_only_the_start_of_a_letter():
    from datetime import UTC, datetime

    long = month.Line("Dear\nMeera " + "x" * 4000, datetime.now(UTC), yours=True, is_letter=True)
    [_, asked] = month.messages([long], Language.ENGLISH)
    assert asked["content"].startswith("1. Dear Meera")
    assert len(asked["content"]) < month.MOMENT_LENGTH + 10


def test_jumbo_never_gets_what_the_user_kept():
    """Moments and letters are read by the API only, never by the program that holds the call."""
    from pathlib import Path

    import missucall

    root = Path(missucall.__file__).parent
    files = [*(root / "worker").glob("*.py"), root / "core" / "companion.py"]
    assert files and not any("moments_of" in file.read_text() for file in files)
