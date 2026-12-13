"""Persistence adapters for application data."""

from ls_py.storage.mongodb import MongoDB, MongoNewsRepository

__all__ = ["MongoDB", "MongoNewsRepository"]
