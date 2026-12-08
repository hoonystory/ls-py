"""Credential configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Credentials:
    """LS OpenAPI app credentials; keep real values outside version control."""

    app_key: str
    secret_key: str

    @classmethod
    def from_env(cls) -> "Credentials":
        """Read credentials from APP_KEY and SECRET_KEY."""
        app_key = os.getenv("APP_KEY", "").strip()
        secret_key = os.getenv("SECRET_KEY", "").strip()
        if not app_key or not secret_key:
            raise ValueError(
                "Set both APP_KEY and SECRET_KEY environment variables."
            )
        return cls(app_key=app_key, secret_key=secret_key)
