"""Real-time USD spot information (CUR) subscription."""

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

USD_REALTIME_WEBSOCKET_URL = DEFAULT_WEBSOCKET_URL
USD_REALTIME_TR_CODE = "CUR"
USD_TR_KEY = "USD"

# CUR response body fields (all values are String):
# time: 전송시간 (length 6)
# offer: 매도호가 (length 7.2)
# bid: 매수호가 (length 7.2)
# open: 시가 (length 7.2)
# high: 고가 (length 7.2)
# low: 저가 (length 7.2)
# price: 체결가 (length 7.2)
# sign: 전일대비구분 (length 1)
# change: 전일대비 (length 7.2)
# drate: 등락율 (length 7.2)
# ctime: 데이타발생시간 (length 6)
# base_id: 기초자산ID (length 6)


def build_usd_realtime_request(access_token: str) -> dict[str, Any]:
    """Build a CUR subscription payload for USD spot information."""
    if not access_token:
        raise ValueError("access_token must not be empty.")
    return {
        "header": {"token": access_token, "tr_type": "3"},
        "body": {"tr_cd": USD_REALTIME_TR_CODE, "tr_key": USD_TR_KEY},
    }


async def get_usd_realtime(
    access_token: str,
    *,
    url: str = USD_REALTIME_WEBSOCKET_URL,
    open_timeout: float = 10.0,
    reconnect_initial_delay: float = RECONNECT_INITIAL_DELAY,
    reconnect_max_delay: float = RECONNECT_MAX_DELAY,
    stable_connection_seconds: float = STABLE_CONNECTION_SECONDS,
) -> AsyncIterator[str]:
    """Yield CUR messages, reconnecting and resubscribing when disconnected."""
    async for message in stream_websocket(
        build_usd_realtime_request(access_token),
        "USD realtime",
        url=url,
        open_timeout=open_timeout,
        reconnect_initial_delay=reconnect_initial_delay,
        reconnect_max_delay=reconnect_max_delay,
        stable_connection_seconds=stable_connection_seconds,
    ):
        yield message
