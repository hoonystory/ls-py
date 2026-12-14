"""Futures and options market-price master lookup services."""

from __future__ import annotations

from typing import Any

from ls_py.futureoption.market_price.client import (
    LSAPIError,
    MarketPriceClient,
)

FUTUREOPTION_GUBUNS = (
    "NFU",
    "NMF",
    "NQF",
    "NCF",
    "NOP",
    "NMO",
    "NQO",
    "NWO",
)
INDEX_FUTURES_GUBUNS = ("", "V", "S", "Q")


class FutureOptionMasterService:
    """Request futureoption master data through the shared market-price client."""

    def __init__(self, client: MarketPriceClient) -> None:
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
            tr_code="t8455",
            input_block="t8455InBlock",
            input_data={"gubun": gubun},
            output_block="t8455OutBlock",
            gubun=gubun,
        )

    def get_option_master(self) -> list[dict[str, Any]]:
        """Return t8433 option master rows."""
        return self._client.post_market_data(
            tr_code="t8433",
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
            tr_code="t8467",
            input_block="t8467InBlock",
            input_data={"gubun": gubun},
            output_block="t8467OutBlock",
            gubun=gubun,
        )
