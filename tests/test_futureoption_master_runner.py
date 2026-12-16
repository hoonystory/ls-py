"""Tests for the future-option master CLI persistence workflow."""

import sys

from ls_py.futureoption.market_price import __main__ as runner


def test_option_master_cli_saves_rows_and_closes_mongodb(monkeypatch, capsys) -> None:
    rows = [
        {
            "hname": "C 2701   605.0",
            "shcode": "B0171605",
            "expcode": "KR4B01716053",
        }
    ]
    captured = {}

    class FakeCredentials:
        @classmethod
        def from_env(cls):
            return cls()

    class FakeLoginClient:
        def __init__(self, _credentials):
            pass

        def login(self):
            return type("FakeToken", (), {"access_token": "token"})()

    class FakeMarketPriceClient:
        def __init__(self, access_token):
            assert access_token == "token"

    class FakeMasterService:
        def __init__(self, _client):
            pass

        def get_option_master(self):
            return rows

    class FakeMongoDB:
        @classmethod
        def from_env(cls):
            return cls()

        def close(self):
            captured["closed"] = True

    class FakeRepository:
        @classmethod
        def from_mongodb(cls, mongodb):
            captured["mongodb"] = mongodb
            return cls()

        def save_new_master_rows(self, master_rows):
            captured["rows"] = master_rows
            return 1

    monkeypatch.setattr(runner, "Credentials", FakeCredentials)
    monkeypatch.setattr(runner, "LoginClient", FakeLoginClient)
    monkeypatch.setattr(runner, "MarketPriceClient", FakeMarketPriceClient)
    monkeypatch.setattr(runner, "FutureOptionMasterService", FakeMasterService)
    monkeypatch.setattr(runner, "MongoDB", FakeMongoDB)
    monkeypatch.setattr(
        runner, "MongoFutureOptionMasterRepository", FakeRepository
    )
    monkeypatch.setattr(
        sys, "argv", ["ls-py-future-option-master", "--service", "option-master"]
    )

    runner.main()

    assert captured["rows"] == rows
    assert captured["closed"] is True
    assert capsys.readouterr().out.strip() == (
        '[\n  {\n    "hname": "C 2701   605.0",\n'
        '    "shcode": "B0171605",\n    "expcode": "KR4B01716053"\n  }\n]'
    )
