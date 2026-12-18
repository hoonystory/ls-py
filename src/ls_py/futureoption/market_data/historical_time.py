"""Command-line entry point for historical daily/minute chart data."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from ls_py.futureoption.market_data._cli import (
    create_market_data_client,
    print_json,
)
from ls_py.futureoption.market_data.chart import HistoricalTimeDataService


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Fetch historical futures/options time data (t8427)."
    )
    parser.add_argument("--fo-gbn", required=True, choices=("F", "O"))
    parser.add_argument("--yyyy", required=True)
    parser.add_argument("--mm", required=True)
    parser.add_argument("--cp-gbn", required=True, choices=("2", "3"))
    parser.add_argument("--actprice", required=True, type=float)
    parser.add_argument("--focode", required=True)
    parser.add_argument("--dt-gbn", required=True, choices=("D", "M"))
    parser.add_argument(
        "--min-term",
        default="",
        help="Two-digit minute interval for minute bars; empty for daily bars.",
    )
    parser.add_argument("--date", default="", help="Next-page cursor date.")
    parser.add_argument("--time", default="", help="Next-page cursor time.")
    args = parser.parse_args(argv)

    result = HistoricalTimeDataService(
        create_market_data_client()
    ).get_historical_time_data(
        fo_gbn=args.fo_gbn,
        yyyy=args.yyyy,
        mm=args.mm,
        cp_gbn=args.cp_gbn,
        actprice=args.actprice,
        focode=args.focode,
        dt_gbn=args.dt_gbn,
        min_term=args.min_term,
        date=args.date,
        time=args.time,
    )
    print_json(result)


if __name__ == "__main__":
    main()
