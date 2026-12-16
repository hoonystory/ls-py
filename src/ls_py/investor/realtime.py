"""Subscribe to the time-based investor trading trend WebSocket service."""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections.abc import AsyncIterator
from typing import Any

import websockets
from websockets.exceptions import WebSocketException

INVESTOR_TREND_WEBSOCKET_URL = "wss://openapi.ls-sec.co.kr:9443/websocket"
INVESTOR_TREND_KEYS = (
    "001",  # 코스피
    "101",  # KP200
    "301",  # 코스닥
    "550",  # ELW
    "560",  # ETF
    "600",  # 주식선물
    "700",  # 콜옵션
    "800",  # 풋옵션
    "900",  # 선물
    "940",  # 미니KP200선물
    "941",  # 미니KP200옵션-콜
    "942",  # 미니KP200옵션-풋
    "946",  # 코스피200위클리-콜
    "947",  # 코스피200위클리-풋
)
RECONNECT_INITIAL_DELAY = 1.0
RECONNECT_MAX_DELAY = 60.0
STABLE_CONNECTION_SECONDS = 60.0


def build_investor_trend_request(
    access_token: str, tr_key: str = ""
) -> dict[str, Any]:
    """Build the BMT WebSocket subscription for the optional product key."""
    if not access_token:
        raise ValueError("access_token must not be empty.")
    if tr_key and tr_key not in INVESTOR_TREND_KEYS:
        raise ValueError(
            f"Unsupported tr_key {tr_key!r}; expected one of "
            f"{', '.join(INVESTOR_TREND_KEYS)} or an empty string."
        )

    return {
        "header": {
            "token": access_token,
            "tr_type": "3",  # 1: 계좌등록, 2: 계좌해제, 3: 실시간 시세 등록, 4: 실시간 시세 해제
        },
        "body": {"tr_cd": "BMT", "tr_key": tr_key},
    }


async def get_investor_trends(
    access_token: str,
    tr_key: str = "",
    *,
    url: str = INVESTOR_TREND_WEBSOCKET_URL,
    open_timeout: float = 10.0,
    reconnect_initial_delay: float = RECONNECT_INITIAL_DELAY,
    reconnect_max_delay: float = RECONNECT_MAX_DELAY,
    stable_connection_seconds: float = STABLE_CONNECTION_SECONDS,
) -> AsyncIterator[str]:
    """Yield BMT messages, reconnecting and resubscribing after interruptions."""
    if reconnect_initial_delay <= 0:
        raise ValueError("reconnect_initial_delay must be positive.")
    if reconnect_max_delay < reconnect_initial_delay:
        raise ValueError(
            "reconnect_max_delay must be at least reconnect_initial_delay."
        )
    if stable_connection_seconds < 0:
        raise ValueError("stable_connection_seconds must not be negative.")

    subscription = json.dumps(build_investor_trend_request(access_token, tr_key))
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
                f"Investor trend WebSocket disconnected: {error}",
                file=sys.stderr,
                flush=True,
            )

        connection_duration = (
            time.monotonic() - connected_at if connected_at is not None else 0
        )
        if connection_duration >= stable_connection_seconds:
            reconnect_delay = reconnect_initial_delay

        print(
            "Reconnecting to investor trend WebSocket in "
            f"{reconnect_delay:g} seconds.",
            file=sys.stderr,
            flush=True,
        )
        await asyncio.sleep(reconnect_delay)
        reconnect_delay = min(reconnect_delay * 2, reconnect_max_delay)
