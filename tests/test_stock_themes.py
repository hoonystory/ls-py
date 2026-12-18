"""Tests for the LS all-themes (t8425) service."""

from types import SimpleNamespace

import pytest
import requests

from ls_py.stock.sector import client


def test_get_all_themes_posts_expected_request(monkeypatch) -> None:
    captured = {}
    rows = [
        {"tmname": "화폐/금융자동화기기(디지털화폐 등)", "tmcode": "0008"},
        {"tmname": "STO(증권형 토큰 발행)", "tmcode": "0531"},
    ]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "rsp_msg": "정상적으로 조회가 완료되었습니다.",
                "t8425OutBlock": rows,
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    themes = client.ThemeClient("test-token").get_all_themes()

    assert themes == rows
    assert captured == {
        "url": client.THEME_URL,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "authorization": "Bearer test-token",
            "tr_cd": "t8425",
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        "json": {"t8425InBlock": {"dummy": ""}},
        "timeout": 10.0,
    }


@pytest.mark.parametrize(
    ("response_payload", "error"),
    [
        ([], "JSON object"),
        (
            {"rsp_cd": "00001", "rsp_msg": "조회 실패"},
            "조회 실패",
        ),
        (
            {"rsp_cd": "00000", "t8425OutBlock": {}},
            "valid t8425OutBlock",
        ),
        (
            {"rsp_cd": "00000", "t8425OutBlock": [{"tmname": "theme"}]},
            None,
        ),
    ],
)
def test_get_all_themes_validates_response(
    monkeypatch, response_payload, error
) -> None:
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: response_payload,
        ),
    )
    theme_client = client.ThemeClient("test-token")

    if error is None:
        assert theme_client.get_all_themes() == [{"tmname": "theme"}]
    else:
        with pytest.raises(client.ThemeAPIError, match=error):
            theme_client.get_all_themes()


def test_get_all_themes_propagates_http_errors(monkeypatch) -> None:
    def fake_post(*args, **kwargs):
        def raise_for_status():
            raise requests.HTTPError("server unavailable")

        return SimpleNamespace(raise_for_status=raise_for_status)

    monkeypatch.setattr(client.requests, "post", fake_post)

    with pytest.raises(requests.HTTPError, match="server unavailable"):
        client.ThemeClient("test-token").get_all_themes()


@pytest.mark.parametrize(
    ("access_token", "timeout"),
    [("", 10.0), ("test-token", 0)],
)
def test_theme_client_rejects_invalid_configuration(
    access_token: str, timeout: float
) -> None:
    with pytest.raises(ValueError):
        client.ThemeClient(access_token, timeout=timeout)


def test_get_special_themes_posts_expected_request(monkeypatch) -> None:
    captured = {}
    rows = [{"tmname": "조선", "tmcode": "0030", "uprate": "100.00"}]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "rsp_msg": "조회완료",
                "t1533OutBlock1": rows,
                "t1533OutBlock": {"bdate": "20230605"},
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    themes = client.SpecialThemeClient("test-token").get_special_themes(
        gubun="3",
        chgdate=2,
    )

    assert themes == rows
    assert captured == {
        "url": client.THEME_URL,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "authorization": "Bearer test-token",
            "tr_cd": "t1533",
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        "json": {"t1533InBlock": {"gubun": "3", "chgdate": 2}},
        "timeout": 10.0,
    }


@pytest.mark.parametrize(
    ("gubun", "chgdate"),
    [("0", 0), ("9", 0), ("1", -1), ("1", True)],
)
def test_get_special_themes_rejects_invalid_parameters(
    gubun: str, chgdate: int
) -> None:
    with pytest.raises(ValueError):
        client.SpecialThemeClient("test-token").get_special_themes(
            gubun=gubun,
            chgdate=chgdate,
        )


def test_get_special_themes_respects_request_interval(monkeypatch) -> None:
    now = [0.0]
    sleeps = []

    def fake_sleep(delay):
        sleeps.append(delay)
        now[0] += delay

    monkeypatch.setattr(client.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(client.time, "sleep", fake_sleep)
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"rsp_cd": "00000", "t1533OutBlock1": []},
        ),
    )

    theme_client = client.SpecialThemeClient("test-token")
    theme_client.get_special_themes()
    theme_client.get_special_themes()

    assert sleeps == [1.0]


