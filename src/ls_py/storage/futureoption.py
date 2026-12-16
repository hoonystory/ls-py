"""Persistence for futures and options master data."""

from __future__ import annotations

from typing import Any

from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

from ls_py.storage.mongodb import MongoDB

FUTUREOPTION_MASTER_DATABASE = "future-option"
FUTUREOPTION_MASTER_COLLECTION = "master"
REQUIRED_MASTER_FIELDS = ("hname", "shcode", "expcode")


class MongoFutureOptionMasterRepository:
    """Insert new master instruments using their shcode as MongoDB _id."""

    def __init__(self, collection: Collection[dict[str, Any]]) -> None:
        self._collection = collection

    @classmethod
    def from_mongodb(
        cls, mongodb: MongoDB
    ) -> MongoFutureOptionMasterRepository:
        """Select the fixed future-option master collection."""
        return cls(
            mongodb.get_collection(
                FUTUREOPTION_MASTER_DATABASE,
                FUTUREOPTION_MASTER_COLLECTION,
            )
        )

    def save_new_master_rows(
        self, rows: list[dict[str, Any]]
    ) -> int:
        """Insert unseen rows and return the number inserted.

        Existing documents are left unchanged. Each row must include non-empty
        hname, shcode, and expcode values.
        """
        documents = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise TypeError(f"Master row {index} must be a dictionary.")
            if any(
                not isinstance(row.get(field), str) or not row[field].strip()
                for field in REQUIRED_MASTER_FIELDS
            ):
                raise ValueError(
                    f"Master row {index} must include non-empty string values "
                    f"for {', '.join(REQUIRED_MASTER_FIELDS)}."
                )
            document = dict(row)
            document["_id"] = row["shcode"]
            documents.append(document)

        inserted_count = 0
        for document in documents:
            try:
                self._collection.insert_one(document)
            except DuplicateKeyError:
                continue
            inserted_count += 1
        return inserted_count
