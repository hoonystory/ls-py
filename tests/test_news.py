"""Tests for NWS real-time news request construction."""

import asyncio

import pytest

from ls_py.realtime import client
from ls_py.realtime import news as realtime
from ls_py.realtime.news import build_news_request


def test_news_request_includes_nws_subscription_and_token() -> None:
    assert build_news_request("test-token") == {
        "header": {"token": "test-token", "tr_type": "3"},
        "body": {"tr_cd": "NWS", "tr_key": "NWS001"},
    }


def test_news_request_rejects_empty_token() -> None:
    with pytest.raises(ValueError, match="access_token"):
        build_news_request("")


def test_get_news_reconnects_and_resubscribes(monkeypatch, capsys) -> None:
    attempts = []
    sent_subscriptions = []
    retry_delays = []
    terminal_error = RuntimeError("stop test")

    class FakeWebSocket:
        async def send(self, payload):
            sent_subscriptions.append(payload)

        def __aiter__(self):
            async def messages():
                yield '{"body": {"realkey": "news-1"}}'

            return messages()

    class FakeConnection:
        async def __aenter__(self):
            attempts.append(len(attempts) + 1)
            if len(attempts) == 1:
                raise OSError("temporary network failure")
            if len(attempts) == 2:
                return FakeWebSocket()
            raise terminal_error

        async def __aexit__(self, exc_type, exc, traceback):
            return False

    def fake_connect(url, *, open_timeout):
        assert url == realtime.NEWS_WEBSOCKET_URL
        assert open_timeout == 10.0
        return FakeConnection()

    async def fake_sleep(delay):
        retry_delays.append(delay)

    monkeypatch.setattr(client.websockets, "connect", fake_connect)
    monkeypatch.setattr(client.asyncio, "sleep", fake_sleep)

    async def collect_until_terminal_error():
        messages = []
        with pytest.raises(RuntimeError, match="stop test"):
            async for message in realtime.get_news(
                "test-token",
                reconnect_initial_delay=1,
                reconnect_max_delay=4,
                stable_connection_seconds=60,
            ):
                messages.append(message)
        return messages

    messages = asyncio.run(collect_until_terminal_error())

    assert messages == ['{"body": {"realkey": "news-1"}}']
    assert len(attempts) == 3
    assert len(sent_subscriptions) == 1
    assert retry_delays == [1, 2]
    assert "News WebSocket disconnected" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("initial", "maximum", "stable"),
    [(0, 1, 60), (2, 1, 60), (1, 2, -1)],
)
def test_get_news_rejects_invalid_retry_configuration(
    initial: float, maximum: float, stable: float
) -> None:
    async def get_first_message():
        async for _ in realtime.get_news(
            "test-token",
            reconnect_initial_delay=initial,
            reconnect_max_delay=maximum,
            stable_connection_seconds=stable,
        ):
            break

    with pytest.raises(ValueError):
        asyncio.run(get_first_message())
