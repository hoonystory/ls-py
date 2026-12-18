"""Fetch and print all stock themes."""

from __future__ import annotations

import argparse
import json

from ls_py.auth import Credentials, LoginClient
from ls_py.stock.sector import SpecialThemeClient, ThemeClient, ThemeStockClient


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch themes from the LS stock-sector API."
    )
    query_type = parser.add_mutually_exclusive_group()
    query_type.add_argument(
        "--special-themes",
        action="store_true",
        help="Fetch special-theme rankings (t1533) instead of all themes.",
    )
    query_type.add_argument(
        "--theme-stocks",
        metavar="TMCODE",
        help="Fetch theme stock prices (t1537) for a four-digit theme code.",
    )
    parser.add_argument(
        "--gubun",
        choices=sorted(("1", "2", "3", "4", "5", "6", "7", "8")),
        default="1",
        help="Special-theme ranking type (default: 1).",
    )
    parser.add_argument(
        "--chgdate",
        type=int,
        default=0,
        help="Comparison date for special themes (default: 0).",
    )
    args = parser.parse_args()
    token = LoginClient(Credentials.from_env()).login()
    if args.theme_stocks is not None:
        themes = ThemeStockClient(token.access_token).get_theme_stocks(
            args.theme_stocks
        )
    elif args.special_themes:
        themes = SpecialThemeClient(token.access_token).get_special_themes(
            gubun=args.gubun,
            chgdate=args.chgdate,
        )
    else:
        themes = ThemeClient(token.access_token).get_all_themes()
    print(json.dumps(themes, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
