"""MongoDB persistence for news items."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

DEFAULT_MONGODB_URI = "mongodb://localhost:27017"
DEFAULT_MONGODB_DATABASE = "realtime"
DEFAULT_MONGODB_COLLECTION = "nws"


class MongoDB:
    """Manage a MongoDB connection and provide access to any collection."""

    def __init__(
        self,
        uri: str = DEFAULT_MONGODB_URI,
    ) -> None:
        if not uri:
            raise ValueError("MongoDB URI must not be empty.")

        self._client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        try:
            self._client.admin.command("ping")
        except PyMongoError:
            self._client.close()
            raise

    @classmethod
    def from_env(cls) -> MongoDB:
        """Create a MongoDB connection using the configured URI."""
        uri = os.getenv("MONGODB_URI", DEFAULT_MONGODB_URI).strip()
        return cls(uri=uri)

    def get_collection(
        self, database: str, collection: str
    ) -> Collection[dict[str, Any]]:
        """Return a collection by database and collection name."""
        if not database:
            raise ValueError("MongoDB database name must not be empty.")
        if not collection:
            raise ValueError("MongoDB collection name must not be empty.")
        return self._client[database][collection]

    def close(self) -> None:
        """Close the underlying MongoDB client."""
        self._client.close()


class MongoNewsRepository:
    """Store complete news documents in a MongoDB collection."""

    def __init__(self, collection: Collection[dict[str, Any]]) -> None:
        self._collection = collection

    @classmethod
    def from_env(cls, mongodb: MongoDB) -> MongoNewsRepository:
        """Select the configured news collection from a MongoDB connection."""
        database = os.getenv(
            "MONGODB_DATABASE", DEFAULT_MONGODB_DATABASE
        ).strip()
        collection = os.getenv(
            "MONGODB_COLLECTION", DEFAULT_MONGODB_COLLECTION
        ).strip()
        return cls(mongodb.get_collection(database, collection))

    def save_news(
        self,
        news_number: str,
        news_metadata: dict[str, Any],
        content: str,
    ) -> None:
        """Upsert one news document with metadata fields and joined content."""
        if not news_number:
            raise ValueError("news_number must not be empty.")
        if not isinstance(news_metadata, dict):
            raise TypeError("news_metadata must be a dictionary.")
        if not isinstance(content, str):
            raise TypeError("content must be a string.")

        document = dict(news_metadata)
        document.pop("realkey", None)
        document.update(
            {
                "_id": news_number,
                "content": content,
                "stored_at": datetime.now(timezone.utc),
            }
        )
        self._collection.replace_one(
            {"_id": news_number},
            document,
            upsert=True,
        )
