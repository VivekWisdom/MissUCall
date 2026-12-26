"""After Sarvam Voice Agents has answered a call for the user: check it, write the recap, save it.

Off unless every setting is there. The agent runs on Sarvam's side, so nothing here can stop a call
halfway. Its own instructions handle a stop and an emergency on the call, and this checks both again.
"""

import asyncio
import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass, replace
from uuid import UUID
from zoneinfo import ZoneInfo

from . import faults, notify, store
from .core import decisions, incoming
from .core.flow import Event, Outcome, State
from .core.incoming import Finished
from .core.rules import Person
from .sarvam import prism, recap, voice
from .stores import help as alerts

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


def settings() -> Settings | None:
    names = ("LINE_USER_ID", "LINE_HOOK_SECRET", "LINE_WEBHOOK_SECRET", "PHONE_KEY_SECRET")
    user, *secrets = (os.environ.get(name) or "" for name in names)
    if not user.isdecimal() or any(len(secret) < 24 for secret in secrets):
        return None
    return Settings(int(user), *secrets)


async def who_rang(phone: str, line: Settings) -> Person | None:
    try:
        key = incoming.phone_key(phone, line.phone_secret)
    except ValueError:
        return None  # a hidden number
    return await store.find_by_phone(line.user_id, key)


class Unchecked(Exception):
    """Prism didn't answer, so nobody knows whether they asked us to stop."""


async def _said(sarvam, talk: recap.Talk) -> set[Event]:
    """Whether they asked us to stop, or described an emergency, anywhere in the call."""
    gate = asyncio.Semaphore(AT_ONCE)
    questions = decisions.questions(State.OPENING, talk.language)  # the two safety questions

    async def check(at: int, turn: recap.Turn) -> Event | None:
        before = talk.turns[at - 1] if at else None
        asked = before.text if before and not before.by_person else ""
        async with gate:
            state = prism.turn(turn.text, talk.language, asked)
            found = await prism.ask_safely(CHECK_SECONDS, sarvam, questions, state)
        if found is None:
            raise Unchecked
        return decisions.read(State.OPENING, found, talk.language, turn.text)

    checks = [check(at, turn) for at, turn in enumerate(talk.turns) if turn.by_person]
    return {event for event in await asyncio.gather(*checks) if event}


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


async def _send_alert(call_id: UUID, user: store.User, person: Person | None) -> None:
    if await notify.tell(user, notify.Note(notify.Kind.EMERGENCY, person, str(call_id))):
        try:
            await alerts.sent(call_id)
        except store.StoreError as error:
            logger.warning("an alert couldn't be marked (%s)", type(error).__name__)


async def _alert_after(call: Finished, user: store.User, person: Person | None) -> None:
    """In case the agent never told us, or nobody was reached then."""
    try:
        new = await alerts.begin(call.id, user.id, person, incoming.ending(call.phone))
        if not new and await alerts.was_sent(call.id):
            return
    except store.StoreError as error:
        logger.warning("an alert couldn't be looked up (%s)", type(error).__name__)
    await _send_alert(call.id, user, person)


async def take(call: Finished, user: store.User, person: Person | None) -> None:
    """Everything after the call. It is already saved by now, marked as being written."""
    kind: notify.Kind | None = notify.Kind.RANG  # also when it can't be written
    try:
        kind = await _write(call, user, person)
    except (Unchecked, recap.RecapError, store.StoreError) as error:
        logger.error("a phone call has no recap (%s)", type(error).__name__)
        try:
            await (store.recap_failed if person else store.other_failed)(call.id)
        except store.StoreError:
            logger.error("and it couldn't be marked either")
        await faults.note(faults.Fault.RECAP)
    if kind:
        await notify.tell(user, notify.Note(kind, person, str(call.id)))


async def _write(call: Finished, user: store.User, person: Person | None) -> notify.Kind | None:
    """What to tell the user now that it is written, if anything."""
    said = " ".join(text for by_caller, text in call.turns if by_caller)
    talk = recap.Talk(
        user=user.name,
        person=person.name if person else A_CALLER,
        turns=[recap.Turn(*turn) for turn in call.turns],
        now=call.at.astimezone(ZoneInfo(person.timezone if person else HOME)),
        language=incoming.language_of(said, person.language if person else None),
        mood=False,
        rang=True,
    )
    sarvam = voice.client()
    events = await _said(sarvam, talk)
    # Both count when they said both.
    if Event.STOP in events and person:
        # Nobody can ask them now whether they meant it, so it only pauses our calls. What they said
        # is still written down: they rang to say it.
        await store.may_have_stopped(person.id, call.at)
    if Event.EMERGENCY in events:
        # Before it is saved, so that nothing can hold it up.
        await _alert_after(call, user, person)
        if person:
            await store.finish_call(call.id, Outcome.EMERGENCY, recap="none")
        else:
            await store.finish_other(call.id, (), urgent=True)
        return None
    if person:
        talk = replace(talk, known=await _known(person))
    found = incoming.may_see(await recap.write(sarvam, talk), person)
    if not person:
        await store.finish_other(call.id, found.notes)
        return notify.Kind.RANG
    record = store.Call(call.id, call.at, person, user)
    await store.save_notes(record, found)
    await store.save_recap(record, found)
    return notify.Kind.RANG
