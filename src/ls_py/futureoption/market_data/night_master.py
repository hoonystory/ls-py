"""Command-line entry point for the night futures/options master."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from ls_py.futureoption.market_data._cli import (
    create_market_data_client,
    master_repository,
    print_json,
)
from ls_py.futureoption.market_data.master import (
    FUTUREOPTION_GUBUNS,
    FutureOptionMasterService,
)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Fetch the LS night futures/options master data."
    )
    parser.add_argument(
        "gubun",
        nargs="?",
        help="Product group. Omit or use 'all' to fetch all supported groups.",
    )
    args = parser.parse_args(argv)
    if args.gubun not in (None, "all", *FUTUREOPTION_GUBUNS):
        parser.error(
            "gubun must be 'all' or one of " + ", ".join(FUTUREOPTION_GUBUNS)
        )

    client = create_market_data_client()
    service = FutureOptionMasterService(client)
    gubuns = (
        FUTUREOPTION_GUBUNS
        if args.gubun in (None, "all")
        else (args.gubun,)
    )
    with master_repository() as repository:
        for gubun in gubuns:
            rows = service.get_night_futureoption_master(gubun)
            repository.save_new_master_rows(rows)
            print_json(rows)


if __name__ == "__main__":
    main()
