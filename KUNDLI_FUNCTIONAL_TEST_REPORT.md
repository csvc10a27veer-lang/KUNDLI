# KUNDLI Functional Test Report

**Date:** 2026-12-31  
**Mode:** Read-only QA testing (no application code modified, no indexes changed, no live payments, no deployment).  
**Environment:** Windows, Python `3.13.9`, Node `v24.14.0`, npm `11.9.0`, Docker CLI `29.4.0` (daemon unavailable), no local `mongod`.

---

## Executive Verdicts

| Scope | Verdict | Summary |
|---|---|---|
| **Core Kundli Portal** | **CONDITIONAL PASS (NOT RELEASE-READY)** | Backend pytest (`28 passed, 1 skipped`), `tsc --noEmit` (`exit 0`), PDF rendering (EN/HI/Indic), timezone conversion, RBAC, quota enforcement, and coupon validation all pass. **Blocked on:** offline/restricted `next build` failing on `next/font/google`, interactive `next lint` prompt, and unavailable Docker/MongoDB for persistence & browser E2E. |
| **Cashfree Sandbox Integration** | **FAIL / BLOCKER** | `uniq_cf_order_per_env` compound `unique + sparse` index in `backend/app/db.py:103-108` still indexes `("SANDBOX", "")` because `payments.py:390` inserts `"cf_order_id": ""`. Two different users starting checkout concurrently before Cashfree assigns an order ID will hit `E11000`. Real MongoDB integration test (`test_real_mongodb_unique_indexes_and_concurrent_renewals`) and genuine sandbox checkout could not execute (`BLOCKED`). |
| **Public Deployment** | **NO-GO** | Blocked by: (1) `uniq_cf_order_per_env` concurrent checkout bug, (2) `next build` failing without Google Fonts network access, (3) `next lint` non-interactive failure, (4) `docker-compose.yml` exposing MongoDB `27017:27017` without auth and missing `MONGODB_URI` override over `./backend/.env`, and (5) production checkout / HTTPS webhook / real-DB persistence checks unexecuted. |

---

## Can I Deploy Today?

**No.** Smallest set of fixes & retests required before deploying:

1. **Fix `uniq_cf_order_per_env` index (`backend/app/db.py:103-108` & `backend/app/routers/payments.py`):** Replace `sparse=True` with `partialFilterExpression={"cf_order_id": {"$type": "string", "$gt": ""}}` (or omit `cf_order_id` until assigned) and retest with two concurrent users on real MongoDB (`TEST_MONGODB_URI`).
2. **Fix `next build` Google Fonts dependency (`frontend/src/app/login/layout.tsx`, `frontend/src/app/page.tsx`):** Self-host or switch to system/local font fallbacks so `next build` succeeds reliably in CI/offline builds.
3. **Add ESLint config + dev dependencies (`frontend/`):** Eliminate the interactive `next lint` prompt so CI runs non-interactively.
4. **Harden `docker-compose.yml`:** Bind MongoDB to `127.0.0.1` (or remove host port exposure), enable authentication, and ensure `backend` connects to the intended database without unintentionally falling through to Atlas.
5. **Run gated acceptance checks:** Execute `test_real_mongodb_unique_indexes_and_concurrent_renewals`, verify Docker restart/backup/restore persistence, and run one genuine Cashfree **Sandbox** checkout against an HTTPS webhook URL.

---

## Baseline Test & Build Results

| Command | Result | Evidence / Notes |
|---|---|---|
| `backend/.venv/Scripts/python.exe -m pytest -v -rs` | **28 passed, 1 skipped, 0 failed, 0 errors** (`73.95s`, exit `0`) | Skipped: `tests/test_payments.py::test_real_mongodb_unique_indexes_and_concurrent_renewals[asyncio]` — reason: `Set TEST_MONGODB_URI to run real MongoDB index & concurrency tests`. `test_api.py` uses `_FakeDB` / `_FakeGridFS`; `test_payments.py` mocks Cashfree httpx calls. |
| `frontend: tsc --noEmit` | **PASS** (exit `0`) | Clean TypeScript compile across all routes and components. |
| `frontend: next lint` | **FAIL (Interactive prompt)** (exit `1`) | Prompts `? How would you like to configure ESLint?`. No ESLint config file exists in `frontend/`. |
| `frontend: next build` | **FAIL** (exit `1`) | `next/font` failed to fetch `Cinzel`, `Inter`, and `Noto Serif Devanagari` from `fonts.googleapis.com` in `src/app/login/layout.tsx` and `src/app/page.tsx`. (`src/app/layout.tsx` and `globals.css` do not import Google Fonts.) |
| `docker info` / `mongod --version` | **BLOCKED** | Docker daemon not running (`open //./pipe/docker_engine: The system cannot find the file specified`); `mongod` not installed locally. |

---

