"""Cashfree Payment Gateway (PG 2026-01-01) async httpx client and verification helpers."""

import base64
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import hmac
import re
from typing import Any
import httpx

from app.config import Settings

CASHFREE_MIN_ORDER_PAISE = 100  # INR 1.00
_INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")


class CashfreeError(Exception):
    """Base exception for sanitized Cashfree gateway failures."""


class CashfreeUncertainOrderError(CashfreeError):
    """Raised when Create Order times out or returns 429/5xx (outcome unknown)."""


class CashfreeApiError(CashfreeError):
    """Raised on definitive Cashfree HTTP errors (4xx, invalid config, etc.)."""

    def __init__(self, message: str, status_code: int = 502, code: str = "CASHFREE_API_ERROR"):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


def rupees_to_paise(value: float | int | str | Decimal) -> int:
    """Convert a rupee amount using Decimal(str(value)) with ROUND_HALF_UP to integer paise."""
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Invalid monetary amount.") from exc
    if not dec.is_finite():
        raise ValueError("Invalid monetary amount.")
    paise = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paise)


def paise_to_rupees_str(paise: int) -> str:
    """Format integer paise into exact 2-decimal rupee string (e.g. 19900 -> '199.00')."""
    if not isinstance(paise, int) or paise < 0:
        raise ValueError("Paise amount must be a non-negative integer.")
    return f"{(Decimal(paise) / Decimal('100')).quantize(Decimal('0.01'))}"


def paise_to_rupees_float(paise: int) -> float:
    """Return exact 2-decimal numeric rupee value for JSON payload."""
    return float(paise_to_rupees_str(paise))


def normalize_indian_phone(raw: str | None) -> str | None:
    """Normalize and validate a 10-digit Indian mobile number; returns None if invalid/missing."""
    if not raw:
        return None
    digits = re.sub(r"\D+", "", str(raw).strip())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if _INDIAN_MOBILE_RE.fullmatch(digits):
        return digits
    return None


def verify_cashfree_webhook_signature(
    raw_body: bytes,
    timestamp: str | None,
    signature: str | None,
    secret_key: str,
) -> bool:
    """Verify Base64 HMAC-SHA256(secret_key, timestamp + raw_body) in constant time."""
    if not secret_key or not timestamp or not signature or not isinstance(raw_body, (bytes, bytearray)):
        return False
    ts = str(timestamp).strip()
    sig = str(signature).strip()
    if not ts or not sig:
        return False
    digest = hmac.new(
        secret_key.encode("utf-8"),
        ts.encode("utf-8") + bytes(raw_body),
        hashlib.sha256,
    ).digest()
    expected_b64 = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(sig, expected_b64)


def resolve_base_url_for_env(gateway_environment: str, settings: Settings) -> str:
    """Return the Cashfree PG base URL scoped to the recorded order environment."""
    env = (gateway_environment or "SANDBOX").upper()
    if env == "PRODUCTION":
        if settings.cashfree_mode == "production" and settings.cashfree_base_url.strip():
            return settings.cashfree_base_url.strip().rstrip("/")
        return "https://api.cashfree.com/pg"
    if settings.cashfree_mode == "sandbox" and settings.cashfree_base_url.strip():
        return settings.cashfree_base_url.strip().rstrip("/")
    return "https://sandbox.cashfree.com/pg"


def _cashfree_headers(settings: Settings, extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "x-client-id": settings.cashfree_app_id.strip(),
        "x-client-secret": settings.cashfree_secret_key.strip(),
        "x-api-version": settings.cashfree_api_version.strip() or "2026-01-01",
    }
    if extra:
        headers.update(extra)
    return headers


def _extract_safe_error(resp: httpx.Response) -> tuple[str, str]:
    """Extract sanitized message and code from a Cashfree error response (never leaking headers/secrets)."""
    code = "CASHFREE_HTTP_ERROR"
    msg = f"Cashfree gateway returned HTTP {resp.status_code}."
    try:
        data = resp.json()
        if isinstance(data, dict):
            if data.get("code"):
                code = str(data["code"])[:60]
            if data.get("message"):
                msg = str(data["message"])[:200]
    except Exception:
        pass
    return msg, code


