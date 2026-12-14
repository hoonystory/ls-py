"""Tests for the KRX night futures and options master service."""

import time
from types import SimpleNamespace

import pytest
import requests

from ls_py.futureoption.market_price import client, master


def test_get_night_master_posts_t8455_and_returns_only_output_rows(
    monkeypatch,
) -> None:
    captured = {}
    output = [{"hname": "F 2506", "shcode": "101W6000"}]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "t8455OutBlock": output,
                "rsp_cd": "00000",
                "rsp_msg": "success",
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    assert service.get_night_futureoption_master("NFU") == output
    assert captured["url"] == client.MARKET_PRICE_URL
    assert captured["headers"]["authorization"] == "Bearer test-token"
    assert captured["headers"]["tr_cd"] == "t8455"
    assert captured["json"] == {"t8455InBlock": {"gubun": "NFU"}}
    assert captured["timeout"] == 10.0


def test_get_index_futures_master_posts_t8467(monkeypatch) -> None:
    captured = {}
    output = [{"hname": "KOSPI 200 Futures", "shcode": "10100000"}]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "t8467OutBlock": output,
                "rsp_cd": "00000",
                "rsp_msg": "success",
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    assert service.get_index_futures_master() == output
    assert captured["url"] == client.MARKET_PRICE_URL
    assert captured["headers"]["tr_cd"] == "t8467"
    assert captured["json"] == {"t8467InBlock": {"gubun": ""}}


def test_get_option_master_posts_t8433_with_dummy(monkeypatch) -> None:
    captured = {}
    output = [{"hname": "KOSPI 200 Option", "shcode": "201W6000"}]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "t8433OutBlock": output,
                "rsp_cd": "00000",
                "rsp_msg": "success",
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    assert service.get_option_master() == output
    assert captured["url"] == client.MARKET_PRICE_URL
    assert captured["headers"]["tr_cd"] == "t8433"
    assert captured["json"] == {"t8433InBlock": {"dummy": ""}}


@pytest.mark.parametrize("gubun", ["V", "S", "Q", ""])
def test_get_index_futures_master_accepts_supported_gubuns(
    monkeypatch, gubun
) -> None:
    captured = {}

    def fake_post(url, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"rsp_cd": "00000", "t8467OutBlock": []},
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    service.get_index_futures_master(gubun)

    assert captured["json"] == {"t8467InBlock": {"gubun": gubun}}


def test_market_price_client_enforces_minimum_request_interval(
    monkeypatch,
) -> None:
    request_times = []
    clock = [0.0]

    def fake_post(url, **kwargs):
        request_times.append(clock[0])
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"rsp_cd": "00000", "out": []},
        )

    def fake_sleep(delay):
        clock[0] += delay

    monkeypatch.setattr(client.requests, "post", fake_post)
    monkeypatch.setattr(client.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(client.time, "sleep", fake_sleep)
    market_client = client.MarketPriceClient("test-token")

    market_client.post_market_data(
        tr_code="t8455",
        input_block="t8455InBlock",
        input_data={"gubun": "NFU"},
        output_block="out",
        gubun="NFU",
    )
    market_client.post_market_data(
        tr_code="t8467",
        input_block="t8467InBlock",
        input_data={"gubun": ""},
        output_block="out",
        gubun="",
    )

    assert request_times[1] - request_times[0] >= 0.5


def test_night_master_rejects_unsupported_gubun() -> None:
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    with pytest.raises(ValueError, match="Unsupported gubun"):
        service.get_night_futureoption_master("BAD")


def test_index_futures_master_rejects_unsupported_gubun() -> None:
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    with pytest.raises(ValueError, match="Unsupported index futures gubun"):
        service.get_index_futures_master("BAD")


def test_get_master_raises_for_api_error_response(monkeypatch) -> None:
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00001",
                "rsp_msg": "invalid request",
            },
        ),
    )
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    with pytest.raises(master.LSAPIError, match="invalid request"):
        service.get_night_futureoption_master("NFU")


def test_get_master_rejects_malformed_success_response(monkeypatch) -> None:
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"rsp_cd": "00000", "t8455OutBlock": {}},
        ),
    )
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    with pytest.raises(master.LSAPIError, match="valid t8455OutBlock"):
        service.get_night_futureoption_master("NFU")


def test_get_master_propagates_http_errors(monkeypatch) -> None:
    def fake_post(*args, **kwargs):
        def raise_for_status():
            raise requests.HTTPError("server unavailable")

        return SimpleNamespace(raise_for_status=raise_for_status)

    monkeypatch.setattr(client.requests, "post", fake_post)
    service = master.FutureOptionMasterService(
        client.MarketPriceClient("test-token")
    )

    with pytest.raises(requests.HTTPError, match="server unavailable"):
        service.get_night_futureoption_master("NFU")


@pytest.mark.parametrize(
    ("access_token", "timeout", "interval"),
    [
        ("", 10.0, 0.5),
        ("test-token", 0.0, 0.5),
        ("test-token", 10.0, 0.49),
    ],
)
def test_client_rejects_invalid_configuration(
    access_token: str, timeout: float, interval: float
) -> None:
    with pytest.raises(ValueError):
        client.MarketPriceClient(
            access_token, timeout=timeout, request_interval=interval
        )
