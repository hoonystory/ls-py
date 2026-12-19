"""Option-board data service."""

from __future__ import annotations

from typing import Any

from ls_py.futureoption.market_data.client import LSAPIError, MarketDataClient

OPTION_BOARD_TR_CODE = "t2301"
OPTION_BOARD_REQUEST_INTERVAL = 0.5


class OptionBoardService:
    """Fetch option-board summary and call/put quote rows."""

    def __init__(self, client: MarketDataClient) -> None:
        self._client = client

    def get_option_board(self, *, yyyymm: str, gubun: str) -> dict[str, Any]:
        """Return the summary, call options, and put options for a contract."""
        self._validate_parameters(yyyymm=yyyymm, gubun=gubun)
        response = self._client.post_market_data_response(
            tr_code=OPTION_BOARD_TR_CODE,
            input_block="t2301InBlock",
            input_data={"yyyymm": yyyymm, "gubun": gubun},
            gubun=gubun,
            minimum_interval=OPTION_BOARD_REQUEST_INTERVAL,
        )

        summary = response.get("t2301OutBlock")
        if not isinstance(summary, dict):
            raise LSAPIError(
                "Successful t2301 response did not contain a valid "
                "t2301OutBlock object."
            )

        call_rows = response.get("t2301OutBlock1")
        if not isinstance(call_rows, list) or not all(
            isinstance(row, dict) for row in call_rows
        ):
            raise LSAPIError(
                "Successful t2301 response did not contain a valid "
                "t2301OutBlock1 array."
            )

        put_rows = response.get("t2301OutBlock2")
        if not isinstance(put_rows, list) or not all(
            isinstance(row, dict) for row in put_rows
        ):
            raise LSAPIError(
                "Successful t2301 response did not contain a valid "
                "t2301OutBlock2 array."
            )

        return {
            "t2301OutBlock": summary,
            "t2301OutBlock1": call_rows,
            "t2301OutBlock2": put_rows,
        }

    @staticmethod
    def _validate_parameters(*, yyyymm: str, gubun: str) -> None:
        if yyyymm == "" and gubun == "":
            return
        if yyyymm == "" or gubun == "":
            raise ValueError(
                "yyyymm and gubun must either both be empty for the API "
                "default or both specify a contract."
            )
        if not isinstance(gubun, str) or gubun not in ("M", "G", "W"):
            raise ValueError("gubun must be 'M' (mini), 'G' (regular), or 'W' (weekly).")
        if not isinstance(yyyymm, str):
            raise ValueError("yyyymm must be a month code string.")
        if gubun == "W":
            if (
                len(yyyymm) != 2
                or yyyymm[0] != "W"
                # or not yyyymm[1].isdigit()
                or yyyymm[1] == "0"
            ):
                raise ValueError("Weekly yyyymm must be a code such as 'W1'.")
        elif (
            len(yyyymm) != 6
            or not yyyymm.isdigit()
            or not 1 <= int(yyyymm[4:]) <= 12
        ):
            raise ValueError(
                "Monthly yyyymm must be a valid YYYYMM month such as '202604'."
            )