async def create_cashfree_order(
    settings: Settings,
    *,
    order_id: str,
    amount_paise: int,
    currency: str,
    customer_id: str,
    customer_name: str,
    customer_email: str,
    customer_phone: str,
    return_url: str,
    notify_url: str | None,
    order_expiry_iso: str,
    order_note: str,
    idempotency_key: str,
    gateway_environment: str,
) -> dict[str, Any]:
    """Create a Cashfree Hosted Checkout order (API 2026-01-01) with idempotency key."""
    if not settings.cashfree_configured:
        raise CashfreeApiError("Cashfree sandbox credentials are not configured.", status_code=503, code="NOT_CONFIGURED")
    if not isinstance(amount_paise, int) or amount_paise < CASHFREE_MIN_ORDER_PAISE:
        raise CashfreeApiError(
            "Order amount must be at least INR 1.00 (100 paise).",
            status_code=400,
            code="AMOUNT_BELOW_MINIMUM",
        )

    payload: dict[str, Any] = {
        "order_id": order_id,
        "order_amount": paise_to_rupees_float(amount_paise),
        "order_currency": currency.upper(),
        "customer_details": {
            "customer_id": str(customer_id),
            "customer_name": (customer_name or "Customer").strip()[:100] or "Customer",
            "customer_email": customer_email.strip(),
            "customer_phone": customer_phone.strip(),
        },
        "order_meta": {
            "return_url": return_url,
        },
        "order_expiry_time": order_expiry_iso,
        "order_note": order_note[:150],
        "order_tags": {
            "gatewayEnv": gateway_environment.upper(),
            "type": "MEMBERSHIP",
        },
    }
    if notify_url:
        payload["order_meta"]["notify_url"] = notify_url

    base_url = resolve_base_url_for_env(gateway_environment, settings)
    url = f"{base_url}/orders"
    headers = _cashfree_headers(settings, {"x-idempotency-key": idempotency_key})

    try:
        async with httpx.AsyncClient(timeout=settings.cashfree_timeout_seconds) as client:
            resp = await client.post(url, json=payload, headers=headers)
    except (httpx.TimeoutException, httpx.TransportError) as exc:
        raise CashfreeUncertainOrderError(f"Cashfree Create Order timed out ({type(exc).__name__}).") from exc

    if resp.status_code == 429 or resp.status_code >= 500:
        msg, _ = _extract_safe_error(resp)
        raise CashfreeUncertainOrderError(msg)
    if resp.status_code >= 400:
        msg, code = _extract_safe_error(resp)
        raise CashfreeApiError(msg, status_code=resp.status_code, code=code)

    data = resp.json()
    return {
        "cf_order_id": str(data.get("cf_order_id") or ""),
        "order_id": str(data.get("order_id") or order_id),
        "order_status": str(data.get("order_status") or "ACTIVE").upper(),
        "payment_session_id": str(data.get("payment_session_id") or ""),
    }


async def get_cashfree_order(
    settings: Settings,
    *,
    order_id: str,
    gateway_environment: str,
) -> dict[str, Any]:
    """Fetch authoritative order status from Cashfree GET /orders/{order_id}."""
    base_url = resolve_base_url_for_env(gateway_environment, settings)
    url = f"{base_url}/orders/{order_id}"
    try:
        async with httpx.AsyncClient(timeout=settings.cashfree_timeout_seconds) as client:
            resp = await client.get(url, headers=_cashfree_headers(settings))
    except (httpx.TimeoutException, httpx.TransportError) as exc:
        raise CashfreeApiError(f"Cashfree Get Order failed ({type(exc).__name__}).", status_code=502) from exc

    if resp.status_code >= 400:
        msg, code = _extract_safe_error(resp)
        raise CashfreeApiError(msg, status_code=resp.status_code, code=code)
    return resp.json()


async def get_cashfree_order_payments(
    settings: Settings,
    *,
    order_id: str,
    gateway_environment: str,
) -> list[dict[str, Any]]:
    """Fetch payment attempts for an order from Cashfree GET /orders/{order_id}/payments."""
    base_url = resolve_base_url_for_env(gateway_environment, settings)
    url = f"{base_url}/orders/{order_id}/payments"
    try:
        async with httpx.AsyncClient(timeout=settings.cashfree_timeout_seconds) as client:
            resp = await client.get(url, headers=_cashfree_headers(settings))
    except (httpx.TimeoutException, httpx.TransportError) as exc:
        raise CashfreeApiError(f"Cashfree Get Payments failed ({type(exc).__name__}).", status_code=502) from exc

    if resp.status_code >= 400:
        msg, code = _extract_safe_error(resp)
        raise CashfreeApiError(msg, status_code=resp.status_code, code=code)
    data = resp.json()
    return data if isinstance(data, list) else []


