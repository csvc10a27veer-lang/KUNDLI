"""Focused Cashfree membership payment tests (mocked gateway + optional real MongoDB tests)."""

import base64
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
from bson import ObjectId
from fastapi.testclient import TestClient
import pytest
from pymongo.errors import DuplicateKeyError

from app.config import Settings, get_settings
from app.deps import _db_dep, _gridfs_dep
from app.main import create_app
from app.services.auth_service import hash_password
from app.services.cashfree_service import (
    CashfreeUncertainOrderError,
    paise_to_rupees_str,
    rupees_to_paise,
    verify_cashfree_webhook_signature,
)
from app.services.payment_fulfillment import (
    fulfill_completed_order,
    run_reconciliation_sweep,
    verify_and_fulfill_order,
)
from tests.test_api import _FakeCollection, _FakeDB, _FakeGridFS, _match_filter


def _nested_get(doc: dict, path: str):
    cur = doc
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, False
        cur = cur[part]
    return cur, True


def _nested_set(doc: dict, path: str, value) -> None:
    parts = path.split(".")
    cur = doc
    for part in parts[:-1]:
        if part not in cur or not isinstance(cur[part], dict):
            cur[part] = {}
        cur = cur[part]
    cur[parts[-1]] = deepcopy(value)


def _match_payment_filter(doc: dict, filt: dict) -> bool:
    if not filt:
        return True
    for k, v in filt.items():
        if k == "$or":
            if not any(_match_payment_filter(doc, sub) for sub in v):
                return False
            continue
        if k == "$and":
            if not all(_match_payment_filter(doc, sub) for sub in v):
                return False
            continue
        val, exists = _nested_get(doc, k)
        if isinstance(v, dict):
            if "$exists" in v:
                if bool(v["$exists"]) != exists:
                    return False
            if "$ne" in v:
                if val == v["$ne"]:
                    return False
            if "$in" in v:
                if val not in v["$in"]:
                    return False
            if "$lte" in v:
                if val is None or val > v["$lte"]:
                    return False
            if "$regex" in v:
                if not _match_filter(doc, {k: v}):
                    return False
        else:
            if not exists or val != v:
                return False
    return True


def _apply_update(doc: dict, update: dict) -> None:
    if "$set" in update:
        for k, v in update["$set"].items():
            _nested_set(doc, k, v)
    if "$inc" in update:
        for k, delta in update["$inc"].items():
            cur, exists = _nested_get(doc, k)
            _nested_set(doc, k, (cur if exists and cur is not None else 0) + delta)


class _PayFakeCollection(_FakeCollection):
    def __init__(self, name: str):
        super().__init__()
        self.name = name

    def _check_unique(self, candidate: dict, skip_idx: int | None = None) -> None:
        if self.name == "payment_orders":
            for i, d in enumerate(self.docs):
                if skip_idx is not None and i == skip_idx:
                    continue
                if d.get("order_id") == candidate.get("order_id"):
                    raise DuplicateKeyError("dup order_id")
                if (
                    d.get("user_id") == candidate.get("user_id")
                    and d.get("client_request_id") == candidate.get("client_request_id")
                ):
                    raise DuplicateKeyError("dup client_request_id")
                if (
                    candidate.get("open_checkout") is True
                    and d.get("open_checkout") is True
                    and d.get("user_id") == candidate.get("user_id")
                    and d.get("gateway_environment") == candidate.get("gateway_environment")
                ):
                    raise DuplicateKeyError("dup open_checkout")
        elif self.name == "payment_webhook_events":
            for i, d in enumerate(self.docs):
                if skip_idx is not None and i == skip_idx:
                    continue
                if d.get("event_key") == candidate.get("event_key"):
                    raise DuplicateKeyError("dup event_key")

    async def find_one(self, filt: dict):
        for d in self.docs:
            if _match_payment_filter(d, filt):
                return deepcopy(d)
        return None

    async def insert_one(self, doc: dict):
        copy = deepcopy(doc)
        if "_id" not in copy:
            copy["_id"] = ObjectId()
        self._check_unique(copy)
        self.docs.append(copy)
        from tests.test_api import _InsertResult
        return _InsertResult(copy["_id"])

    async def update_one(self, filt: dict, update: dict, upsert: bool = False):
        for i, d in enumerate(self.docs):
            if _match_payment_filter(d, filt):
                cand = deepcopy(d)
                _apply_update(cand, update)
                self._check_unique(cand, skip_idx=i)
                self.docs[i] = cand
                return
        if upsert:
            cand = deepcopy(filt)
            _apply_update(cand, update)
            self._check_unique(cand)
            self.docs.append(cand)

    async def find_one_and_update(self, filt: dict, update: dict, return_document: bool = True):
        for i, d in enumerate(self.docs):
            if _match_payment_filter(d, filt):
                cand = deepcopy(d)
                _apply_update(cand, update)
                self._check_unique(cand, skip_idx=i)
                self.docs[i] = cand
                return deepcopy(cand)
        return None

    def find(self, filt: dict):
        from tests.test_api import _FakeCursor
        return _FakeCursor([deepcopy(d) for d in self.docs if _match_payment_filter(d, filt)])


