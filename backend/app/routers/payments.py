"""Cashfree membership purchase, status, rate-limited refresh, and signed webhook routes."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import logging
import secrets
import time
import uuid
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.config import Settings, get_settings
from app.deps import _db_dep, get_current_user
from app.models.auth import UserPublic
from app.models.payments import (
    CouponValidateRequest,
    CouponValidateResponse,
    CreatePaymentOrderRequest,
    MyMembershipResponse,
    PaymentOrderSummary,
)
from app.services.cashfree_service import (
    CASHFREE_MIN_ORDER_PAISE,
    CashfreeApiError,
    CashfreeUncertainOrderError,
    create_cashfree_order,
    normalize_indian_phone,
    paise_to_rupees_str,
    rupees_to_paise,
    verify_cashfree_webhook_signature,
)
from app.services.payment_fulfillment import (
    _as_utc,
    fulfill_completed_order,
    verify_and_fulfill_order,
)

router = APIRouter(prefix="/api/payments", tags=["payments"])
logger = logging.getLogger("vjsp.payments")

MAX_WEBHOOK_BYTES = 64 * 1024  # 64 KB
_REFRESH_MIN_INTERVAL_SECONDS = 3.0
_refresh_timestamps: dict[str, float] = {}


def _serialize_order(doc: dict, *, resumed: bool = False) -> PaymentOrderSummary:
    attempts = doc.get("payment_attempts") or []
    latest_attempt_status = str(attempts[-1].get("payment_status") or "") if attempts else ""
    env = str(doc.get("gateway_environment") or "SANDBOX").upper()
    mode = "production" if env == "PRODUCTION" else "sandbox"
    amount_paise = int(doc.get("amount_paise", 0))
    return PaymentOrderSummary(
        order_id=doc["order_id"],
        support_reference=doc["order_id"],
        plan_slug=doc["plan_slug"],
        plan_name=doc.get("plan_name_snapshot") or doc["plan_slug"],
        billing_cycle=doc["billing_cycle"],
        duration_days=int(doc["duration_days"]),
        amount_paise=amount_paise,
        amount_rupees=paise_to_rupees_str(amount_paise),
        coupon_code=str(doc.get("coupon_code") or ""),
        original_amount_paise=int(doc["original_amount_paise"]) if doc.get("original_amount_paise") is not None else None,
        discount_amount_paise=int(doc.get("discount_amount_paise") or 0),
        currency=str(doc.get("currency") or "INR"),
        gateway=str(doc.get("gateway") or "CASHFREE"),
        gateway_environment="PRODUCTION" if env == "PRODUCTION" else "SANDBOX",
        mode=mode,
        payment_status=doc.get("payment_status") or "PENDING",
        fulfillment_status=doc.get("fulfillment_status") or "PENDING",
        provider_create_status=doc.get("provider_create_status") or "PENDING",
        open_checkout=bool(doc.get("open_checkout", False)),
        payment_session_id=doc.get("payment_session_id") or None,
        resumed=resumed,
        review_reason=str(doc.get("review_reason") or ""),
        failure_reason=str(doc.get("failure_reason") or ""),
        applied_at=_as_utc(doc.get("applied_at")),
        membership_expires_at_before=_as_utc(doc.get("membership_expires_at_before")),
        membership_expires_at_after=_as_utc(doc.get("membership_expires_at_after")),
        order_expires_at=_as_utc(doc.get("order_expires_at")),
        attempt_count=len(attempts),
        latest_attempt_status=latest_attempt_status,
        created_at=_as_utc(doc.get("created_at")) or datetime.now(timezone.utc),
        updated_at=_as_utc(doc.get("updated_at")) or datetime.now(timezone.utc),
    )


def _membership_status(user_doc: dict, now: datetime) -> tuple[str, str, datetime | None]:
    plan = user_doc.get("plan") or "free"
    if plan not in ("free", "personal", "business"):
        plan = "free"
    exp = _as_utc(user_doc.get("membership_expires_at"))
    if plan == "free":
        return "free", "free", None
    if exp is not None and exp <= now:
        return plan, "expired", exp
    return plan, plan, exp


def _build_return_url(settings: Settings, order_id: str) -> str:
    origin = settings.frontend_public_url.strip().rstrip("/")
    return f"{origin}/plans/return?order_id={order_id}"


async def _validate_and_calculate_coupon(
    db: AsyncDatabase,
    *,
    code: str,
    plan_slug: str,
    original_paise: int,
    base_duration_days: int,
    now: datetime,
) -> tuple[dict, int, int, int]:
    """Validate coupon code server-side and return (coupon_doc, discount_paise, final_paise, duration_days)."""
    norm_code = code.strip().upper()
    if not norm_code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a coupon code.")

    coupon = await db["coupons"].find_one({"code": norm_code})
    if not coupon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon code not found.")
    if not coupon.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This coupon is disabled.")

    raw_exp = coupon.get("expires_at")
    if raw_exp:
        exp_date = date.fromisoformat(str(raw_exp)[:10])
        if exp_date < now.date():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This coupon has expired.")

    max_red = coupon.get("max_redemptions")
    red_count = int(coupon.get("redemption_count") or 0)
    if max_red is not None and red_count >= int(max_red):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This coupon has already been fully used.",
        )

    target_plan = str(coupon.get("target_plan") or "any")
    if target_plan != "any" and target_plan != plan_slug:
        label = "Basic Plan" if target_plan == "personal" else "Premium Plan"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This coupon is valid only for the {label}.",
        )

    c_type = str(coupon.get("coupon_type") or "")
    duration_days = base_duration_days
    if c_type == "free_access":
        discount_paise = original_paise
        final_paise = 0
        if coupon.get("free_access_days"):
            duration_days = int(coupon["free_access_days"])
    elif c_type == "percent_discount":
        pct = Decimal(str(coupon.get("discount_value") or 0))
        if pct <= 0 or pct > 100:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Coupon discount value is invalid.")
        discount_paise = int(
            (Decimal(original_paise) * pct / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        )
        discount_paise = min(original_paise, max(0, discount_paise))
        final_paise = max(0, original_paise - discount_paise)
    elif c_type == "flat_discount":
        flat_paise = rupees_to_paise(coupon.get("discount_value") or 0)
        discount_paise = min(original_paise, max(0, flat_paise))
        final_paise = max(0, original_paise - discount_paise)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported coupon type.")

    return coupon, discount_paise, final_paise, duration_days


@router.post("/coupons/validate", response_model=CouponValidateResponse)
async def validate_coupon(
    payload: CouponValidateRequest,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Validate a coupon code against the selected plan and return discounted totals."""
    from app.routers.admin import ensure_default_plans

    await ensure_default_plans(db)
    plan_doc = await db["plans"].find_one({"slug": payload.plan_slug})
    if not plan_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected plan not found.")

    base_days = 30 if payload.billing_cycle == "monthly" else 365
    price_field = "monthly_price" if payload.billing_cycle == "monthly" else "yearly_price"
    original_paise = rupees_to_paise(plan_doc.get(price_field, 0))
    now = datetime.now(timezone.utc)

    coupon, discount_paise, final_paise, eff_days = await _validate_and_calculate_coupon(
        db,
        code=payload.code,
        plan_slug=payload.plan_slug,
        original_paise=original_paise,
        base_duration_days=base_days,
        now=now,
    )
    return CouponValidateResponse(
        code=str(coupon["code"]),
        coupon_type=coupon["coupon_type"],
        target_plan=coupon["target_plan"],
        plan_slug=payload.plan_slug,
        plan_name=str(plan_doc.get("name") or payload.plan_slug),
        billing_cycle=payload.billing_cycle,
        duration_days=eff_days,
        original_amount_paise=original_paise,
        discount_amount_paise=discount_paise,
        final_amount_paise=final_paise,
        original_amount_rupees=paise_to_rupees_str(original_paise),
        discount_amount_rupees=paise_to_rupees_str(discount_paise),
        final_amount_rupees=paise_to_rupees_str(final_paise),
        is_free_checkout=(final_paise == 0),
        free_access_days=int(coupon["free_access_days"]) if coupon.get("free_access_days") else None,
    )


