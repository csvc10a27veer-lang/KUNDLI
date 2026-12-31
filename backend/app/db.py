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
    _client = AsyncMongoClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=15000,
        connectTimeoutMS=15000,
        socketTimeoutMS=30000,
        maxIdleTimeMS=45000,
        retryReads=True,
        retryWrites=True,
    )
    _db = _client[settings.mongodb_db_name]
    _gridfs = AsyncGridFSBucket(_db, bucket_name="kundli_pdfs")
    try:
        await _client.admin.command("ping")
        await ensure_indexes(_db)
        logger.info("MongoDB connected (db=%s)", settings.mongodb_db_name)
    except Exception as exc:
        logger.warning(
            "MongoDB unreachable at startup (will retry on incoming requests): %s: %s",
            type(exc).__name__,
            exc,
        )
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

    # Cashfree payment orders & webhook deduplication indexes
    await db["payment_orders"].create_index([("order_id", ASCENDING)], unique=True)
    await db["payment_orders"].create_index(
        [("user_id", ASCENDING), ("client_request_id", ASCENDING)],
        unique=True,
    )
    await db["payment_orders"].create_index(
        [("user_id", ASCENDING), ("gateway_environment", ASCENDING)],
        unique=True,
        partialFilterExpression={"open_checkout": True},
        name="uniq_open_checkout_per_user_env",
    )
    expected_cf_partial = {"cf_order_id": {"$type": "string", "$gt": ""}}
    existing_po_indexes = await db["payment_orders"].index_information()
    existing_cf_idx = existing_po_indexes.get("uniq_cf_order_per_env")
    if existing_cf_idx is not None and (
        existing_cf_idx.get("sparse")
        or existing_cf_idx.get("partialFilterExpression") != expected_cf_partial
    ):
        await db["payment_orders"].drop_index("uniq_cf_order_per_env")

    await db["payment_orders"].create_index(
        [("gateway_environment", ASCENDING), ("cf_order_id", ASCENDING)],
        unique=True,
        partialFilterExpression=expected_cf_partial,
        name="uniq_cf_order_per_env",
    )
    await db["payment_orders"].create_index([("idempotency_key", ASCENDING)], unique=True)
    await db["payment_orders"].create_index(
        [("open_checkout", ASCENDING), ("next_reconcile_at", ASCENDING)]
    )
    await db["payment_orders"].create_index(
        [("fulfillment_status", ASCENDING), ("updated_at", DESCENDING)]
    )
    await db["payment_webhook_events"].create_index([("event_key", ASCENDING)], unique=True)
    await db["payment_webhook_events"].create_index([("order_id", ASCENDING)])