class _PayFakeDB(_FakeDB):
    def __getitem__(self, name: str) -> _PayFakeCollection:
        if name not in self._cols:
            self._cols[name] = _PayFakeCollection(name)
        return self._cols[name]  # type: ignore[return-value]


def _sign_webhook(raw_body: bytes, timestamp: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), timestamp.encode("utf-8") + raw_body, hashlib.sha256).digest()
    return base64.b64encode(digest).decode("ascii")


def _build_payment_client(*, cashfree_enabled: bool = True):
    fake_db = _PayFakeDB()
    fake_fs = _FakeGridFS()
    now = datetime.now(timezone.utc)
    fake_db["users"].docs.extend(
        [
            {
                "_id": ObjectId(),
                "username": "admin1",
                "email": "admin@example.com",
                "full_name": "Admin User",
                "role": "admin",
                "password_hash": hash_password("TestAdminPass123!"),
                "is_active": True,
                "created_at": now,
            },
            {
                "_id": ObjectId(),
                "username": "staff1",
                "email": "staff@example.com",
                "full_name": "Staff User",
                "role": "staff",
                "password_hash": hash_password("TestStaffPass123!"),
                "is_active": True,
                "created_at": now,
            },
            # Legacy user with NO membership_version, admin_membership_revision, or payment_receipts fields!
            {
                "_id": ObjectId(),
                "username": "legacy_user",
                "email": "legacy@example.com",
                "full_name": "Legacy Buyer",
                "role": "user",
                "mobile": "9876543210",
                "password_hash": hash_password("BuyerPass123!"),
                "is_active": True,
                "created_at": now,
            },
            {
                "_id": ObjectId(),
                "username": "other_user",
                "email": "other@example.com",
                "full_name": "Other User",
                "role": "user",
                "mobile": "9876543211",
                "password_hash": hash_password("OtherPass123!"),
                "is_active": True,
                "created_at": now,
            },
        ]
    )
    settings = Settings(
        environment="development",
        jwt_secret_key="test_secret_key_for_payments_1234567890",
        session_timeout_minutes=60,
        cookie_secure=False,
        cashfree_enabled=cashfree_enabled,
        cashfree_mode="sandbox",
        cashfree_api_version="2026-01-01",
        cashfree_app_id="TEST_SANDBOX_APP_ID",
        cashfree_secret_key="TEST_SANDBOX_SECRET_KEY",
        cashfree_reconcile_enabled=False,
        frontend_public_url="http://localhost:3000",
    )
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[_db_dep] = lambda: fake_db
    app.dependency_overrides[_gridfs_dep] = lambda: fake_fs
    return TestClient(app), fake_db, settings


def test_paise_conversion_and_webhook_hmac():
    assert rupees_to_paise(199.0) == 19900
    assert rupees_to_paise(499.99) == 49999
    assert paise_to_rupees_str(49999) == "499.99"
    body = b'{"type":"PAYMENT_SUCCESS_WEBHOOK"}'
    ts = "1735000000000"
    sig = _sign_webhook(body, ts, "TEST_SECRET")
    assert verify_cashfree_webhook_signature(body, ts, sig, "TEST_SECRET") is True
    assert verify_cashfree_webhook_signature(body + b" ", ts, sig, "TEST_SECRET") is False
    assert verify_cashfree_webhook_signature(body, ts, "bad_sig", "TEST_SECRET") is False


