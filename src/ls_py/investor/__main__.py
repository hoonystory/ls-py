"""Run the time-based investor trading trend subscriber."""

from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any

from ls_py.auth import Credentials, LoginClient
from ls_py.realtime.investor import INVESTOR_TREND_KEYS, get_investor_trends


async def run(tr_key: str) -> None:
    token = LoginClient(Credentials.from_env()).login()
    async for message in get_investor_trends(token.access_token, tr_key):
        try:
            payload: Any = json.loads(message)
        except json.JSONDecodeError:
            print(message, flush=True)
            continue
        print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Subscribe to LS time-based investor trading trends."
    )
    parser.add_argument(
        "tr_key",
        nargs="?",
        choices=INVESTOR_TREND_KEYS,
        default="001",
        help="Optional product code; omit to send an empty tr_key.",
    )
    args = parser.parse_args()
    asyncio.run(run(args.tr_key))


if __name__ == "__main__":
    main()
