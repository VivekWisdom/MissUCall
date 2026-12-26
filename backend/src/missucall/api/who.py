"""Who is asking, for the files that `app` includes. It imports them, so they can't import it."""

from typing import Annotated

from fastapi import Cookie, Depends

from .. import store
from ..core.rules import Person


async def _user(space: Annotated[str | None, Cookie()] = None) -> store.User:
    from .app import my_user, user_key

    return await my_user(user_key(space))


MyUser = Annotated[store.User, Depends(_user)]


async def _person(person_id: int, user: MyUser) -> Person:
    from .app import my_person

    return await my_person(person_id, user)


MyPerson = Annotated[Person, Depends(_person)]
