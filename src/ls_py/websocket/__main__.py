"""Clear LS OpenAPI WebSocket sessions."""

from __future__ import annotations

import argparse
import json

from ls_py.auth import Credentials, LoginClient
from ls_py.websocket.session import clear_websocket_session


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clear LS OpenAPI WebSocket sessions."
    )
    parser.parse_args()

    token = LoginClient(Credentials.from_env()).login()
    result = clear_websocket_session(token.access_token)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
