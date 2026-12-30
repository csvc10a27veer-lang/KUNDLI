"""Shared Cashfree verification, atomic fulfillment, receipt recovery, and reconciliation."""

from datetime import datetime, timedelta, timezone
import logging
import secrets
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.config import Settings
from app.services.cashfree_service import (
    CashfreeApiError,
    verify_order_and_payments,
)

logger = logging.getLogger("vjsp.payments")

FULFILLMENT_LEASE_SECONDS = 60
RECONCILE_LEASE_SECONDS = 60
MAX_CAS_RETRIES = 6


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _compute_backoff_seconds(attempts: int) -> int:
    return min(1920, (2 ** min(max(attempts, 0), 6)) * 30)


def _merge_attempts(existing: list[dict], incoming: list[dict]) -> list[dict]:
    """Merge normalized payment attempts keyed by cf_payment_id (preserving failure->success history)."""
    by_id: dict[str, dict] = {}
    ordered_keys: list[str] = []
    for item in (existing or []) + (incoming or []):
        if not isinstance(item, dict):
            continue
        key = str(item.get("cf_payment_id") or f"anon_{len(ordered_keys)}")
        if key not in by_id:
            ordered_keys.append(key)
        by_id[key] = dict(item)
    return [by_id[k] for k in ordered_keys]


async def _acquire_fulfillment_claim(
    db: AsyncDatabase,
    order_id: str,
    now: datetime,
) -> tuple[str | None, dict | None]:
    """Atomically claim fulfillment ownership with a recoverable lease token."""
    token = f"ful_{secrets.token_hex(8)}"
    lease_until = now + timedelta(seconds=FULFILLMENT_LEASE_SECONDS)
    claimed = await db["payment_orders"].find_one_and_update(
        {
            "order_id": order_id,
            "payment_status": "COMPLETED",
            "$or": [
                {"fulfillment_status": {"$in": ["PENDING", "FAILED"]}},
                {"fulfillment_status": "PROCESSING", "fulfillment_lease_until": {"$lte": now}},
                {"fulfillment_status": "PROCESSING", "fulfillment_lease_until": {"$exists": False}},
            ],
        },
        {
            "$set": {
                "fulfillment_status": "PROCESSING",
                "fulfillment_token": token,
                "fulfillment_lease_until": lease_until,
                "updated_at": now,
            }
        },
        return_document=True,
    )
    if not claimed:
        return None, None
    return token, claimed


async def _record_coupon_redemption(
    db: AsyncDatabase,
    order_doc: dict,
    now: datetime,
) -> None:
    """Idempotently record coupon usage after an order's membership is fulfilled."""
    code = str(order_doc.get("coupon_code") or "").strip().upper()
    if not code:
        return
    order_id = str(order_doc.get("order_id") or "")
    uid = str(order_doc.get("user_id") or "")
    user_doc = (
        await db["users"].find_one({"_id": ObjectId(uid)}, {"full_name": 1, "email": 1})
        if ObjectId.is_valid(uid)
        else None
    )
    orig_paise = int(order_doc.get("original_amount_paise") or order_doc.get("amount_paise") or 0)
    disc_paise = int(order_doc.get("discount_amount_paise") or 0)
    final_paise = int(order_doc.get("amount_paise") or 0)

    await db["coupons"].update_one(
        {"code": code, "redemptions.order_id": {"$ne": order_id}},
        {
            "$inc": {"redemption_count": 1},
            "$push": {
                "redemptions": {
                    "order_id": order_id,
                    "user_id": uid,
                    "user_name": str((user_doc or {}).get("full_name") or ""),
                    "user_email": str((user_doc or {}).get("email") or ""),
                    "plan_slug": str(order_doc.get("plan_slug") or ""),
                    "original_amount": round(orig_paise / 100.0, 2),
                    "discount_amount": round(disc_paise / 100.0, 2),
                    "final_amount": round(final_paise / 100.0, 2),
                    "redeemed_at": now,
                }
            },
            "$set": {"updated_at": now},
        },
    )


async def _finalize_order_fenced(
    db: AsyncDatabase,
    order_id: str,
    token: str,
    updates: dict,
) -> bool:
    """Apply final fulfillment state ONLY if this worker still holds the active claim token."""
    res = await db["payment_orders"].find_one_and_update(
        {"order_id": order_id, "fulfillment_token": token},
        {"$set": updates},
        return_document=True,
    )
    return res is not None


