"""Database connection management and persistent JSON-backed in-memory fallback."""

from __future__ import annotations

import copy
import json
import logging
import os
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from app.core.config import BASE_DIR, settings

logger = logging.getLogger(__name__)


class InMemoryCursor:
    """Async cursor mimicking PyMongo's AsyncCursor API."""

    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = docs
        self._sort_key: str | None = None
        self._sort_dir: int = 1
        self._skip: int = 0
        self._limit: int | None = None

    def sort(self, key_or_list: str | list[tuple[str, int]], direction: int = 1) -> InMemoryCursor:
        if isinstance(key_or_list, list) and key_or_list:
            self._sort_key, self._sort_dir = key_or_list[0]
        elif isinstance(key_or_list, str):
            self._sort_key = key_or_list
            self._sort_dir = direction
        return self

    def skip(self, count: int) -> InMemoryCursor:
        self._skip = max(0, count)
        return self

    def limit(self, count: int) -> InMemoryCursor:
        self._limit = count
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        docs = [copy.deepcopy(d) for d in self._docs]
        if self._sort_key:
            docs.sort(
                key=lambda item: (item.get(self._sort_key) is None, item.get(self._sort_key, "")),
                reverse=(self._sort_dir < 0),
            )
        if self._skip:
            docs = docs[self._skip :]
        effective_limit = self._limit if self._limit is not None else length
        if effective_limit is not None and effective_limit > 0:
            docs = docs[:effective_limit]
        return docs


class InMemoryInsertResult:
    def __init__(self, inserted_id: str) -> None:
        self.inserted_id = inserted_id


class InMemoryUpdateResult:
    def __init__(self, matched_count: int, modified_count: int) -> None:
        self.matched_count = matched_count
        self.modified_count = modified_count


class InMemoryDeleteResult:
    def __init__(self, deleted_count: int) -> None:
        self.deleted_count = deleted_count


