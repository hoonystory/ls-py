"""Tests for NWS real-time news request construction."""

import pytest

from ls_py.news.realtime import build_news_request


def test_news_request_includes_nws_subscription_and_token() -> None:
    assert build_news_request("test-token") == {
        "header": {"token": "test-token", "tr_type": "3"},
        "body": {"tr_cd": "NWS", "tr_key": "NWS001"},
    }


def test_news_request_rejects_empty_token() -> None:
    with pytest.raises(ValueError, match="access_token"):
        build_news_request("")
