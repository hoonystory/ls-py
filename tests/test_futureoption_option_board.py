"""Tests for the t2301 options-board service and CLI."""

from types import SimpleNamespace

import pytest

from ls_py.futureoption.market_data import client, option_board
from ls_py.futureoption.market_data import option_board_cli


def test_get_option_board_posts_t2301_and_returns_all_blocks(monkeypatch) -> None:
    captured = {}
    summary = {"histimpv": 0, "gmprice": "343.65", "gmshcode": "101T6000"}
    calls = [{"optcode": "201T5200", "actprice": "520.00"}]
    puts = [{"optcode": "301T6520", "actprice": "520.00"}]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "rsp_msg": "정상적으로 조회가 완료되었습니다.",
                "t2301OutBlock": summary,
                "t2301OutBlock1": calls,
                "t2301OutBlock2": puts,
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    result = option_board.OptionBoardService(
        client.MarketDataClient("test-token")
    ).get_option_board(yyyymm="202604", gubun="G")

    assert result == {
        "t2301OutBlock": summary,
        "t2301OutBlock1": calls,
        "t2301OutBlock2": puts,
    }
    assert captured == {
        "url": client.MARKET_DATA_URL,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "authorization": "Bearer test-token",
            "tr_cd": "t2301",
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        "json": {"t2301InBlock": {"yyyymm": "202604", "gubun": "G"}},
        "timeout": 10.0,
    }


@pytest.mark.parametrize(
    ("yyyymm", "gubun"),
    [
        ("202600", "M"),
        ("202613", "G"),
        ("202604", "X"),
        ("W1", "M"),
        ("202604", "W"),
        ("W0", "W"),
        ("W01", "W"),
    ],
)
def test_get_option_board_rejects_invalid_contract(
    yyyymm: str, gubun: str
) -> None:
    class UnusedClient:
        def post_market_data_response(self, **_kwargs):
            pytest.fail("invalid inputs must not make an API request")

    with pytest.raises(ValueError):
        option_board.OptionBoardService(UnusedClient()).get_option_board(
            yyyymm=yyyymm,
            gubun=gubun,
        )


@pytest.mark.parametrize(
    ("response_payload", "error"),
    [
        ({"rsp_cd": "00000", "t2301OutBlock1": [], "t2301OutBlock2": []},
         "t2301OutBlock object"),
        (
            {
                "rsp_cd": "00000",
                "t2301OutBlock": {},
                "t2301OutBlock1": {},
                "t2301OutBlock2": [],
            },
            "t2301OutBlock1 array",
        ),
        (
            {
                "rsp_cd": "00000",
                "t2301OutBlock": {},
                "t2301OutBlock1": [],
                "t2301OutBlock2": [{"optcode": "301T6520"}, None],
            },
            "t2301OutBlock2 array",
        ),
    ],
)
def test_get_option_board_rejects_malformed_response(
    response_payload: dict, error: str
) -> None:
    class FakeClient:
        def post_market_data_response(self, **_kwargs):
            return response_payload

    with pytest.raises(client.LSAPIError, match=error):
        option_board.OptionBoardService(FakeClient()).get_option_board(
            yyyymm="202604",
            gubun="G",
        )


def test_weekly_option_board_accepts_weekly_contract_code() -> None:
    class FakeClient:
        def post_market_data_response(self, **_kwargs):
            return {
                "rsp_cd": "00000",
                "t2301OutBlock": {},
                "t2301OutBlock1": [],
                "t2301OutBlock2": [],
            }

    result = option_board.OptionBoardService(FakeClient()).get_option_board(
        yyyymm="W1",
        gubun="W",
    )

    assert result["t2301OutBlock1"] == []


def test_option_board_accepts_api_default_parameters() -> None:
    captured = {}

    class FakeClient:
        def post_market_data_response(self, **kwargs):
            captured.update(kwargs)
            return {
                "rsp_cd": "00000",
                "t2301OutBlock": {},
                "t2301OutBlock1": [],
                "t2301OutBlock2": [],
            }

    option_board.OptionBoardService(FakeClient()).get_option_board(
        yyyymm="",
        gubun="",
    )

    assert captured["input_data"] == {"yyyymm": "", "gubun": ""}


@pytest.mark.parametrize(("yyyymm", "gubun"), [("", "G"), ("202604", "")])
def test_option_board_requires_both_parameters_or_api_defaults(
    yyyymm: str, gubun: str
) -> None:
    class UnusedClient:
        def post_market_data_response(self, **_kwargs):
            pytest.fail("invalid inputs must not make an API request")

    with pytest.raises(ValueError, match="both be empty"):
        option_board.OptionBoardService(UnusedClient()).get_option_board(
            yyyymm=yyyymm,
            gubun=gubun,
        )


def test_option_board_cli_uses_service_and_prints_result(monkeypatch) -> None:
    captured = {}
    expected = {
        "t2301OutBlock": {},
        "t2301OutBlock1": [],
        "t2301OutBlock2": [],
    }

    class FakeService:
        def __init__(self, _client):
            pass

        def get_option_board(self, **kwargs):
            captured.update(kwargs)
            return expected

    monkeypatch.setattr(
        option_board_cli, "create_market_data_client", lambda: "market client"
    )
    monkeypatch.setattr(option_board_cli, "OptionBoardService", FakeService)
    monkeypatch.setattr(option_board_cli, "print_json", lambda result: captured.update(result=result))

    option_board_cli.main(["--yyyymm", "W1", "--gubun", "W"])

    assert captured == {"yyyymm": "W1", "gubun": "W", "result": expected}


def test_option_board_cli_uses_api_defaults_without_arguments(monkeypatch) -> None:
    captured = {}

    class FakeService:
        def __init__(self, _client):
            pass

        def get_option_board(self, **kwargs):
            captured.update(kwargs)
            return {}

    monkeypatch.setattr(
        option_board_cli, "create_market_data_client", lambda: "market client"
    )
    monkeypatch.setattr(option_board_cli, "OptionBoardService", FakeService)
    monkeypatch.setattr(option_board_cli, "print_json", lambda _result: None)

    option_board_cli.main([])

    assert captured == {"yyyymm": "", "gubun": ""}
