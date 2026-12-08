"""OAuth2 client-credentials login for LS OpenAPI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from ls_py.auth.credentials import Credentials

TOKEN_URL = "https://openapi.ebestsec.co.kr:8080/oauth2/token"


@dataclass(frozen=True)
class Token:
    """OAuth token response. Do not log or publish access_token."""

    access_token: str
    expires_in: int | None = None


class LoginClient:
    """Request an OAuth access token using app credentials."""

    def __init__(self, credentials: Credentials, *, timeout: float = 10.0) -> None:
        self._credentials = credentials
        self._timeout = timeout

    def login(self) -> Token:
        response = requests.post(
            TOKEN_URL,
            data={
                "appkey": self._credentials.app_key,
                "appsecretkey": self._credentials.secret_key,
                "grant_type": "client_credentials",
                "scope": "oob",
            },
            headers={"content-type": "application/x-www-form-urlencoded"},
            timeout=self._timeout,
        )
        response.raise_for_status()
        payload: Any = response.json()
        access_token = payload.get("access_token") if isinstance(payload, dict) else None
        if not isinstance(access_token, str) or not access_token:
            raise ValueError("Token response did not contain a valid access_token.")

        expires_in = payload.get("expires_in")
        return Token(
            access_token=access_token,
            expires_in=expires_in if isinstance(expires_in, int) else None,
        )
