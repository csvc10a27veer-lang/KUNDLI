"""Admin dashboard overview, user/membership, plan, and coupon management routes."""

from datetime import date, datetime, timedelta, timezone
import math
import re
import secrets
from typing import Literal
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from gridfs import AsyncGridFSBucket
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.deps import (
    _db_dep,
    _gridfs_dep,
    load_org_settings_and_logo,
    merge_user_settings_with_default,
    require_admin,
)
from app.models.admin import (
    AdminOverviewResponse,
    AdminUserItem,
    AdminUserListResponse,
    CouponItem,
    CouponRedemptionItem,
    CouponStatus,
    CreateCouponRequest,
    GrantMembershipRequest,
    MembershipStatus,
    PlanItem,
    UpdateCouponStatusRequest,
    UpdatePlanRequest,
)
from app.models.auth import UserPublic
from app.models.payments import AdminPaymentOrderItem
from app.models.settings import OrganizationSettings, UpdateOrganizationSettingsRequest
from app.services.cashfree_service import paise_to_rupees_str
from app.services.payment_fulfillment import verify_and_fulfill_order
from app.services.storage_service import delete_file, download_bytes

router = APIRouter(prefix="/api/admin", tags=["admin"])

_DEFAULT_PLANS = [
    {
        "slug": "free",
        "name": "Free Plan",
        "monthly_price": 0.0,
        "yearly_price": 0.0,
        "free_kundli_limit": 3,
        "per_kundli_price": 0.0,
        "kundlis_per_day": 0,
        "kundlis_per_month": 0,
        "kundlis_per_year": 0,
        "order": 1,
    },
    {
        "slug": "personal",
        "name": "Basic Plan",
        "monthly_price": 199.0,
        "yearly_price": 1999.0,
        "free_kundli_limit": 0,
        "per_kundli_price": 0.0,
        "kundlis_per_day": 5,
        "kundlis_per_month": 50,
        "kundlis_per_year": 500,
        "order": 2,
    },
    {
        "slug": "business",
        "name": "Premium Plan",
        "monthly_price": 499.0,
        "yearly_price": 4999.0,
        "free_kundli_limit": 0,
        "per_kundli_price": 0.0,
        "kundlis_per_day": 25,
        "kundlis_per_month": 250,
        "kundlis_per_year": 2500,
        "order": 3,
    },
]
_COUPON_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _user_membership_status(doc: dict, now: datetime) -> MembershipStatus:
    plan = doc.get("plan") or "free"
    if plan not in ("free", "personal", "business"):
        plan = "free"
    if plan == "free":
        return "free"
    exp = _as_utc(doc.get("membership_expires_at"))
    if exp is not None and exp <= now:
        return "expired"
    return plan


def _serialize_admin_user(doc: dict, now: datetime) -> AdminUserItem:
    account_type = doc.get("account_type") or "personal"
    if account_type not in ("personal", "business"):
        account_type = "personal"
    plan = doc.get("plan") or "free"
    if plan not in ("free", "personal", "business"):
        plan = "free"
    role = doc.get("role") or "user"
    if role not in ("admin", "staff", "user"):
        role = "user"
    return AdminUserItem(
        id=str(doc["_id"]),
        full_name=doc.get("full_name", ""),
        username=doc.get("username", ""),
        email=doc.get("email", ""),
        mobile=doc.get("mobile", "") or "",
        role=role,
        account_type=account_type,
        plan=plan,
        membership_status=_user_membership_status(doc, now),
        membership_expires_at=_as_utc(doc.get("membership_expires_at")),
        created_at=_as_utc(doc.get("created_at")) or now,
    )


