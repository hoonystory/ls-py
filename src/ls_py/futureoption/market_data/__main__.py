"""Fetch, store, and print futures and options market-data master data."""

from __future__ import annotations

import argparse
import json

from ls_py.auth import Credentials, LoginClient
from ls_py.futureoption.market_data.client import MarketDataClient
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
        choices=("night-master", "index-futures", "option-master"),
        default="night-master",
        help="Master service to query (default: night-master).",
    )
    parser.add_argument(
        "gubun",
        nargs="?",
        help="Product group. Omit for all night groups or KOSPI 200 index futures.",
    )
    args = parser.parse_args()

    token = LoginClient(Credentials.from_env()).login()
    service = FutureOptionMasterService(MarketDataClient(token.access_token))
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