def evaluate_verified_order(
    order_data: dict[str, Any],
    attempts: list[dict[str, Any]],
    *,
    expected_order_id: str,
    expected_amount_paise: int,
    expected_currency: str = "INR",
) -> dict[str, Any]:
    """Cross-verify Cashfree order + attempts against local snapshot; returns normalized state."""
    provider_order_id = str(order_data.get("order_id") or "")
    provider_order_status = str(order_data.get("order_status") or "").upper()
    provider_currency = str(order_data.get("order_currency") or "").upper()
    provider_amount_paise = rupees_to_paise(order_data.get("order_amount", 0))

    normalized_attempts: list[dict[str, Any]] = []
    winning_attempt: dict[str, Any] | None = None
    for a in attempts:
        if not isinstance(a, dict):
            continue
        cf_pid = str(a.get("cf_payment_id") or "")
        p_status = str(a.get("payment_status") or "").upper()
        p_curr = str(a.get("payment_currency") or provider_currency or expected_currency).upper()
        try:
            p_paise = rupees_to_paise(a.get("payment_amount", 0))
        except ValueError:
            p_paise = -1
        entry = {
            "cf_payment_id": cf_pid,
            "payment_status": p_status,
            "amount_paise": p_paise,
            "currency": p_curr,
            "payment_group": str(a.get("payment_group") or ""),
            "payment_message": str(a.get("payment_message") or "")[:160],
            "payment_time": str(a.get("payment_time") or ""),
        }
        normalized_attempts.append(entry)
        if p_status == "SUCCESS" and winning_attempt is None:
            winning_attempt = entry

    if provider_order_id and provider_order_id != expected_order_id:
        return {
            "verified": False,
            "is_paid": False,
            "mismatch_reason": "order_id_mismatch",
            "order_status": provider_order_status,
            "cf_order_id": str(order_data.get("cf_order_id") or ""),
            "payment_session_id": str(order_data.get("payment_session_id") or ""),
            "attempts": normalized_attempts,
        }

    if provider_currency != expected_currency.upper() or provider_amount_paise != expected_amount_paise:
        return {
            "verified": False,
            "is_paid": False,
            "mismatch_reason": "amount_or_currency_mismatch",
            "order_status": provider_order_status,
            "cf_order_id": str(order_data.get("cf_order_id") or ""),
            "payment_session_id": str(order_data.get("payment_session_id") or ""),
            "attempts": normalized_attempts,
        }

    is_paid = provider_order_status == "PAID" and winning_attempt is not None
    if is_paid and (
        winning_attempt["currency"] != expected_currency.upper()
        or winning_attempt["amount_paise"] != expected_amount_paise
    ):
        return {
            "verified": False,
            "is_paid": False,
            "mismatch_reason": "attempt_amount_or_currency_mismatch",
            "order_status": provider_order_status,
            "cf_order_id": str(order_data.get("cf_order_id") or ""),
            "payment_session_id": str(order_data.get("payment_session_id") or ""),
            "attempts": normalized_attempts,
        }

    return {
        "verified": True,
        "is_paid": is_paid,
        "mismatch_reason": "",
        "order_status": provider_order_status,
        "cf_order_id": str(order_data.get("cf_order_id") or ""),
        "cf_payment_id": winning_attempt["cf_payment_id"] if winning_attempt else "",
        "payment_session_id": str(order_data.get("payment_session_id") or ""),
        "attempts": normalized_attempts,
    }


async def verify_order_and_payments(
    settings: Settings,
    *,
    order_id: str,
    expected_amount_paise: int,
    expected_currency: str,
    gateway_environment: str,
) -> dict[str, Any]:
    """Fetch both GET /orders/{id} and GET /orders/{id}/payments and cross-verify."""
    order_data = await get_cashfree_order(settings, order_id=order_id, gateway_environment=gateway_environment)
    attempts = await get_cashfree_order_payments(settings, order_id=order_id, gateway_environment=gateway_environment)
    return evaluate_verified_order(
        order_data,
        attempts,
        expected_order_id=order_id,
        expected_amount_paise=expected_amount_paise,
        expected_currency=expected_currency,
    )
