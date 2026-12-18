"""Client for the LS all-themes (t8425) service."""

from __future__ import annotations

import threading
import time
from typing import Any

import requests

THEME_URL = "https://openapi.ls-sec.co.kr:8080/stock/sector"
THEME_TR_CODE = "t8425"
SPECIAL_THEME_TR_CODE = "t1533"
SPECIAL_THEME_REQUEST_INTERVAL = 1.0
SPECIAL_THEME_GROUPS = frozenset(str(group) for group in range(1, 9))
THEME_STOCK_TR_CODE = "t1537"
THEME_STOCK_REQUEST_INTERVAL = 1.0


class ThemeAPIError(RuntimeError):
    """Raised when a stock-sector API request fails or has an invalid response."""


class ThemeClient:
    """Fetch all stock themes from the LS OpenAPI."""

    def __init__(self, access_token: str, *, timeout: float = 10.0) -> None:
        if not access_token:
            raise ValueError("access_token must not be empty.")
        if timeout <= 0:
            raise ValueError("timeout must be positive.")
        self._access_token = access_token
        self._timeout = timeout

    def get_all_themes(self) -> list[dict[str, Any]]:
        """Return the successful response's ``t8425OutBlock`` rows."""
        response = requests.post(
            THEME_URL,
            headers={
                "content-type": "application/json; charset=utf-8",
                "authorization": f"Bearer {self._access_token}",
                "tr_cd": THEME_TR_CODE,
                "tr_cont": "N",
                "tr_cont_key": "",
                "mac_address": "",
            },
            json={"t8425InBlock": {"dummy": ""}},
            timeout=self._timeout,
        )
        response.raise_for_status()
        payload: Any = response.json()
        if not isinstance(payload, dict):
            raise ThemeAPIError("t8425 response must be a JSON object.")

        response_code = payload.get("rsp_cd")
        if response_code != "00000":
            response_message = payload.get("rsp_msg", "Unknown API error")
            raise ThemeAPIError(
                f"t8425 request failed: {response_code!r} - "
                f"{response_message}"
            )

        rows = payload.get("t8425OutBlock")
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) for row in rows
        ):
            raise ThemeAPIError(
                "Successful t8425 response did not contain a valid "
                "t8425OutBlock array."
            )
        return rows


class SpecialThemeClient:
    """Fetch special-theme rankings from the LS OpenAPI."""

    def __init__(self, access_token: str, *, timeout: float = 10.0) -> None:
        if not access_token:
            raise ValueError("access_token must not be empty.")
        if timeout <= 0:
            raise ValueError("timeout must be positive.")
        self._access_token = access_token
        self._timeout = timeout
        self._request_lock = threading.Lock()
        self._last_request_at: float | None = None

    def get_special_themes(
        self, gubun: str = "1", chgdate: int = 0
    ) -> list[dict[str, Any]]:
        """Return the ``t1533OutBlock1`` rows for the selected ranking."""
        if not isinstance(gubun, str) or gubun not in SPECIAL_THEME_GROUPS:
            raise ValueError("gubun must be a string from '1' through '8'.")
        if type(chgdate) is not int or chgdate < 0:
            raise ValueError("chgdate must be a non-negative integer.")

        with self._request_lock:
            if self._last_request_at is not None:
                delay = (
                    self._last_request_at
                    + SPECIAL_THEME_REQUEST_INTERVAL
                    - time.monotonic()
                )
                if delay > 0:
                    time.sleep(delay)

            self._last_request_at = time.monotonic()
            response = requests.post(
                THEME_URL,
                headers={
                    "content-type": "application/json; charset=utf-8",
                    "authorization": f"Bearer {self._access_token}",
                    "tr_cd": SPECIAL_THEME_TR_CODE,
                    "tr_cont": "N",
                    "tr_cont_key": "",
                    "mac_address": "",
                },
                json={
                    "t1533InBlock": {
                        "gubun": gubun,
                        "chgdate": chgdate,
                    }
                },
                timeout=self._timeout,
            )

        response.raise_for_status()
        payload: Any = response.json()
        if not isinstance(payload, dict):
            raise ThemeAPIError("t1533 response must be a JSON object.")

        response_code = payload.get("rsp_cd")
        if response_code != "00000":
            response_message = payload.get("rsp_msg", "Unknown API error")
            raise ThemeAPIError(
                f"t1533 request failed: {response_code!r} - "
                f"{response_message}"
            )

        rows = payload.get("t1533OutBlock1")
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) for row in rows
        ):
            raise ThemeAPIError(
                "Successful t1533 response did not contain a valid "
                "t1533OutBlock1 array."
            )
        return rows


class ThemeStockClient:
    """Fetch stock prices for a stock theme from the LS OpenAPI."""

    def __init__(self, access_token: str, *, timeout: float = 10.0) -> None:
        if not access_token:
            raise ValueError("access_token must not be empty.")
        if timeout <= 0:
            raise ValueError("timeout must be positive.")
        self._access_token = access_token
        self._timeout = timeout
        self._request_lock = threading.Lock()
        self._last_request_at: float | None = None

    def get_theme_stocks(self, tmcode: str) -> dict[str, Any]:
        """Return the theme summary and its ``t1537OutBlock1`` stock rows."""
        if not isinstance(tmcode, str) or len(tmcode) != 4 or not tmcode.isdigit():
            raise ValueError("tmcode must be a four-digit string.")

        with self._request_lock:
            if self._last_request_at is not None:
                delay = (
                    self._last_request_at
                    + THEME_STOCK_REQUEST_INTERVAL
                    - time.monotonic()
                )
                if delay > 0:
                    time.sleep(delay)

            self._last_request_at = time.monotonic()
            response = requests.post(
                THEME_URL,
                headers={
                    "content-type": "application/json; charset=utf-8",
                    "authorization": f"Bearer {self._access_token}",
                    "tr_cd": THEME_STOCK_TR_CODE,
                    "tr_cont": "N",
                    "tr_cont_key": "",
                    "mac_address": "",
                },
                json={"t1537InBlock": {"tmcode": tmcode}},
                timeout=self._timeout,
            )

        response.raise_for_status()
        payload: Any = response.json()
        if not isinstance(payload, dict):
            raise ThemeAPIError("t1537 response must be a JSON object.")

        response_code = payload.get("rsp_cd")
        if response_code != "00000":
            response_message = payload.get("rsp_msg", "Unknown API error")
            raise ThemeAPIError(
                f"t1537 request failed for tmcode {tmcode!r}: "
                f"{response_code!r} - {response_message}"
            )

        summary = payload.get("t1537OutBlock")
        if not isinstance(summary, dict):
            raise ThemeAPIError(
                "Successful t1537 response did not contain a valid "
                "t1537OutBlock object."
            )

        rows = payload.get("t1537OutBlock1")
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) for row in rows
        ):
            raise ThemeAPIError(
                "Successful t1537 response did not contain a valid "
                "t1537OutBlock1 array."
            )
        return {"summary": summary, "stocks": rows}