@pytest.mark.parametrize(
    ("response_payload", "error"),
    [
        ([], "JSON object"),
        ({"rsp_cd": "00001", "rsp_msg": "조회 실패"}, "조회 실패"),
        ({"rsp_cd": "00000", "t1533OutBlock1": {}}, "valid t1533OutBlock1"),
        (
            {"rsp_cd": "00000", "t1533OutBlock1": [{"tmname": "theme"}, None]},
            "valid t1533OutBlock1",
        ),
    ],
)
def test_get_special_themes_validates_response(
    monkeypatch, response_payload, error
) -> None:
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: response_payload,
        ),
    )
    theme_client = client.SpecialThemeClient("test-token")

    with pytest.raises(client.ThemeAPIError, match=error):
        theme_client.get_special_themes()


def test_get_theme_stocks_posts_expected_request(monkeypatch) -> None:
    captured = {}
    summary = {"tmname": "증권", "tmcnt": 21, "upcnt": 17, "uprate": 80}
    stocks = [
        {
            "hname": "유진투자증권",
            "shcode": "001200",
            "price": 3675,
            "diff": "000.41",
        }
    ]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "rsp_msg": "정상적으로 조회가 완료되었습니다.",
                "t1537OutBlock": summary,
                "t1537OutBlock1": stocks,
            },
        )

    monkeypatch.setattr(client.requests, "post", fake_post)
    result = client.ThemeStockClient("test-token").get_theme_stocks("0151")

    assert result == {"summary": summary, "stocks": stocks}
    assert captured == {
        "url": client.THEME_URL,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "authorization": "Bearer test-token",
            "tr_cd": "t1537",
            "tr_cont": "N",
            "tr_cont_key": "",
            "mac_address": "",
        },
        "json": {"t1537InBlock": {"tmcode": "0151"}},
        "timeout": 10.0,
    }


@pytest.mark.parametrize("tmcode", ["", "151", "01510", "0A51", 151])
def test_get_theme_stocks_rejects_invalid_theme_code(tmcode) -> None:
    with pytest.raises(ValueError, match="four-digit string"):
        client.ThemeStockClient("test-token").get_theme_stocks(tmcode)


def test_get_theme_stocks_respects_request_interval(monkeypatch) -> None:
    now = [0.0]
    sleeps = []

    def fake_sleep(delay):
        sleeps.append(delay)
        now[0] += delay

    monkeypatch.setattr(client.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(client.time, "sleep", fake_sleep)
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "rsp_cd": "00000",
                "t1537OutBlock": {},
                "t1537OutBlock1": [],
            },
        ),
    )

    theme_client = client.ThemeStockClient("test-token")
    theme_client.get_theme_stocks("0151")
    theme_client.get_theme_stocks("0151")

    assert sleeps == [1.0]


@pytest.mark.parametrize(
    ("response_payload", "error"),
    [
        ([], "JSON object"),
        ({"rsp_cd": "00001", "rsp_msg": "조회 실패"}, "조회 실패"),
        (
            {"rsp_cd": "00000", "t1537OutBlock": [], "t1537OutBlock1": []},
            "valid t1537OutBlock object",
        ),
        (
            {"rsp_cd": "00000", "t1537OutBlock": {}, "t1537OutBlock1": {}},
            "valid t1537OutBlock1 array",
        ),
        (
            {
                "rsp_cd": "00000",
                "t1537OutBlock": {},
                "t1537OutBlock1": [{"shcode": "001200"}, None],
            },
            "valid t1537OutBlock1 array",
        ),
    ],
)
def test_get_theme_stocks_validates_response(
    monkeypatch, response_payload, error
) -> None:
    monkeypatch.setattr(
        client.requests,
        "post",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: response_payload,
        ),
    )

    with pytest.raises(client.ThemeAPIError, match=error):
        client.ThemeStockClient("test-token").get_theme_stocks("0151")


def test_get_theme_stocks_propagates_http_errors(monkeypatch) -> None:
    def fake_post(*args, **kwargs):
        def raise_for_status():
            raise requests.HTTPError("server unavailable")

        return SimpleNamespace(raise_for_status=raise_for_status)

    monkeypatch.setattr(client.requests, "post", fake_post)

    with pytest.raises(requests.HTTPError, match="server unavailable"):
        client.ThemeStockClient("test-token").get_theme_stocks("0151")
