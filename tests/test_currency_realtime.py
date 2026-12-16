"""Tests for real-time USD spot information."""

import asyncio
import json

import pytest

from ls_py.realtime import client
from ls_py.realtime import currency as realtime


def test_build_usd_request_includes_padded_key() -> None:
    assert realtime.build_usd_realtime_request("test-token") == {
        "header": {"token": "test-token", "tr_type": "3"},
        "body": {"tr_cd": "CUR", "tr_key": "USD   "},
    }


def test_build_usd_request_rejects_empty_token() -> None:
    with pytest.raises(ValueError, match="access_token"):
        realtime.build_usd_realtime_request("")


def test_get_usd_realtime_sends_subscription_and_reconnects(monkeypatch) -> None:
    sent_requests = []
    connection_count = 0
    terminal_error = RuntimeError("stop test")

    class FakeWebSocket:
        async def send(self, payload):
            sent_requests.append(json.loads(payload))

        def __aiter__(self):
            async def messages():
                yield '{"header": {"tr_cd": "CUR"}, "body": {"price": "1318.20"}}'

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
        assert url == realtime.USD_REALTIME_WEBSOCKET_URL
        assert open_timeout == 10.0
        return FakeConnection()

    async def no_wait(_delay):
        pass

    monkeypatch.setattr(client.websockets, "connect", fake_connect)
    monkeypatch.setattr(client.asyncio, "sleep", no_wait)

    async def collect():
        messages = []
        with pytest.raises(RuntimeError, match="stop test"):
            async for message in realtime.get_usd_realtime(
                "test-token",
                stable_connection_seconds=60,
            ):
                messages.append(message)
        return messages

    assert asyncio.run(collect()) == [
        '{"header": {"tr_cd": "CUR"}, "body": {"price": "1318.20"}}'
    ]
    assert sent_requests == [
        {
            "header": {"token": "test-token", "tr_type": "3"},
            "body": {"tr_cd": "CUR", "tr_key": "USD   "},
        }
    ]
    assert connection_count == 2


@pytest.mark.parametrize(
    ("initial", "maximum", "stable"),
    [(0, 1, 60), (2, 1, 60), (1, 2, -1)],
)
def test_get_usd_realtime_rejects_invalid_retry_configuration(
    initial: float, maximum: float, stable: float
) -> None:
    async def get_first_message():
        async for _ in realtime.get_usd_realtime(
            "test-token",
            reconnect_initial_delay=initial,
            reconnect_max_delay=maximum,
            stable_connection_seconds=stable,
        ):
            break

    with pytest.raises(ValueError):
        asyncio.run(get_first_message())
