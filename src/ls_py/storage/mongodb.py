"""Generic MongoDB connection management."""

from __future__ import annotations

import os
from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

DEFAULT_MONGODB_URI = "mongodb://localhost:27017"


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
