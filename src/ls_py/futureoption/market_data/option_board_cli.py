"""Command-line entry point for the options board."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from ls_py.futureoption.market_data._cli import (
    create_market_data_client,
    print_json,
)
from ls_py.futureoption.market_data.option_board import OptionBoardService


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Fetch the LS options board (t2301)."
    )
    parser.add_argument(
        "--yyyymm",
        default="",
        help="Contract month (YYYYMM) or weekly code (for example W1); "
        "omit to use the API default.",
    )
    parser.add_argument(
        "--gubun",
        choices=("M", "G", "W"),
        default="",
        help="Contract type: M mini, G regular, W weekly; "
        "omit to use the API default.",
    )
    args = parser.parse_args(argv)

    result = OptionBoardService(
        create_market_data_client()
    ).get_option_board(yyyymm=args.yyyymm, gubun=args.gubun)
    print_json(result)


if __name__ == "__main__":
    main()
