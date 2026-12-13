"""Subscribe to NWS real-time news and yield incoming messages."""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections.abc import AsyncIterator
from typing import Any

import websockets
from websockets.exceptions import WebSocketException

NEWS_WEBSOCKET_URL = "wss://openapi.ls-sec.co.kr:9443/websocket"
RECONNECT_INITIAL_DELAY = 1.0
RECONNECT_MAX_DELAY = 60.0
STABLE_CONNECTION_SECONDS = 60.0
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
    reconnect_initial_delay: float = RECONNECT_INITIAL_DELAY,
    reconnect_max_delay: float = RECONNECT_MAX_DELAY,
    stable_connection_seconds: float = STABLE_CONNECTION_SECONDS,
) -> AsyncIterator[str]:
    """Yield NWS messages, reconnecting and resubscribing after interruptions.

    Transient network errors and normal server disconnects trigger retries
    with exponential backoff. The backoff resets after a stable connection.
    """
    if reconnect_initial_delay <= 0:
        raise ValueError("reconnect_initial_delay must be positive.")
    if reconnect_max_delay < reconnect_initial_delay:
        raise ValueError(
            "reconnect_max_delay must be at least reconnect_initial_delay."
        )
    if stable_connection_seconds < 0:
        raise ValueError("stable_connection_seconds must not be negative.")

    payload = build_news_request(access_token)
    subscription = json.dumps(payload)
    reconnect_delay = reconnect_initial_delay

    while True:
        connected_at = None
        try:
            async with websockets.connect(
                url, open_timeout=open_timeout
            ) as websocket:
                connected_at = time.monotonic()
                await websocket.send(subscription)
                async for message in websocket:
                    yield message
        except (OSError, TimeoutError, WebSocketException) as error:
            print(
                f"News WebSocket disconnected: {error}",
                file=sys.stderr,
                flush=True,
            )

        connection_duration = (
            time.monotonic() - connected_at if connected_at is not None else 0
        )
        if connection_duration >= stable_connection_seconds:
            reconnect_delay = reconnect_initial_delay

        print(
            f"Reconnecting to news WebSocket in {reconnect_delay:g} seconds.",
            file=sys.stderr,
            flush=True,
        )
        await asyncio.sleep(reconnect_delay)
        reconnect_delay = min(reconnect_delay * 2, reconnect_max_delay)
