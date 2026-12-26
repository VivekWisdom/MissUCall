"""Rings the user's own phones: for a call from another account, and when someone may need help."""

import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from . import push, store
from .core import hours
from .core.rules import Person
from .stores import my_hours, own_phones

logger = logging.getLogger("missucall.rings")

HELP_RINGS_FOR = timedelta(seconds=30)
HOME = "Asia/Kolkata"  # for someone who never said when their phone may ring


async def ring(user_id: int, call: push.Ring) -> bool:
    """Whether at least one phone was sent it. Never raises: what it is about goes on without."""
    if not push.services():
        return False
    try:
        phones = await own_phones.phones_of(user_id)
        if not phones:
            return False
        answers = await push.send([(one.platform, one.push_token) for one in phones], call)
        for phone, answer in zip(phones, answers, strict=True):
            if answer is push.Sent.GONE:
                await own_phones.forget_phone(phone.id)
    except store.StoreError as error:
        logger.warning("a ring failed (%s)", type(error).__name__)
        return False
    return push.Sent.YES in answers


async def for_help(user: store.User, person: Person | None, call_id: str) -> bool:
    """Someone may need help: louder than a notification, and at any hour, unless the user switched
    that off. Says only who. Not for a number that isn't on their list, because numbers can be faked
    and a stranger must not be able to wake anyone."""
    if person is None or not push.services():
        return False
    now = datetime.now(UTC)
    try:
        mine = await my_hours.read(user.id)
    except store.StoreError as error:
        logger.warning("no ring for help (%s)", type(error).__name__)
        return False
    if not mine.help_in_quiet and not hours.allow(mine.ring_hours, mine.timezone or HOME, now):
        return False
    call = push.Ring(
        call_id=UUID(call_id),
        user_name=person.name,
        language=user.language,
        expires_at=now + HELP_RINGS_FOR,
        kind="help",
    )
    return await ring(user.id, call)
