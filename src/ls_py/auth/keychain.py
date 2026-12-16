"""Secure storage for OAuth access tokens using the operating-system keychain."""

from __future__ import annotations

import json
import math
import time
from typing import Any

import keyring

KEYCHAIN_SERVICE = "ls-py"
KEYCHAIN_ACCOUNT = "oauth-access-token"


class KeychainTokenStore:
    """Save and retrieve an access token through the system keyring.

    On macOS, ``keyring`` uses the macOS Keychain backend. The token is stored
    with its expiration time when the OAuth response includes ``expires_in``.
    """

    def __init__(
        self,
        *,
        service: str = KEYCHAIN_SERVICE,
        account: str = KEYCHAIN_ACCOUNT,
    ) -> None:
        if not service:
            raise ValueError("service must not be empty.")
        if not account:
            raise ValueError("account must not be empty.")
        self._service = service
        self._account = account

    def save_access_token(
        self, access_token: str, expires_in: int | None = None
    ) -> None:
        """Store an access token, optionally expiring it after ``expires_in``."""
        if not access_token:
            raise ValueError("access_token must not be empty.")
        if expires_in is not None and expires_in <= 0:
            raise ValueError("expires_in must be positive.")

        payload: dict[str, Any] = {"access_token": access_token}
        if expires_in is not None:
            payload["expires_at"] = time.time() + expires_in
        keyring.set_password(
            self._service,
            self._account,
            json.dumps(payload),
        )

    def get_access_token(self) -> str | None:
        """Return the stored token, or ``None`` if absent or expired."""
        stored_value = keyring.get_password(self._service, self._account)
        if stored_value is None:
            return None

        try:
            payload: Any = json.loads(stored_value)
        except json.JSONDecodeError as error:
            raise ValueError("Stored Keychain token data is invalid.") from error

        if not isinstance(payload, dict):
            raise ValueError("Stored Keychain token data must be an object.")
        access_token = payload.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise ValueError("Stored Keychain data has no valid access token.")

        expires_at = payload.get("expires_at")
        if expires_at is not None:
            if (
                isinstance(expires_at, bool)
                or not isinstance(expires_at, (int, float))
                or not math.isfinite(expires_at)
            ):
                raise ValueError("Stored Keychain token expiry is invalid.")
            if expires_at <= time.time():
                self.delete_access_token()
                return None
        return access_token

    def delete_access_token(self) -> None:
        """Delete the stored access token; do nothing if none is present."""
        if keyring.get_password(self._service, self._account) is None:
            return
        keyring.delete_password(self._service, self._account)
