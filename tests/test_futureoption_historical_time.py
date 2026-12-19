"""Tests for t8427 historical futures/options time data."""

from types import SimpleNamespace

import pandas as pd
import pytest
import requests

from ls_py.futureoption.market_data import chart, client
from ls_py.futureoption.market_data import historical_time as runner


def test_get_historical_time_data_posts_expected_request(monkeypatch) -> None:
    captured = {}
    cursor = {"focode": "101T6000", "date": "20230209", "time": ""}
    bars = [{"date": "20230309", "time": "", "close": "313.95"}]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "rsp_msg": "정상적으로 조회가 완료되었습니다.",
                "t8427OutBlock": cursor,
                "t8427OutBlock1": bars,
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    market_client = client.MarketDataClient("test-token")
    result = chart.HistoricalTimeDataService(
        market_client
    ).get_historical_time_data(
        fo_gbn="F",
        yyyy="2023",
        mm="05",
        cp_gbn="2",
        actprice=0.0,
        focode="101T6000",
        dt_gbn="D",
        min_term="",
    )

    assert result == {
        "t8427OutBlock": cursor,
        "t8427OutBlock1": bars,
    }
    assert captured == {
        "url": client.MARKET_DATA_URL,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "authorization": "Bearer test-token",
            "tr_cd": "t8427",
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        "json": {
            "t8427InBlock": {
                "fo_gbn": "F",
                "yyyy": "2023",
                "mm": "05",
                "cp_gbn": "2",
                "actprice": 0.0,
                "focode": "101T6000",
                "dt_gbn": "D",
                "min_term": "",
                "date": "",
                "time": "",
            }
        },
        "timeout": 10.0,
    }


def test_minute_chart_and_cursor_are_passed_to_request(monkeypatch) -> None:
    captured = {}

    def fake_post(_url, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "t8427OutBlock": {
                    "focode": "101T6000",
                    "date": "20230209",
                    "time": "143000",
                },
                "t8427OutBlock1": [],
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    chart.HistoricalTimeDataService(
        client.MarketDataClient("test-token")
    ).get_historical_time_data(
        fo_gbn="F",
        yyyy="2023",
        mm="05",
        cp_gbn="2",
        actprice=0,
        focode="101T6000",
        dt_gbn="M",
        min_term="05",
        date="20230209",
        time="143000",
    )

    assert captured["json"]["t8427InBlock"]["min_term"] == "05"
    assert captured["json"]["t8427InBlock"]["date"] == "20230209"
    assert captured["json"]["t8427InBlock"]["time"] == "143000"


def test_daily_cursor_allows_empty_time(monkeypatch) -> None:
    captured = {}

    def fake_post(_url, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "t8427OutBlock": {
                    "focode": "101T6000",
                    "date": "20230209",
                    "time": "",
                },
                "t8427OutBlock1": [],
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    chart.HistoricalTimeDataService(
        client.MarketDataClient("test-token")
    ).get_historical_time_data(
        fo_gbn="F",
        yyyy="2023",
        mm="05",
        cp_gbn="2",
        actprice=0,
        focode="101T6000",
        dt_gbn="D",
        min_term="",
        date="20230209",
    )

    assert captured["json"]["t8427InBlock"]["date"] == "20230209"
    assert captured["json"]["t8427InBlock"]["time"] == ""


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"fo_gbn": "X"}, "fo_gbn"),
        ({"yyyy": "23"}, "yyyy"),
        ({"mm": "13"}, "mm"),
        ({"cp_gbn": "1"}, "cp_gbn"),
        ({"actprice": -1}, "actprice"),
        ({"actprice": True}, "actprice"),
        ({"actprice": float("nan")}, "actprice"),
        ({"focode": "123"}, "focode"),
        ({"dt_gbn": "W"}, "dt_gbn"),
        ({"dt_gbn": "D", "min_term": "05"}, "min_term"),
        ({"dt_gbn": "M", "min_term": ""}, "min_term"),
        ({"date": "2023011", "time": "123456"}, "date"),
    ],
)
def test_get_historical_time_data_validates_parameters(
    overrides: dict[str, object], error: str
) -> None:
    class UnusedClient:
        def post_market_data_response(self, **_kwargs):
            pytest.fail("invalid inputs must not make an API request")

    params = {
        "fo_gbn": "F",
        "yyyy": "2023",
        "mm": "05",
        "cp_gbn": "2",
        "actprice": 0,
        "focode": "101T6000",
        "dt_gbn": "D",
        "min_term": "",
        "date": "",
        "time": "",
    }
    params.update(overrides)

    with pytest.raises(ValueError, match=error):
        chart.HistoricalTimeDataService(UnusedClient()).get_historical_time_data(
            **params
        )


