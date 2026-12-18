"""Historical time-based futures and options chart data."""

from __future__ import annotations

import math
from typing import Any

from ls_py.futureoption.market_data.client import LSAPIError, MarketDataClient

HISTORICAL_TIME_DATA_TR_CODE = "t8427"
HISTORICAL_TIME_DATA_REQUEST_INTERVAL = 1.0


class HistoricalTimeDataService:
    """Request historical daily or minute bars for a futures/options code."""

    def __init__(self, client: MarketDataClient) -> None:
        self._client = client

    def get_historical_time_data(
        self,
        *,
        fo_gbn: str,
        yyyy: str,
        mm: str,
        cp_gbn: str,
        actprice: int | float,
        focode: str,
        dt_gbn: str,
        min_term: str,
        date: str = "",
        time: str = "",
    ) -> dict[str, Any]:
        """Return one page of bars and the cursor for a subsequent request."""
        self._validate_parameters(
            fo_gbn=fo_gbn,
            yyyy=yyyy,
            mm=mm,
            cp_gbn=cp_gbn,
            actprice=actprice,
            focode=focode,
            dt_gbn=dt_gbn,
            min_term=min_term,
            date=date,
            time=time,
        )
        response = self._client.post_market_data_response(
            tr_code=HISTORICAL_TIME_DATA_TR_CODE,
            input_block="t8427InBlock",
            input_data={
                "fo_gbn": fo_gbn,
                "yyyy": yyyy,
                "mm": mm,
                "cp_gbn": cp_gbn,
                "actprice": actprice,
                "focode": focode,
                "dt_gbn": dt_gbn,
                "min_term": min_term,
                "date": date,
                "time": time,
            },
            gubun=focode,
            minimum_interval=HISTORICAL_TIME_DATA_REQUEST_INTERVAL,
        )

        cursor = response.get("t8427OutBlock")
        if not isinstance(cursor, dict):
            raise LSAPIError(
                "Successful t8427 response did not contain a valid "
                "t8427OutBlock object."
            )
        if not isinstance(cursor.get("date"), str) or not isinstance(
            cursor.get("time"), str
        ):
            raise LSAPIError(
                "Successful t8427 response did not contain string date/time "
                "cursor values in t8427OutBlock."
            )

        rows = response.get("t8427OutBlock1")
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) for row in rows
        ):
            raise LSAPIError(
                "Successful t8427 response did not contain a valid "
                "t8427OutBlock1 array."
            )
        return {
            "t8427OutBlock": cursor,
            "t8427OutBlock1": rows,
        }

    @staticmethod
    def _validate_parameters(
        *,
        fo_gbn: str,
        yyyy: str,
        mm: str,
        cp_gbn: str,
        actprice: int | float,
        focode: str,
        dt_gbn: str,
        min_term: str,
        date: str,
        time: str,
    ) -> None:
        if fo_gbn not in ("F", "O"):
            raise ValueError("fo_gbn must be 'F' (futures) or 'O' (options).")
        if not isinstance(yyyy, str) or len(yyyy) != 4 or not yyyy.isdigit():
            raise ValueError("yyyy must be a four-digit year string.")
        if (
            not isinstance(mm, str)
            or len(mm) != 2
            or not mm.isdigit()
            or not 1 <= int(mm) <= 12
        ):
            raise ValueError("mm must be a month string from '01' through '12'.")
        if cp_gbn not in ("2", "3"):
            raise ValueError("cp_gbn must be '2' (call) or '3' (put).")
        if (
            isinstance(actprice, bool)
            or not isinstance(actprice, (int, float))
            or (
                isinstance(actprice, float)
                and not math.isfinite(actprice)
            )
            or actprice < 0
        ):
            raise ValueError("actprice must be a non-negative number.")
        if not isinstance(focode, str) or len(focode) != 8:
            raise ValueError("focode must be an eight-character string.")
        if dt_gbn not in ("D", "M"):
            raise ValueError("dt_gbn must be 'D' (daily) or 'M' (minute).")
        if not isinstance(min_term, str):
            raise ValueError("min_term must be a string.")
        if dt_gbn == "D" and min_term != "":
            raise ValueError("min_term must be empty for daily data.")
        if dt_gbn == "M" and (
            len(min_term) != 2 or not min_term.isdigit()
        ):
            raise ValueError(
                "min_term must be a two-digit minute interval for minute data."
            )
        if not isinstance(date, str) or (
            date and (len(date) != 8 or not date.isdigit())
        ):
            raise ValueError("date must be empty or an eight-digit date.")
        if not isinstance(time, str) or (
            time and (len(time) != 6 or not time.isdigit())
        ):
            raise ValueError("time must be empty or a six-digit time.")
