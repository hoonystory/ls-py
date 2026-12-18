"""Command-line entry point for the index-futures master."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from ls_py.futureoption.market_data._cli import (
    create_market_data_client,
    master_repository,
    print_json,
)
from ls_py.futureoption.market_data.master import FutureOptionMasterService


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Fetch the LS index-futures master data."
    )
    parser.add_argument(
        "gubun",
        nargs="?",
        choices=("", "V", "S", "Q"),
        help="Index group: empty (KOSPI 200), V, S, or Q.",
    )
    args = parser.parse_args(argv)

    service = FutureOptionMasterService(create_market_data_client())
    with master_repository() as repository:
        rows = service.get_index_futures_master(args.gubun or "")
        repository.save_new_master_rows(rows)
        print_json(rows)


if __name__ == "__main__":
    main()
