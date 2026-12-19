"""Dispatch to the selected futures/options market-data command."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from ls_py.futureoption.market_data import (
    historical_time,
    index_futures,
    night_master,
    option_board_cli,
    option_master,
)

SERVICE_MODULES = {
    "night-master": night_master,
    "index-futures": index_futures,
    "option-master": option_master,
    "option-board": option_board_cli,
    "historical-time": historical_time,
}


def main(argv: Sequence[str] | None = None) -> None:
    raw_args = list(argv) if argv is not None else sys.argv[1:]
    service_is_explicit = any(
        argument == "--service" or argument.startswith("--service=")
        for argument in raw_args
    )
    parser = argparse.ArgumentParser(
        description="Fetch LS futures/options market data.",
        add_help=False,
    )
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument(
        "--service",
        choices=tuple(SERVICE_MODULES),
        default="night-master",
        help="Service to query (default: night-master).",
    )
    args, service_args = parser.parse_known_args(raw_args)
    if args.help:
        if service_is_explicit:
            SERVICE_MODULES[args.service].main(["--help"])
        else:
            parser.print_help()
        return
    SERVICE_MODULES[args.service].main(service_args)


if __name__ == "__main__":
    main()