class InMemoryCollection:
    """Async collection mimicking a subset of PyMongo's AsyncCollection."""

    def __init__(
        self,
        name: str,
        initial_docs: list[dict[str, Any]] | None = None,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        self.name = name
        self._docs: list[dict[str, Any]] = copy.deepcopy(initial_docs) if initial_docs else []
        self._unique_fields: set[str] = set()
        self._on_change = on_change

    async def create_index(self, field: str | list[tuple[str, int]], unique: bool = False, **_: Any) -> str:
        field_name = field[0][0] if isinstance(field, list) else field
        if unique:
            self._unique_fields.add(field_name)
        return f"{field_name}_1"

    def _matches(self, doc: dict[str, Any], query: dict[str, Any]) -> bool:
        for key, value in query.items():
            if doc.get(key) != value:
                return False
        return True

    def _persist(self) -> None:
        if self._on_change is not None:
            self._on_change()

    async def insert_one(self, document: dict[str, Any]) -> InMemoryInsertResult:
        doc = copy.deepcopy(document)
        if "_id" not in doc or doc["_id"] is None:
            doc["_id"] = uuid4().hex
        for u_field in self._unique_fields:
            val = doc.get(u_field)
            if val is not None and any(existing.get(u_field) == val for existing in self._docs):
                raise DuplicateKeyError(f"Duplicate value for unique index field '{u_field}'")
        self._docs.append(doc)
        self._persist()
        return InMemoryInsertResult(doc["_id"])

    async def find_one(self, query: dict[str, Any] | None = None) -> dict[str, Any] | None:
        query = query or {}
        for doc in self._docs:
            if self._matches(doc, query):
                return copy.deepcopy(doc)
        return None

    def find(self, query: dict[str, Any] | None = None) -> InMemoryCursor:
        query = query or {}
        matched = [doc for doc in self._docs if self._matches(doc, query)]
        return InMemoryCursor(matched)

    async def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> InMemoryUpdateResult:
        for doc in self._docs:
            if self._matches(doc, query):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        doc[k] = copy.deepcopy(v)
                self._persist()
                return InMemoryUpdateResult(1, 1)
        return InMemoryUpdateResult(0, 0)

    async def delete_one(self, query: dict[str, Any]) -> InMemoryDeleteResult:
        for idx, doc in enumerate(self._docs):
            if self._matches(doc, query):
                self._docs.pop(idx)
                self._persist()
                return InMemoryDeleteResult(1)
        return InMemoryDeleteResult(0)

    async def count_documents(self, query: dict[str, Any] | None = None) -> int:
        query = query or {}
        return sum(1 for doc in self._docs if self._matches(doc, query))


class InMemoryDatabase:
    """In-memory database container with optional atomic JSON file persistence."""

    def __init__(self, persist_path: Path | None = None) -> None:
        self._persist_path = persist_path
        self._collections: dict[str, InMemoryCollection] = {}
        if self._persist_path is not None:
            self._load_from_disk()

    def _load_from_disk(self) -> None:
        if self._persist_path is None or not self._persist_path.exists():
            return
        try:
            raw = json.loads(self._persist_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for col_name, docs in raw.items():
                    if isinstance(docs, list):
                        self._collections[col_name] = InMemoryCollection(
                            col_name,
                            initial_docs=docs,
                            on_change=self._save_to_disk,
                        )
        except Exception as exc:
            logger.warning("Could not load local JSON DB (%s): %s", self._persist_path, exc)

    def _save_to_disk(self) -> None:
        if self._persist_path is None:
            return
        try:
            self._persist_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {name: col._docs for name, col in self._collections.items()}
            tmp_path = self._persist_path.with_suffix(f"{self._persist_path.suffix}.tmp")
            tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            os.replace(tmp_path, self._persist_path)
        except Exception as exc:
            logger.warning("Failed to persist local JSON DB (%s): %s", self._persist_path, exc)

    def __getitem__(self, name: str) -> InMemoryCollection:
        if name not in self._collections:
            self._collections[name] = InMemoryCollection(
                name,
                on_change=self._save_to_disk if self._persist_path is not None else None,
            )
        return self._collections[name]

    def __getattr__(self, name: str) -> InMemoryCollection:
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]


class _DBState:
    client: AsyncMongoClient | None = None
    db: Any = None
    mode: str = "uninitialized"
    detail: str = ""
    json_persistence: bool = False


_state = _DBState()


def _resolve_local_db_path() -> Path | None:
    raw = os.getenv("LOCAL_DB_FILE", settings.LOCAL_DB_FILE).strip()
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


async def _ensure_indexes(db: Any) -> None:
    await db["users"].create_index([("email", ASCENDING)], unique=True)
    await db["resumes"].create_index([("user_id", ASCENDING)])
    await db["resumes"].create_index([("share_slug", ASCENDING)])
    await db["ats_analyses"].create_index([("user_id", ASCENDING)])


async def connect_db() -> Any:
    """Initialize MongoDB connection or fall back to JSON-persisted local storage."""
    mode = os.getenv("DB_MODE", settings.DB_MODE).strip().lower()
    persist_path = _resolve_local_db_path()

    if mode == "memory":
        _state.client = None
        _state.db = InMemoryDatabase(persist_path=persist_path)
        _state.mode = "memory"
        _state.json_persistence = persist_path is not None
        _state.detail = (
            f"Local JSON persistence ({persist_path.name})"
            if persist_path is not None
            else "Configured DB_MODE=memory (ephemeral)"
        )
        await _ensure_indexes(_state.db)
        return _state.db

    try:
        client: AsyncMongoClient = AsyncMongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=3000,
        )
        await client.admin.command("ping")
        db = client[settings.MONGODB_DB_NAME]
        await _ensure_indexes(db)
        _state.client = client
        _state.db = db
        _state.mode = "mongodb"
        _state.json_persistence = False
        _state.detail = f"Connected to MongoDB ({settings.MONGODB_DB_NAME})"
        logger.info(_state.detail)
        return _state.db
    except Exception as exc:
        if mode == "mongodb" or not settings.ALLOW_IN_MEMORY_FALLBACK:
            raise RuntimeError(f"Failed to connect to MongoDB: {exc}") from exc

        logger.warning("MongoDB unavailable (%s); falling back to local storage.", exc)
        _state.client = None
        _state.db = InMemoryDatabase(persist_path=persist_path)
        _state.mode = "memory_fallback"
        _state.json_persistence = persist_path is not None
        _state.detail = (
            f"Local JSON fallback active ({persist_path.name}); MongoDB unreachable: {type(exc).__name__}"
            if persist_path is not None
            else f"In-memory fallback active (MongoDB unreachable: {type(exc).__name__})"
        )
        await _ensure_indexes(_state.db)
        return _state.db


async def close_db() -> None:
    """Close active database client if any."""
    if _state.client is not None:
        await _state.client.close()
        _state.client = None
    _state.db = None
    _state.mode = "closed"
    _state.detail = ""
    _state.json_persistence = False


def get_db() -> Any:
    """Return active database instance."""
    if _state.db is None:
        raise RuntimeError("Database is not initialized. Call connect_db() first.")
    return _state.db


def get_db_status() -> dict[str, Any]:
    """Return current database mode, persistence flag, and connection detail."""
    return {
        "mode": _state.mode,
        "json_persistence": _state.json_persistence,
        "detail": _state.detail,
    }


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert Mongo-style _id field to id without mutating input."""
    if doc is None:
        return None
    out = dict(doc)
    if "_id" in out:
        out["id"] = str(out.pop("_id"))
    return out
