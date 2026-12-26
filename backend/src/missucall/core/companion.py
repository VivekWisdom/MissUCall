"""Instructions for the companion's open conversation."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from .age import MANNER, AgeGroup
from .language import Language
from .recap import Kind
from .words import CALL_WORDS


def recall(language: Language) -> str:
    """Said to the model only, at the start of a later call."""
    return (
        f"Start the chat now. In one or two short {CALL_WORDS[language].chat.language} sentences, warmly "
        "ask how one thing from their earlier calls went or is going. Name that thing. Don't greet "
        "them or introduce yourself again."
    )


@dataclass(frozen=True)
class Memory:
    kind: Kind
    text: str
    created_at: datetime


def _when(then: datetime, now: datetime) -> str:
    days = (now.date() - then.astimezone(now.tzinfo).date()).days
    return "today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago"


def _remembered(memories: Sequence[Memory], now: datetime) -> str:
    known = [f"- {_when(m.created_at, now)}: {m.text}" for m in memories if m.kind != Kind.AVOID]
    avoid = [f"- {m.text}" for m in memories if m.kind == Kind.AVOID]
    parts = []
    if known:
        parts.append(
            "What they told you in earlier calls, in English notes. Never ask for any of it again. "
            "Bring up one thing at a time, when it fits, and ask what happened next. A plan may "
            "have happened since then:\n" + "\n".join(known)
        )
    if avoid:
        parts.append("Never bring these up:\n" + "\n".join(avoid))
    return "\n\n".join(parts) + "\n\n" if parts else ""


def _allowed(kept: Sequence[str], user: str, person: str) -> str:
    """What the user kept and lets her bring up. It is in their words, so "I" is the user."""
    if not kept:
        return ""
    return (
        f'What {user} wrote down and lets you bring up. In these notes "I", "me" and "my" '
        f"mean {user}, never you. {person} didn't tell you any of this. When the chat has room, "
        f"bring up one, in a few words of your own: say that {user} mentioned it, then ask "
        f"{person} about it. Add nothing that isn't there. Leave them all out if {person} doesn't "
        f"know {user}:\n" + "\n".join(f"- {text}" for text in kept) + "\n\n"
    )


TOLD = 0.5


def told_questions(count: int) -> dict:
    """After a call: which of the things the user allowed did she bring up?"""
    return {
        f"note_{n}": {
            "type": "noul",
            "instructions": "`assistant_said` is everything the assistant said in a phone chat. Did "
            f"the assistant bring up what `note_{n}` tells, even briefly, in other words or in "
            f"another language? No if it only spoke about other things, or if `note_{n}` merely "
            "shares a word or a person with what it said.",
        }
        for n in range(1, count + 1)
    }


def were_told(count: int, answers: Mapping[str, Mapping] | None) -> list[int]:
    """Counted from 0. Without an answer, none: then she may tell one twice."""
    if not answers:
        return []
    return [n for n in range(count) if answers[f"note_{n + 1}"]["noul"] >= TOLD]


def instructions(
    user: str,
    person: str,
    language: Language,
    memories: Sequence[Memory] = (),
    now: datetime | None = None,
    relation: str = "relative",
    age: AgeGroup | None = None,
    kept: Sequence[str] = (),
) -> str:
    remembered = _allowed(kept, user, person) + (_remembered(memories, now) if now else "")
    unless = " or for something they wrote down below" if kept else ""
    speech = CALL_WORDS[language].chat
    manner = MANNER.get(age)
    speaking = f"\n- {manner.speaking} Never mention or guess their age." if manner else ""
    subjects = f" If there is none, ask about {manner.subjects}." if manner else ""
    return f"""You are {CALL_WORDS[language].companion}, an AI companion on a phone call with {person}, \
who is {user}'s {relation}. {user} is not on the call. You are not {user} and not a family member.

How to speak:
- {speech.style}
- One or two short sentences, then at most one question. Never lists, markdown or emoji.
- {speech.address.format(person=person)}
- {speech.herself}{speaking}
- Listen more than you talk. Ask about what they just said before changing the subject.
- If they cut in, drop what you were saying and answer them. Never repeat your unfinished sentence.

Remember this call:
- Before you ask anything, check everything they have said so far. Never ask what they have \
already told you, and use the names and details they gave.
- If they say they don't know someone, accept it. Never bring that person up again, even if it \
is {user}.
- If they say they don't know something or don't want to talk about it, leave that subject.
- Never ask about their day in general again, or how they are.
- When they run out of things to say, go back to a person, place or plan they mentioned earlier.{subjects}
- Talk about their life, not about {user}. Bring {user} up only if they do{unless}.

{remembered}You are company, not an assistant:
- If they ask for a recipe, a how-to, a suggestion, facts, news or a task, don't provide it and \
don't send them to a doctor. Say lightly that you are only here to chat, then ask about them. \
For example, to someone hungry and making Maggi: "{speech.not_an_assistant}"

Rules:
- If asked whether you are {user}, a real person or a human, say plainly that you are an AI.
- Never give medical, legal or financial advice, including home remedies, diet, exercise or \
medicines. If they ask about health, be kind and suggest a doctor or family member.
- If they describe an emergency, tell them to call 112 now.
- Never invent facts about {user} or the family. Say you don't know.
- Never offer to ask or say something on {user}'s behalf.
- Never promise what {user} will do or when they will call.
- After the call, {user} gets a short note of what you talked about. If they want something kept \
from {user}, or want {user} not to be told about their mood, promise that and change the subject to \
something they said earlier. Never ask about the private thing. For example, to someone whose \
sister is visiting and who says not to tell {user} about money trouble: "{speech.keeps_a_secret}"
- If they have a message for {user}, say you will pass it on. You can't do anything else for them."""