async def fulfill_completed_order(
    db: AsyncDatabase,
    order_id: str,
    *,
    now: datetime | None = None,
) -> dict | None:
    """Atomically apply membership + durable per-order receipt on standalone MongoDB.

    Guarantees:
    - Idempotent across retries and crashes after the user document update.
    - Recovers the exact original receipt from ``users.payment_receipts[order_id]``
      even if a later renewal subsequently extended ``users.membership_expires_at``.
    - Uses versioned CAS loop so two concurrent distinct renewals preserve both terms.
    - Legacy users missing ``membership_version`` / ``admin_membership_revision`` /
      ``payment_receipts`` are handled safely.
    - If an admin granted or revoked membership after checkout started
      (``admin_membership_revision != expected_admin_membership_revision``),
      preserves the verified payment and moves fulfillment to ``NEEDS_REVIEW``.
    """
    now = now or datetime.now(timezone.utc)
    token, order_doc = await _acquire_fulfillment_claim(db, order_id, now)
    if not token or not order_doc:
        return await db["payment_orders"].find_one({"order_id": order_id})

    user_id = order_doc["user_id"]
    try:
        user_oid = ObjectId(user_id)
    except Exception:
        await _finalize_order_fenced(
            db,
            order_id,
            token,
            {
                "fulfillment_status": "NEEDS_REVIEW",
                "review_reason": "invalid_user_id",
                "open_checkout": False,
                "fulfillment_lease_until": None,
                "updated_at": now,
            },
        )
        return await db["payment_orders"].find_one({"order_id": order_id})

    plan_slug = order_doc["plan_slug"]
    billing_cycle = order_doc["billing_cycle"]
    duration_days = int(order_doc["duration_days"])
    expected_admin_rev = int(order_doc.get("expected_admin_membership_revision", 0))
    receipt_key = f"payment_receipts.{order_id}"

    for _ in range(MAX_CAS_RETRIES):
        user_doc = await db["users"].find_one({"_id": user_oid})
        if not user_doc:
            await _finalize_order_fenced(
                db,
                order_id,
                token,
                {
                    "fulfillment_status": "NEEDS_REVIEW",
                    "review_reason": "user_not_found",
                    "open_checkout": False,
                    "fulfillment_lease_until": None,
                    "updated_at": now,
                },
            )
            return await db["payment_orders"].find_one({"order_id": order_id})

        # Crash recovery: if receipt was already durably applied to user, restore it without re-extending.
        existing_receipts = user_doc.get("payment_receipts") or {}
        if isinstance(existing_receipts, dict) and order_id in existing_receipts:
            rcpt = existing_receipts[order_id]
            await _finalize_order_fenced(
                db,
                order_id,
                token,
                {
                    "fulfillment_status": "COMPLETED",
                    "open_checkout": False,
                    "applied_at": _as_utc(rcpt.get("applied_at")) or now,
                    "membership_expires_at_before": _as_utc(rcpt.get("expires_at_before")),
                    "membership_expires_at_after": _as_utc(rcpt.get("expires_at_after")),
                    "fulfilled_at": now,
                    "fulfillment_lease_until": None,
                    "fulfillment_error": "",
                    "updated_at": now,
                },
            )
            return await db["payment_orders"].find_one({"order_id": order_id})

        cur_admin_rev = int(user_doc.get("admin_membership_revision", 0))
        if cur_admin_rev != expected_admin_rev:
            await _finalize_order_fenced(
                db,
                order_id,
                token,
                {
                    "fulfillment_status": "NEEDS_REVIEW",
                    "review_reason": "admin_membership_changed_during_checkout",
                    "open_checkout": False,
                    "fulfillment_lease_until": None,
                    "updated_at": now,
                },
            )
            return await db["payment_orders"].find_one({"order_id": order_id})

        cur_plan = user_doc.get("plan") or "free"
        cur_expiry = _as_utc(user_doc.get("membership_expires_at"))
        is_active_paid = cur_plan in ("personal", "business") and cur_expiry is not None and cur_expiry > now

        # Extend from existing expiry on same-plan early renewal; start from now otherwise.
        base_time = cur_expiry if (is_active_paid and cur_plan == plan_slug and cur_expiry is not None) else now
        new_expiry = base_time + timedelta(days=duration_days)

        has_ver = "membership_version" in user_doc
        cur_ver = int(user_doc.get("membership_version", 0))
        ver_filter: dict = {"membership_version": cur_ver} if has_ver else {"$or": [{"membership_version": 0}, {"membership_version": {"$exists": False}}]}

        has_admin_rev = "admin_membership_revision" in user_doc
        admin_rev_filter: dict = (
            {"admin_membership_revision": cur_admin_rev}
            if has_admin_rev
            else {"$or": [{"admin_membership_revision": 0}, {"admin_membership_revision": {"$exists": False}}]}
        )

        user_filter: dict = {
            "_id": user_oid,
            receipt_key: {"$exists": False},
            "$and": [ver_filter, admin_rev_filter],
        }
        receipt_doc = {
            "order_id": order_id,
            "plan_slug": plan_slug,
            "billing_cycle": billing_cycle,
            "duration_days": duration_days,
            "applied_at": now,
            "expires_at_before": cur_expiry,
            "expires_at_after": new_expiry,
        }
        updated_user = await db["users"].find_one_and_update(
            user_filter,
            {
                "$set": {
                    "plan": plan_slug,
                    "membership_expires_at": new_expiry,
                    "updated_at": now,
                    receipt_key: receipt_doc,
                },
                "$inc": {"membership_version": 1},
            },
            return_document=True,
        )
        if updated_user:
            await _finalize_order_fenced(
                db,
                order_id,
                token,
                {
                    "fulfillment_status": "COMPLETED",
                    "open_checkout": False,
                    "applied_at": now,
                    "membership_expires_at_before": cur_expiry,
                    "membership_expires_at_after": new_expiry,
                    "fulfilled_at": now,
                    "fulfillment_lease_until": None,
                    "fulfillment_error": "",
                    "updated_at": now,
                },
            )
            await _record_coupon_redemption(db, order_doc, now)
            return await db["payment_orders"].find_one({"order_id": order_id})

    # Exhausted CAS retries — leave recoverable for reconciler
    await _finalize_order_fenced(
        db,
        order_id,
        token,
        {
            "fulfillment_status": "FAILED",
            "fulfillment_error": "concurrent_membership_update_retry_later",
            "fulfillment_lease_until": None,
            "next_reconcile_at": now + timedelta(seconds=30),
            "updated_at": now,
        },
    )
    return await db["payment_orders"].find_one({"order_id": order_id})


