"""Rings the user's own phones: for a call from another account, and when someone may need help."""

import logging

from . import push, store
from .stores import own_phones

logger = logging.getLogger("missucall.rings")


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