def test_purchase_rules_roles_legacy_user_and_price_snapshot(monkeypatch):
    client, fake_db, _ = _build_payment_client()

    created_calls = []

    async def fake_create(settings, **kw):
        created_calls.append(kw)
        return {
            "cf_order_id": f"cf_{kw['order_id']}",
            "order_id": kw["order_id"],
            "order_status": "ACTIVE",
            "payment_session_id": f"sess_{kw['order_id']}",
        }

    async def fake_verify(settings, **kw):
        return {
            "verified": True,
            "is_paid": True,
            "mismatch_reason": "",
            "order_status": "PAID",
            "cf_order_id": f"cf_{kw['order_id']}",
            "cf_payment_id": "cfpay_1",
            "payment_session_id": f"sess_{kw['order_id']}",
            "attempts": [
                {"cf_payment_id": "cfpay_fail", "payment_status": "FAILED", "amount_paise": 19900, "currency": "INR"},
                {"cf_payment_id": "cfpay_1", "payment_status": "SUCCESS", "amount_paise": 19900, "currency": "INR"},
            ],
        }

    monkeypatch.setattr("app.routers.payments.create_cashfree_order", fake_create)
    monkeypatch.setattr("app.services.payment_fulfillment.verify_order_and_payments", fake_verify)

    # Staff cannot purchase (admin is allowed to test in sandbox mode only)
    assert client.post("/api/auth/login", json={"identifier": "staff1", "password": "TestStaffPass123!"}).status_code == 200
    assert client.post("/api/payments/orders", json={"plan_slug": "personal", "billing_cycle": "monthly", "client_request_id": "staff_req_1234"}).status_code == 403
    client.post("/api/auth/logout")

    # Legacy user creates Basic monthly order (₹199 = 19900 paise)
    assert client.post("/api/auth/login", json={"identifier": "legacy_user", "password": "BuyerPass123!"}).status_code == 200
    r1 = client.post(
        "/api/payments/orders",
        json={"plan_slug": "personal", "billing_cycle": "monthly", "client_request_id": "req_legacy_0001"},
    )
    assert r1.status_code == 200
    order_id = r1.json()["order_id"]
    assert r1.json()["amount_paise"] == 19900
    assert r1.json()["open_checkout"] is True

    # Repeat same client_request_id returns original order; different selection returns 409
    r_dup = client.post(
        "/api/payments/orders",
        json={"plan_slug": "personal", "billing_cycle": "monthly", "client_request_id": "req_legacy_0001"},
    )
    assert r_dup.status_code == 200 and r_dup.json()["order_id"] == order_id
    r_mismatch = client.post(
        "/api/payments/orders",
        json={"plan_slug": "business", "billing_cycle": "monthly", "client_request_id": "req_legacy_0001"},
    )
    assert r_mismatch.status_code == 409

    # Two tabs with different request IDs: same selection resumes; different selection returns 409
    r_tab_same = client.post(
        "/api/payments/orders",
        json={"plan_slug": "personal", "billing_cycle": "monthly", "client_request_id": "req_legacy_tab2"},
    )
    assert r_tab_same.status_code == 200 and r_tab_same.json()["order_id"] == order_id
    r_tab_diff = client.post(
        "/api/payments/orders",
        json={"plan_slug": "business", "billing_cycle": "yearly", "client_request_id": "req_legacy_tab3"},
    )
    assert r_tab_diff.status_code == 409

    # Admin edits plan price AFTER checkout began -> original snapshot (19900) still honored
    fake_db["plans"].docs[1]["monthly_price"] = 999.0

    # Invalid webhook signature rejected
    bad_body = json.dumps({"type": "PAYMENT_SUCCESS_WEBHOOK", "data": {"order": {"order_id": order_id}}}).encode()
    assert client.post("/api/payments/webhooks/cashfree", content=bad_body, headers={"x-webhook-signature": "bad", "x-webhook-timestamp": "1"}).status_code == 401

    # Valid webhook activates membership and records both failed + success attempts
    ts = "1735000001000"
    sig = _sign_webhook(bad_body, ts, "TEST_SANDBOX_SECRET_KEY")
    wh = client.post("/api/payments/webhooks/cashfree", content=bad_body, headers={"x-webhook-signature": sig, "x-webhook-timestamp": ts})
    assert wh.status_code == 200

    st = client.get(f"/api/payments/orders/{order_id}").json()
    assert st["payment_status"] == "COMPLETED"
    assert st["fulfillment_status"] == "COMPLETED"
    assert st["amount_paise"] == 19900
    assert st["attempt_count"] == 2
    assert st["open_checkout"] is False
    first_expiry = st["membership_expires_at_after"]

    # Duplicate webhook is a no-op (expiry unchanged)
    wh2 = client.post("/api/payments/webhooks/cashfree", content=bad_body, headers={"x-webhook-signature": sig, "x-webhook-timestamp": ts})
    assert wh2.status_code == 200 and wh2.json()["deduplicated"] is True
    assert client.get(f"/api/payments/orders/{order_id}").json()["membership_expires_at_after"] == first_expiry

    # Active plan switch (personal -> business) is blocked
    assert client.post(
        "/api/payments/orders",
        json={"plan_slug": "business", "billing_cycle": "monthly", "client_request_id": "req_switch_block"},
    ).status_code == 409

    # Another user cannot read order status
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"identifier": "other_user", "password": "OtherPass123!"}).status_code == 200
    assert client.get(f"/api/payments/orders/{order_id}").status_code == 403


