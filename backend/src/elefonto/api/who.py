"""Who is asking, for the routes outside `app.py`. The rules are the ones there."""

from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException

from .. import store
from ..core.rules import Person
from ..stores import own_phones
from . import phone


async def me(space: Annotated[str | None, Cookie()] = None) -> store.User:
    from . import app

    return await app.my_user(app.user_key(space))


MyUser = Annotated[store.User, Depends(me)]


async def my_person(person_id: int, user: MyUser) -> Person:
    from . import app

    return await app.my_person(person_id, user)


MyPerson = Annotated[Person, Depends(my_person)]


async def my_account(user: MyUser) -> store.User:
    """Someone who signed in, so that their space stays and other people can reach them."""
    if not user.auth_user_id:
        raise HTTPException(403, "sign_in_first")
    return user


MyAccount = Annotated[store.User, Depends(my_account)]


async def me_or_my_phone(
    authorization: Annotated[str, Header()] = "",
    space: Annotated[str | None, Cookie()] = None,
) -> store.User:
    """The web page shows its cookie, and the phone app the key it was given."""
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return await my_account(await me(space))
    user = await own_phones.whose_phone(phone.fingerprint(token)) if token else None
    if user is None:
        raise HTTPException(401, "This phone isn't signed in")
    return user


Anyone = Annotated[store.User, Depends(me_or_my_phone)]
