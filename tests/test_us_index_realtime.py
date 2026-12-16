"""Tests for real-time US market index subscriptions."""

import asyncio
import json

import pytest

from ls_py.realtime import client
from ls_py.realtime import indices as us_realtime


@pytest.mark.parametrize(
    "tr_key",
    us_realtime.US_INDEX_KEYS,
)
def test_build_us_index_request_pads_key_to_fixed_width(tr_key: str) -> None:
    request = us_realtime.build_us_index_request("test-token", tr_key)

    assert request == {
        "header": {"token": "test-token", "tr_type": "3"},
        "body": {
            "tr_cd": "MK2",
            "tr_key": tr_key.ljust(us_realtime.US_INDEX_TR_KEY_LENGTH),
        },
    }
    assert len(request["body"]["tr_key"]) == 16


@pytest.mark.parametrize(
    ("access_token", "tr_key"),
    [("", "DJI@DJI"), ("test-token", "NII@NI225")],
)
def test_build_us_index_request_rejects_invalid_values(
    access_token: str, tr_key: str
) -> None:
    with pytest.raises(ValueError):
        us_realtime.build_us_index_request(access_token, tr_key)


def test_get_us_index_realtime_sends_subscription_and_reconnects(
    monkeypatch,
) -> None:
    sent_requests = []
    connection_count = 0
    terminal_error = RuntimeError("stop test")

    class FakeWebSocket:
        async def send(self, payload):
            sent_requests.append(json.loads(payload))

        def __aiter__(self):
            async def messages():
                yield '{"header": {"tr_cd": "MK2"}, "body": {"price": "123.45"}}'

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
        assert url == us_realtime.US_INDEX_WEBSOCKET_URL
        assert open_timeout == 10.0
        return FakeConnection()

    async def no_wait(_delay):
        pass

    monkeypatch.setattr(client.websockets, "connect", fake_connect)
    monkeypatch.setattr(client.asyncio, "sleep", no_wait)

    async def collect():
        messages = []
        with pytest.raises(RuntimeError, match="stop test"):
            async for message in us_realtime.get_us_index_realtime(
                "test-token",
                "SPI@SPX",
                stable_connection_seconds=60,
            ):
                messages.append(message)
        return messages

    assert asyncio.run(collect()) == [
        '{"header": {"tr_cd": "MK2"}, "body": {"price": "123.45"}}'
    ]
    assert sent_requests == [
        {
            "header": {"token": "test-token", "tr_type": "3"},
            "body": {
                "tr_cd": "MK2",
                "tr_key": "SPI@SPX".ljust(us_realtime.US_INDEX_TR_KEY_LENGTH),
            },
        }
    ]
    assert connection_count == 2
