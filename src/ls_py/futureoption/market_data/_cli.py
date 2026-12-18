"""Shared command-line helpers for futures/options market-data services."""

from __future__ import annotations

import json
from contextlib import contextmanager
from collections.abc import Iterator
from typing import Any

from ls_py.auth import Credentials, LoginClient
from ls_py.futureoption.market_data.client import MarketDataClient
from ls_py.storage import MongoDB, MongoFutureOptionMasterRepository


def create_market_data_client() -> MarketDataClient:
    """Authenticate and create the shared market-data client."""
    token = LoginClient(Credentials.from_env()).login()
    return MarketDataClient(token.access_token)


def print_json(data: Any) -> None:
    """Print JSON data with Unicode preserved."""
    print(json.dumps(data, ensure_ascii=False, indent=2), flush=True)


@contextmanager
def master_repository() -> Iterator[MongoFutureOptionMasterRepository]:
    """Yield the master-data repository and close its MongoDB connection."""
    mongodb = MongoDB.from_env()
    try:
        yield MongoFutureOptionMasterRepository.from_mongodb(mongodb)
    finally:
        mongodb.close()
