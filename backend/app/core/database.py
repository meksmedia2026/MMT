"""MongoDB connection, indexes and document helpers."""
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
from pymongo.errors import ConfigurationError as MongoAddressError
from pymongo.errors import ConnectionFailure, OperationFailure

from app.core.config import ConfigurationError, get_settings

_client: AsyncMongoClient | None = None


def get_client() -> AsyncMongoClient:
    global _client
    if _client is None:
        _client = AsyncMongoClient(get_settings().mongo_uri, serverSelectionTimeoutMS=10000, tz_aware=True)
    return _client


def get_db():
    return get_client()[get_settings().mongo_db_name]


async def close_db() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None


@contextmanager
def readable_errors():
    """Replace long driver errors during the start with one sentence that says what to correct."""
    try:
        yield
    except OperationFailure as exc:
        text = str(exc).lower()
        if exc.code == 18 or "bad auth" in text or "authentication failed" in text:
            reason = "MongoDB refused the username or password in MONGO_URI"
        elif exc.code == 13 or "not authorized" in text or "not allowed" in text:
            reason = "The MongoDB user in MONGO_URI may not write. In Atlas give it the readWriteAnyDatabase role"
        else:
            raise
    except ConnectionFailure:
        reason = "MongoDB did not answer. In Atlas open Network Access and allow this server's addresses"
    except (MongoAddressError, ValueError):
        reason = "MONGO_URI is not a valid MongoDB address. Special characters in the password must be URL-encoded"
    else:
        return
    raise ConfigurationError(reason)


async def prepare() -> None:
    """Check the connection and the user's rights, and create the indexes."""
    with readable_errors():
        await get_client().admin.command("ping")
        await ensure_indexes()


async def ensure_indexes() -> None:
    db = get_db()
    await db.admins.create_index("email", unique=True)
    await db.services.create_index("slug", unique=True)
    await db.services.create_index([("order", ASCENDING)])
    await db.media.create_index("slug", unique=True)
    await db.media.create_index([("published", ASCENDING), ("created_at", DESCENDING)])
    await db.testimonials.create_index([("approved", ASCENDING), ("created_at", DESCENDING)])
    await db.messages.create_index([("created_at", DESCENDING)])
    await db.quote_requests.create_index([("created_at", DESCENDING)])
    await db.materials.create_index("name_key", unique=True)
    await db.quotations.create_index("number", unique=True)
    await db.quotations.create_index([("year", DESCENDING), ("month", DESCENDING), ("issue_date", DESCENDING)])
    await db.throttles.create_index("expires_at", expireAfterSeconds=0)
    await db.visits.create_index([("day", ASCENDING), ("path", ASCENDING)], unique=True)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def object_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail="Not found")


def serialize(value: Any) -> Any:
    """Convert a Mongo document into plain JSON values, exposing _id as id."""
    if isinstance(value, dict):
        return {("id" if k == "_id" else k): serialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize(v) for v in value]
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value
