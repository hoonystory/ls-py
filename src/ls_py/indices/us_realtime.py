"""Subscribe to real-time US market indices."""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections.abc import AsyncIterator
from typing import Any

import websockets
from websockets.exceptions import WebSocketException

US_INDEX_WEBSOCKET_URL = "wss://openapi.ls-sec.co.kr:9443/websocket"
US_INDEX_TR_KEY_LENGTH = 16
US_INDEX_KEYS = (
    "DJI@DJI",  # 다우산업
    "NAS@IXIC",  # 나스닥 종합
    "SPI@SPX",  # S&P 500
    "USI@SOXX",  # 필라델피아 반도체
)
RECONNECT_INITIAL_DELAY = 1.0
RECONNECT_MAX_DELAY = 60.0
STABLE_CONNECTION_SECONDS = 60.0

# MK2 response body fields (all values are String):
# date: 일자 (length 8)
# time: 시간 (length 6)
# kodate: 한국일자 (length 8)
# kotime: 한국시간 (length 6)
# open: 시가 (length 9.2)
# high: 고가 (length 9.2)
# low: 저가 (length 9.2)
# price: 현재가 (length 9.2)
# sign: 전일대비구분 (length 1)
# change: 전일대비 (length 9.2)
# uprate: 등락율 (length 9.2)
# bidho: 매수호가 (length 9.2)
# bidrem: 매수잔량 (length 9)
# offerho: 매도호가 (length 9.2)
# offerrem: 매도잔량 (length 9)
# volume: 누적거래량 (length 12.0)
# xsymbol: 심벌 (length 16)
# cvolume: 체결거래량 (length 8.0)


def build_us_index_request(access_token: str, tr_key: str) -> dict[str, Any]:
    """Build an MK2 subscription using the fixed-width US index key."""
    if not access_token:
        raise ValueError("access_token must not be empty.")
    if tr_key not in US_INDEX_KEYS:
        raise ValueError(
            f"Unsupported US index tr_key {tr_key!r}; expected one of "
            f"{', '.join(US_INDEX_KEYS)}."
        )

    return {
        "header": {
            "token": access_token,
            "tr_type": "3",  # 실시간 시세 등록
        },
        "body": {
            "tr_cd": "MK2",
            "tr_key": tr_key.ljust(US_INDEX_TR_KEY_LENGTH),
        },
    }


async def get_us_index_realtime(
    access_token: str,
    tr_key: str,
    *,
    url: str = US_INDEX_WEBSOCKET_URL,
    open_timeout: float = 10.0,
    reconnect_initial_delay: float = RECONNECT_INITIAL_DELAY,
    reconnect_max_delay: float = RECONNECT_MAX_DELAY,
    stable_connection_seconds: float = STABLE_CONNECTION_SECONDS,
) -> AsyncIterator[str]:
    """Yield MK2 messages, reconnecting and resubscribing after interruptions."""
    if reconnect_initial_delay <= 0:
        raise ValueError("reconnect_initial_delay must be positive.")
    if reconnect_max_delay < reconnect_initial_delay:
        raise ValueError(
            "reconnect_max_delay must be at least reconnect_initial_delay."
        )
    if stable_connection_seconds < 0:
        raise ValueError("stable_connection_seconds must not be negative.")

    subscription = json.dumps(build_us_index_request(access_token, tr_key))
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
                f"US index WebSocket disconnected: {error}",
                file=sys.stderr,
                flush=True,
            )

        connection_duration = (
            time.monotonic() - connected_at if connected_at is not None else 0
        )
        if connection_duration >= stable_connection_seconds:
            reconnect_delay = reconnect_initial_delay

        print(
            f"Reconnecting to US index WebSocket in {reconnect_delay:g} seconds.",
            file=sys.stderr,
            flush=True,
        )
        await asyncio.sleep(reconnect_delay)
        reconnect_delay = min(reconnect_delay * 2, reconnect_max_delay)
