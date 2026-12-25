"""What the API and the worker agree on about a call's LiveKit room.

The room's metadata carries the call's live state. Only our servers can write it. The relative's
page can read it, so it never holds anything private from them. Results go to the database.
"""

import json
from dataclasses import asdict, dataclass

RELATIVE = "relative"
HOST = "host"
ANSWER_TOPIC = "host-answer"
DECLINE = b"decline"
NO_TRANSLATION = b"no-translation"  # either of them can send this
CAPTION_TOPIC = "caption"  # from the interpreter, to one person: what the other one said


def room_name(call_id: str) -> str:
    return f"call-{call_id}"


def call_id(room: str) -> str:
    return room.removeprefix("call-")


@dataclass(frozen=True)
class CallStatus:
    state: str
    outcome: str | None = None
    note: str | None = None  # when they asked to be called back, in their own words
    join_by: float | None = None  # Unix time the join prompt closes

    def dump(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def load(cls, metadata: str) -> "CallStatus | None":
        return cls(**json.loads(metadata)) if metadata else None
