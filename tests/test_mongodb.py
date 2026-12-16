"""Tests for generic MongoDB access and news persistence."""

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from pymongo.errors import DuplicateKeyError

from ls_py.storage import futureoption, mongodb, news


def test_mongodb_selects_arbitrary_database_and_collection(monkeypatch) -> None:
    captured = {}

    class FakeClient:
        def __init__(self, uri, **kwargs):
            self.admin = SimpleNamespace(
                command=lambda name: captured.setdefault("ping", name)
            )
            captured["uri"] = uri

        def __getitem__(self, database):
            captured["database"] = database
            return FakeDatabase()

        def close(self):
            captured["closed"] = True

    class FakeDatabase:
        def __getitem__(self, collection):
            captured["collection"] = collection
            return "selected collection"

    monkeypatch.setattr(mongodb, "MongoClient", FakeClient)
    client = mongodb.MongoDB("mongodb://test")

    collection = client.get_collection("market_data", "prices")

    assert collection == "selected collection"
    assert captured["ping"] == "ping"
    assert captured["uri"] == "mongodb://test"
    assert captured["database"] == "market_data"
    assert captured["collection"] == "prices"
    client.close()
    assert captured["closed"] is True


def test_repository_upserts_news_by_realkey() -> None:
    captured = {}

    class FakeCollection:
        def replace_one(self, filter_document, replacement, *, upsert):
            captured["filter"] = filter_document
            captured["replacement"] = replacement
            captured["upsert"] = upsert

    repository = news.MongoNewsRepository(FakeCollection())
    metadata = {
        "realkey": "news-1",
        "date": "20261213",
        "title": "Headline",
        "time": "224543",
    }

    repository.save_news("news-1", metadata, "Full story")

    assert captured["filter"] == {"_id": "news-1"}
    assert captured["replacement"]["_id"] == "news-1"
    assert "realkey" not in captured["replacement"]
    assert captured["replacement"]["date"] == "20261213"
    assert captured["replacement"]["title"] == "Headline"
    assert captured["replacement"]["time"] == "224543"
    assert captured["replacement"]["content"] == "Full story"
    assert "header" not in captured["replacement"]
    assert "realtime" not in captured["replacement"]
    assert "details" not in captured["replacement"]
    assert isinstance(captured["replacement"]["stored_at"], datetime)
    assert captured["replacement"]["stored_at"].tzinfo == timezone.utc
    assert captured["upsert"] is True


def test_mongodb_closes_client_when_connection_check_fails(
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
        mongodb.MongoDB()

    assert clients[0].closed


def test_futureoption_repository_inserts_new_rows_and_skips_duplicates() -> None:
    documents = {}

    class FakeCollection:
        def insert_one(self, document):
            if document["_id"] in documents:
                raise DuplicateKeyError("duplicate _id")
            documents[document["_id"]] = document

    repository = futureoption.MongoFutureOptionMasterRepository(FakeCollection())
    rows = [
        {
            "hname": "C 2701   605.0",
            "shcode": "B0171605",
            "expcode": "KR4B01716053",
            "hprice": "230.85",
        },
        {
            "hname": "F 2703",
            "shcode": "101W3000",
            "expcode": "KR4101W30001",
        },
    ]

    assert repository.save_new_master_rows(rows) == 2
    assert repository.save_new_master_rows(rows) == 0
    assert documents["B0171605"]["_id"] == "B0171605"
    assert documents["B0171605"]["shcode"] == "B0171605"
    assert documents["B0171605"]["hprice"] == "230.85"
    assert len(documents) == 2


@pytest.mark.parametrize(
    "row",
    [
        {"shcode": "B0171605", "expcode": "KR4B01716053"},
        {"hname": "Option", "shcode": "", "expcode": "KR4B01716053"},
        {"hname": "Option", "shcode": "B0171605", "expcode": "  "},
    ],
)
def test_futureoption_repository_rejects_rows_missing_required_fields(row) -> None:
    class FakeCollection:
        def insert_one(self, document):
            pytest.fail("invalid rows must not be inserted")

    repository = futureoption.MongoFutureOptionMasterRepository(FakeCollection())

    with pytest.raises(ValueError, match="hname, shcode, expcode"):
        repository.save_new_master_rows([row])
