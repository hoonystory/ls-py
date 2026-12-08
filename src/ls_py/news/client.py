"""Subscribe to NWS real-time news and yield incoming messages."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import websockets

NEWS_WEBSOCKET_URL = "wss://openapi.ebestsec.co.kr:9443/websocket"
NEWS_REQUEST: dict[str, Any] = {
    "header": {"token": "", "tr_type": "3"},
    "body": {"tr_cd": "NWS", "tr_key": "NWS001"},
}


def build_news_request(access_token: str) -> dict[str, Any]:
    """Build a fresh subscription payload with the supplied access token."""
    if not access_token:
        raise ValueError("access_token must not be empty.")
    return {
        "header": {"token": access_token, "tr_type": "3"},
        "body": {"tr_cd": "NWS", "tr_key": "NWS001"},
    }


async def get_news(
    access_token: str,
    *,
    url: str = NEWS_WEBSOCKET_URL,
    open_timeout: float = 10.0,
) -> AsyncIterator[str]:
    """Connect to the NWS WebSocket and yield raw messages until it closes.

    Use as an async iterator. The access token is sent only in the subscription
    frame, never logged or included in an exception message.
    """
    payload = build_news_request(access_token)
    async with websockets.connect(url, open_timeout=open_timeout) as websocket:
        await websocket.send(json.dumps(payload))
        async for message in websocket:
            yield message
