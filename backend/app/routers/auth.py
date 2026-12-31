"""Authentication routes."""

from datetime import datetime, timezone
import re
import secrets
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response, status
# pyrefly: ignore[missing-import]
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.config import Settings, get_settings
from app.deps import (
    SESSION_COOKIE_NAME,
    _db_dep,
    get_current_session,
    get_current_user,
)
from app.models.auth import (
    AuthSessionResponse,
    LoginRequest,
    RegisterRequest,
    UpdateProfileRequest,
    UserPublic,
)
from app.services.auth_service import (
    create_session_token,
    generate_id,
    hash_password,
    verify_password,
)
from app.services.cashfree_service import normalize_indian_phone

router = APIRouter(prefix="/api/auth", tags=["auth"])


async def _issue_session_response(
    db: AsyncDatabase,
    user_doc: dict,
    response: Response,
    settings: Settings,
    now: datetime,
) -> AuthSessionResponse:
    """Create a server-side session, set HttpOnly cookie, and return AuthSessionResponse."""
    session_id = generate_id("sess_")
    user_id = str(user_doc["_id"])
    token, expires_at = create_session_token(user_id, user_doc["role"], session_id, settings)

    await db["sessions"].insert_one(
        {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": now,
            "last_activity_at": now,
            "expires_at": expires_at,
            "revoked": False,
        }
    )
    await db["users"].update_one({"_id": user_doc["_id"]}, {"$set": {"last_login_at": now}})

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.session_timeout_minutes * 60,
        path="/",
    )

    account_type = user_doc.get("account_type", "personal")
    if account_type not in ("personal", "business"):
        account_type = "personal"

    return AuthSessionResponse(
        user=UserPublic(
            id=user_id,
            username=user_doc["username"],
            email=user_doc["email"],
            full_name=user_doc["full_name"],
            role=user_doc["role"],
            is_active=user_doc["is_active"],
            account_type=account_type,
            mobile=user_doc.get("mobile", "") or "",
            address=user_doc.get("address", "") or "",
            organization_name=user_doc.get("organization_name", "") or "",
            head_name=user_doc.get("head_name", "") or "",
            last_login_at=now,
            created_at=user_doc["created_at"],
        ),
        session_expires_at=expires_at,
        session_timeout_minutes=settings.session_timeout_minutes,
    )


async def _unique_username_from_email(db: AsyncDatabase, email_lower: str) -> str:
    """Derive a clean unique username from an email address."""
    local = email_lower.split("@")[0]
    base = re.sub(r"[^a-zA-Z0-9._-]+", "_", local).strip("._-")[:40] or "user"
    if len(base) < 3:
        base = f"{base}_user"
    candidate = base
    while await db["users"].find_one({"username": candidate}):
        candidate = f"{base[:32]}_{secrets.token_hex(2)}"
    return candidate


@router.post("/register", response_model=AuthSessionResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Register a new user account with email and password, store Argon2 hash, and sign in."""
    email_lower = payload.email.strip().lower()
    full_name = " ".join(payload.full_name.strip().split())
    if len(full_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter your full name (at least 2 characters).",
        )

    raw_mobile = (payload.mobile or "").strip()
    normalized_mobile = ""
    if raw_mobile:
        normalized_mobile = normalize_indian_phone(raw_mobile) or ""
        if not normalized_mobile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter a valid 10-digit Indian mobile number.",
            )

    existing = await db["users"].find_one({"email": email_lower})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead.",
        )

    now = datetime.now(timezone.utc)
    username = await _unique_username_from_email(db, email_lower)
    new_user = {
        "username": username,
        "email": email_lower,
        "full_name": full_name,
        "mobile": normalized_mobile,
        "role": "user",
        "password_hash": hash_password(payload.password),
        "is_active": True,
        "created_at": now,
        "updated_at": now,
        "last_login_at": now,
    }
    try:
        res = await db["users"].insert_one(new_user)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead.",
        ) from exc

    new_user["_id"] = res.inserted_id
    return await _issue_session_response(db, new_user, response, settings, now)


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Authenticate user or staff using username or email and password."""
    ident = payload.identifier.strip()
    ident_lower = ident.lower()
    user_doc = await db["users"].find_one(
        {"$or": [{"username": ident}, {"username": ident_lower}, {"email": ident_lower}]}
    )

    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if not user_doc.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is disabled. Please contact an administrator.",
        )

    now = datetime.now(timezone.utc)
    return await _issue_session_response(db, user_doc, response, settings, now)


@router.post("/logout")
async def logout(
    response: Response,
    auth: tuple[UserPublic, dict] = Depends(get_current_session),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Revoke the current server-side session and clear the session cookie."""
    _, session_doc = auth
    await db["sessions"].update_one(
        {"_id": session_doc["_id"]},
        {"$set": {"revoked": True}},
    )
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=AuthSessionResponse)
async def get_me(
    auth: tuple[UserPublic, dict] = Depends(get_current_session),
    settings: Settings = Depends(get_settings),
):
    """Return the signed-in staff member and current session expiry."""
    user, session_doc = auth
    expires_at = session_doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return AuthSessionResponse(
        user=user,
        session_expires_at=expires_at,
        session_timeout_minutes=settings.session_timeout_minutes,
    )


@router.put("/profile", response_model=UserPublic)
async def update_my_profile(
    payload: UpdateProfileRequest,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Update signed-in user's personal or organization profile details (registered email remains fixed)."""
    mobile = payload.mobile.strip()
    address = payload.address.strip()
    org_name = " ".join(payload.organization_name.strip().split())
    head_name = " ".join(payload.head_name.strip().split())
    full_name = " ".join(payload.full_name.strip().split())

    if payload.account_type == "business":
        if len(org_name) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter your organization name (at least 2 characters).",
            )
        if len(head_name) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter the organization head name (at least 2 characters).",
            )
        next_full_name = head_name
    else:
        if len(full_name) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter your full name (at least 2 characters).",
            )
        next_full_name = full_name

    now = datetime.now(timezone.utc)
    updated = await db["users"].find_one_and_update(
        {"_id": ObjectId(user.id)},
        {
            "$set": {
                "account_type": payload.account_type,
                "full_name": next_full_name,
                "mobile": mobile,
                "address": address,
                "organization_name": org_name,
                "head_name": head_name,
                "updated_at": now,
            }
        },
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    return UserPublic(
        id=str(updated["_id"]),
        username=updated["username"],
        email=updated["email"],
        full_name=updated["full_name"],
        role=updated["role"],
        is_active=updated["is_active"],
        account_type=updated.get("account_type", "personal"),
        mobile=updated.get("mobile", "") or "",
        address=updated.get("address", "") or "",
        organization_name=updated.get("organization_name", "") or "",
        head_name=updated.get("head_name", "") or "",
        last_login_at=updated.get("last_login_at"),
        created_at=updated["created_at"],
    )
