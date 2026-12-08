"""Authentication, password hashing, JWT session, and filename utilities."""

from datetime import datetime, timedelta, timezone
import re
import secrets
import jwt
from passlib.context import CryptContext

from app.config import Settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    return pwd_context.verify(plain_password, password_hash)


def create_session_token(
    user_id: str,
    role: str,
    session_id: str,
    settings: Settings,
) -> tuple[str, datetime]:
    """Create a signed JWT bound to a server-side session record."""
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.session_timeout_minutes)
    payload = {
        "sub": user_id,
        "role": role,
        "sid": session_id,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")
    return token, expires_at


def decode_session_token(token: str, settings: Settings) -> dict:
    """Decode and validate a signed JWT session token."""
    return jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])


def generate_id(prefix: str = "") -> str:
    """Generate a URL-safe cryptographically random identifier."""
    raw = secrets.token_urlsafe(18)
    return f"{prefix}{raw}" if prefix else raw


def sanitize_kundli_name(name: str) -> tuple[str, str]:
    """Normalize a user-provided Kundli display name and produce a safe .pdf filename.

    Example: 'Rahul Sharma' -> ('Rahul Sharma', 'Kundli_Rahul_Sharma.pdf')
    """
    display = " ".join(name.strip().split())
    if not display:
        raise ValueError("Saved Kundli name cannot be empty.")

    # Remove leading 'Kundli' prefix when forming filename to avoid Kundli_Kundli_...
    stem = re.sub(r"^(kundli[\s_-]*)+", "", display, flags=re.IGNORECASE).strip()
    if not stem:
        stem = display
    safe_stem = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_")
    if not safe_stem:
        safe_stem = "Report"
    safe_stem = safe_stem[:80]
    filename = f"Kundli_{safe_stem}.pdf"
    return display, filename
