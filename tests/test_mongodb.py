"""Tests for MongoDB news persistence."""

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from ls_py.storage import mongodb


def test_repository_upserts_news_by_realkey(monkeypatch) -> None:
    captured = {}

    class FakeCollection:
        def replace_one(self, filter_document, replacement, *, upsert):
            captured["filter"] = filter_document
            captured["replacement"] = replacement
            captured["upsert"] = upsert

    class FakeClient:
        def __init__(self, uri, **kwargs):
            self.closed = False
            self.admin = SimpleNamespace(
                command=lambda name: captured.setdefault("ping", name)
            )
            captured["uri"] = uri
            captured["client_options"] = kwargs

        def __getitem__(self, database):
            captured["database"] = database
            return FakeDatabase()

        def close(self):
            self.closed = True
            captured["closed"] = True

    class FakeDatabase:
        def __getitem__(self, collection):
            captured["collection"] = collection
            return FakeCollection()

    monkeypatch.setattr(mongodb, "MongoClient", FakeClient)
    repository = mongodb.MongoNewsRepository("mongodb://test", "test_db", "news")
    metadata = {
        "realkey": "news-1",
        "date": "20261213",
        "title": "Headline",
        "time": "224543",
    }
    content = "Full story"

    repository.save_news("news-1", metadata, content)

    assert captured["ping"] == "ping"
    assert captured["uri"] == "mongodb://test"
    assert captured["database"] == "test_db"
    assert captured["collection"] == "news"
    assert captured["filter"] == {"_id": "news-1"}
    assert captured["replacement"]["_id"] == "news-1"
    assert "realkey" not in captured["replacement"]
    assert captured["replacement"]["date"] == "20261213"
    assert captured["replacement"]["title"] == "Headline"
    assert captured["replacement"]["time"] == "224543"
    assert captured["replacement"]["content"] == content
    assert "header" not in captured["replacement"]
    assert "realtime" not in captured["replacement"]
    assert "details" not in captured["replacement"]
    assert isinstance(captured["replacement"]["stored_at"], datetime)
    assert captured["replacement"]["stored_at"].tzinfo == timezone.utc
    assert captured["upsert"] is True


def test_repository_closes_client_when_connection_check_fails(
    monkeypatch,
) -> None:
    class FakeClient:
        def __init__(self, uri, **kwargs):
            self.admin = SimpleNamespace(
                command=lambda _: (_ for _ in ()).throw(
                    mongodb.PyMongoError("offline")
                )
            )
            self.closed = False

        def close(self):
            self.closed = True

    clients = []

    def create_client(uri, **kwargs):
        client = FakeClient(uri, **kwargs)
        clients.append(client)
        return client

    monkeypatch.setattr(mongodb, "MongoClient", create_client)

    with pytest.raises(mongodb.PyMongoError, match="offline"):
        mongodb.MongoNewsRepository()

    assert clients[0].closed
