"""Tests for OAuth access-token Keychain storage."""

import json

import pytest

from ls_py.auth import Credentials, KeychainTokenStore, LoginClient
from ls_py.auth import keychain


def test_keychain_token_store_saves_retrieves_and_deletes(monkeypatch) -> None:
    entries = {}

    def set_password(service, account, password):
        entries[(service, account)] = password

    def get_password(service, account):
        return entries.get((service, account))

    def delete_password(service, account):
        del entries[(service, account)]

    monkeypatch.setattr(keychain.keyring, "set_password", set_password)
    monkeypatch.setattr(keychain.keyring, "get_password", get_password)
    monkeypatch.setattr(keychain.keyring, "delete_password", delete_password)

    store = KeychainTokenStore(service="test-service", account="test-account")
    store.save_access_token("secret-token", expires_in=300)

    stored = json.loads(entries[("test-service", "test-account")])
    assert stored["access_token"] == "secret-token"
    assert stored["expires_at"] > keychain.time.time()
    assert store.get_access_token() == "secret-token"

    store.delete_access_token()
    assert store.get_access_token() is None


def test_keychain_token_store_deletes_expired_token(monkeypatch) -> None:
    entries = {}
    monkeypatch.setattr(
        keychain.keyring,
        "set_password",
        lambda service, account, password: entries.update(
            {(service, account): password}
        ),
    )
    monkeypatch.setattr(
        keychain.keyring,
        "get_password",
        lambda service, account: entries.get((service, account)),
    )
    monkeypatch.setattr(
        keychain.keyring,
        "delete_password",
        lambda service, account: entries.pop((service, account)),
    )
    monkeypatch.setattr(keychain.time, "time", lambda: 1000)

    store = KeychainTokenStore()
    store.save_access_token("expired-token", expires_in=1)
    monkeypatch.setattr(keychain.time, "time", lambda: 1002)

    assert store.get_access_token() is None
    assert entries == {}


def test_login_can_save_token_in_keychain_without_printing(
    monkeypatch, capsys
) -> None:
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"access_token": "secret-token", "expires_in": 300}

    class FakeTokenStore:
        saved = None

        def save_access_token(self, access_token, expires_in):
            self.saved = (access_token, expires_in)

    monkeypatch.setattr(
        "ls_py.auth.client.requests.post",
        lambda *args, **kwargs: FakeResponse(),
    )
    token_store = FakeTokenStore()
    client = LoginClient(
        Credentials(app_key="test-key", secret_key="test-secret"),
        token_store=token_store,
    )

    token = client.login()

    assert token.access_token == "secret-token"
    assert token_store.saved == ("secret-token", 300)
    assert "secret-token" not in capsys.readouterr().out


def test_keychain_store_rejects_empty_token() -> None:
    with pytest.raises(ValueError, match="access_token"):
        KeychainTokenStore().save_access_token("")
