"""MongoDB async client, GridFS bucket, and index management."""

import logging
from gridfs import AsyncGridFSBucket
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
# pyrefly: ignore[missing-import]
from pymongo.asynchronous.database import AsyncDatabase

from app.config import Settings

logger = logging.getLogger("vjsp.db")

_client: AsyncMongoClient | None = None
_db: AsyncDatabase | None = None
_gridfs: AsyncGridFSBucket | None = None


async def connect_db(settings: Settings) -> AsyncDatabase:
    """Initialize MongoDB connection using MONGODB_URI, verify with ping, and ensure indexes."""
    global _client, _db, _gridfs
    _client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    await _client.admin.command("ping")
    _db = _client[settings.mongodb_db_name]
    _gridfs = AsyncGridFSBucket(_db, bucket_name="kundli_pdfs")
    await ensure_indexes(_db)
    logger.info("MongoDB connected (db=%s)", settings.mongodb_db_name)
    return _db


async def close_db() -> None:
    """Close MongoDB connection cleanly."""
    global _client, _db, _gridfs
    if _client is not None:
        await _client.close()
    _client = None
    _db = None
    _gridfs = None


def get_db() -> AsyncDatabase:
    if _db is None:
        raise RuntimeError("Database connection is not initialized.")
    return _db


def get_gridfs() -> AsyncGridFSBucket:
    if _gridfs is None:
        raise RuntimeError("GridFS bucket is not initialized.")
    return _gridfs


async def ensure_indexes(db: AsyncDatabase) -> None:
    """Create indexes required for authentication, sessions, search, and temp expiry."""
    await db["users"].create_index([("username", ASCENDING)], unique=True)
    await db["users"].create_index([("email", ASCENDING)], unique=True)
    await db["users"].create_index([("mobile", ASCENDING)])
    await db["users"].create_index([("created_at", DESCENDING)])

    await db["plans"].create_index([("slug", ASCENDING)], unique=True)

    await db["coupons"].create_index([("code", ASCENDING)], unique=True)
    await db["coupons"].create_index([("is_active", ASCENDING)])
    await db["coupons"].create_index([("expires_at", ASCENDING)])

    await db["sessions"].create_index([("session_id", ASCENDING)], unique=True)
    await db["sessions"].create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)

    await db["kundlis"].create_index([("saved_name", ASCENDING)])
    await db["kundlis"].create_index([("person_name", ASCENDING)])
    await db["kundlis"].create_index([("created_at", DESCENDING)])
    await db["kundlis"].create_index([("created_by.user_id", ASCENDING)])

    await db["temp_kundlis"].create_index([("temp_id", ASCENDING)], unique=True)
    await db["temp_kundlis"].create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
