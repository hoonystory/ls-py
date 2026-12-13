"""Request the full content for an NWS real-time news item."""

from __future__ import annotations

import asyncio
import sys
import time
from asyncio import Queue
from collections.abc import Callable
from typing import Any

import requests

NEWS_DETAIL_URL = "https://openapi.ls-sec.co.kr:8080/stock/investinfo"
NEWS_DETAIL_REQUEST_INTERVAL = 1.0


def get_news_detail(
    access_token: str,
    news_number: str,
    *,
    timeout: float = 10.0,
) -> Any:
    """Fetch full news content using the NWS realkey as sNewsno."""
    if not access_token:
        raise ValueError("access_token must not be empty.")
    if not news_number:
        raise ValueError("news_number must not be empty.")

    response = requests.post(
        NEWS_DETAIL_URL,
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {access_token}",
            "tr_cd": "t3102",
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        json={"t3102InBlock": {"sNewsno": news_number}},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


async def process_news_queue(
    queue: Queue[str],
    access_token: str,
    on_result: Callable[[str, Any], None],
    *,
    request_interval: float = NEWS_DETAIL_REQUEST_INTERVAL,
) -> None:
    """Fetch queued news sequentially, respecting the API request interval."""
    next_request_at = 0.0
    while True:
        news_number = await queue.get()
        try:
            delay = next_request_at - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)

            next_request_at = time.monotonic() + request_interval
            details = await asyncio.to_thread(
                get_news_detail, access_token, news_number
            )
            on_result(news_number, details)
        except requests.RequestException as error:
            print(
                f"News detail request failed for {news_number}: {error}",
                file=sys.stderr,
                flush=True,
            )
        finally:
            queue.task_done()
