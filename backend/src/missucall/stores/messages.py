"""Messages in the user's own voice, and the answers to them. Words only: no sound is kept."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from .. import store
from ..core.message import ANSWERS, KEPT, OPENS, Message, fingerprint
from ..core.rules import Person

LATELY = timedelta(days=2)  # how long an answer shows on Today
_ALL = "*,people(*,users(*,voices(*)))"


@dataclass(frozen=True)
class Sent:
    id: UUID
    message: Message
    approved: str  # the fingerprint of what the user heard
    created_at: datetime
    opens: int
    answers: int
    answer: str | None
    person: Person
    user: store.User


async def add(message: Message, code_key: str) -> None:
    row = {
        "person_id": message.person_id,
        "voice_id": message.voice_id,
        "language": message.language,
        "wrote": message.wrote,
        "says": message.says,
        "approved": fingerprint(message),
        "code_key": code_key,
    }
    await store._send("POST", "messages", json=row)


async def find(code_key: str) -> Sent | None:
    params = {"code_key": f"eq.{code_key}", "select": _ALL}
    rows = await store._send("GET", "messages", params=params)
    if not rows:
        return None
    row, user = rows[0], store._user(rows[0]["people"]["users"])
    [person] = await store._known(user.id, [store._pick(Person, row["people"])])
    return Sent(
        id=UUID(row["id"]),
        message=store._pick(Message, row),
        approved=row["approved"],
        created_at=datetime.fromisoformat(row["created_at"]),
        opens=row["opens"],
        answers=row["answers"],
        answer=row["answer"],
        person=person,
        user=user,
    )


async def _take(sent: Sent, column: str, used: int, most: int, **values) -> bool:
    """Counts first, so that pressing twice at once can't slip by."""
    if used >= most:
        return False
    params = {"id": f"eq.{sent.id}", column: f"eq.{used}"}
    row = {column: used + 1} | values
    return bool(await store._send("PATCH", "messages", params=params, json=row))


async def take_open(sent: Sent) -> bool:
    return await _take(sent, "opens", sent.opens, OPENS, opened_at=store._now())


async def take_answer(sent: Sent) -> bool:
    return await _take(sent, "answers", sent.answers, ANSWERS)


async def save_answer(sent: Sent, text: str, *, urgent: bool) -> None:
    """A second answer goes under the first."""
    row = {
        "answer": "\n".join(filter(None, [sent.answer, text])),
        "answer_shown": None,
        "answered_at": store._now(),
    }
    if urgent:
        row["urgent"] = True
    await store._send("PATCH", "messages", params={"id": f"eq.{sent.id}"}, json=row)


async def save_translation(sent: Sent, text: str) -> None:
    params = {"id": f"eq.{sent.id}"}
    await store._send("PATCH", "messages", params=params, json={"answer_shown": text})


async def sent_to(person_id: int) -> list[dict]:
    params = {
        "person_id": f"eq.{person_id}",
        "select": "id,wrote,created_at,opened_at,answer,answer_shown,answered_at,urgent",
        "order": "created_at.desc",
        "limit": 20,
    }
    return await store._send("GET", "messages", params=params)


async def forget(person_id: int, message_id: UUID) -> None:
    params = {"id": f"eq.{message_id}", "person_id": f"eq.{person_id}"}
    await store._send("DELETE", "messages", params=params)


async def answered_lately(user_id: int) -> list[dict]:
    params = {
        "people.user_id": f"eq.{user_id}",
        "answered_at": f"gt.{(datetime.now(UTC) - LATELY).isoformat()}",
        "select": "urgent,people!inner(id,name)",
        "order": "answered_at.desc",
    }
    return await store._send("GET", "messages", params=params)


async def forget_old() -> None:
    before = (datetime.now(UTC) - KEPT).isoformat()
    await store._send("DELETE", "messages", params={"created_at": f"lt.{before}"})
