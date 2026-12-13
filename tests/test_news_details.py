"""Tests for the LS OpenAPI news detail request."""

from types import SimpleNamespace

import pytest

from ls_py.news import details


def test_get_news_detail_posts_t3102_request(monkeypatch) -> None:
    expected_response = {"t3102OutBlock": {"title": "Market update"}}
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: expected_response,
        )

    monkeypatch.setattr(details.requests, "post", fake_post)

    result = details.get_news_detail("test-token", "news-number")

    assert result == expected_response
    assert captured["url"] == details.NEWS_DETAIL_URL
    assert captured["headers"]["authorization"] == "Bearer test-token"
    assert captured["headers"]["tr_cd"] == "t3102"
    assert captured["json"] == {
        "t3102InBlock": {"sNewsno": "news-number"}
    }


@pytest.mark.parametrize(
    ("access_token", "news_number", "missing"),
    [("", "news-number", "access_token"), ("test-token", "", "news_number")],
)
def test_get_news_detail_rejects_empty_parameters(
    access_token: str, news_number: str, missing: str
) -> None:
    with pytest.raises(ValueError, match=missing):
        details.get_news_detail(access_token, news_number)
