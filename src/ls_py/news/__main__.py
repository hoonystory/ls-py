"""Run the real-time news subscriber and print received news to stdout."""

from __future__ import annotations

import asyncio
import json
from asyncio import Queue
from typing import Any

from ls_py.auth import Credentials, LoginClient
from ls_py.news.details import process_news_queue
from ls_py.news.realtime import get_news


def print_news_detail(news_number: str, details: Any) -> None:
    print(f"News detail ({news_number}):", flush=True)
    print(json.dumps(details, ensure_ascii=False, indent=2), flush=True)


async def main() -> None:
    credentials = Credentials.from_env()
    token = LoginClient(credentials).login()
    queue: Queue[str] = Queue()
    request_task = asyncio.create_task(
        process_news_queue(queue, token.access_token, print_news_detail)
    )

    try:
        async for message in get_news(token.access_token):
            try:
                payload: Any = json.loads(message)
            except json.JSONDecodeError:
                print(message, flush=True)
                continue

            if not isinstance(payload, dict):
                continue
            body = payload.get("body")
            if not isinstance(body, dict):
                continue

            print("Realtime news:", flush=True)
            print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
            news_number = body.get("realkey")
            if isinstance(news_number, str) and news_number:
                await queue.put(news_number)

        await queue.join()
    finally:
        request_task.cancel()
        try:
            await request_task
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    asyncio.run(main())
