"""After Sarvam Voice Agents has answered a call for the user: check it, write the recap, save it.

Off unless every setting is there. The agent runs on Sarvam's side, so nothing here can stop a call
halfway. Its own instructions handle a stop and an emergency on the call, and this checks both again.
"""

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from . import faults, notify, store
from .core import decisions, incoming, limits
from .core.flow import Event, Outcome, State
from .core.incoming import Finished
from .core.rules import Person
from .sarvam import prism, recap, voice
from .stores import help as alerts
from .stores import line as lines
from .stores.line import Reached

logger = logging.getLogger("missucall.phone")

CHECK_SECONDS = 25  # nobody is waiting on the line, and a missed stop would matter
AT_ONCE = 4
A_CALLER = "The caller"
HOME = "Asia/Kolkata"  # for a caller we know nothing about


@dataclass(frozen=True)
class Settings:
    user_id: int  # whose line it is
    hook_secret: str  # the agent shows it when it asks who is calling
    webhook_secret: str  # Sarvam signs finished calls with it
    phone_secret: str  # turns numbers into keys
    # The agent at Sarvam has the newer greeting and instructions (voice-agents/shared-line.md), so it
    # can turn someone away. Before that it would promise a summary that nobody writes.
    closes: bool = False
    shared: bool = False  # one number for everyone who switched it on, not only for `user_id`


def settings() -> Settings | None:
    names = ("LINE_USER_ID", "LINE_HOOK_SECRET", "LINE_WEBHOOK_SECRET", "PHONE_KEY_SECRET")
    user, *secrets = (os.environ.get(name) or "" for name in names)
    if not user.isdecimal() or any(len(secret) < 24 for secret in secrets):
        return None
    closes, shared = (os.environ.get(name) == "1" for name in ("LINE_CLOSES", "LINE_SHARED"))
    return Settings(int(user), *secrets, closes=closes, shared=closes and shared)


def _key(phone: str, line: Settings) -> str | None:
    try:
        return incoming.phone_key(phone, line.phone_secret)
    except ValueError:
        return None  # a hidden number


async def who_rang(phone: str, line: Settings) -> Person | None:
    key = _key(phone, line)
    return await store.find_by_phone(line.user_id, key) if key else None


# --- before the agent speaks


@dataclass(frozen=True)
class Answer:
    """What the agent is told. Nothing about the caller, whose number can be faked."""

    mode: incoming.Mode
    user_name: str
    says: str | None = None  # which fixed line it greets with. None: the agent has only its own
    names: tuple[str, ...] = ()


async def on_lists(phone: str, line: Settings) -> list[Reached]:
    """The shared number: everyone who has this caller on their list and switched it on."""
    key = _key(phone, line)
    return await lines.on_lists(key) if key else []


async def answer(user: store.User, person: Person | None, line: Settings) -> Answer:
    """On a line that belongs to one user."""
    if not line.closes:
        return Answer(incoming.mode_for(person), user.name)
    if person is None and (await lines.switches(user.id)).only_my_people:
        return Answer(incoming.Mode.CLOSED, user.name, incoming.SAVED_ONLY)
    return Answer(incoming.mode_for(person), user.name, incoming.ONE, (user.name,))


async def answer_shared(phone: str, line: Settings) -> Answer:
    """On the shared number. Someone on no list is told so, and nothing is kept."""
    found = await on_lists(phone, line)
    if not found:
        return Answer(incoming.Mode.CLOSED, "", incoming.ON_NO_LIST)
    names = [each.user.name for each in found]
    if len(found) > 1 and incoming.cannot_choose(names):
        return Answer(incoming.Mode.CLOSED, "", incoming.UNCLEAR)
    # Counted for each of them, because nobody knows yet whom it is for. If one has none left, the
    # others must not get a call that may be meant for that one.
    used = await asyncio.gather(
        *(store.use(limits.Kind.LINE, each.user) for each in found if each.user.is_visitor)
    )
    if any(used):
        return Answer(incoming.Mode.FULL, "", incoming.FULL)
    if len(found) > 1:
        return Answer(incoming.Mode.CHOOSE, "", incoming.CHOOSE, tuple(names))
    name = incoming.first_name(names[0])
    return Answer(incoming.mode_for(found[0].person), name, incoming.ONE, (name,))


