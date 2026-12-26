"""Something broke. Counted by its kind, and the owner is told at most once an hour.

Nothing here says whom it happened to or what was said. It never raises, because whatever failed
matters more than counting it.
"""

import asyncio
import logging
from datetime import timedelta
from enum import StrEnum

from . import notify
from .stores import trust

logger = logging.getLogger("missucall.faults")

TELL_EVERY = timedelta(hours=1)
SECONDS = 12  # for all of it


class Fault(StrEnum):
    CALL = "call"  # a call broke off or couldn't start
    RECAP = "recap"  # none could be written
    NOTIFICATION = "notification"  # a push service refused it or didn't answer
    SAVE = "save"  # the worker gave up on saving something


async def note(kind: Fault, times: int = 1) -> None:
    try:
        async with asyncio.timeout(SECONDS):
            for _ in range(times):
                await trust.add_fault(kind)
            if times and notify.public_key() and (owner := await trust.owner_to_tell(TELL_EVERY)):
                # Without counting, or a failing push service would never stop calling us.
                await notify.send(owner, notify.Note(notify.Kind.BROKEN))
    except Exception as error:  # noqa: BLE001
        logger.error("a %s failure wasn't counted (%s)", kind, type(error).__name__)
