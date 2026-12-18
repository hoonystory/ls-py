"""Request the full content for an NWS real-time news item."""

from __future__ import annotations

import asyncio
import logging
import time
from asyncio import Queue
from collections.abc import Callable
from typing import Any

import requests
from pymongo.errors import PyMongoError

NewsPayload = dict[str, Any]
NEWS_DETAIL_URL = "https://openapi.ls-sec.co.kr:8080/stock/investinfo"
NEWS_DETAIL_TR_CODE = "t3102"
NEWS_DETAIL_REQUEST_INTERVAL = 1.0
logger = logging.getLogger(__name__)


class NewsDetailFormatError(ValueError):
    """Raised when the news detail response has no usable article body."""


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
            "tr_cd": NEWS_DETAIL_TR_CODE,
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        json={"t3102InBlock": {"sNewsno": news_number}},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def extract_news_content(response: Any) -> str:
    """Join the sBody chunks returned by t3102OutBlock1."""
    if not isinstance(response, dict):
        raise NewsDetailFormatError("News detail response must be a JSON object.")

    chunks = response.get("t3102OutBlock1")
    if not isinstance(chunks, list):
        raise NewsDetailFormatError(
            "News detail response is missing t3102OutBlock1."
        )

    parts = []
    for chunk in chunks:
        if not isinstance(chunk, dict) or not isinstance(chunk.get("sBody"), str):
            raise NewsDetailFormatError(
                "News detail response contains an invalid sBody chunk."
            )
        parts.append(chunk["sBody"])

    content = "".join(parts)
    return content.removeprefix("t3102OutBlock1").lstrip()


async def process_news_queue(
    queue: Queue[NewsPayload],
    access_token: str,
    on_result: Callable[[str, NewsPayload, str], None],
    *,
    request_interval: float = NEWS_DETAIL_REQUEST_INTERVAL,
) -> None:
    """Fetch queued news sequentially, respecting the API request interval."""
    next_request_at = 0.0
    while True:
        news_payload = await queue.get()
        body = news_payload.get("body")
        news_number = body.get("realkey") if isinstance(body, dict) else None
        try:
            if not isinstance(news_number, str) or not news_number:
                continue

            delay = next_request_at - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)

            next_request_at = time.monotonic() + request_interval
            details = await asyncio.to_thread(
                get_news_detail, access_token, news_number
            )
            try:
                content = extract_news_content(details)
            except NewsDetailFormatError as error:
                logger.error(
                    "News detail response invalid for %s: %s",
                    news_number,
                    error,
                )
                continue
            await asyncio.to_thread(
                on_result, news_number, body, content
            )
        except (requests.RequestException, PyMongoError) as error:
            logger.error(
                "News detail request failed for %s: %s",
                news_number,
                error,
            )
        finally:
            queue.task_done()
