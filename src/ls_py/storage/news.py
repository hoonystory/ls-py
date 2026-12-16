"""Persistence for real-time news articles."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from pymongo.collection import Collection

from ls_py.storage.mongodb import MongoDB

DEFAULT_NEWS_DATABASE = "realtime"
DEFAULT_NEWS_COLLECTION = "nws"


class MongoNewsRepository:
    """Store complete news documents in a MongoDB collection."""

    def __init__(self, collection: Collection[dict[str, Any]]) -> None:
        self._collection = collection

    @classmethod
    def from_env(cls, mongodb: MongoDB) -> MongoNewsRepository:
        """Select the configured news collection from a MongoDB connection."""
        database = os.getenv(
            "MONGODB_DATABASE", DEFAULT_NEWS_DATABASE
        ).strip()
        collection = os.getenv(
            "MONGODB_COLLECTION", DEFAULT_NEWS_COLLECTION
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
