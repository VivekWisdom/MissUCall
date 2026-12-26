"""Asks Sarvam Voice Agents to ring one phone, once. Off unless RING_OUT=1 and all the rest is set.

`place` is called from one place only, when the user has pressed for this one call. It never tries
again: a call that timed out may still be ringing.
"""

import logging
import os
from dataclasses import dataclass

import httpx

from ..core.language import Language
from ..logs import quiet_http

quiet_http()
logger = logging.getLogger("missucall.ring_out")

URL = "https://apps.sarvam.ai/api/outbounds/v1/orgs/{org}/workspaces/{workspace}/outbounds"
SECONDS = 15
LANGUAGES = {Language.HINDI: "Hindi", Language.ENGLISH: "English"}


class NotPlaced(Exception):
    """Sarvam refused, so nobody's phone rings. The message holds no number."""


@dataclass(frozen=True)
class Settings:
    key: str
    org: str
    workspace: str
    agent: str
    version: int
    connection: str
    number: str  # that it rings from


def settings() -> Settings | None:
    names = ("KEY", "ORG", "WORKSPACE", "AGENT", "AGENT_VERSION", "CONNECTION", "NUMBER")
    found = [(os.environ.get(f"RING_OUT_{name}") or "").strip() for name in names]
    if os.environ.get("RING_OUT") != "1" or not all(found) or not found[4].isdecimal():
        return None
    return Settings(*found[:4], int(found[4]), *found[5:])


async def place(
    using: Settings,
    phone: str,
    language: Language,
    opening: str,
    user_name: str,
    ticket: str,
    webhook: str,
) -> str | None:
    """Sarvam's name for the attempt. None: no answer, so the phone may be ringing. `ticket` comes back with the outcome and proves it is ours."""
    body = {
        "app_config": {
            "app_id": using.agent,
            "app_version": using.version,
            "connection_config": {
                "connection_id": using.connection,
                "agent_phone_number": using.number,
            },
            "agent_variables": {"user_name": user_name, "ring": ticket},
            "app_overrides": {
                "initial_bot_message": opening,
                "initial_language_name": LANGUAGES[language],
            },
        },
        "user_config": {"user_phone_number": phone},
        "webhook_config": {"url": webhook, "metadata": {"ring": ticket}},
    }
    url = URL.format(org=using.org, workspace=using.workspace)
    try:
        async with httpx.AsyncClient(timeout=SECONDS, follow_redirects=False) as http:
            response = await http.post(url, json=body, headers={"X-API-Key": using.key})
    except httpx.ConnectError:
        raise NotPlaced("no connection") from None
    except httpx.HTTPError as error:
        logger.warning("nobody knows whether a phone rings (%s)", type(error).__name__)
        return None
    if response.is_server_error:
        return None
    if not response.is_success:
        raise NotPlaced(f"HTTP {response.status_code}")  # the body may repeat the number
    try:
        return str(response.json()["attempt_id"])
    except (ValueError, KeyError, TypeError):
        return None
