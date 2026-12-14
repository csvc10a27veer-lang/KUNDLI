"""Authentication routes."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response, status
# pyrefly: ignore[missing-import]
from pymongo.asynchronous.database import AsyncDatabase

from app.config import Settings, get_settings
from app.deps import (
    SESSION_COOKIE_NAME,
    _db_dep,
    get_current_session,
)
from app.models.auth import AuthSessionResponse, LoginRequest, UserPublic
from app.services.auth_service import (
    create_session_token,
    generate_id,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Authenticate staff using username or email and password."""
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
            detail="Your staff account is disabled. Please contact an administrator.",
        )

    now = datetime.now(timezone.utc)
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

    return AuthSessionResponse(
        user=UserPublic(
            id=user_id,
            username=user_doc["username"],
            email=user_doc["email"],
            full_name=user_doc["full_name"],
            role=user_doc["role"],
            is_active=user_doc["is_active"],
            last_login_at=now,
            created_at=user_doc["created_at"],
        ),
        session_expires_at=expires_at,
        session_timeout_minutes=settings.session_timeout_minutes,
    )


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