## Feature Matrix

| Feature | Role(s) | Page / API | Method | Result | Evidence & Notes |
|---|---|---|---|---|---|
| Registration (incl. 10-digit mobile) | Public | `/login?mode=register`, `POST /api/auth/register` | API + Static | **PASS** | `201 Created`, normalizes/stores mobile, rejects invalid mobile with `400`. |
| Login / Logout / Protected after logout | All | `/login`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me` | API + Mocked | **PASS** | `test_api.py` + `qa_verify.py`: logout invalidates session; `/api/auth/me` returns `401`. |
| Static branding on Landing & Login/Register | Public | `/`, `/login` | Static | **PASS** | Locked to `Vedic Marg` / `वैदिक मार्ग` / `/images/vjsp-logo.png?v=2` (no `getPublicBranding()` call). |
| Roles & cross-account isolation | `user`, `staff`, `admin` | `/api/admin/*`, `/api/kundlis/*`, `/api/payments/orders/{id}` | API + Mocked | **PASS** | Ordinary users get `403` on admin routes; cannot read/delete other users' Kundlis or orders. |
| Profiles & per-user branding settings | `user`, `staff`, `admin` | `/settings`, `/api/settings/*`, `/api/admin/users/{id}/settings` | API + Mocked | **PASS** | `test_per_user_settings_isolation_and_admin_view_edit`, `test_settings_branding_scope_and_logo_clear`. |
| Timezone conversion (prev UTC date) | System | `convert_local_to_utc` | Direct Python | **PASS** | `2026-01-15T02:30:00+05:30` → `2026-01-14T21:00:00+00:00` (`UTC+05:30`). |
| Geocoding & fallback | Authenticated | `/api/locations/search` | Mocked | **PASS** | `test_location_time.py` (6/6 passed: Google, LocationIQ, graceful fallback). |
| Kundli ephemeris & isolation | Authenticated | `POST /api/kundlis/generate` | Mocked + API | **PASS** | `test_ephemeris.py` (4/4 passed: 1947 reference, unknown time warning, no bleed between users, filename sanitization). |
| PDF generation (EN, HI, Gujarati, Indic) | Authenticated | `pdf_service.py` | Mocked + API | **PASS** | `test_pdf.py` (6/6 passed) + `test_generate_and_save_hindi_kundli_via_api`. |
| Saved Kundlis CRUD & GridFS storage | Authenticated | `/saved`, `/api/kundlis` | API + Mocked | **PASS** | Stored in MongoDB `kundlis` + GridFS bucket `kundli_pdfs` (temp in `temp_kundlis`). |
| Free total & Paid daily quota enforcement | `user` | `POST /api/kundlis/generate` | API + Mocked | **PASS** | `qa_verify.py`: Free limit → `403` upgrade message; Paid daily limit → `403` `"Your daily reach is over..."`. |
| Early renewal / switch blocked while active | `user` | `/plans`, `POST /api/payments/orders` | API + Mocked | **PASS** | `qa_verify.py`: Active paid plan returns `409 Conflict`; `/plans` shows `Active until <date>`. |
| Plan expiry reminder popup (2d / 1d, once/day) | `user` | `AppShell.tsx` | Static + `tsc` | **UNVERIFIED (UI)** | Implemented with per-user, per-day `localStorage` key; browser E2E not run. |
| Coupon admin CRUD, random code gate, delete | `admin` | `/admin/coupons`, `/api/admin/coupons/*` | API + Mocked | **PASS** | `test_admin_dashboard_users_plans_and_coupons` passed. |
| Coupon validation (%, flat, expired, disabled, wrong plan) | `user` | `POST /api/payments/coupons/validate` | API + Mocked | **PASS** | `qa_verify.py`: `199.00 → 39.80 discount → 159.20 final`; expired/disabled/wrong-plan → `400`; missing → `404`. |
| Free-access coupon redemption (₹0) | `user` | `POST /api/payments/orders` | API + Mocked | **UNVERIFIED (Mock gap)** | `_record_coupon_redemption` calls `find_one(filt, projection)`, unsupported by `_FakeCollection` in `test_api.py` (works on real PyMongo). |
| Payment cancel (no Resume UI) | `user` | `/plans`, `/plans/return`, `POST /api/payments/orders/{id}/cancel` | API + Mocked | **PASS** | `test_payments.py` (5/5 passed) + `tsc --noEmit`. |
| Admin Payment History page | `admin` | `/admin/payments`, `GET /api/admin/payments/orders` | API + `tsc` | **PASS** | Enriches `user_name`, `user_email`, `user_mobile`, `membership_expires_at_before`/`after`. |
| Payment index concurrency (`uniq_cf_order_per_env`) | System | `backend/app/db.py:103-108` | Static Inspection | **FAIL** | Compound `unique + sparse` index still indexes `("SANDBOX", "")` because `payments.py` writes `"cf_order_id": ""`. |
| Real MongoDB unique index & concurrent renewal test | System | `test_payments.py:566` | Integration | **BLOCKED** | Docker daemon unavailable & `mongod` not installed locally. |
| Genuine Cashfree Sandbox checkout | `user` | Hosted Checkout + Webhook | E2E | **BLOCKED** | Requires public HTTPS webhook callback + interactive sandbox checkout session. |
| Docker Compose persistence & backup/restore | Ops | `docker-compose.yml` | Integration | **BLOCKED** | Docker daemon unavailable. |
| Frontend production build (`next build`) | Ops | `frontend/` | Build | **FAIL** | Fails fetching Google Fonts in `login/layout.tsx` and `page.tsx`. |
| Frontend lint (`next lint`) | Dev/CI | `frontend/` | Lint | **FAIL** | Interactive ESLint setup prompt; exits `1`. |
| WhatsApp Business sharing | Authenticated | `POST /api/kundlis/{id}/whatsapp` | Static Inspection | **UNVERIFIED** | Access restricted to owning user/staff/admin; external API not configured/called. |

---

## Defects (Ordered by Severity)

### 1. **HIGH — `uniq_cf_order_per_env` rejects concurrent new orders**
- **Location:** `backend/app/db.py:103-108` and `backend/app/routers/payments.py` (`order_doc` initializes `"cf_order_id": ""`).
- **Impact:** In real MongoDB, a compound `unique + sparse` index still indexes documents where `gateway_environment` is `"SANDBOX"` and `cf_order_id` is `""`. Two different users starting checkout concurrently before Cashfree responds will collide with `E11000`.
- **Suggested Fix:** Replace `sparse=True` with `partialFilterExpression={"cf_order_id": {"$type": "string", "$gt": ""}}` (and drop/recreate the old index in disposable DBs).
- **Retest:** Run `test_real_mongodb_unique_indexes_and_concurrent_renewals` plus a two-user simultaneous `create_or_resume_order` test against real MongoDB.

### 2. **HIGH — `next build` fails offline/in restricted CI due to Google Fonts**
- **Location:** `frontend/src/app/login/layout.tsx` and `frontend/src/app/page.tsx`.
- **Impact:** Production build aborts with `Failed to fetch Cinzel / Inter / Noto Serif Devanagari from Google Fonts` whenever outbound access to `fonts.googleapis.com` is unavailable.
- **Suggested Fix:** Self-host font files or switch to local/system font stacks matching `frontend/src/app/layout.tsx`.
- **Retest:** Run `next build` in a network-restricted environment and confirm exit `0`.

### 3. **MEDIUM — `docker-compose.yml` exposes unauthenticated MongoDB on all interfaces**
- **Location:** `docker-compose.yml:5-6`.
- **Impact:** Publishes `"27017:27017"` with no auth enabled, and `backend` loads `./backend/.env` without overriding `MONGODB_URI` to the Compose container.
- **Suggested Fix:** Remove public port binding (or bind to `127.0.0.1:27017`), enable auth for non-local deployments, and explicitly set/validate `MONGODB_URI` per environment.
- **Retest:** Verify `docker compose config` and container startup/persistence against a fresh disposable volume.

### 4. **MEDIUM — `next lint` prompts interactively and fails CI**
- **Location:** `frontend/package.json` (no ESLint config file present).
- **Impact:** Non-interactive `next lint` exits with code `1`.
- **Suggested Fix:** Add an ESLint configuration (`eslint` + `eslint-config-next`) or migrate to ESLint CLI flat config.
- **Retest:** Run `npm run lint` non-interactively and confirm exit `0` with no prompt.

### 5. **LOW — `_FakeCollection.find_one` lacks optional `projection` parameter**
- **Location:** `backend/tests/test_api.py` (used by `payment_fulfillment.py:93` and `admin.py:846`).
- **Impact:** Test-only gap; breaks mocked tests exercising `_record_coupon_redemption` or `admin_reconcile_payment_order`. Real PyMongo works normally.
- **Suggested Fix:** Update `_FakeCollection.find_one(self, filt, projection=None)` in `backend/tests/test_api.py`.
- **Retest:** Add an automated test for free-access coupon checkout (`₹0`) and single-use redemption tracking.

---

## Remaining Unexecuted Checks

- **Real MongoDB 8.0 tests & concurrency verification** (`BLOCKED` — Docker daemon stopped, no local `mongod`).
- **Backup/restore & restart persistence** (`BLOCKED` — Docker daemon stopped).
- **Genuine Cashfree Sandbox checkout & live webhook round-trip** (`BLOCKED` — requires public HTTPS webhook endpoint and interactive sandbox checkout).
- **Browser E2E at desktop & mobile widths** (`UNVERIFIED` — no running production build).
