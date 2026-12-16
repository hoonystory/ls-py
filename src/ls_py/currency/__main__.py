"""Run the real-time USD spot information subscriber."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from ls_py.auth import Credentials, LoginClient
from ls_py.realtime.currency import get_usd_realtime


async def run() -> None:
    token = LoginClient(Credentials.from_env()).login()
    async for message in get_usd_realtime(token.access_token):
        try:
            payload: Any = json.loads(message)
        except json.JSONDecodeError:
            print(message, flush=True)
            continue
        print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
