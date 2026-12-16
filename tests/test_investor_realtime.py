"""Tests for the BMT investor trading trend WebSocket service."""

import asyncio
import json

import pytest

from ls_py.realtime import client
from ls_py.realtime import investor as realtime


def test_build_request_uses_bmt_and_requested_key() -> None:
    assert realtime.build_investor_trend_request(
        "test-token", "001"
    ) == {
        "header": {"token": "test-token", "tr_type": "3"},
        "body": {"tr_cd": "BMT", "tr_key": "001"},
    }


def test_build_request_allows_missing_key() -> None:
    assert realtime.build_investor_trend_request("test-token")["body"] == {
        "tr_cd": "BMT",
        "tr_key": "",
    }


@pytest.mark.parametrize(
    ("access_token", "tr_key"),
    [("", "001"), ("test-token", "999")],
)
def test_build_request_rejects_invalid_values(
    access_token: str, tr_key: str
) -> None:
    with pytest.raises(ValueError):
        realtime.build_investor_trend_request(access_token, tr_key)


def test_get_investor_trends_sends_request_and_reconnects(monkeypatch) -> None:
    sent_requests = []
    connection_count = 0
    terminal_error = RuntimeError("stop test")

    class FakeWebSocket:
        async def send(self, payload):
            sent_requests.append(json.loads(payload))

        def __aiter__(self):
            async def messages():
                yield '{"body": {"value": "sample"}}'

            return messages()

    class FakeConnection:
        async def __aenter__(self):
            nonlocal connection_count
            connection_count += 1
            if connection_count == 1:
                return FakeWebSocket()
            raise terminal_error

        async def __aexit__(self, exc_type, exc, traceback):
            return False

    def fake_connect(url, *, open_timeout):
        assert url == realtime.INVESTOR_TREND_WEBSOCKET_URL
        assert open_timeout == 10.0
        return FakeConnection()

    async def no_wait(_delay):
        pass

    monkeypatch.setattr(client.websockets, "connect", fake_connect)
    monkeypatch.setattr(client.asyncio, "sleep", no_wait)

    async def collect():
        messages = []
        with pytest.raises(RuntimeError, match="stop test"):
            async for message in realtime.get_investor_trends(
                "test-token",
                "560",
                stable_connection_seconds=60,
            ):
                messages.append(message)
        return messages

    assert asyncio.run(collect()) == ['{"body": {"value": "sample"}}']
    assert sent_requests == [
        {
            "header": {"token": "test-token", "tr_type": "3"},
            "body": {"tr_cd": "BMT", "tr_key": "560"},
        }
    ]
    assert connection_count == 2
