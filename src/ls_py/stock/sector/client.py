"""Client for the LS all-themes (t8425) service."""

from __future__ import annotations

from typing import Any

import requests

THEME_URL = "https://openapi.ls-sec.co.kr:8080/stock/sector"
THEME_TR_CODE = "t8425"


class ThemeAPIError(RuntimeError):
    """Raised when the all-themes API returns an unsuccessful response."""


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
