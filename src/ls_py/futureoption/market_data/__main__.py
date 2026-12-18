"""Fetch, store, and print futures and options market-data master data."""

from __future__ import annotations

import argparse
import json

from ls_py.auth import Credentials, LoginClient
from ls_py.futureoption.market_data.client import MarketDataClient
from ls_py.futureoption.market_data.chart import HistoricalTimeDataService
from ls_py.futureoption.market_data.master import (
    FUTUREOPTION_GUBUNS,
    FutureOptionMasterService,
)
from ls_py.storage import MongoDB, MongoFutureOptionMasterRepository


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch LS futures and options market-data master data."
    )
    parser.add_argument(
        "--service",
        choices=(
            "night-master",
            "index-futures",
            "option-master",
            "historical-time",
        ),
        default="night-master",
        help="Market-data service to query (default: night-master).",
    )
    parser.add_argument(
        "gubun",
        nargs="?",
        help="Product group. Omit for all night groups or KOSPI 200 index futures.",
    )
    parser.add_argument("--fo-gbn", choices=("F", "O"), help="Futures or options.")
    parser.add_argument("--yyyy", help="Four-digit contract year.")
    parser.add_argument("--mm", help="Two-digit contract month.")
    parser.add_argument(
        "--cp-gbn",
        choices=("2", "3"),
        help="Option type: 2 for call, 3 for put.",
    )
    parser.add_argument("--actprice", type=float, help="Option strike price.")
    parser.add_argument("--focode", help="Eight-character futures/options code.")
    parser.add_argument(
        "--dt-gbn",
        choices=("D", "M"),
        help="Data interval: D for daily, M for minute.",
    )
    parser.add_argument(
        "--min-term",
        default="",
        help="Two-digit minute interval for dt-gbn M; empty for D.",
    )
    parser.add_argument("--date", default="", help="Next-page cursor date.")
    parser.add_argument("--time", default="", help="Next-page cursor time.")
    args = parser.parse_args()

    if args.service == "historical-time":
        if args.gubun is not None:
            parser.error("historical-time does not accept a positional gubun.")
        required = {
            "--fo-gbn": args.fo_gbn,
            "--yyyy": args.yyyy,
            "--mm": args.mm,
            "--cp-gbn": args.cp_gbn,
            "--actprice": args.actprice,
            "--focode": args.focode,
            "--dt-gbn": args.dt_gbn,
        }
        missing = [option for option, value in required.items() if value is None]
        if missing:
            parser.error("historical-time requires " + ", ".join(missing) + ".")
    elif any(
        value is not None
        for value in (
            args.fo_gbn,
            args.yyyy,
            args.mm,
            args.cp_gbn,
            args.actprice,
            args.focode,
            args.dt_gbn,
        )
    ) or args.min_term or args.date or args.time:
        parser.error("historical-time options require --service historical-time.")

    token = LoginClient(Credentials.from_env()).login()
    market_data_client = MarketDataClient(token.access_token)
    service = FutureOptionMasterService(market_data_client)
    if args.service == "historical-time":
        rows = HistoricalTimeDataService(
            market_data_client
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
        print(json.dumps(rows, ensure_ascii=False, indent=2), flush=True)
        return

    mongodb = MongoDB.from_env()

    try:
        repository = MongoFutureOptionMasterRepository.from_mongodb(mongodb)
        if args.service == "option-master":
            if args.gubun is not None:
                parser.error("option-master does not accept a gubun.")
            rows = service.get_option_master()
            repository.save_new_master_rows(rows)
            print(json.dumps(rows, ensure_ascii=False, indent=2), flush=True)
            return

        if args.service == "index-futures":
            if args.gubun not in (None, "", "V", "S", "Q"):
                parser.error("index-futures gubun must be empty, V, S, or Q.")
            rows = service.get_index_futures_master(args.gubun or "")
            repository.save_new_master_rows(rows)
            print(json.dumps(rows, ensure_ascii=False, indent=2), flush=True)
            return

        if args.gubun not in (None, "all", *FUTUREOPTION_GUBUNS):
            parser.error(
                "night-master gubun must be 'all' or one of "
                + ", ".join(FUTUREOPTION_GUBUNS)
            )
        gubuns = (
            FUTUREOPTION_GUBUNS
            if args.gubun in (None, "all")
            else (args.gubun,)
        )
        for gubun in gubuns:
            rows = service.get_night_futureoption_master(gubun)
            repository.save_new_master_rows(rows)
            print(json.dumps(rows, ensure_ascii=False, indent=2), flush=True)
    finally:
        mongodb.close()


if __name__ == "__main__":
    main()
