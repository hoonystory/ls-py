"""MongoDB persistence for news items."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from pymongo import MongoClient
from pymongo.errors import PyMongoError

DEFAULT_MONGODB_URI = "mongodb://localhost:27017"
DEFAULT_MONGODB_DATABASE = "realtime"
DEFAULT_MONGODB_COLLECTION = "nws"


class MongoNewsRepository:
    """Store real-time and full news data as one document per realkey."""

    def __init__(
        self,
        uri: str = DEFAULT_MONGODB_URI,
        database: str = DEFAULT_MONGODB_DATABASE,
        collection: str = DEFAULT_MONGODB_COLLECTION,
    ) -> None:
        if not uri:
            raise ValueError("MongoDB URI must not be empty.")
        if not database:
            raise ValueError("MongoDB database name must not be empty.")
        if not collection:
            raise ValueError("MongoDB collection name must not be empty.")

        self._client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        try:
            self._client.admin.command("ping")
        except PyMongoError:
            self._client.close()
            raise

        self._collection = self._client[database][collection]

    @classmethod
    def from_env(cls) -> "MongoNewsRepository":
        """Create a repository from MongoDB environment settings."""
        return cls(
            uri=os.getenv("MONGODB_URI", DEFAULT_MONGODB_URI).strip(),
            database=os.getenv(
                "MONGODB_DATABASE", DEFAULT_MONGODB_DATABASE
            ).strip(),
            collection=os.getenv(
                "MONGODB_COLLECTION", DEFAULT_MONGODB_COLLECTION
            ).strip(),
        )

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

    def close(self) -> None:
        """Close the underlying MongoDB client."""
        self._client.close()
