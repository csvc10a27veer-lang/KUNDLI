"""FastAPI dependency injection helpers for auth, DB, and settings."""

from datetime import datetime, timedelta, timezone
from bson import ObjectId
from fastapi import Cookie, Depends, Header, HTTPException, status
from gridfs import AsyncGridFSBucket
import jwt
from pymongo.asynchronous.database import AsyncDatabase

from app.config import Settings, get_settings
from app.db import get_db, get_gridfs
from app.models.auth import UserPublic
from app.models.settings import OrganizationSettings
from app.services.auth_service import decode_session_token
from app.services.storage_service import download_bytes

SESSION_COOKIE_NAME = "vjsp_session"


def _db_dep() -> AsyncDatabase:
    return get_db()


def _gridfs_dep() -> AsyncGridFSBucket:
    return get_gridfs()


async def get_current_session(
    vjsp_session: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
) -> tuple[UserPublic, dict]:
    """Authenticate current staff user via HttpOnly cookie or Bearer token and verify server-side session."""
    token = vjsp_session
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )

    try:
        payload = decode_session_token(token, settings)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Please sign in again.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication session. Please sign in again.",
        ) from exc

    session_id = payload.get("sid")
    user_id = payload.get("sub")
    if not session_id or not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session token.")

    now = datetime.now(timezone.utc)
    session_doc = await db["sessions"].find_one({"session_id": session_id, "revoked": False})
    if not session_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is no longer active. Please sign in again.",
        )

    expires_at = session_doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        await db["sessions"].update_one({"_id": session_doc["_id"]}, {"$set": {"revoked": True}})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session timed out due to inactivity. Please sign in again.",
        )

    # Refresh sliding idle expiry window
    new_expiry = now + timedelta(minutes=settings.session_timeout_minutes)
    await db["sessions"].update_one(
        {"_id": session_doc["_id"]},
        {"$set": {"expires_at": new_expiry, "last_activity_at": now}},
    )
    session_doc["expires_at"] = new_expiry

    try:
        user_oid = ObjectId(user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user identity.") from exc

    user_doc = await db["users"].find_one({"_id": user_oid})
    if not user_doc or not user_doc.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive or unavailable.",
        )

    user = UserPublic(
        id=str(user_doc["_id"]),
        username=user_doc["username"],
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        role=user_doc["role"],
        is_active=user_doc["is_active"],
        last_login_at=user_doc.get("last_login_at"),
        created_at=user_doc["created_at"],
    )
    return user, session_doc


async def get_current_user(
    auth: tuple[UserPublic, dict] = Depends(get_current_session),
) -> UserPublic:
    return auth[0]


async def require_admin(user: UserPublic = Depends(get_current_user)) -> UserPublic:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges are required for this action.",
        )
    return user


async def load_org_settings_and_logo(
    db: AsyncDatabase,
    bucket: AsyncGridFSBucket | None = None,
    *,
    for_pdf: bool = False,
) -> tuple[OrganizationSettings, bytes | None]:
    """Load organization settings and optional logo bytes from MongoDB.

    When ``for_pdf`` is True and ``branding_scope == 'pdf_only'``, returns the
    PDF-specific branding fields and PDF logo without changing site branding.
    """
    doc = await db["organization_settings"].find_one({"_id": "default"})
    if not doc:
        return OrganizationSettings(), None

    branding_scope = doc.get("branding_scope", "site_and_pdf")
    if branding_scope not in ("site_and_pdf", "pdf_only"):
        branding_scope = "site_and_pdf"

    site_org_name = doc.get("organization_name", "Vedic Jyotish Sansthan Prayagraj")
    site_tagline = doc.get("tagline", "")
    site_address = doc.get("address", "")
    site_phone = doc.get("phone", "")
    site_email = doc.get("email", "")
    site_logo_id = doc.get("logo_file_id")

    pdf_org_name = doc.get("pdf_organization_name", "")
    pdf_tagline = doc.get("pdf_tagline", "")
    pdf_address = doc.get("pdf_address", "")
    pdf_phone = doc.get("pdf_phone", "")
    pdf_email = doc.get("pdf_email", "")
    pdf_logo_id = doc.get("pdf_logo_file_id")
    pdf_logo_cleared = bool(doc.get("pdf_logo_cleared", False))

    use_pdf_override = for_pdf and branding_scope == "pdf_only"
    eff_org_name = (pdf_org_name or site_org_name) if use_pdf_override else site_org_name
    eff_tagline = pdf_tagline if use_pdf_override else site_tagline
    eff_address = pdf_address if use_pdf_override else site_address
    eff_phone = pdf_phone if use_pdf_override else site_phone
    eff_email = pdf_email if use_pdf_override else site_email

    if use_pdf_override:
        target_logo_id = None if pdf_logo_cleared else (pdf_logo_id or site_logo_id)
    else:
        target_logo_id = site_logo_id

    logo_bytes: bytes | None = None
    if bucket is not None and target_logo_id is not None:
        try:
            logo_bytes = await download_bytes(bucket, target_logo_id)
        except Exception:
            logo_bytes = None

    settings_obj = OrganizationSettings(
        organization_name=eff_org_name,
        tagline=eff_tagline,
        address=eff_address,
        phone=eff_phone,
        email=eff_email,
        website=doc.get("website", ""),
        primary_color=doc.get("primary_color", "#7C2D12"),
        secondary_color=doc.get("secondary_color", "#B45309"),
        accent_color=doc.get("accent_color", "#FFFBEB"),
        has_logo=bool(target_logo_id) if use_pdf_override else bool(site_logo_id),
        branding_scope=branding_scope,
        pdf_organization_name=pdf_org_name,
        pdf_tagline=pdf_tagline,
        pdf_address=pdf_address,
        pdf_phone=pdf_phone,
        pdf_email=pdf_email,
        pdf_has_logo=bool(pdf_logo_id),
        pdf_logo_cleared=pdf_logo_cleared,
        ai_explanations_enabled=bool(doc.get("ai_explanations_enabled", False)),
        calculation_conventions=doc.get("calculation_conventions") or {},
        updated_at=doc.get("updated_at"),
    )
    return settings_obj, logo_bytes
