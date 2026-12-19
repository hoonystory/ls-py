"""Shared command-line helpers for futures/options market-data services."""

from __future__ import annotations

from contextlib import contextmanager
from collections.abc import Iterator
from typing import Any

import pandas as pd

from ls_py.auth import Credentials, LoginClient
from ls_py.futureoption.market_data.client import MarketDataClient
from ls_py.storage import MongoDB, MongoFutureOptionMasterRepository


def create_market_data_client() -> MarketDataClient:
    """Authenticate and create the shared market-data client."""
    token = LoginClient(Credentials.from_env()).login()
    return MarketDataClient(token.access_token)


def print_json(data: Any) -> None:
    """Print arrays of records as pandas tables and retain non-array data."""
    if isinstance(data, list):
        _print_table(data)
        return

    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list):
                print(f"{key}:")
                _print_table(value)
            else:
                print(f"{key}: {value}")
        return

    print(data, flush=True)


def _print_table(rows: list[Any]) -> None:
    if not all(isinstance(row, dict) for row in rows):
        raise TypeError("Table output requires a list of dictionaries.")
    print(
        pd.DataFrame.from_records(rows).to_string(
            index=False,
            max_rows=len(rows),
            max_cols=None,
        ),
        flush=True,
    )


@contextmanager
def master_repository() -> Iterator[MongoFutureOptionMasterRepository]:
    """Yield the master-data repository and close its MongoDB connection."""
    mongodb = MongoDB.from_env()
    try:
        yield MongoFutureOptionMasterRepository.from_mongodb(mongodb)
    finally:
        mongodb.close()
