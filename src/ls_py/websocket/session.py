"""Explicitly clear LS OpenAPI WebSocket sessions."""

from __future__ import annotations

from typing import Any

import requests

WEBSOCKET_SESSION_CLEAR_URL = (
    "https://openapi.ls-sec.co.kr:8080/websocket/session/clear"
)
WEBSOCKET_SESSION_CLEAR_TR_CODE = "session/clear"


def clear_websocket_session(
    access_token: str,
    *,
    timeout: float = 10.0,
) -> Any:
    """Clear WebSocket sessions associated with the authenticated account.

    This operation can disconnect active WebSocket clients. Call it explicitly,
    not automatically as part of reconnect handling.
    """
    if not access_token:
        raise ValueError("access_token must not be empty.")
    if timeout <= 0:
        raise ValueError("timeout must be positive.")

    response = requests.post(
        WEBSOCKET_SESSION_CLEAR_URL,
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {access_token}",
            "tr_cd": WEBSOCKET_SESSION_CLEAR_TR_CODE,
            "tr_cont": "N",
        },
        json={},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()
