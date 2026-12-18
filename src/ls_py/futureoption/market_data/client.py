"""Shared LS OpenAPI client for futures and options market-data requests."""

from __future__ import annotations

import threading
import time
from typing import Any

import requests

MARKET_DATA_URL = "https://openapi.ls-sec.co.kr:8080/futureoption/market-data"
REQUEST_INTERVAL_SECONDS = 0.5


class LSAPIError(RuntimeError):
    """Raised when LS OpenAPI reports an unsuccessful transaction."""


class MarketDataClient:
    """Share authentication, request pacing, and response handling."""

    def __init__(
        self,
        access_token: str,
        *,
        timeout: float = 10.0,
        request_interval: float = REQUEST_INTERVAL_SECONDS,
    ) -> None:
        if not access_token:
            raise ValueError("access_token must not be empty.")
        if timeout <= 0:
            raise ValueError("timeout must be positive.")
        if request_interval < REQUEST_INTERVAL_SECONDS:
            raise ValueError(
                "request_interval must be at least 0.5 seconds "
                "to respect the API rate limit."
            )

        self._access_token = access_token
        self._timeout = timeout
        self._request_interval = request_interval
        self._request_lock = threading.Lock()
        self._last_request_at: float | None = None

    def post_market_data(
        self,
        *,
        tr_code: str,
        input_block: str,
        input_data: dict[str, Any],
        output_block: str,
        gubun: str,
        minimum_interval: float = REQUEST_INTERVAL_SECONDS,
    ) -> list[dict[str, Any]]:
        """Post a market-data transaction and return its output block."""
        payload = self.post_market_data_response(
            tr_code=tr_code,
            input_block=input_block,
            input_data=input_data,
            gubun=gubun,
            minimum_interval=minimum_interval,
        )

        output = payload.get(output_block)
        if not isinstance(output, list) or not all(
            isinstance(row, dict) for row in output
        ):
            raise LSAPIError(
                f"Successful {tr_code} response for gubun {gubun!r} "
                f"did not contain a valid {output_block} array."
            )
        return output

    def post_market_data_response(
        self,
        *,
        tr_code: str,
        input_block: str,
        input_data: dict[str, Any],
        gubun: str,
        minimum_interval: float = REQUEST_INTERVAL_SECONDS,
    ) -> dict[str, Any]:
        """Post a market-data transaction and return its full response."""
        if minimum_interval < REQUEST_INTERVAL_SECONDS:
            raise ValueError(
                "minimum_interval must be at least 0.5 seconds."
            )
        request_interval = max(self._request_interval, minimum_interval)
        with self._request_lock:
            if self._last_request_at is not None:
                delay = (
                    self._last_request_at
                    + request_interval
                    - time.monotonic()
                )
                if delay > 0:
                    time.sleep(delay)

            self._last_request_at = time.monotonic()
            response = requests.post(
                MARKET_DATA_URL,
                headers={
                    "content-type": "application/json; charset=utf-8",
                    "authorization": f"Bearer {self._access_token}",
                    "tr_cd": tr_code,
                    "tr_cont": "N",
                    "tr_cont_key": "",
                    "mac_address": "",
                },
                json={input_block: input_data},
                timeout=self._timeout,
            )

        response.raise_for_status()
        payload: Any = response.json()
        if not isinstance(payload, dict):
            raise LSAPIError(f"{tr_code} response must be a JSON object.")

        response_code = payload.get("rsp_cd")
        if response_code != "00000":
            response_message = payload.get("rsp_msg", "Unknown API error")
            raise LSAPIError(
                f"{tr_code} request failed for gubun {gubun!r}: "
                f"{response_code!r} - {response_message}"
            )

        return payload
