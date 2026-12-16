"""Run the real-time news subscriber and print received news to stdout."""

from __future__ import annotations

import asyncio
import json
from asyncio import Queue
from functools import partial
from typing import Any

from ls_py.auth import Credentials, LoginClient
from ls_py.news.details import NewsPayload, process_news_queue
from ls_py.realtime.news import get_news
from ls_py.storage import MongoDB, MongoNewsRepository


def handle_news_detail(
    news_number: str,
    news_metadata: NewsPayload,
    content: str,
    repository: MongoNewsRepository,
) -> None:
    repository.save_news(news_number, news_metadata, content)
    print(f"News detail ({news_number}):", flush=True)
    print(content, flush=True)


async def main() -> None:
    credentials = Credentials.from_env()
    token = LoginClient(credentials).login()
    mongodb = MongoDB.from_env()
    repository = MongoNewsRepository.from_env(mongodb)
    queue: Queue[NewsPayload] = Queue()
    request_task = asyncio.create_task(
        process_news_queue(
            queue,
            token.access_token,
            partial(handle_news_detail, repository=repository),
        )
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
                await queue.put(payload)

        await queue.join()
    finally:
        request_task.cancel()
        try:
            await request_task
        except asyncio.CancelledError:
            pass
        await asyncio.to_thread(mongodb.close)


if __name__ == "__main__":
    asyncio.run(main())
