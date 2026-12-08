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
) -> tuple[OrganizationSettings, bytes | None]:
    """Load organization settings and optional logo bytes from MongoDB."""
    doc = await db["organization_settings"].find_one({"_id": "default"})
    if not doc:
        return OrganizationSettings(), None

    logo_bytes: bytes | None = None
    logo_id = doc.get("logo_file_id")
    if bucket is not None and logo_id is not None:
        try:
            logo_bytes = await download_bytes(bucket, logo_id)
        except Exception:
            logo_bytes = None

    settings_obj = OrganizationSettings(
        organization_name=doc.get("organization_name", "Vedic Jyotish Sansthan Prayagraj"),
        tagline=doc.get("tagline", ""),
        address=doc.get("address", ""),
        phone=doc.get("phone", ""),
        email=doc.get("email", ""),
        website=doc.get("website", ""),
        primary_color=doc.get("primary_color", "#7C2D12"),
        secondary_color=doc.get("secondary_color", "#B45309"),
        accent_color=doc.get("accent_color", "#FFFBEB"),
        has_logo=bool(logo_id),
        ai_explanations_enabled=bool(doc.get("ai_explanations_enabled", False)),
        calculation_conventions=doc.get("calculation_conventions") or {},
        updated_at=doc.get("updated_at"),
    )
    return settings_obj, logo_bytes
