"""Tests for the real-time news command entrypoint."""

import asyncio
import json
import time
from types import SimpleNamespace

from ls_py.news import __main__ as news_runner
from ls_py.news import details as news_details


def test_main_queues_news_and_prints_detail_responses(
    monkeypatch, capsys
) -> None:
    credentials = object()
    monkeypatch.setattr(
        news_runner.Credentials, "from_env", lambda: credentials
    )

    class FakeLoginClient:
        def __init__(self, actual_credentials) -> None:
            assert actual_credentials is credentials

        def login(self):
            return SimpleNamespace(access_token="test-token")

    saved = []

    class FakeRepository:
        @classmethod
        def from_env(cls, mongodb):
            return cls()

        def save_news(self, news_number, realtime_news, detail):
            saved.append((news_number, realtime_news, detail))

        def close(self):
            pass

    class FakeMongoDB:
        @classmethod
        def from_env(cls):
            return cls()

        def close(self):
            pass

    async def fake_get_news(access_token):
        assert access_token == "test-token"
        yield json.dumps({"body": None})
        yield json.dumps(
            {
                "header": {},
                "body": {
                    "realkey": "news-1",
                    "title": "First headline",
                },
            }
        )
        yield json.dumps(
            {
                "header": {},
                "body": {
                    "realkey": "news-2",
                    "title": "Second headline",
                },
            }
        )

    requested = []

    def fake_get_news_detail(access_token, news_number):
        assert access_token == "test-token"
        requested.append((news_number, time.monotonic()))
        return {
            "t3102OutBlock1": [{"sBody": "t3102OutBlock1  Full story"}],
            "t3102OutBlock2": {"sTitle": "garbled title"},
        }

    monkeypatch.setattr(news_runner, "LoginClient", FakeLoginClient)
    monkeypatch.setattr(news_runner, "MongoDB", FakeMongoDB)
    monkeypatch.setattr(news_runner, "MongoNewsRepository", FakeRepository)
    monkeypatch.setattr(news_runner, "get_news", fake_get_news)
    monkeypatch.setattr(news_details, "get_news_detail", fake_get_news_detail)
    monkeypatch.setattr(news_details, "NEWS_DETAIL_REQUEST_INTERVAL", 0.01)

    asyncio.run(news_runner.main())

    output = capsys.readouterr().out
    assert "Realtime news:" in output
    assert "News detail (news-1):" in output
    assert "News detail (news-2):" in output
    assert "Full story" in output
    assert [news_number for news_number, _ in requested] == ["news-1", "news-2"]
    assert requested[1][1] - requested[0][1] >= 0.01
    assert [news_number for news_number, _, _ in saved] == ["news-1", "news-2"]
    assert saved[0][1]["title"] == "First headline"
    assert saved[0][2] == "Full story"