@pytest.mark.anyio
async def test_timeout_recovery_crash_receipt_and_admin_revoke_review(monkeypatch):
    client, fake_db, settings = _build_payment_client()
    # 1. Create Order timeout -> preserves UNKNOWN and original merchant order ID + UUID
    seen_ids = []

    async def timeout_create(settings, **kw):
        seen_ids.append((kw["order_id"], kw["idempotency_key"]))
        raise CashfreeUncertainOrderError("simulated timeout")

    async def still_active_verify(settings, **kw):
        return {
            "verified": True,
            "is_paid": False,
            "mismatch_reason": "",
            "order_status": "ACTIVE",
            "cf_order_id": f"cf_{kw['order_id']}",
            "payment_session_id": f"recovered_sess_{kw['order_id']}",
            "attempts": [],
        }

    monkeypatch.setattr("app.routers.payments.create_cashfree_order", timeout_create)
    monkeypatch.setattr("app.services.payment_fulfillment.verify_order_and_payments", still_active_verify)
    assert client.post("/api/auth/login", json={"identifier": "legacy_user", "password": "BuyerPass123!"}).status_code == 200
    r = client.post(
        "/api/payments/orders",
        json={"plan_slug": "personal", "billing_cycle": "monthly", "client_request_id": "req_timeout_0001"},
    )
    assert r.status_code == 200
    assert r.json()["payment_session_id"].startswith("recovered_sess_")
    assert len(seen_ids) == 1

    # 2. Crash after user update before order marked COMPLETED -> replay restores original receipt without double extension
    order_id = r.json()["order_id"]
    user_doc = await fake_db["users"].find_one({"username": "legacy_user"})
    now = datetime.now(timezone.utc)
    orig_expiry = now + timedelta(days=30)
    later_expiry = orig_expiry + timedelta(days=30)
    await fake_db["users"].update_one(
        {"_id": user_doc["_id"]},
        {
            "$set": {
                "plan": "personal",
                "membership_expires_at": later_expiry,
                f"payment_receipts.{order_id}": {
                    "order_id": order_id,
                    "plan_slug": "personal",
                    "billing_cycle": "monthly",
                    "duration_days": 30,
                    "applied_at": now,
                    "expires_at_before": None,
                    "expires_at_after": orig_expiry,
                },
            },
            "$inc": {"membership_version": 2},
        },
    )
    await fake_db["payment_orders"].update_one(
        {"order_id": order_id},
        {"$set": {"payment_status": "COMPLETED", "fulfillment_status": "PENDING"}},
    )
    recovered = await fulfill_completed_order(fake_db, order_id, now=now)
    assert recovered["fulfillment_status"] == "COMPLETED"
    assert recovered["membership_expires_at_after"] == orig_expiry
    assert (await fake_db["users"].find_one({"_id": user_doc["_id"]}))["membership_expires_at"] == later_expiry

    # 3. Admin revocation during open checkout sends verified payment to NEEDS_REVIEW
    oid2 = "KN_REV_TEST_01"
    await fake_db["payment_orders"].insert_one(
        {
            "order_id": oid2,
            "user_id": str(user_doc["_id"]),
            "client_request_id": "req_rev_0001",
            "idempotency_key": "idem_rev_0001",
            "plan_slug": "personal",
            "plan_name_snapshot": "Basic Plan",
            "billing_cycle": "monthly",
            "duration_days": 30,
            "amount_paise": 19900,
            "currency": "INR",
            "gateway": "CASHFREE",
            "gateway_environment": "SANDBOX",
            "expected_admin_membership_revision": 0,
            "payment_status": "COMPLETED",
            "fulfillment_status": "PENDING",
            "open_checkout": True,
            "created_at": now,
            "updated_at": now,
        }
    )
    await fake_db["users"].update_one(
        {"_id": user_doc["_id"]},
        {"$inc": {"admin_membership_revision": 1, "membership_version": 1}},
    )
    rev_res = await fulfill_completed_order(fake_db, oid2, now=now)
    assert rev_res["fulfillment_status"] == "NEEDS_REVIEW"
    assert rev_res["review_reason"] == "admin_membership_changed_during_checkout"