async def ensure_default_plans(db: AsyncDatabase) -> list[dict]:
    """Ensure default Free, Basic, and Premium plans exist."""
    now = datetime.now(timezone.utc)
    for spec in _DEFAULT_PLANS:
        existing = await db["plans"].find_one({"slug": spec["slug"]})
        if not existing:
            try:
                await db["plans"].insert_one(
                    {
                        "slug": spec["slug"],
                        "name": spec["name"],
                        "monthly_price": spec["monthly_price"],
                        "yearly_price": spec["yearly_price"],
                        "free_kundli_limit": spec["free_kundli_limit"],
                        "per_kundli_price": spec["per_kundli_price"],
                        "kundlis_per_day": spec["kundlis_per_day"],
                        "kundlis_per_month": spec["kundlis_per_month"],
                        "kundlis_per_year": spec["kundlis_per_year"],
                        "order": spec["order"],
                        "created_at": now,
                        "updated_at": now,
                    }
                )
            except DuplicateKeyError:
                pass
    docs = [d async for d in db["plans"].find({}).sort([("order", 1), ("slug", 1)])]
    return docs


def _parse_coupon_date(val) -> date:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    return date.fromisoformat(str(val)[:10])


def _coupon_status(doc: dict, today: date) -> CouponStatus:
    redemption_count = int(doc.get("redemption_count", 0))
    max_redemptions = doc.get("max_redemptions")
    if max_redemptions is not None and redemption_count >= int(max_redemptions):
        return "used"
    if not doc.get("is_active", True):
        return "disabled"
    if _parse_coupon_date(doc["expires_at"]) < today:
        return "expired"
    return "active"


def _serialize_coupon(doc: dict, today: date) -> CouponItem:
    raw_redemptions = doc.get("redemptions") or []
    redemptions: list[CouponRedemptionItem] = []
    for entry in raw_redemptions:
        if not isinstance(entry, dict):
            continue
        redemptions.append(
            CouponRedemptionItem(
                user_id=str(entry.get("user_id") or ""),
                user_name=str(entry.get("user_name") or ""),
                user_email=str(entry.get("user_email") or ""),
                plan_slug=str(entry.get("plan_slug") or ""),
                original_amount=float(entry.get("original_amount", 0.0)),
                discount_amount=float(entry.get("discount_amount", 0.0)),
                final_amount=float(entry.get("final_amount", 0.0)),
                redeemed_at=_as_utc(entry.get("redeemed_at")),
            )
        )
    return CouponItem(
        id=str(doc["_id"]),
        code=doc["code"],
        coupon_type=doc["coupon_type"],
        target_plan=doc["target_plan"],
        free_access_days=doc.get("free_access_days"),
        discount_value=doc.get("discount_value"),
        max_redemptions=doc.get("max_redemptions"),
        redemption_count=int(doc.get("redemption_count", 0)),
        redemptions=redemptions,
        expires_at=_parse_coupon_date(doc["expires_at"]),
        note=doc.get("note", "") or "",
        is_active=bool(doc.get("is_active", True)),
        status=_coupon_status(doc, today),
        created_at=_as_utc(doc.get("created_at")) or datetime.now(timezone.utc),
        updated_at=_as_utc(doc.get("updated_at")) or datetime.now(timezone.utc),
    )


async def _generate_unique_coupon_code(db: AsyncDatabase) -> str:
    for _ in range(20):
        candidate = "VJSP" + "".join(secrets.choice(_COUPON_ALPHABET) for _ in range(6))
        if not await db["coupons"].find_one({"code": candidate}):
            return candidate
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Could not generate a unique coupon code. Please try again.",
    )


