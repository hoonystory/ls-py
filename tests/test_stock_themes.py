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
