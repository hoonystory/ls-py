"""Real-time news (NWS) subscription."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from ls_py.realtime.client import (
    DEFAULT_WEBSOCKET_URL,
    RECONNECT_INITIAL_DELAY,
    RECONNECT_MAX_DELAY,
    STABLE_CONNECTION_SECONDS,
    stream_websocket,
)

NEWS_WEBSOCKET_URL = DEFAULT_WEBSOCKET_URL
NEWS_TR_CODE = "NWS"
NEWS_REQUEST: dict[str, Any] = {
    "header": {"token": "", "tr_type": "3"},
    "body": {"tr_cd": NEWS_TR_CODE, "tr_key": "NWS001"},
}


def build_news_request(access_token: str) -> dict[str, Any]:
    """Build a fresh NWS subscription payload."""
    if not access_token:
        raise ValueError("access_token must not be empty.")
    return {
        "header": {"token": access_token, "tr_type": "3"},
        "body": {"tr_cd": NEWS_TR_CODE, "tr_key": "NWS001"},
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
    """Yield NWS messages, reconnecting and resubscribing when disconnected."""
    async for message in stream_websocket(
        build_news_request(access_token),
        "News",
        url=url,
        open_timeout=open_timeout,
        reconnect_initial_delay=reconnect_initial_delay,
        reconnect_max_delay=reconnect_max_delay,
        stable_connection_seconds=stable_connection_seconds,
    ):
        yield message
