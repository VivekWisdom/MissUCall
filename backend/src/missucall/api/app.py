"""HTTP API. M1: start a call and hand the browser a short-lived room token."""

import os
from datetime import timedelta
from uuid import uuid4

from fastapi import FastAPI
from livekit import api
from pydantic import BaseModel

from ..config import agent_name

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class CallAccess(BaseModel):
    url: str
    token: str


@app.post("/api/calls")
async def start_call() -> CallAccess:
    grants = api.VideoGrants(
        room_join=True,
        room=f"call-{uuid4()}",
        can_publish_sources=["microphone"],
        can_publish_data=False,
    )
    room = api.RoomConfiguration(
        max_participants=3,  # the relative, the user and the AI
        empty_timeout=60,
        departure_timeout=20,
        agents=[api.RoomAgentDispatch(agent_name=agent_name())],
    )
    token = (
        api.AccessToken(os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"])
        .with_identity("relative")
        .with_ttl(timedelta(minutes=5))
        .with_grants(grants)
        .with_room_config(room)
        .to_jwt()
    )
    return CallAccess(url=os.environ["LIVEKIT_URL"], token=token)