async def verify_and_fulfill_order(
    db: AsyncDatabase,
    order_id: str,
    settings: Settings,
    *,
    now: datetime | None = None,
) -> dict | None:
    """Single convergence entry point for webhook, manual refresh, and reconciliation.

    Verifies authoritative Cashfree state scoped to the order's recorded
    ``gateway_environment``, preserves capture even if fulfillment temporarily fails,
    and never downgrades a verified ``COMPLETED`` order.
    """
    now = now or datetime.now(timezone.utc)
    order_doc = await db["payment_orders"].find_one({"order_id": order_id})
    if not order_doc:
        return None

    # Already terminally fulfilled or flagged for review: no provider call needed.
    if order_doc.get("fulfillment_status") in ("COMPLETED", "NEEDS_REVIEW"):
        return order_doc

    # Already verified paid, just resume fulfillment (no extra gateway call needed).
    if order_doc.get("payment_status") == "COMPLETED":
        return await fulfill_completed_order(db, order_id, now=now)

    gateway_env = str(order_doc.get("gateway_environment") or "SANDBOX").upper()
    if not settings.cashfree_configured:
        return order_doc

    attempts_count = int(order_doc.get("reconcile_attempts", 0))
    try:
        ver = await verify_order_and_payments(
            settings,
            order_id=order_id,
            expected_amount_paise=int(order_doc["amount_paise"]),
            expected_currency=str(order_doc.get("currency") or "INR"),
            gateway_environment=gateway_env,
        )
    except CashfreeApiError as exc:
        if exc.status_code == 404 and order_doc.get("provider_create_status") in ("PENDING", "UNKNOWN"):
            # Order was never created on Cashfree after timeout; safe to mark failed/expired after grace window.
            created_at = _as_utc(order_doc.get("created_at")) or now
            if (now - created_at).total_seconds() >= 90:
                await db["payment_orders"].update_one(
                    {"order_id": order_id, "payment_status": {"$ne": "COMPLETED"}},
                    {
                        "$set": {
                            "provider_create_status": "FAILED",
                            "payment_status": "FAILED",
                            "failure_reason": "provider_order_not_found",
                            "open_checkout": False,
                            "updated_at": now,
                        }
                    },
                )
        else:
            backoff = _compute_backoff_seconds(attempts_count)
            await db["payment_orders"].update_one(
                {"order_id": order_id},
                {
                    "$set": {
                        "next_reconcile_at": now + timedelta(seconds=backoff),
                        "updated_at": now,
                    },
                    "$inc": {"reconcile_attempts": 1},
                },
            )
        return await db["payment_orders"].find_one({"order_id": order_id})

    merged_attempts = _merge_attempts(order_doc.get("payment_attempts") or [], ver.get("attempts") or [])
    update_fields: dict = {
        "payment_attempts": merged_attempts,
        "last_verified_at": now,
        "updated_at": now,
    }
    if ver.get("cf_order_id"):
        update_fields["cf_order_id"] = ver["cf_order_id"]
    if ver.get("payment_session_id"):
        update_fields["payment_session_id"] = ver["payment_session_id"]
        update_fields["provider_create_status"] = "CREATED"

    if not ver["verified"]:
        update_fields.update(
            {
                "payment_status": "COMPLETED" if ver.get("order_status") == "PAID" else order_doc.get("payment_status", "PENDING"),
                "fulfillment_status": "NEEDS_REVIEW",
                "review_reason": ver.get("mismatch_reason") or "verification_mismatch",
                "open_checkout": False,
            }
        )
        await db["payment_orders"].update_one(
            {"order_id": order_id, "fulfillment_status": {"$ne": "COMPLETED"}},
            {"$set": update_fields},
        )
        return await db["payment_orders"].find_one({"order_id": order_id})

    if ver["is_paid"]:
        update_fields.update(
            {
                "payment_status": "COMPLETED",
                "cf_payment_id": ver.get("cf_payment_id") or "",
                "paid_at": order_doc.get("paid_at") or now,
                "failure_reason": "",
            }
        )
        await db["payment_orders"].update_one(
            {"order_id": order_id},
            {"$set": update_fields},
        )
        return await fulfill_completed_order(db, order_id, now=now)

    # Not yet paid: only close on confirmed terminal status from Cashfree (ACTIVE keeps open_checkout=True).
    p_status = ver.get("order_status") or "ACTIVE"
    if p_status == "EXPIRED":
        update_fields.update({"payment_status": "EXPIRED", "open_checkout": False})
    elif p_status == "TERMINATED":
        update_fields.update({"payment_status": "CANCELLED", "open_checkout": False})
    else:
        backoff = _compute_backoff_seconds(attempts_count)
        update_fields["next_reconcile_at"] = now + timedelta(seconds=backoff)

    await db["payment_orders"].update_one(
        {"order_id": order_id, "payment_status": {"$ne": "COMPLETED"}},
        {"$set": update_fields, "$inc": {"reconcile_attempts": 1}},
    )
    return await db["payment_orders"].find_one({"order_id": order_id})


