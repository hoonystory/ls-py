"""Tests for the future-option master CLI persistence workflow."""

from contextlib import contextmanager

import pandas as pd

from ls_py.futureoption.market_data import __main__ as dispatcher
from ls_py.futureoption.market_data import option_master


def test_option_master_cli_saves_rows_and_closes_mongodb(monkeypatch, capsys) -> None:
    rows = [
        {
            "hname": "C 2701   605.0",
            "shcode": "B0171605",
            "expcode": "KR4B01716053",
        }
    ]
    captured = {}

    class FakeMasterService:
        def __init__(self, _client):
            pass

        def get_option_master(self):
            return rows

    class FakeRepository:
        def save_new_master_rows(self, master_rows):
            captured["rows"] = master_rows
            return 1

    @contextmanager
    def fake_master_repository():
        yield FakeRepository()
        captured["closed"] = True

    monkeypatch.setattr(
        option_master, "create_market_data_client", lambda: "market client"
    )
    monkeypatch.setattr(
        option_master, "FutureOptionMasterService", FakeMasterService
    )
    monkeypatch.setattr(
        option_master, "master_repository", fake_master_repository
    )

    option_master.main([])

    assert captured["rows"] == rows
    assert captured["closed"] is True
    assert capsys.readouterr().out.rstrip("\n") == pd.DataFrame.from_records(
        rows
    ).to_string(
        index=False,
        max_rows=len(rows),
        max_cols=None,
    )


def test_dispatcher_routes_service_and_preserves_service_arguments(
    monkeypatch,
) -> None:
    captured = {}
    monkeypatch.setattr(
        dispatcher.night_master,
        "main",
        lambda argv: captured.update({"service": "night-master", "argv": argv}),
    )

    dispatcher.main(["--service", "night-master", "NFU"])

    assert captured == {"service": "night-master", "argv": ["NFU"]}


def test_dispatcher_forwards_help_to_selected_service(capsys) -> None:
    import pytest

    with pytest.raises(SystemExit) as exit_info:
        dispatcher.main(["--service", "historical-time", "--help"])

    assert exit_info.value.code == 0
    assert "--fo-gbn" in capsys.readouterr().out
