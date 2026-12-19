"""Tests for shared futures/options CLI output helpers."""

import pandas as pd
import pytest

from ls_py.futureoption.market_data import _cli


def test_print_json_formats_record_array_as_dataframe(capsys) -> None:
    rows = [
        {"focode": "101T6000", "name": "KOSPI 200", "close": 313.95},
        {"focode": "101T3000", "name": "Mini futures", "close": 314.65},
    ]

    _cli.print_json(rows)

    expected = pd.DataFrame.from_records(rows).to_string(
        index=False,
        max_rows=len(rows),
        max_cols=None,
    )
    assert capsys.readouterr().out == expected + "\n"


def test_print_json_formats_nested_arrays_and_preserves_cursor(capsys) -> None:
    result = {
        "t8427OutBlock": {"date": "20230209", "time": ""},
        "t8427OutBlock1": [{"date": "20230309", "close": "313.95"}],
    }

    _cli.print_json(result)

    output = capsys.readouterr().out
    expected_table = pd.DataFrame.from_records(result["t8427OutBlock1"]).to_string(
        index=False,
        max_rows=1,
        max_cols=None,
    )
    assert "t8427OutBlock: {'date': '20230209', 'time': ''}" in output
    assert "t8427OutBlock1:\n" + expected_table in output


def test_print_json_handles_empty_array(capsys) -> None:
    _cli.print_json([])

    assert capsys.readouterr().out == "Empty DataFrame\nColumns: []\nIndex: []\n"


def test_print_json_rejects_non_record_array() -> None:
    with pytest.raises(TypeError, match="list of dictionaries"):
        _cli.print_json(["invalid"])
