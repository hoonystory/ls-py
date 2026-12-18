"""Real-time US market indices (MK2) subscription."""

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

US_INDEX_WEBSOCKET_URL = DEFAULT_WEBSOCKET_URL
US_INDEX_TR_CODE = "MK2"
US_INDEX_TR_KEY_LENGTH = 16
US_INDEX_KEYS = (
    "DJI@DJI",  # 다우산업
    "NAS@IXIC",  # 나스닥 종합
    "SPI@SPX",  # S&P 500
    "USI@SOXX",  # 필라델피아 반도체
)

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
        "header": {"token": access_token, "tr_type": "3"},
        "body": {
            "tr_cd": US_INDEX_TR_CODE,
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
    """Yield MK2 messages, reconnecting and resubscribing when disconnected."""
    async for message in stream_websocket(
        build_us_index_request(access_token, tr_key),
        "US index",
        url=url,
        open_timeout=open_timeout,
        reconnect_initial_delay=reconnect_initial_delay,
        reconnect_max_delay=reconnect_max_delay,
        stable_connection_seconds=stable_connection_seconds,
    ):
        yield message