async def turned_away(user: store.User) -> None:
    try:
        await lines.count_turned_away(user.id)
    except store.StoreError as error:
        logger.warning("a call wasn't counted (%s)", type(error).__name__)


class Unchecked(Exception):
    """Prism didn't answer, so nobody knows whether they asked us to stop."""


async def _said(sarvam, talk: recap.Talk) -> set[Event]:
    """Whether they asked us to stop, or described an emergency, anywhere in the call."""
    gate = asyncio.Semaphore(AT_ONCE)
    questions = decisions.questions(State.OPENING, talk.language)  # the two safety questions

    async def check(at: int, turn: recap.Turn) -> set[Event]:
        before = talk.turns[at - 1] if at else None
        asked = before.text if before and not before.by_person else ""
        async with gate:
            state = prism.turn(turn.text, talk.language, asked)
            found = await prism.ask_safely(CHECK_SECONDS, sarvam, questions, state)
        if found is None:
            raise Unchecked
        event = decisions.read(State.OPENING, found, talk.language, turn.text)
        # In one breath with an emergency, `read` gives only the emergency.
        stops = decisions.asks_to_stop(State.OPENING, found, talk.language, turn.text)
        return {each for each in (event, Event.STOP if stops else None) if each}

    checks = [check(at, turn) for at, turn in enumerate(talk.turns) if turn.by_person]
    return set().union(*await asyncio.gather(*checks))


async def _known(person: Person) -> Sequence[str]:
    return [memory.text for memory in await store.remembered(person.id)]


async def alert(call_id: UUID, user: store.User, person: Person | None, ending: str) -> None:
    """Tell the user at once that someone may need help, and only once for each call. It counts as
    sent when a browser was reached, so the check after the call tries again if none was. When the
    database doesn't answer, two alerts are better than none."""
    try:
        if not await alerts.begin(call_id, user.id, person, ending):
            return
    except store.StoreError as error:
        logger.warning("an alert couldn't be noted (%s)", type(error).__name__)
    await _send_alert(call_id, user, person)


def alert_id(call_id: UUID, user: store.User, line: Settings) -> UUID:
    """One call to the shared number can alert several users, each once."""
    return uuid5(call_id, str(user.id)) if line.shared else call_id


async def alert_whoever(call_id: UUID, phone: str, line: Settings) -> None:
    """During a call to the shared number. Everyone it may be for is told: a false alarm costs less
    than a miss."""
    ending = incoming.ending(phone)
    found = await on_lists(phone, line)
    await asyncio.gather(
        *(alert(alert_id(call_id, e.user, line), e.user, e.person, ending) for e in found)
    )


async def _send_alert(call_id: UUID, user: store.User, person: Person | None) -> None:
    if await notify.tell(user, notify.Note(notify.Kind.EMERGENCY, person, str(call_id))):
        try:
            await alerts.sent(call_id)
        except store.StoreError as error:
            logger.warning("an alert couldn't be marked (%s)", type(error).__name__)


async def _alert_after(
    call: Finished, user: store.User, person: Person | None, alert: UUID | None
) -> None:
    """In case the agent never told us, or nobody was reached then."""
    alert = alert or call.id
    try:
        new = await alerts.begin(alert, user.id, person, incoming.ending(call.phone))
        if not new and await alerts.was_sent(alert):
            return
    except store.StoreError as error:
        logger.warning("an alert couldn't be looked up (%s)", type(error).__name__)
    await _send_alert(alert, user, person)