@pytest.mark.parametrize(
    ("response_payload", "error"),
    [
        ({"t8427OutBlock1": []}, "t8427OutBlock object"),
        (
            {"t8427OutBlock": {"date": "20230101"}, "t8427OutBlock1": []},
            "date/time cursor",
        ),
        (
            {
                "t8427OutBlock": {"date": "", "time": ""},
                "t8427OutBlock1": {},
            },
            "t8427OutBlock1 array",
        ),
        (
            {
                "t8427OutBlock": {"date": "", "time": ""},
                "t8427OutBlock1": [{"close": "1"}, None],
            },
            "t8427OutBlock1 array",
        ),
    ],
)
def test_get_historical_time_data_validates_response(
    response_payload: dict, error: str
) -> None:
    class FakeClient:
        def post_market_data_response(self, **_kwargs):
            return response_payload

    with pytest.raises(client.LSAPIError, match=error):
        chart.HistoricalTimeDataService(FakeClient()).get_historical_time_data(
            fo_gbn="F",
            yyyy="2023",
            mm="05",
            cp_gbn="2",
            actprice=0,
            focode="101T6000",
            dt_gbn="D",
            min_term="",
        )


def test_historical_time_request_enforces_one_second_interval(
    monkeypatch,
) -> None:
    request_times = []
    now = [0.0]

    def fake_post(_url, **_kwargs):
        request_times.append(now[0])
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "t8427OutBlock": {"date": "", "time": "", "focode": "101T6000"},
                "t8427OutBlock1": [],
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    monkeypatch.setattr(client.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(client.time, "sleep", lambda delay: now.__setitem__(0, now[0] + delay))
    historical_service = chart.HistoricalTimeDataService(
        client.MarketDataClient("test-token")
    )
    params = {
        "fo_gbn": "F",
        "yyyy": "2023",
        "mm": "05",
        "cp_gbn": "2",
        "actprice": 0,
        "focode": "101T6000",
        "dt_gbn": "D",
        "min_term": "",
    }

    historical_service.get_historical_time_data(**params)
    historical_service.get_historical_time_data(**params)

    assert request_times[1] - request_times[0] >= 1.0


def test_historical_time_request_propagates_http_errors(monkeypatch) -> None:
    def fake_post(*_args, **_kwargs):
        def raise_for_status():
            raise requests.HTTPError("server unavailable")

        return SimpleNamespace(raise_for_status=raise_for_status)

    monkeypatch.setattr(client.requests, "post", fake_post)
    service = chart.HistoricalTimeDataService(
        client.MarketDataClient("test-token")
    )

    with pytest.raises(requests.HTTPError, match="server unavailable"):
        service.get_historical_time_data(
            fo_gbn="F",
            yyyy="2023",
            mm="05",
            cp_gbn="2",
            actprice=0,
            focode="101T6000",
            dt_gbn="D",
            min_term="",
        )


def test_historical_time_cli_prints_result_without_opening_mongodb(
    monkeypatch, capsys
) -> None:
    captured = {}
    result = {
        "t8427OutBlock": {"date": "20230209", "time": ""},
        "t8427OutBlock1": [{"date": "20230309", "close": "313.95"}],
    }

    class FakeHistoricalTimeDataService:
        def __init__(self, _client):
            pass

        def get_historical_time_data(self, **kwargs):
            captured.update(kwargs)
            return result

    monkeypatch.setattr(
        runner, "create_market_data_client", lambda: "market client"
    )
    monkeypatch.setattr(
        runner,
        "HistoricalTimeDataService",
        FakeHistoricalTimeDataService,
    )

    runner.main(
        [
            "--fo-gbn",
            "F",
            "--yyyy",
            "2023",
            "--mm",
            "05",
            "--cp-gbn",
            "2",
            "--actprice",
            "0",
            "--focode",
            "101T6000",
            "--dt-gbn",
            "D",
        ]
    )

    assert captured == {
        "fo_gbn": "F",
        "yyyy": "2023",
        "mm": "05",
        "cp_gbn": "2",
        "actprice": 0.0,
        "focode": "101T6000",
        "dt_gbn": "D",
        "min_term": "",
        "date": "",
        "time": "",
    }
    output = capsys.readouterr().out
    expected_bars = pd.DataFrame.from_records(
        result["t8427OutBlock1"]
    ).to_string(index=False, max_rows=1, max_cols=None)
    assert "t8427OutBlock: {'date': '20230209', 'time': ''}" in output
    assert "t8427OutBlock1:\n" + expected_bars in output
