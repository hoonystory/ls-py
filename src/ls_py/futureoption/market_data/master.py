"""Futures and options market-data master lookup services."""

from __future__ import annotations

from typing import Any

from ls_py.futureoption.market_data.client import (
    LSAPIError,
    MarketDataClient,
)

NIGHT_FUTUREOPTION_TR_CODE = "t8455"
OPTION_MASTER_TR_CODE = "t8433"
INDEX_FUTURES_MASTER_TR_CODE = "t8467"

FUTUREOPTION_GUBUNS = (
    "NFU",  # KOSPI 200 night futures
    # "NMF",  # Mini night futures
    # "NQF",  # KOSDAQ 150 night futures
    # "NCF",  # Commodity night futures
    "NOP",  # KOSPI 200 night options
    # "NMO",  # Mini night options
    # "NQO",  # KOSDAQ 150 night options
    "NWO",  # Weekly night options
)
INDEX_FUTURES_GUBUNS = (
    "",  # KOSPI 200 index futures (default)
    "V",  # Volatility index futures
    "S",  # Sector index futures
    "Q",  # KOSDAQ 150 index futures
)


class FutureOptionMasterService:
    """Request futureoption master data through the shared market-data client."""

    def __init__(self, client: MarketDataClient) -> None:
        self._client = client

    def get_night_futureoption_master(
        self, gubun: str
    ) -> list[dict[str, Any]]:
        """Return t8455 master rows for one night futures/options product."""
        if gubun not in FUTUREOPTION_GUBUNS:
            raise ValueError(
                f"Unsupported gubun {gubun!r}; expected one of "
                f"{', '.join(FUTUREOPTION_GUBUNS)}."
            )

        return self._client.post_market_data(
            tr_code=NIGHT_FUTUREOPTION_TR_CODE,
            input_block="t8455InBlock",
            input_data={"gubun": gubun},
            output_block="t8455OutBlock",
            gubun=gubun,
        )

    def get_option_master(self) -> list[dict[str, Any]]:
        """Return t8433 option master rows."""
        return self._client.post_market_data(
            tr_code=OPTION_MASTER_TR_CODE,
            input_block="t8433InBlock",
            input_data={"dummy": ""},
            output_block="t8433OutBlock",
            gubun="option master",
        )

    def get_index_futures_master(
        self, gubun: str = ""
    ) -> list[dict[str, Any]]:
        """Return t8467 index-futures master rows for the selected group."""
        if gubun not in INDEX_FUTURES_GUBUNS:
            raise ValueError(
                f"Unsupported index futures gubun {gubun!r}; expected one of "
                "empty string (KOSPI 200), V, S, or Q."
            )

        return self._client.post_market_data(
            tr_code=INDEX_FUTURES_MASTER_TR_CODE,
            input_block="t8467InBlock",
            input_data={"gubun": gubun},
            output_block="t8467OutBlock",
            gubun=gubun,
        )