async def take_shared(
    call: Finished, line: Settings, told: Mapping[str, object]
) -> Callable[[], Awaitable[None]] | None:
    """What is left to do after a call to the shared number. Nothing for someone on no list."""
    found = await on_lists(call.phone, line)
    if not found:
        return None
    at = incoming.chosen([each.user.name for each in found], told)
    if at is None:
        return partial(only_safety, call, found, line)
    user, person = found[at].user, found[at].person
    if not await store.they_rang(call.id, person.id, call.at):
        return None
    return partial(take, call, user, person, alert_id(call.id, user, line))


async def only_safety(call: Finished, found: Sequence[Reached], line: Settings) -> None:
    """Nobody can be sure whom the call was for, so nobody gets a message. A stop and an emergency
    still count, for everyone it may have been for."""
    said = " ".join(text for by_caller, text in call.turns if by_caller)
    turns = [recap.Turn(*turn) for turn in call.turns]
    talk = recap.Talk("", A_CALLER, turns, call.at, incoming.language_of(said))
    try:
        events = await _said(voice.client(), talk)
        for each in found:
            if Event.STOP in events:
                await store.may_have_stopped(each.person.id, call.at)
            if Event.EMERGENCY in events:
                alert = alert_id(call.id, each.user, line)
                await _alert_after(call, each.user, each.person, alert)
    except (Unchecked, store.StoreError) as error:
        logger.error("a phone call wasn't checked (%s)", type(error).__name__)


async def take(
    call: Finished, user: store.User, person: Person | None, alert: UUID | None = None
) -> None:
    """Everything after the call. It is already saved by now, marked as being written."""
    # Also when it can't be written.
    kind: notify.Kind | None = notify.Kind.CHATTED if call.by_us else notify.Kind.RANG
    try:
        if await _write(call, user, person, alert):
            kind = None
    except (Unchecked, recap.RecapError, store.StoreError) as error:
        logger.error("a phone call has no recap (%s)", type(error).__name__)
        try:
            await (store.recap_failed if person else store.other_failed)(call.id)
        except store.StoreError:
            logger.error("and it couldn't be marked either")
        await faults.note(faults.Fault.RECAP)
    if kind:
        await notify.tell(user, notify.Note(kind, person, str(call.id)))


async def _write(
    call: Finished, user: store.User, person: Person | None, alert: UUID | None
) -> bool:
    """Whether the user was alerted instead of getting a recap."""
    said = " ".join(text for by_caller, text in call.turns if by_caller)
    talk = recap.Talk(
        user=user.name,
        person=person.name if person else A_CALLER,
        turns=[recap.Turn(*turn) for turn in call.turns],
        now=call.at.astimezone(ZoneInfo(person.timezone if person else HOME)),
        language=incoming.language_of(said, person.language if person else None),
        mood=False,
        rang=not call.by_us,
    )
    sarvam = voice.client()
    events = await _said(sarvam, talk)
    # Both count when they said both.
    if Event.STOP in events and person:
        if call.by_us:
            # We rang their own number, so nobody can have faked it: no more calls.
            await store.stop_calls(person.id)
        else:
            # Nobody can ask them now whether they meant it, so it only pauses our calls. What they
            # said is still written down: they rang to say it.
            await store.may_have_stopped(person.id, call.at)
    if Event.EMERGENCY in events:
        # Before it is saved, so that nothing can hold it up.
        await _alert_after(call, user, person, alert)
        if person:
            await store.finish_call(call.id, Outcome.EMERGENCY, recap="none")
        else:
            await store.finish_other(call.id, (), urgent=True)
        return True
    if person:
        talk = replace(talk, known=await _known(person))
    found = incoming.may_see(await recap.write(sarvam, talk), person)
    if not person:
        await store.finish_other(call.id, found.notes)
        return False
    record = store.Call(call.id, call.at, person, user)
    await store.save_notes(record, found)
    await store.save_recap(record, found)
    return False
