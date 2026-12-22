# Vedic Jyotish Sansthan Prayagraj — Staff Kundli Portal

A full-stack web application for authorized staff of **Vedic Jyotish Sansthan Prayagraj** to sign in, enter birth details, calculate Vedic horoscopes deterministically, preview branded A4 Kundli PDFs, save them under sanitized filenames, search saved records, and share PDFs via WhatsApp.

## Architecture

- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS (`frontend/`). Proxies `/api/*` to the FastAPI backend so `HttpOnly` session cookies remain same-origin.
- **Backend:** FastAPI with Pydantic validation (`backend/`).
- **Database & PDF Storage:** MongoDB + GridFS (`kundli_pdfs` bucket) via official `pymongo` (`AsyncMongoClient` & `AsyncGridFSBucket`).
- **Ephemeris & Calculation Engine:** Deterministic Python calculation service (`backend/app/services/ephemeris_service.py`) supporting:
  - `skyfield_jpl` (default): **MIT-licensed** Skyfield + NASA JPL `de421.bsp` ephemeris.
  - `pyswisseph` (optional): Swiss Ephemeris binding (see licensing note below).
  - `licensed_api` (adapter point): Commercial external astrology calculation API.
- **Location & Time Zones:** Geocoding via LocationIQ, Google Maps (Places Text Search & Geocoding API), Nominatim, or OpenCage (with curated offline city fallback) and historical IANA time-zone conversion via `timezonefinder` + Python `zoneinfo` + `tzdata`.
- **PDF Rendering:** Server-side A4 ReportLab generator (`backend/app/services/pdf_service.py`) with reusable vector North/South Indian charts, page headers/footers, and `Page X of Y` numbering.

---

## Calculation Engine Licensing Note

- **Swiss Ephemeris (`pyswisseph`)** is dual-licensed: **GNU AGPLv3** (which requires source disclosure for network-hosted commercial/public services) or a paid **Swiss Ephemeris Commercial License** from Astrodienst AG.
- To avoid unintended AGPLv3 obligations by default, this repository defaults `EPHEMERIS_PROVIDER=skyfield_jpl` using **Skyfield** (MIT License) and **NASA JPL DE421** public-domain planetary ephemeris data (`backend/ephemeris_data/de421.bsp`, covering years 1900–2050).
- If the organization purchases a commercial Swiss Ephemeris license (or operates under AGPLv3), install `pyswisseph` in a C-build environment (e.g. Linux Docker container) and set `EPHEMERIS_PROVIDER=pyswisseph`.

---

## Local Development Setup

### Quick Start Commands

**Backend:**
```powershell
cd backend
python run.py
```

**Frontend (in a second terminal):**
```powershell
cd frontend
npm run dev
```

### 1. Environment Configuration
Copy `.env.example` to `.env` and fill in strong secrets:
```powershell
Copy-Item .env.example .env
```
Set `JWT_SECRET_KEY` to a random string of at least 32 characters and point `MONGODB_URI` to your local MongoDB or MongoDB Atlas cluster.

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Create the initial administrator/staff account (passwords are hashed with Argon2; no credentials are hardcoded):
```powershell
python -m app.cli create-user --username admin --email admin@example.org --full-name "Portal Administrator" --role admin
```
Start the backend API:
```powershell
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## MongoDB Configuration & Collections

Collections created and indexed automatically on backend startup (`backend/app/db.py`):

- `users`: `username` (unique), `email` (unique), `full_name`, `role` (`admin` | `staff`), `password_hash` (Argon2), `is_active`, timestamps.
- `sessions`: server-side session records (`session_id`, `user_id`, `expires_at` with MongoDB TTL index, `revoked`).
- `kundlis`: `saved_name`, `filename`, `person_name`, `birth_date`, `birth_time`, `birth_time_status`, `location`, `calculation_meta`, `chart_data`, `pdf_file_id` (GridFS reference), `created_by`, timestamps. Indexed on `saved_name`, `person_name`, `created_at`, and `created_by.user_id`.
- `temp_kundlis`: short-lived unsaved previews (`expires_at` TTL index, default 30 minutes). Automatically removed on Save, Clear All, Cancel, or expiry along with their GridFS PDF.
- `organization_settings`: editable organization name, tagline, contact details, brand colors, logo GridFS reference, `ai_explanations_enabled` (default `false`), and Vedic calculation conventions.

For **MongoDB Atlas** in staging/production:
- Use an `mongodb+srv://` URI with TLS enforced and IP allowlisting.
- Enable **Continuous Cloud Backup** or scheduled snapshots on Atlas (or `mongodump` cron backups for self-hosted deployments).

---

## PDF Branding & Sample Layout Alignment

1. Sign in as an **admin** and open **Settings** (`/settings`).
2. Upload the organization's PNG/JPEG/WEBP logo and enter the official address, phone, email, website, and brand colors.
3. Once you share the organization's **reference Kundli PDF**, `backend/app/services/pdf_service.py` can be tailored to match its exact page structure, typography, chart style, spacing, and approved sections.

---

## WhatsApp Sharing Setup

1. **Default User-Controlled Method (Recommended):**
   - Uses the browser/device **Web Share API** (`navigator.share({ files: [...] })`) where supported so staff choose the WhatsApp recipient directly.
   - Where file sharing is unsupported (e.g., many desktop browsers), it automatically downloads the sanitized PDF (`Kundli_Name.pdf`) and instructs the staff member to attach it in WhatsApp Web/Desktop.
2. **Optional Official Meta WhatsApp Business Cloud API:**
   - Only active when `WHATSAPP_API_ENABLED=true`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN`, and `WHATSAPP_TEMPLATE_NAME` are configured in server-side environment variables.
   - Access tokens are never exposed to frontend code. Staff must confirm recipient consent before sending.

---

## Running Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
And for the frontend typecheck & production build:
```powershell
cd frontend
npx tsc --noEmit
npm run build
```

---

## Docker Deployment

1. Configure `.env` for your target environment (`development`, `staging`, or `production`).
   - In `production`, set `ENVIRONMENT=production`, `COOKIE_SECURE=true`, HTTPS reverse proxy (e.g., Nginx/Caddy/Cloudflare), and a strong `JWT_SECRET_KEY`.
2. Build and start services:
```powershell
docker compose up --build -d
```

---

## Decisions & Confirmations Needed from Organization

1. **Sample Kundli PDF & Logo:** Upload the reference Kundli PDF and official logo/contact details so PDF layout, typography, colors, and report sections match your exact standard.
2. **Vedic Astrology Reviewer Confirmation:** Have your qualified astrologer confirm:
   - Sidereal Ayanamsha (`Lahiri`, `True Citra`, `Raman`, `KP`, or `Yukteshwar`)
   - House system (`Whole Sign`, `Equal Lagna`, `Sripati / Bhava Chalit`, or `Placidus`)
   - Lunar node convention (`Mean` vs `True` Rahu/Ketu)
   - Dasha year length (`365.2425`, `365.25`, or `360` days)
   - Chart style (`North Indian` diamond vs `South Indian` grid) and divisional charts (`D1`, `D9`, `D10`, etc.)
   - 2–3 reviewer-approved reference birth records to verify against trusted charts.
3. **Ephemeris Range & License:** Confirm whether `skyfield_jpl` (MIT License, 1900–2050 via `de421.bsp`, extendable to 1849–2150 with `de440s.bsp`) meets requirements or if a commercial Swiss Ephemeris license / API will be used.