@router.get("/overview", response_model=AdminOverviewResponse)
async def get_admin_overview(
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Return live dashboard overview metrics for admin."""
    now = datetime.now(timezone.utc)
    seven_days_ago = now - timedelta(days=7)

    total_users = 0
    business_users = 0
    premium_users = 0
    free_users = 0
    expired_users = 0
    new_users_last_7_days = 0
    rating_sum = 0.0
    rating_count = 0

    async for u in db["users"].find({}):
        total_users += 1
        if u.get("account_type") == "business":
            business_users += 1
        m_status = _user_membership_status(u, now)
        if m_status in ("personal", "business"):
            premium_users += 1
        else:
            free_users += 1
            if m_status == "expired":
                expired_users += 1
        created = _as_utc(u.get("created_at"))
        if created and created >= seven_days_ago:
            new_users_last_7_days += 1
        u_rating = u.get("rating")
        if isinstance(u_rating, (int, float)) and 1 <= float(u_rating) <= 5:
            rating_sum += float(u_rating)
            rating_count += 1

    # Also aggregate standalone ratings documents if present
    async for r in db["ratings"].find({}):
        score = r.get("score")
        if isinstance(score, (int, float)) and 1 <= float(score) <= 5:
            rating_sum += float(score)
            rating_count += 1

    avg_rating = round(rating_sum / rating_count, 2) if rating_count > 0 else 0.0

    return AdminOverviewResponse(
        total_users=total_users,
        business_users=business_users,
        premium_users=premium_users,
        free_users=free_users,
        expired_users=expired_users,
        average_rating=avg_rating,
        rating_count=rating_count,
        new_users_last_7_days=new_users_last_7_days,
        last_updated_at=now,
    )


@router.get("/users", response_model=AdminUserListResponse)
async def list_admin_users(
    q: str = Query(default="", max_length=120),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Search and paginate users by full name or mobile number."""
    filt: dict = {}
    search_text = q.strip()
    if search_text:
        escaped = re.escape(search_text)
        filt["$or"] = [
            {"full_name": {"$regex": escaped, "$options": "i"}},
            {"mobile": {"$regex": escaped, "$options": "i"}},
            {"email": {"$regex": escaped, "$options": "i"}},
        ]

    total = await db["users"].count_documents(filt)
    total_pages = max(1, math.ceil(total / limit))
    safe_page = min(page, total_pages)
    skip = (safe_page - 1) * limit

    now = datetime.now(timezone.utc)
    cursor = db["users"].find(filt).sort([("created_at", -1)]).skip(skip).limit(limit)
    items = [_serialize_admin_user(doc, now) async for doc in cursor]

    return AdminUserListResponse(
        items=items,
        total=total,
        page=safe_page,
        limit=limit,
        total_pages=total_pages,
    )


@router.post("/users/{user_id}/grant-membership", response_model=AdminUserItem)
async def grant_user_membership(
    user_id: str,
    payload: GrantMembershipRequest,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Grant a Basic or Premium membership for monthly, yearly, or custom days."""
    try:
        oid = ObjectId(user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID.") from exc

    existing = await db["users"].find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.duration_type == "monthly":
        days = 30
    elif payload.duration_type == "yearly":
        days = 365
    else:
        assert payload.custom_days is not None
        days = payload.custom_days

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=days)

    updated = await db["users"].find_one_and_update(
        {"_id": oid},
        {
            "$set": {
                "plan": payload.plan,
                "membership_expires_at": expires_at,
                "updated_at": now,
            },
            "$inc": {
                "admin_membership_revision": 1,
                "membership_version": 1,
            },
        },
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return _serialize_admin_user(updated, now)


@router.post("/users/{user_id}/revoke-membership", response_model=AdminUserItem)
async def revoke_user_membership(
    user_id: str,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Revoke active paid membership and return user to the Free plan."""
    try:
        oid = ObjectId(user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID.") from exc

    now = datetime.now(timezone.utc)
    updated = await db["users"].find_one_and_update(
        {"_id": oid},
        {
            "$set": {
                "plan": "free",
                "membership_expires_at": None,
                "updated_at": now,
            },
            "$inc": {
                "admin_membership_revision": 1,
                "membership_version": 1,
            },
        },
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return _serialize_admin_user(updated, now)


@router.get("/users/{user_id}/settings", response_model=OrganizationSettings)
async def get_admin_user_settings(
    user_id: str,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """View organization branding and calculation settings configured by a specific user."""
    try:
        oid = ObjectId(user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID.") from exc

    user_doc = await db["users"].find_one({"_id": oid})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    doc_id = f"user:{user_id}" if user_doc.get("role") == "user" else "default"
    org_settings, _ = await load_org_settings_and_logo(db, doc_id=doc_id)
    return org_settings


@router.put("/users/{user_id}/settings", response_model=OrganizationSettings)
async def update_admin_user_settings(
    user_id: str,
    payload: UpdateOrganizationSettingsRequest,
    admin_user: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Edit organization branding and calculation settings for a specific user."""
    from app.routers.settings import DEFAULT_ORG_NAME, DEFAULT_ORG_NAME_HI, _transliterate_to_hindi

    try:
        oid = ObjectId(user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID.") from exc

    user_doc = await db["users"].find_one({"_id": oid})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    doc_id = f"user:{user_id}" if user_doc.get("role") == "user" else "default"
    now = datetime.now(timezone.utc)
    conv = payload.calculation_conventions.model_copy()
    if conv.reviewer_confirmed and not conv.confirmed_at:
        conv.confirmed_at = now
    if not conv.reviewer_confirmed:
        conv.confirmed_at = None

    existing = await db["organization_settings"].find_one({"_id": doc_id}) or {}
    if not existing and doc_id != "default":
        default_doc = await db["organization_settings"].find_one({"_id": "default"}) or {}
        existing = {k: v for k, v in default_doc.items() if k != "_id"}

    scope = payload.branding_scope
    org_name = payload.organization_name.strip()
    org_name_hi = payload.organization_name_hi.strip()

    updates: dict = {
        "branding_scope": scope,
        "website": payload.website.strip(),
        "primary_color": payload.primary_color,
        "secondary_color": payload.secondary_color,
        "accent_color": payload.accent_color,
        "ai_explanations_enabled": payload.ai_explanations_enabled,
        "calculation_conventions": conv.model_dump(mode="json"),
        "updated_at": now,
        "updated_by": admin_user.username,
    }

    if scope == "pdf_only":
        prev_name = (existing.get("pdf_organization_name") or existing.get("organization_name") or "").strip()
        prev_name_hi = (existing.get("pdf_organization_name_hi") or existing.get("organization_name_hi") or "").strip()
        if org_name.lower() == DEFAULT_ORG_NAME.lower():
            if not org_name_hi:
                org_name_hi = DEFAULT_ORG_NAME_HI
        elif not org_name_hi or (org_name.lower() != prev_name.lower() and org_name_hi == prev_name_hi):
            org_name_hi = await _transliterate_to_hindi(org_name)

        updates["pdf_organization_name"] = org_name
        updates["pdf_organization_name_hi"] = org_name_hi
        updates["pdf_tagline"] = payload.tagline.strip()
        updates["pdf_address"] = payload.address.strip()
        updates["pdf_phone"] = payload.phone.strip()
        updates["pdf_email"] = payload.email.strip()
        updates["pdf_logo_shape"] = payload.logo_shape
        if "organization_name" not in existing:
            updates["organization_name"] = DEFAULT_ORG_NAME
            updates["organization_name_hi"] = DEFAULT_ORG_NAME_HI
    else:
        prev_name = (existing.get("organization_name") or "").strip()
        prev_name_hi = (existing.get("organization_name_hi") or "").strip()
        if org_name.lower() == DEFAULT_ORG_NAME.lower():
            if not org_name_hi:
                org_name_hi = DEFAULT_ORG_NAME_HI
        elif not org_name_hi or (org_name.lower() != prev_name.lower() and org_name_hi == prev_name_hi):
            org_name_hi = await _transliterate_to_hindi(org_name)

        tagline = payload.tagline.strip()
        address = payload.address.strip()
        phone = payload.phone.strip()
        email = payload.email.strip()
        updates.update(
            {
                "organization_name": org_name,
                "organization_name_hi": org_name_hi,
                "tagline": tagline,
                "address": address,
                "phone": phone,
                "email": email,
                "logo_shape": payload.logo_shape,
                "pdf_organization_name": org_name,
                "pdf_organization_name_hi": org_name_hi,
                "pdf_tagline": tagline,
                "pdf_address": address,
                "pdf_phone": phone,
                "pdf_email": email,
                "pdf_logo_shape": payload.logo_shape,
            }
        )
        if existing.get("branding_scope") == "pdf_only":
            if existing.get("pdf_logo_file_id"):
                old_site_logo = existing.get("logo_file_id")
                if old_site_logo and old_site_logo != existing["pdf_logo_file_id"]:
                    await delete_file(bucket, old_site_logo)
                updates["logo_file_id"] = existing["pdf_logo_file_id"]
                updates["logo_mime_type"] = existing.get("pdf_logo_mime_type", "image/png")
                updates["pdf_logo_file_id"] = None
                updates["pdf_logo_cleared"] = False
            elif existing.get("pdf_logo_cleared"):
                if existing.get("logo_file_id"):
                    await delete_file(bucket, existing["logo_file_id"])
                updates["logo_file_id"] = None
                updates["pdf_logo_file_id"] = None
                updates["pdf_logo_cleared"] = False

    await db["organization_settings"].update_one(
        {"_id": doc_id},
        {"$set": updates},
        upsert=True,
    )
    org_settings, _ = await load_org_settings_and_logo(db, doc_id=doc_id)
    return org_settings


@router.get("/users/{user_id}/settings/logo")
async def get_admin_user_settings_logo(
    user_id: str,
    scope: Literal["site", "pdf"] = Query(default="site"),
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Stream the logo configured by a specific user (falls back to default logo)."""
    try:
        oid = ObjectId(user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID.") from exc

    user_doc = await db["users"].find_one({"_id": oid})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    doc_id = f"user:{user_id}" if user_doc.get("role") == "user" else "default"
    if doc_id != "default":
        default_doc = await db["organization_settings"].find_one({"_id": "default"})
        user_settings_doc = await db["organization_settings"].find_one({"_id": doc_id})
        doc = merge_user_settings_with_default(user_settings_doc, default_doc)
    else:
        doc = await db["organization_settings"].find_one({"_id": "default"})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No organization logo uploaded yet.")

    if scope == "pdf" and doc.get("branding_scope") == "pdf_only":
        if doc.get("pdf_logo_cleared"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF logo cleared.")
        logo_id = doc.get("pdf_logo_file_id") or doc.get("logo_file_id")
        mime = doc.get("pdf_logo_mime_type") if doc.get("pdf_logo_file_id") else doc.get("logo_mime_type", "image/png")
    else:
        logo_id = doc.get("logo_file_id")
        mime = doc.get("logo_mime_type", "image/png")

    if not logo_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No organization logo uploaded yet.")
    data = await download_bytes(bucket, logo_id)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "no-store"})


def _serialize_plan(doc: dict) -> PlanItem:
    slug = doc.get("slug")
    default_limit = 3 if slug == "free" else 0
    return PlanItem(
        id=str(doc["_id"]),
        slug=doc["slug"],
        name=doc["name"],
        monthly_price=float(doc.get("monthly_price", 0.0)),
        yearly_price=float(doc.get("yearly_price", 0.0)),
        free_kundli_limit=int(doc.get("free_kundli_limit", default_limit)),
        per_kundli_price=float(doc.get("per_kundli_price", 0.0)),
        kundlis_per_day=int(
            doc.get("kundlis_per_day", 5 if slug == "personal" else 25 if slug == "business" else 0)
        ),
        kundlis_per_month=int(
            doc.get("kundlis_per_month", 50 if slug == "personal" else 250 if slug == "business" else 0)
        ),
        kundlis_per_year=int(
            doc.get("kundlis_per_year", 500 if slug == "personal" else 2500 if slug == "business" else 0)
        ),
        is_unlimited=bool(doc.get("is_unlimited", False)),
        updated_at=_as_utc(doc.get("updated_at")),
    )


@router.get("/plans", response_model=list[PlanItem])
async def list_plans(
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Return available membership plans."""
    docs = await ensure_default_plans(db)
    return [_serialize_plan(doc) for doc in docs]


@router.put("/plans/{plan_id}", response_model=PlanItem)
async def update_plan(
    plan_id: str,
    payload: UpdatePlanRequest,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Update a plan's display name, monthly/yearly prices, and Free-plan Kundli quota/rate."""
    await ensure_default_plans(db)
    try:
        oid = ObjectId(plan_id)
        filt = {"_id": oid}
    except Exception:
        filt = {"slug": plan_id}

    now = datetime.now(timezone.utc)
    updates: dict = {
        "name": payload.name.strip(),
        "monthly_price": round(float(payload.monthly_price), 2),
        "yearly_price": round(float(payload.yearly_price), 2),
        "updated_at": now,
    }
    if payload.free_kundli_limit is not None:
        updates["free_kundli_limit"] = int(payload.free_kundli_limit)
    if payload.per_kundli_price is not None:
        updates["per_kundli_price"] = round(float(payload.per_kundli_price), 2)
    if payload.kundlis_per_day is not None:
        updates["kundlis_per_day"] = int(payload.kundlis_per_day)
    if payload.kundlis_per_month is not None:
        updates["kundlis_per_month"] = int(payload.kundlis_per_month)
    if payload.kundlis_per_year is not None:
        updates["kundlis_per_year"] = int(payload.kundlis_per_year)
    if payload.is_unlimited is not None:
        updates["is_unlimited"] = bool(payload.is_unlimited)

    updated = await db["plans"].find_one_and_update(
        filt,
        {"$set": updates},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    return _serialize_plan(updated)


@router.get("/coupons", response_model=list[CouponItem])
async def list_coupons(
    status_filter: str = Query(default="all", alias="status"),
    q: str = Query(default="", max_length=40),
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """List coupons filtered by status (all, active, disabled, expired) and optional code search."""
    filt: dict = {}
    search_code = q.strip()
    if search_code:
        filt["code"] = {"$regex": re.escape(search_code), "$options": "i"}

    today = datetime.now().date()
    docs = [d async for d in db["coupons"].find(filt).sort([("created_at", -1)])]
    items = [_serialize_coupon(doc, today) for doc in docs]

    norm_status = status_filter.strip().lower()
    if norm_status == "used":
        items = [item for item in items if item.redemption_count > 0 or item.status == "used"]
    elif norm_status in ("active", "disabled", "expired"):
        items = [item for item in items if item.status == norm_status]
    return items


@router.post("/coupons", response_model=CouponItem, status_code=status.HTTP_201_CREATED)
async def create_coupon(
    payload: CreateCouponRequest,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Create a Free Access, Percent Discount, or Flat Discount coupon."""
    code = payload.code or await _generate_unique_coupon_code(db)
    existing = await db["coupons"].find_one({"code": code})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Coupon code '{code}' already exists.",
        )

    now = datetime.now(timezone.utc)
    doc = {
        "code": code,
        "coupon_type": payload.coupon_type,
        "target_plan": payload.target_plan,
        "free_access_days": payload.free_access_days,
        "discount_value": round(float(payload.discount_value), 2) if payload.discount_value is not None else None,
        "max_redemptions": payload.max_redemptions,
        "redemption_count": 0,
        "redemptions": [],
        "expires_at": payload.expires_at.isoformat(),
        "note": payload.note,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = await db["coupons"].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Coupon code '{code}' already exists.",
        ) from exc

    doc["_id"] = res.inserted_id
    return _serialize_coupon(doc, datetime.now().date())


@router.patch("/coupons/{coupon_id}/status", response_model=CouponItem)
async def update_coupon_status(
    coupon_id: str,
    payload: UpdateCouponStatusRequest,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Enable or disable an existing coupon."""
    try:
        oid = ObjectId(coupon_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid coupon ID.") from exc

    now = datetime.now(timezone.utc)
    updated = await db["coupons"].find_one_and_update(
        {"_id": oid},
        {"$set": {"is_active": payload.is_active, "updated_at": now}},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found.")
    return _serialize_coupon(updated, datetime.now().date())


@router.delete("/coupons/{coupon_id}")
async def delete_coupon(
    coupon_id: str,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Permanently delete a coupon from MongoDB."""
    try:
        oid = ObjectId(coupon_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid coupon ID.") from exc

    existing = await db["coupons"].find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found.")

    await db["coupons"].delete_one({"_id": oid})
    return {"message": f"Coupon '{existing['code']}' deleted."}


def _serialize_admin_payment_order(doc: dict, user_doc: dict | None = None) -> AdminPaymentOrderItem:
    amount_paise = int(doc.get("amount_paise", 0))
    env = str(doc.get("gateway_environment") or "SANDBOX").upper()
    return AdminPaymentOrderItem(
        order_id=doc["order_id"],
        support_reference=doc["order_id"],
        user_id=doc["user_id"],
        user_name=str((user_doc or {}).get("full_name") or ""),
        user_email=str((user_doc or {}).get("email") or ""),
        user_mobile=str((user_doc or {}).get("mobile") or ""),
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
        gateway_environment="PRODUCTION" if env == "PRODUCTION" else "SANDBOX",
        payment_status=doc.get("payment_status") or "PENDING",
        fulfillment_status=doc.get("fulfillment_status") or "PENDING",
        open_checkout=bool(doc.get("open_checkout", False)),
        cf_order_id=str(doc.get("cf_order_id") or ""),
        cf_payment_id=str(doc.get("cf_payment_id") or ""),
        review_reason=str(doc.get("review_reason") or ""),
        failure_reason=str(doc.get("failure_reason") or ""),
        attempt_count=len(doc.get("payment_attempts") or []),
        applied_at=_as_utc(doc.get("applied_at")),
        membership_expires_at_before=_as_utc(doc.get("membership_expires_at_before")),
        membership_expires_at_after=_as_utc(doc.get("membership_expires_at_after")),
        created_at=_as_utc(doc.get("created_at")) or datetime.now(timezone.utc),
        updated_at=_as_utc(doc.get("updated_at")) or datetime.now(timezone.utc),
    )


@router.get("/payments/orders", response_model=list[AdminPaymentOrderItem])
async def list_admin_payment_orders(
    fulfillment_status: Literal["all", "NEEDS_REVIEW", "PENDING", "FAILED", "COMPLETED", "PROCESSING"] = Query(
        default="all"
    ),
    payment_status: Literal["all", "COMPLETED", "PENDING", "FAILED", "EXPIRED", "CANCELLED"] = Query(
        default="all"
    ),
    limit: int = Query(default=100, ge=1, le=200),
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """List payment orders for admin payment history and review/support."""
    filt: dict = {}
    if fulfillment_status != "all":
        filt["fulfillment_status"] = fulfillment_status
    if payment_status != "all":
        filt["payment_status"] = payment_status
    docs = [doc async for doc in db["payment_orders"].find(filt).sort([("created_at", -1)]).limit(limit)]

    user_oids: list[ObjectId] = []
    seen: set[str] = set()
    for doc in docs:
        uid = str(doc.get("user_id") or "")
        if uid and uid not in seen and ObjectId.is_valid(uid):
            seen.add(uid)
            user_oids.append(ObjectId(uid))

    users_by_id: dict[str, dict] = {}
    if user_oids:
        cursor = db["users"].find(
            {"_id": {"$in": user_oids}},
            {"full_name": 1, "email": 1, "mobile": 1},
        )
        async for u in cursor:
            users_by_id[str(u["_id"])] = u

    return [_serialize_admin_payment_order(doc, users_by_id.get(str(doc.get("user_id") or ""))) for doc in docs]


@router.post("/payments/orders/{order_id}/reconcile", response_model=AdminPaymentOrderItem)
async def admin_reconcile_payment_order(
    order_id: str,
    _: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Manually trigger verification and idempotent fulfillment for a specific order."""
    from app.config import get_settings

    settings = get_settings()
    updated = await verify_and_fulfill_order(db, order_id, settings)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment order not found.")
    uid = str(updated.get("user_id") or "")
    user_doc = await db["users"].find_one({"_id": ObjectId(uid)}, {"full_name": 1, "email": 1, "mobile": 1}) if ObjectId.is_valid(uid) else None
    return _serialize_admin_payment_order(updated, user_doc)
