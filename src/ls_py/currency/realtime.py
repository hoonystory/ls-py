"""Subscribe to real-time USD spot information."""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections.abc import AsyncIterator
from typing import Any

import websockets
from websockets.exceptions import WebSocketException

USD_REALTIME_WEBSOCKET_URL = "wss://openapi.ls-sec.co.kr:9443/websocket"
USD_TR_KEY = "USD   "
RECONNECT_INITIAL_DELAY = 1.0
RECONNECT_MAX_DELAY = 60.0
STABLE_CONNECTION_SECONDS = 60.0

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
    """Build the CUR subscription request for USD spot information."""
    if not access_token:
        raise ValueError("access_token must not be empty.")

    return {
        "header": {
            "token": access_token,
            "tr_type": "3",  # 실시간 시세 등록
        },
        "body": {"tr_cd": "CUR", "tr_key": USD_TR_KEY},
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
    """Yield CUR messages, reconnecting and resubscribing after interruptions."""
    if reconnect_initial_delay <= 0:
        raise ValueError("reconnect_initial_delay must be positive.")
    if reconnect_max_delay < reconnect_initial_delay:
        raise ValueError(
            "reconnect_max_delay must be at least reconnect_initial_delay."
        )
    if stable_connection_seconds < 0:
        raise ValueError("stable_connection_seconds must not be negative.")

    subscription = json.dumps(build_usd_realtime_request(access_token))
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
                f"USD realtime WebSocket disconnected: {error}",
                file=sys.stderr,
                flush=True,
            )

        connection_duration = (
            time.monotonic() - connected_at if connected_at is not None else 0
        )
        if connection_duration >= stable_connection_seconds:
            reconnect_delay = reconnect_initial_delay

        print(
            f"Reconnecting to USD realtime WebSocket in {reconnect_delay:g} seconds.",
            file=sys.stderr,
            flush=True,
        )
        await asyncio.sleep(reconnect_delay)
        reconnect_delay = min(reconnect_delay * 2, reconnect_max_delay)