@pytest.mark.anyio
async def test_disabled_new_checkout_still_activates_existing_paid_order(monkeypatch):
    client, fake_db, settings = _build_payment_client(cashfree_enabled=False)
    user_doc = await fake_db["users"].find_one({"username": "legacy_user"})
    now = datetime.now(timezone.utc)

    # New checkout blocked with 503
    assert client.post("/api/auth/login", json={"identifier": "legacy_user", "password": "BuyerPass123!"}).status_code == 200
    assert client.post(
        "/api/payments/orders",
        json={"plan_slug": "personal", "billing_cycle": "monthly", "client_request_id": "req_disabled_01"},
    ).status_code == 503

    # Existing paid order still activates via reconciliation sweep even when cashfree_enabled=False
    await fake_db["payment_orders"].insert_one(
        {
            "order_id": "KN_EXISTING_PAID_01",
            "user_id": str(user_doc["_id"]),
            "client_request_id": "req_existing_01",
            "idempotency_key": "idem_existing_01",
            "plan_slug": "business",
            "plan_name_snapshot": "Premium Plan",
            "billing_cycle": "yearly",
            "duration_days": 365,
            "amount_paise": 499900,
            "currency": "INR",
            "gateway": "CASHFREE",
            "gateway_environment": "SANDBOX",
            "expected_admin_membership_revision": 0,
            "payment_status": "COMPLETED",
            "fulfillment_status": "PENDING",
            "open_checkout": True,
            "created_at": now,
            "updated_at": now,
        }
    )
    count = await run_reconciliation_sweep(fake_db, settings, now=now)
    assert count == 1
    done = await fake_db["payment_orders"].find_one({"order_id": "KN_EXISTING_PAID_01"})
    assert done["fulfillment_status"] == "COMPLETED"
    updated_user = await fake_db["users"].find_one({"_id": user_doc["_id"]})
    assert updated_user["plan"] == "business"


@pytest.mark.anyio
async def test_mismatch_amount_goes_to_needs_review(monkeypatch):
    _, fake_db, settings = _build_payment_client()
    user_doc = await fake_db["users"].find_one({"username": "legacy_user"})
    now = datetime.now(timezone.utc)
    await fake_db["payment_orders"].insert_one(
        {
            "order_id": "KN_MISMATCH_01",
            "user_id": str(user_doc["_id"]),
            "client_request_id": "req_mismatch_01",
            "idempotency_key": "idem_mismatch_01",
            "plan_slug": "personal",
            "plan_name_snapshot": "Basic Plan",
            "billing_cycle": "monthly",
            "duration_days": 30,
            "amount_paise": 19900,
            "currency": "INR",
            "gateway": "CASHFREE",
            "gateway_environment": "SANDBOX",
            "expected_admin_membership_revision": 0,
            "payment_status": "PENDING",
            "fulfillment_status": "PENDING",
            "open_checkout": True,
            "created_at": now,
            "updated_at": now,
        }
    )

    async def mismatch_verify(settings, **kw):
        return {
            "verified": False,
            "is_paid": False,
            "mismatch_reason": "amount_or_currency_mismatch",
            "order_status": "PAID",
            "cf_order_id": "cf_mis",
            "payment_session_id": "",
            "attempts": [],
        }

    monkeypatch.setattr("app.services.payment_fulfillment.verify_order_and_payments", mismatch_verify)
    res = await verify_and_fulfill_order(fake_db, "KN_MISMATCH_01", settings, now=now)
    assert res["fulfillment_status"] == "NEEDS_REVIEW"
    assert res["review_reason"] == "amount_or_currency_mismatch"
    assert (await fake_db["users"].find_one({"_id": user_doc["_id"]})).get("plan", "free") == "free"


