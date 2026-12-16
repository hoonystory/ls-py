"""Tests for explicit WebSocket session clearing."""

from types import SimpleNamespace

import pytest
import requests

from ls_py.websocket import session


def test_clear_websocket_session_posts_expected_request(monkeypatch) -> None:
    captured = {}
    expected_response = {"rsp_cd": "00000", "rsp_msg": "success"}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: expected_response,
        )

    monkeypatch.setattr(session.requests, "post", fake_post)

    result = session.clear_websocket_session("test-token")

    assert result == expected_response
    assert captured["url"] == session.WEBSOCKET_SESSION_CLEAR_URL
    assert captured["headers"] == {
        "content-type": "application/json; charset=utf-8",
        "authorization": "Bearer test-token",
        "tr_cd": "session/clear",
        "tr_cont": "N",
    }
    assert captured["json"] == {}
    assert captured["timeout"] == 10.0


@pytest.mark.parametrize(
    ("access_token", "timeout"),
    [("", 10.0), ("test-token", 0.0)],
)
def test_clear_websocket_session_rejects_invalid_arguments(
    access_token: str, timeout: float
) -> None:
    with pytest.raises(ValueError):
        session.clear_websocket_session(access_token, timeout=timeout)


def test_clear_websocket_session_propagates_http_errors(monkeypatch) -> None:
    def fake_post(*args, **kwargs):
        def raise_for_status():
            raise requests.HTTPError("server unavailable")

        return SimpleNamespace(raise_for_status=raise_for_status)

    monkeypatch.setattr(session.requests, "post", fake_post)

    with pytest.raises(requests.HTTPError, match="server unavailable"):
        session.clear_websocket_session("test-token")
