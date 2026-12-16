"""Run a real-time US market index subscriber."""

from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any

from ls_py.auth import Credentials, LoginClient
from ls_py.indices.us_realtime import US_INDEX_KEYS, get_us_index_realtime


async def run(tr_key: str) -> None:
    token = LoginClient(Credentials.from_env()).login()
    async for message in get_us_index_realtime(token.access_token, tr_key):
        try:
            payload: Any = json.loads(message)
        except json.JSONDecodeError:
            print(message, flush=True)
            continue
        print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Subscribe to a real-time LS US market index."
    )
    parser.add_argument(
        "tr_key",
        choices=US_INDEX_KEYS,
        help="Index key: DJI@DJI, NAS@IXIC, SPI@SPX, or USI@SOXX.",
    )
    args = parser.parse_args()
    asyncio.run(run(args.tr_key))


if __name__ == "__main__":
    main()