@pytest.mark.skipif(not os.getenv("TEST_MONGODB_URI"), reason="Set TEST_MONGODB_URI to run real MongoDB index & concurrency tests")
@pytest.mark.anyio
async def test_real_mongodb_unique_indexes_and_concurrent_renewals():
    """Runnable integration test against real standalone MongoDB (set TEST_MONGODB_URI)."""
    import asyncio
    from pymongo import AsyncMongoClient
    from app.db import ensure_indexes

    client = AsyncMongoClient(os.environ["TEST_MONGODB_URI"])
    db = client["kundli_payment_test_tmp"]
    try:
        await db.drop_collection("payment_orders")
        await db.drop_collection("payment_webhook_events")
        await db.drop_collection("users")
        await ensure_indexes(db)

        uid = ObjectId()
        now = datetime.now(timezone.utc)
        await db["users"].insert_one(
            {
                "_id": uid,
                "username": "real_buyer",
                "email": "real@example.com",
                "full_name": "Real Buyer",
                "role": "user",
                "is_active": True,
                "created_at": now,
            }
        )
        # 1. Partial unique index blocks second open checkout for same (user, env)
        await db["payment_orders"].insert_one(
            {
                "order_id": "KN_REAL_OPEN_1",
                "user_id": str(uid),
                "client_request_id": "req_real_1",
                "idempotency_key": "idem_real_1",
                "gateway_environment": "SANDBOX",
                "open_checkout": True,
            }
        )
        with pytest.raises(DuplicateKeyError):
            await db["payment_orders"].insert_one(
                {
                    "order_id": "KN_REAL_OPEN_2",
                    "user_id": str(uid),
                    "client_request_id": "req_real_2",
                    "idempotency_key": "idem_real_2",
                    "gateway_environment": "SANDBOX",
                    "open_checkout": True,
                }
            )
        await db["payment_orders"].update_one({"order_id": "KN_REAL_OPEN_1"}, {"$set": {"open_checkout": False}})

        # 2. Two distinct paid renewals concurrently preserve both 30-day terms (+60d total)
        for idx in (1, 2):
            await db["payment_orders"].insert_one(
                {
                    "order_id": f"KN_REAL_REN_{idx}",
                    "user_id": str(uid),
                    "client_request_id": f"req_ren_{idx}",
                    "idempotency_key": f"idem_ren_{idx}",
                    "plan_slug": "personal",
                    "plan_name_snapshot": "Basic Plan",
                    "billing_cycle": "monthly",
                    "duration_days": 30,
                    "amount_paise": 19900,
                    "currency": "INR",
                    "gateway": "CASHFREE",
                    "gateway_environment": "SANDBOX",
                    "expected_admin_membership_revision": 0,
                    "payment_status": "COMPLETED",
                    "fulfillment_status": "PENDING",
                    "open_checkout": False,
                    "created_at": now,
                    "updated_at": now,
                }
            )
        await asyncio.gather(
            fulfill_completed_order(db, "KN_REAL_REN_1", now=now),
            fulfill_completed_order(db, "KN_REAL_REN_2", now=now),
        )
        u = await db["users"].find_one({"_id": uid})
        exp = u["membership_expires_at"]
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        assert abs((exp - (now + timedelta(days=60))).total_seconds()) < 5
        assert len(u["payment_receipts"]) == 2
    finally:
        await client.drop_database("kundli_payment_test_tmp")
        await client.close()