@router.get("/my-membership", response_model=MyMembershipResponse)
async def get_my_membership(
    user: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Return the signed-in user's current plan, expiry, checkout availability, and open order."""
    now = datetime.now(timezone.utc)
    user_doc = await db["users"].find_one({"_id": ObjectId(user.id)})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    plan, m_status, exp = _membership_status(user_doc, now)
    open_doc = await db["payment_orders"].find_one(
        {
            "user_id": user.id,
            "gateway_environment": settings.cashfree_gateway_env,
            "open_checkout": True,
        }
    )
    return MyMembershipResponse(
        plan=plan,  # type: ignore[arg-type]
        membership_status=m_status,  # type: ignore[arg-type]
        membership_expires_at=exp,
        checkout_enabled=bool(settings.cashfree_enabled and settings.cashfree_configured),
        cashfree_configured=settings.cashfree_configured,
        mode=settings.cashfree_mode,
        open_order=_serialize_order(open_doc, resumed=True) if open_doc else None,
    )


@router.post("/orders", response_model=PaymentOrderSummary)
async def create_or_resume_order(
    payload: CreatePaymentOrderRequest,
    user: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Create or resume a one-time Cashfree membership order for an ordinary signed-in user."""
    if user.role != "user" and not (user.role == "admin" and settings.cashfree_mode == "sandbox"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only ordinary user accounts can purchase membership plans.",
        )

    now = datetime.now(timezone.utc)
    env = settings.cashfree_gateway_env
    req_id = payload.client_request_id.strip()

    # 1. Check idempotency by (user_id, client_request_id) first.
    existing_by_req = await db["payment_orders"].find_one(
        {"user_id": user.id, "client_request_id": req_id}
    )
    if existing_by_req:
        if (
            existing_by_req.get("plan_slug") != payload.plan_slug
            or existing_by_req.get("billing_cycle") != payload.billing_cycle
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This checkout request ID was already used for a different plan or billing term.",
            )
        return _serialize_order(existing_by_req, resumed=True)

    # 2. Check existing open checkout reservation for (user_id, gateway_environment).
    open_doc = await db["payment_orders"].find_one(
        {"user_id": user.id, "gateway_environment": env, "open_checkout": True}
    )
    if open_doc:
        if (
            open_doc.get("plan_slug") == payload.plan_slug
            and open_doc.get("billing_cycle") == payload.billing_cycle
            and open_doc.get("payment_status") != "COMPLETED"
        ):
            return _serialize_order(open_doc, resumed=True)
        if open_doc.get("payment_status") == "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Your previous payment was received and membership activation is in progress. Please check its status instead of paying again.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"You already have an unresolved checkout for {open_doc.get('plan_name_snapshot')} "
                f"({open_doc.get('billing_cycle')}). Resume or finish order {open_doc['order_id']} first."
            ),
        )

    # 3. Kill-switch blocks NEW checkouts while existing orders can still be resumed/verified.
    if not settings.cashfree_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="New online plan purchases are temporarily disabled.",
        )
    if not settings.cashfree_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cashfree payment gateway credentials are not configured.",
        )

    # 4. Validate purchase rules against the current user document.
    user_doc = await db["users"].find_one({"_id": ObjectId(user.id)})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    cur_plan, cur_status, cur_exp = _membership_status(user_doc, now)
    if cur_status in ("personal", "business"):
        active_label = "Basic Plan" if cur_plan == "personal" else "Premium Plan"
        exp_text = f" until {cur_exp.strftime('%d %b %Y')}" if cur_exp else ""
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Your {active_label} is already active{exp_text}. "
                "You can purchase or renew a plan after your current plan expires."
            ),
        )

    # 5. Validate customer phone (profile phone if valid, else inline supplied).
    profile_phone = normalize_indian_phone(user_doc.get("mobile"))
    supplied_phone = normalize_indian_phone(payload.customer_phone)
    customer_phone = supplied_phone or profile_phone
    if not customer_phone:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PROFILE_INCOMPLETE_PHONE: Please enter a valid 10-digit Indian mobile number to proceed.",
        )
    if supplied_phone and payload.save_phone_to_profile:
        await db["users"].update_one(
            {"_id": ObjectId(user.id)},
            {"$set": {"mobile": supplied_phone, "updated_at": now}},
        )

    # 6. Load authoritative price from MongoDB plans using Decimal -> integer paise.
    from app.routers.admin import ensure_default_plans

    await ensure_default_plans(db)
    plan_doc = await db["plans"].find_one({"slug": payload.plan_slug})
    if not plan_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected plan not found.")

    duration_days = 30 if payload.billing_cycle == "monthly" else 365
    price_field = "monthly_price" if payload.billing_cycle == "monthly" else "yearly_price"
    raw_price = plan_doc.get(price_field, 0)
    try:
        original_paise = rupees_to_paise(raw_price)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Plan price configuration is invalid.") from exc

    applied_coupon_code = ""
    discount_paise = 0
    amount_paise = original_paise
    raw_coupon = (payload.coupon_code or "").strip()
    if raw_coupon:
        coupon_doc, discount_paise, amount_paise, duration_days = await _validate_and_calculate_coupon(
            db,
            code=raw_coupon,
            plan_slug=payload.plan_slug,
            original_paise=original_paise,
            base_duration_days=duration_days,
            now=now,
        )
        applied_coupon_code = str(coupon_doc["code"])

    if not applied_coupon_code and amount_paise < CASHFREE_MIN_ORDER_PAISE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected plan price must be at least INR 1.00 for online checkout.",
        )

    if 0 < amount_paise < CASHFREE_MIN_ORDER_PAISE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Discounted amount must be either ₹0 (free) or at least ₹1.00 for online checkout.",
        )

    # 7. Persist local order + separate provider idempotency UUID BEFORE calling Cashfree.
    order_id = f"KN_{int(now.timestamp() * 1000)}_{secrets.token_hex(4).upper()}"
    idempotency_key = str(uuid.uuid4())
    order_expires_at = now + timedelta(minutes=max(16, settings.cashfree_order_ttl_minutes))
    expected_admin_rev = int(user_doc.get("admin_membership_revision", 0))

    order_doc = {
        "order_id": order_id,
        "user_id": user.id,
        "client_request_id": req_id,
        "idempotency_key": idempotency_key,
        "plan_slug": payload.plan_slug,
        "plan_name_snapshot": str(plan_doc.get("name") or payload.plan_slug),
        "billing_cycle": payload.billing_cycle,
        "duration_days": duration_days,
        "amount_paise": amount_paise,
        "original_amount_paise": original_paise,
        "discount_amount_paise": discount_paise,
        "coupon_code": applied_coupon_code,
        "currency": "INR",
        "gateway": "COUPON" if amount_paise == 0 else "CASHFREE",
        "gateway_environment": env,
        "expected_admin_membership_revision": expected_admin_rev,
        "provider_create_status": "CREATED" if amount_paise == 0 else "PENDING",
        "payment_status": "COMPLETED" if amount_paise == 0 else "PENDING",
        "fulfillment_status": "PENDING",
        "open_checkout": False if amount_paise == 0 else True,
        "cf_order_id": "",
        "cf_payment_id": "",
        "payment_session_id": "",
        "payment_attempts": [],
        "review_reason": "",
        "failure_reason": "",
        "order_expires_at": order_expires_at,
        "next_reconcile_at": now + timedelta(seconds=60),
        "reconcile_attempts": 0,
        "created_at": now,
        "updated_at": now,
    }

    # For free (100% / free-access) coupon checkout, fulfill immediately without Cashfree.
    if amount_paise == 0 and applied_coupon_code:
        await db["payment_orders"].insert_one(order_doc)
        fulfilled = await fulfill_completed_order(db, order_id, now=now)
        return _serialize_order(fulfilled or order_doc)

    try:
        await db["payment_orders"].insert_one(order_doc)
    except DuplicateKeyError:
        # Race condition resolved by MongoDB unique indexes.
        again_req = await db["payment_orders"].find_one({"user_id": user.id, "client_request_id": req_id})
        if again_req:
            if (
                again_req.get("plan_slug") != payload.plan_slug
                or again_req.get("billing_cycle") != payload.billing_cycle
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This checkout request ID was already used for a different plan or billing term.",
                )
            return _serialize_order(again_req, resumed=True)
        again_open = await db["payment_orders"].find_one(
            {"user_id": user.id, "gateway_environment": env, "open_checkout": True}
        )
        if again_open:
            if (
                again_open.get("plan_slug") == payload.plan_slug
                and again_open.get("billing_cycle") == payload.billing_cycle
                and again_open.get("payment_status") != "COMPLETED"
            ):
                return _serialize_order(again_open, resumed=True)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have an unresolved membership checkout in progress.",
            )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate checkout request.")

    # 8. Call Cashfree Create Order (sending ONLY required customer details; no Kundli/birth data).
    return_url = _build_return_url(settings, order_id)
    notify_url = settings.cashfree_notify_url.strip() or None
    expiry_iso = order_expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    order_note = f"KUNDLI {order_doc['plan_name_snapshot']} ({payload.billing_cycle}, {duration_days} days)"

    try:
        cf_res = await create_cashfree_order(
            settings,
            order_id=order_id,
            amount_paise=amount_paise,
            currency="INR",
            customer_id=user.id,
            customer_name=user.full_name,
            customer_email=user.email,
            customer_phone=customer_phone,
            return_url=return_url,
            notify_url=notify_url,
            order_expiry_iso=expiry_iso,
            order_note=order_note,
            idempotency_key=idempotency_key,
            gateway_environment=env,
        )
    except CashfreeUncertainOrderError as exc:
        logger.warning("Uncertain Cashfree order creation order=%s: %s", order_id, exc)
        await db["payment_orders"].update_one(
            {"order_id": order_id},
            {
                "$set": {
                    "provider_create_status": "UNKNOWN",
                    "next_reconcile_at": now + timedelta(seconds=15),
                    "updated_at": now,
                }
            },
        )
        # Immediately probe that same merchant order ID once before returning uncertain status.
        recovered = await verify_and_fulfill_order(db, order_id, settings, now=now)
        if recovered and (recovered.get("payment_session_id") or recovered.get("payment_status") == "COMPLETED"):
            return _serialize_order(recovered, resumed=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment gateway confirmation timed out. Your checkout is safely reserved; please refresh status in a moment.",
        ) from exc
    except CashfreeApiError as exc:
        # Definitive pre-creation rejection releases the open checkout reservation safely.
        await db["payment_orders"].update_one(
            {"order_id": order_id},
            {
                "$set": {
                    "provider_create_status": "FAILED",
                    "payment_status": "FAILED",
                    "failure_reason": str(exc)[:160],
                    "open_checkout": False,
                    "updated_at": now,
                }
            },
        )
        raise HTTPException(status_code=exc.status_code if exc.status_code < 500 else 502, detail=str(exc)) from exc

    updated_doc = await db["payment_orders"].find_one_and_update(
        {"order_id": order_id},
        {
            "$set": {
                "provider_create_status": "CREATED",
                "cf_order_id": cf_res["cf_order_id"],
                "payment_session_id": cf_res["payment_session_id"],
                "updated_at": now,
            }
        },
        return_document=True,
    )
    return _serialize_order(updated_doc or order_doc)


@router.get("/orders/{order_id}", response_model=PaymentOrderSummary)
async def get_order_status(
    order_id: str,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Owner-authorized local order status read (does NOT call Cashfree)."""
    order_doc = await db["payment_orders"].find_one({"order_id": order_id})
    if not order_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order_doc["user_id"] != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this order.")
    return _serialize_order(order_doc)


@router.post("/orders/{order_id}/refresh", response_model=PaymentOrderSummary)
async def refresh_order_status(
    order_id: str,
    user: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Explicit rate-limited provider verification and fulfillment trigger for owner/admin."""
    order_doc = await db["payment_orders"].find_one({"order_id": order_id})
    if not order_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order_doc["user_id"] != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to refresh this order.")

    rate_key = f"{user.id}:{order_id}"
    now_mono = time.monotonic()
    last = _refresh_timestamps.get(rate_key, 0.0)
    if (now_mono - last) < _REFRESH_MIN_INTERVAL_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Please wait a few seconds before refreshing payment status again.",
        )
    _refresh_timestamps[rate_key] = now_mono

    updated = await verify_and_fulfill_order(db, order_id, settings)
    return _serialize_order(updated or order_doc)


@router.post("/orders/{order_id}/cancel", response_model=PaymentOrderSummary)
async def cancel_order(
    order_id: str,
    user: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Cancel an unpaid open checkout order so the user can start a fresh payment."""
    order_doc = await db["payment_orders"].find_one({"order_id": order_id})
    if not order_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order_doc["user_id"] != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to cancel this order.")

    if (
        order_doc.get("payment_status") == "COMPLETED"
        or order_doc.get("fulfillment_status") in ("COMPLETED", "NEEDS_REVIEW")
        or not order_doc.get("open_checkout", False)
    ):
        return _serialize_order(order_doc)

    # Probe Cashfree once before cancelling so a completed payment is never cancelled.
    checked = await verify_and_fulfill_order(db, order_id, settings)
    current_doc = checked or order_doc
    if (
        current_doc.get("payment_status") == "COMPLETED"
        or current_doc.get("fulfillment_status") in ("COMPLETED", "NEEDS_REVIEW")
    ):
        return _serialize_order(current_doc)

    now = datetime.now(timezone.utc)
    updated_doc = await db["payment_orders"].find_one_and_update(
        {
            "order_id": order_id,
            "payment_status": {"$ne": "COMPLETED"},
            "fulfillment_status": {"$nin": ["COMPLETED", "NEEDS_REVIEW"]},
        },
        {
            "$set": {
                "payment_status": "CANCELLED",
                "open_checkout": False,
                "failure_reason": "Payment was cancelled before completion.",
                "updated_at": now,
            }
        },
        return_document=True,
    )
    return _serialize_order(updated_doc or current_doc)


@router.post("/webhooks/cashfree")
async def cashfree_webhook(
    request: Request,
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Public signed Cashfree webhook receiver using exact raw request bytes."""
    if not settings.cashfree_secret_key.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook verification secret is not configured.",
        )

    raw_body = await request.body()
    if len(raw_body) > MAX_WEBHOOK_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Webhook payload too large.")

    signature = request.headers.get("x-webhook-signature")
    timestamp = request.headers.get("x-webhook-timestamp")
    if not verify_cashfree_webhook_signature(raw_body, timestamp, signature, settings.cashfree_secret_key.strip()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed webhook JSON.") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook payload.")

    event_type = str(payload.get("type") or "").upper()
    event_time = str(payload.get("event_time") or timestamp or "")
    data = payload.get("data") or {}
    order_info = data.get("order") or {}
    payment_info = data.get("payment") or {}

    order_id = str(order_info.get("order_id") or "").strip()
    cf_payment_id = str(payment_info.get("cf_payment_id") or "").strip()
    payment_status = str(payment_info.get("payment_status") or "").upper()
    if not order_id:
        return {"ok": True, "ignored": "missing_order_id"}

    order_doc = await db["payment_orders"].find_one({"order_id": order_id})
    if not order_doc:
        logger.warning("Cashfree webhook for unknown order=%s", order_id)
        return {"ok": True, "ignored": "unknown_order"}

    if str(order_doc.get("gateway_environment") or "SANDBOX").upper() != settings.cashfree_gateway_env:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="GATEWAY_ENVIRONMENT_MISMATCH")

    # Persist durable event row first; duplicate event still resumes incomplete fulfillment!
    dedup_raw = f"{order_id}:{event_type}:{cf_payment_id}:{payment_status}:{event_time}"
    event_key = hashlib.sha256(dedup_raw.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    is_duplicate = False
    try:
        await db["payment_webhook_events"].insert_one(
            {
                "event_key": event_key,
                "order_id": order_id,
                "event_type": event_type,
                "cf_payment_id": cf_payment_id,
                "payment_status": payment_status,
                "gateway_environment": settings.cashfree_gateway_env,
                "received_at": now,
            }
        )
    except DuplicateKeyError:
        is_duplicate = True

    if is_duplicate and order_doc.get("fulfillment_status") in ("COMPLETED", "NEEDS_REVIEW"):
        return {"ok": True, "deduplicated": True}

    # Authoritatively verify with Cashfree and converge fulfillment (late failed never downgrades paid).
    await verify_and_fulfill_order(db, order_id, settings, now=now)
    return {"ok": True, "deduplicated": is_duplicate}