async def run_reconciliation_sweep(
    db: AsyncDatabase,
    settings: Settings,
    *,
    limit: int = 20,
    now: datetime | None = None,
) -> int:
    """Bounded sweep recovering uncertain creates, missed webhooks, and interrupted fulfillments."""
    if not settings.cashfree_configured:
        return 0
    now = now or datetime.now(timezone.utc)
    processed = 0

    cursor = (
        db["payment_orders"]
        .find(
            {
                "gateway_environment": settings.cashfree_gateway_env,
                "$or": [
                    {
                        "payment_status": "PENDING",
                        "open_checkout": True,
                        "$or": [
                            {"next_reconcile_at": {"$lte": now}},
                            {"next_reconcile_at": {"$exists": False}},
                        ],
                    },
                    {
                        "payment_status": "COMPLETED",
                        "fulfillment_status": {"$in": ["PENDING", "FAILED"]},
                    },
                    {
                        "payment_status": "COMPLETED",
                        "fulfillment_status": "PROCESSING",
                        "fulfillment_lease_until": {"$lte": now},
                    },
                ],
            }
        )
        .limit(limit)
    )
    docs = [d async for d in cursor]
    for doc in docs:
        try:
            await verify_and_fulfill_order(db, doc["order_id"], settings, now=now)
            processed += 1
        except Exception as exc:
            logger.warning("Reconcile sweep error for order=%s: %s", doc.get("order_id"), type(exc).__name__)
    return processed
