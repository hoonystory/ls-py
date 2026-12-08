"""Tests for environment-based credentials."""

import pytest

from ls_py.auth.credentials import Credentials


def test_credentials_load_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LS_APP_KEY", "test-app-key")
    monkeypatch.setenv("LS_SECRET_KEY", "test-secret-key")

    assert Credentials.from_env() == Credentials("test-app-key", "test-secret-key")


def test_credentials_require_both_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LS_APP_KEY", raising=False)
    monkeypatch.delenv("LS_SECRET_KEY", raising=False)

    with pytest.raises(ValueError, match="LS_APP_KEY and LS_SECRET_KEY"):
        Credentials.from_env()
