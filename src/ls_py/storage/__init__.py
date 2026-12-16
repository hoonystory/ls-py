"""Persistence adapters for application data."""

from ls_py.storage.futureoption import MongoFutureOptionMasterRepository
from ls_py.storage.mongodb import MongoDB
from ls_py.storage.news import MongoNewsRepository

__all__ = [
    "MongoDB",
    "MongoFutureOptionMasterRepository",
    "MongoNewsRepository",
]
