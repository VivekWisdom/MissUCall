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

READ = "/api/people/1/letters/read"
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
    return asyncio.run(reader.read(sarvam, PHOTO))


def test_a_page_is_read_in_order(prism_says):
    sarvam = DocumentAI(block("तुम्हारी माँ", 2), block("## प्यारे बेटे,", 1))
    assert read(sarvam) == "प्यारे बेटे,\nतुम्हारी माँ"
    [sent] = sarvam.sent
    assert sent["content_type"] == "handwritten" and "language" not in sent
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

    async def fake(_sarvam, photo):
        data["asked"].append(photo)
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
    assert page["asked"] == [PHOTO]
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


# --- what the AI may bring up


def test_jumbo_gets_only_what_the_user_allowed(monkeypatch):
    """The call asks for the approved words and nothing else that was kept."""
    from pathlib import Path

    import missucall

    sent = []

    async def send(method, table, **request):
        sent.append((method, table, request["params"]))
        return [{"id": 7, "for_jumbo": "The marigolds bloomed."}]

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(store.for_jumbo(4)) == [store.Allowed(7, "The marigolds bloomed.")]
    [(method, table, params)] = sent
    assert (method, table) == ("GET", "moments")
    assert (params["for_jumbo"], params["select"]) == ("not.is.null", "id,for_jumbo")
    assert params["told_at"] == "is.null"  # and never the same thing twice
    assert params["person_id"] == "eq.4"

    root = Path(missucall.__file__).parent
    files = [*(root / "worker").glob("*.py"), root / "core" / "companion.py"]
    assert files and not any("moments_of" in file.read_text() for file in files)


def test_nothing_kept_is_for_jumbo_until_the_user_says_so(monkeypatch):
    sent = []

    async def send(_method, _table, **request):
        sent.append(request["json"])

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.keep_moment(1, "A surprise party", False))
    assert "for_jumbo" not in sent[0]
    assert store.Moment(1, "A surprise party", None).for_jumbo is None


def test_the_user_allows_one_thing_and_takes_it_back(client, monkeypatch):  # noqa: F811
    allowed = []

    async def let_jumbo(*given):
        allowed.append(given)

    monkeypatch.setattr(store, "let_jumbo", let_jumbo)
    path = "/api/people/1/moments/7/jumbo"
    assert client.put(path, json={"text": " A  goat "}).status_code == 204
    assert client.put(path, json={"text": None}).status_code == 204
    assert allowed == [(1, 7, "A goat"), (1, 7, None)]
    for wrong in ("", "  ", "x" * (month.MOMENT_LENGTH + 1)):
        assert client.put(path, json={"text": wrong}).status_code == 422
    assert client.put(path, json={}).status_code == 422
    assert client.put(path.replace("/1/", "/2/"), json={"text": "hers"}).status_code == 404
    assert len(allowed) == 2


def test_allowing_touches_only_that_persons_thing(monkeypatch):
    sent = []

    async def send(method, table, **request):
        sent.append((method, table, request))

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.let_jumbo(4, 7, None))
    where = {"id": "eq.7", "person_id": "eq.4"}
    assert sent == [
        ("PATCH", "moments", {"params": where, "json": {"for_jumbo": None, "told_at": None}})
    ]


def test_a_draft_about_a_letter_is_only_a_draft(client, page, monkeypatch):  # noqa: F811
    asked, allowed = [], []

    async def moments_of(_person_id):
        return [store.Moment(7, "Dear Meera, the marigolds bloomed", None, True)]

    async def short_note(_sarvam, text):
        asked.append(text)
        return "The marigolds bloomed."

    async def let_jumbo(*given):
        allowed.append(given)

    monkeypatch.setattr(store, "moments_of", moments_of)
    monkeypatch.setattr(store, "let_jumbo", let_jumbo)
    monkeypatch.setattr(reader, "short_note", short_note)
    path = "/api/people/1/moments/7/draft"
    assert client.post(path).json() == {"text": "The marigolds bloomed."}
    assert asked[0].startswith("Dear Meera") and allowed == []
    assert client.post(path.replace("/7/", "/8/")).status_code == 404
    assert len(asked) == 1


class Writes:
    def __init__(self, answer):
        self.answer, self.chat = answer, self

    async def completions(self, **_request):
        if isinstance(self.answer, Exception):
            raise self.answer
        return Made(choices=[Made(message=Made(content=self.answer))])


@pytest.mark.parametrize(
    ("answer", "note"),
    [
        (" The marigolds\nbloomed. ", "The marigolds bloomed."),
        ("-", ""),
        (None, ""),
        (TimeoutError(), ""),
        ("x" * 900, "x" * month.MOMENT_LENGTH),
    ],
)
def test_a_failed_draft_leaves_the_words_to_the_user(answer, note):
    assert asyncio.run(reader.short_note(Writes(answer), "Dear Meera")) == note


def test_a_note_is_asked_for_in_the_language_of_the_letter():
    assert "Write in English." in letter.note_prompt("Dear Rohan, the marigolds bloomed")
    assert "Write in English." not in letter.note_prompt("गेंदे खिल गए हैं")
