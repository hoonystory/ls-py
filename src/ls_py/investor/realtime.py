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

# BMT response body fields (all values are String):
# tjjtime: 수신시간 (length 8)
# upcode: 업종코드 (length 3)
#
# Investor 1 (개인):
# tjjcode1: 투자자코드1 (length 4)
# msvolume1/mdvolume1/msvol1: 매수거래량1/매도거래량1/거래량순매수1 (length 8 each)
# msvalue1/mdvalue1/msval1: 매수거래대금1/매도거래대금1/거래대금순매수1 (length 6 each)
# Investor 2 (외국인):
# tjjcode2: 투자자코드2 (length 4)
# msvolume2/mdvolume2/msvol2: 매수거래량2/매도거래량2/거래량순매수2 (length 8 each)
# msvalue2/mdvalue2/msval2: 매수거래대금2/매도거래대금2/거래대금순매수2 (length 6 each)
# Investor 3 (기관계):
# tjjcode3: 투자자코드3 (length 4)
# msvolume3/mdvolume3/msvol3: 매수거래량3/매도거래량3/거래량순매수3 (length 8 each)
# msvalue3/mdvalue3/msval3: 매수거래대금3/매도거래대금3/거래대금순매수3 (length 6 each)
# Investor 4 (증권):
# tjjcode4: 투자자코드4 (length 4)
# msvolume4/mdvolume4/msvol4: 매수거래량4/매도거래량4/거래량순매수4 (length 8 each)
# msvalue4/mdvalue4/msval4: 매수거래대금4/매도거래대금4/거래대금순매수4 (length 6 each)
# Investor 5 (투신):
# tjjcode5: 투자자코드5 (length 4)
# msvolume5/mdvolume5/msvol5: 매수거래량5/매도거래량5/거래량순매수5 (length 8 each)
# msvalue5/mdvalue5/msval5: 매수거래대금5/매도거래대금5/거래대금순매수5 (length 6 each)
# Investor 6 (은행):
# tjjcode6: 투자자코드6 (length 4)
# msvolume6/mdvolume6/msvol6: 매수거래량6/매도거래량6/거래량순매수6 (length 8 each)
# msvalue6/mdvalue6/msval6: 매수거래대금6/매도거래대금6/거래대금순매수6 (length 6 each)
# Investor 7 (보험):
# tjjcode7: 투자자코드7 (length 4)
# msvolume7/mdvolume7/msvol7: 매수거래량7/매도거래량7/거래량순매수7 (length 8 each)
# msvalue7/mdvalue7/msval7: 매수거래대금7/매도거래대금7/거래대금순매수7 (length 6 each)
# Investor 8 (종금):
# tjjcode8: 투자자코드8 (length 4)
# msvolume8/mdvolume8/msvol8: 매수거래량8/매도거래량8/거래량순매수8 (length 8 each)
# msvalue8/mdvalue8/msval8: 매수거래대금8/매도거래대금8/거래대금순매수8 (length 6 each)
# Investor 9 (기금):
# tjjcode9: 투자자코드9 (length 4)
# msvolume9/mdvolume9/msvol9: 매수거래량9/매도거래량9/거래량순매수9 (length 8 each)
# msvalue9/mdvalue9/msval9: 매수거래대금9/매도거래대금9/거래대금순매수9 (length 6 each)
# Investor 10 (선물업자):
# tjjcode10: 투자자코드10 (length 4)
# msvolume10/mdvolume10/msvol10: 매수거래량10/매도거래량10/거래량순매수10 (length 8 each)
# msvalue10/mdvalue10/msval10: 매수거래대금10/매도거래대금10/거래대금순매수10 (length 6 each)
# Investor 11 (기타):
# tjjcode11: 투자자코드11 (length 4)
# msvolume11/mdvolume11/msvol11: 매수거래량11/매도거래량11/거래량순매수11 (length 8 each)
# msvalue11/mdvalue11/msval11: 매수거래대금11/매도거래대금11/거래대금순매수11 (length 6 each)
# Investor 0 (사모펀드):
# tjjcode0: 투자자코드0 (length 4)
# msvolume0/mdvolume0/msvol0: 매수거래량0/매도거래량0/거래량순매수0 (length 8 each)
# msvalue0/mdvalue0/msval0: 매수거래대금0/매도거래대금0/거래대금순매수0 (length 6 each)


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
