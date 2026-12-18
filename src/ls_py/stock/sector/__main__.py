"""Fetch and print all stock themes."""

from __future__ import annotations

import argparse
import json

from ls_py.auth import Credentials, LoginClient
from ls_py.stock.sector import ThemeClient


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch the LS stock-sector theme list (t8425)."
    )
    parser.parse_args()
    token = LoginClient(Credentials.from_env()).login()
    themes = ThemeClient(token.access_token).get_all_themes()
    print(json.dumps(themes, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
