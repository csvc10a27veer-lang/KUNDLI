"""API end-to-end tests using an in-memory async MongoDB/GridFS substitute."""

from copy import deepcopy
from datetime import datetime, timezone
import re
from bson import ObjectId
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.deps import _db_dep, _gridfs_dep
from app.main import create_app
from app.services.auth_service import hash_password


class _InsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _FakeCursor:
    def __init__(self, docs: list[dict]):
        self._docs = docs
        self._idx = 0

    def sort(self, key_specs):
        for field, direction in reversed(key_specs):
            reverse = direction < 0
            def _key(d):
                cur = d
                for part in field.split("."):
                    cur = cur.get(part, "") if isinstance(cur, dict) else ""
                return cur if cur is not None else ""
            self._docs.sort(key=_key, reverse=reverse)
        return self

    def skip(self, n: int):
        self._docs = self._docs[n:]
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    def __aiter__(self):
        self._idx = 0
        return self

    async def __anext__(self):
        if self._idx >= len(self._docs):
            raise StopAsyncIteration
        item = deepcopy(self._docs[self._idx])
        self._idx += 1
        return item


def _match_filter(doc: dict, filt: dict) -> bool:
    if not filt:
        return True
    for k, v in filt.items():
        if k == "$or":
            if not any(_match_filter(doc, sub) for sub in v):
                return False
            continue
        if k == "$and":
            if not all(_match_filter(doc, sub) for sub in v):
                return False
            continue
        val = doc
        for part in k.split("."):
            val = val.get(part) if isinstance(val, dict) else None
        if isinstance(v, dict):
            if "$regex" in v:
                flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                if not re.search(v["$regex"], str(val or ""), flags):
                    return False
            elif "$lte" in v:
                if val is None or val > v["$lte"]:
                    return False
        else:
            if val != v:
                return False
    return True


class _FakeCollection:
    def __init__(self):
        self.docs: list[dict] = []

    async def find_one(self, filt: dict):
        for d in self.docs:
            if _match_filter(d, filt):
                return deepcopy(d)
        return None

    async def insert_one(self, doc: dict):
        copy = deepcopy(doc)
        if "_id" not in copy:
            copy["_id"] = ObjectId()
        self.docs.append(copy)
        return _InsertResult(copy["_id"])

    async def update_one(self, filt: dict, update: dict, upsert: bool = False):
        for i, d in enumerate(self.docs):
            if _match_filter(d, filt):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        self.docs[i][k] = deepcopy(v)
                return
        if upsert:
            new_doc = dict(filt)
            if "$set" in update:
                new_doc.update(deepcopy(update["$set"]))
            self.docs.append(new_doc)

    async def find_one_and_update(self, filt: dict, update: dict, return_document: bool = True):
        for i, d in enumerate(self.docs):
            if _match_filter(d, filt):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        self.docs[i][k] = deepcopy(v)
                return deepcopy(self.docs[i])
        return None

    async def delete_one(self, filt: dict):
        for i, d in enumerate(self.docs):
            if _match_filter(d, filt):
                self.docs.pop(i)
                return

    async def count_documents(self, filt: dict) -> int:
        return sum(1 for d in self.docs if _match_filter(d, filt))

    def find(self, filt: dict):
        matched = [deepcopy(d) for d in self.docs if _match_filter(d, filt)]
        return _FakeCursor(matched)


class _FakeDB:
    def __init__(self):
        self._cols: dict[str, _FakeCollection] = {}

    def __getitem__(self, name: str) -> _FakeCollection:
        if name not in self._cols:
            self._cols[name] = _FakeCollection()
        return self._cols[name]


class _FakeGridFS:
    def __init__(self):
        self.files: dict[ObjectId, bytes] = {}

    async def upload_from_stream(self, filename: str, stream, metadata: dict | None = None) -> ObjectId:
        oid = ObjectId()
        self.files[oid] = stream.read()
        return oid

    async def download_to_stream(self, file_id: ObjectId, buf) -> None:
        buf.write(self.files[file_id])

    async def delete(self, file_id: ObjectId) -> None:
        self.files.pop(file_id, None)


def _build_test_client() -> tuple[TestClient, _FakeDB, _FakeGridFS]:
    fake_db = _FakeDB()
    fake_fs = _FakeGridFS()
    now = datetime.now(timezone.utc)
    fake_db["users"].docs.extend(
        [
            {
                "_id": ObjectId(),
                "username": "staff1",
                "email": "staff1@example.org",
                "full_name": "Staff One",
                "role": "staff",
                "password_hash": hash_password("TestStaffPass123!"),
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "_id": ObjectId(),
                "username": "admin1",
                "email": "admin1@example.org",
                "full_name": "Admin One",
                "role": "admin",
                "password_hash": hash_password("TestAdminPass123!"),
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )

    app = create_app()
    test_settings = Settings(
        jwt_secret_key="test-secret-key-at-least-32-chars-long",
        ephemeris_provider="skyfield_jpl",
        ephemeris_data_path="ephemeris_data",
        geocoding_provider="offline_fallback",
    )
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[_db_dep] = lambda: fake_db
    app.dependency_overrides[_gridfs_dep] = lambda: fake_fs
    return TestClient(app), fake_db, fake_fs


def test_full_staff_kundli_workflow():
    client, fake_db, fake_fs = _build_test_client()

    # Unauthenticated request must fail
    assert client.get("/api/kundlis").status_code == 401

    # Invalid login fails cleanly
    bad = client.post("/api/auth/login", json={"identifier": "staff1", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login sets HttpOnly cookie
    login = client.post("/api/auth/login", json={"identifier": "staff1", "password": "TestStaffPass123!"})
    assert login.status_code == 200
    assert login.json()["user"]["username"] == "staff1"

    # Search location (offline fallback)
    loc_resp = client.post("/api/locations/search", json={"query": "Prayagraj", "limit": 3})
    assert loc_resp.status_code == 200
    prayagraj = loc_resp.json()["results"][0]
    assert prayagraj["timezone"] == "Asia/Kolkata"

    # Generate Kundli
    gen_resp = client.post(
        "/api/kundlis/generate",
        json={
            "person_name": "Rahul Sharma",
            "birth_date": "1994-03-21",
            "birth_time": "06:45",
            "birth_time_status": "exact",
            "location": prayagraj,
            "reference_number": "VJ-01",
            "notes": "Sample test",
        },
    )
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    temp_id = gen_data["temp_id"]
    assert gen_data["suggested_filename"] == "Kundli_Rahul_Sharma.pdf"

    # Preview temp PDF
    pdf_resp = client.get(f"/api/kundlis/temp/{temp_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Save Kundli under custom name
    save_resp = client.post(
        "/api/kundlis",
        json={"temp_id": temp_id, "saved_name": "Rahul Sharma Prayagraj"},
    )
    assert save_resp.status_code == 201
    saved = save_resp.json()
    assert saved["filename"] == "Kundli_Rahul_Sharma_Prayagraj.pdf"
    kundli_id = saved["id"]

    # Temp record should now be removed
    assert client.get(f"/api/kundlis/temp/{temp_id}/pdf").status_code == 404

    # Search Saved Kundlis
    list_resp = client.get("/api/kundlis?q=Rahul")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Rename Saved Kundli
    ren_resp = client.patch(f"/api/kundlis/{kundli_id}", json={"saved_name": "Rahul S Updated"})
    assert ren_resp.status_code == 200
    assert ren_resp.json()["filename"] == "Kundli_Rahul_S_Updated.pdf"

    # Generate second temporary Kundli and verify Clear All discards temp without touching saved Kundlis
    gen2 = client.post(
        "/api/kundlis/generate",
        json={
            "person_name": "Temporary Person",
            "birth_date": "1995-07-10",
            "birth_time": "14:00",
            "birth_time_status": "exact",
            "location": prayagraj,
        },
    ).json()
    temp_id2 = gen2["temp_id"]
    del_temp = client.delete(f"/api/kundlis/temp/{temp_id2}")
    assert del_temp.status_code == 200
    assert len(fake_db["temp_kundlis"].docs) == 0
    assert client.get("/api/kundlis").json()["total"] == 1

    # Staff cannot update organization settings (403)
    put_staff = client.put(
        "/api/settings",
        json={
            "organization_name": "Hacked Org",
            "calculation_conventions": {},
        },
    )
    assert put_staff.status_code == 403

    # WhatsApp Business API returns 501 when unconfigured
    wa_resp = client.post(
        f"/api/kundlis/{kundli_id}/whatsapp",
        json={"recipient_phone": "+919876543210", "recipient_consent_confirmed": True},
    )
    assert wa_resp.status_code == 501

    # Delete saved Kundli cleans up both DB doc and GridFS file
    del_saved = client.delete(f"/api/kundlis/{kundli_id}")
    assert del_saved.status_code == 200
    assert len(fake_fs.files) == 0

    # Logout revokes session
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_generate_and_save_hindi_kundli_via_api():
    """Verify POST /api/kundlis/generate with language='hi' renders and persists a Hindi PDF."""
    from io import BytesIO
    from pypdf import PdfReader

    client, _, _ = _build_test_client()
    login = client.post("/api/auth/login", json={"identifier": "staff1", "password": "TestStaffPass123!"})
    assert login.status_code == 200

    prayagraj = client.post("/api/locations/search", json={"query": "Prayagraj", "limit": 1}).json()["results"][0]
    gen_resp = client.post(
        "/api/kundlis/generate",
        json={
            "person_name": "लाखन सिंह चौहान",
            "gender": "male",
            "language": "hi",
            "birth_date": "1998-05-17",
            "birth_time": "12:05:00",
            "birth_time_status": "exact",
            "location": prayagraj,
            "reference_number": "",
            "notes": "",
        },
    )
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    assert gen_data["language"] == "hi"
    temp_id = gen_data["temp_id"]

    pdf_resp = client.get(f"/api/kundlis/temp/{temp_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")
    reader = PdfReader(BytesIO(pdf_resp.content))
    text = "\n".join(p.extract_text() or "" for p in reader.pages)
    assert "लाखन सिंह चौहान" in text
    assert "अवकाहड़ा चक्र" in text

    save_resp = client.post("/api/kundlis", json={"temp_id": temp_id, "saved_name": "Lakhan Hindi Report"})
    assert save_resp.status_code == 201
    saved = save_resp.json()
    assert saved["language"] == "hi"

    saved_pdf_resp = client.get(f"/api/kundlis/{saved['id']}/pdf")
    assert saved_pdf_resp.status_code == 200
    saved_reader = PdfReader(BytesIO(saved_pdf_resp.content))
    assert "अवकाहड़ा चक्र" in (saved_reader.pages[1].extract_text() or "")


def test_user_registration_login_and_kundli_isolation():
    """Verify public user registration hashes password, allows repeat login, and isolates saved Kundlis."""
    client, fake_db, _ = _build_test_client()

    # 1. Staff creates a record first
    assert client.post("/api/auth/login", json={"identifier": "staff1", "password": "TestStaffPass123!"}).status_code == 200
    prayagraj = client.post("/api/locations/search", json={"query": "Prayagraj", "limit": 1}).json()["results"][0]
    staff_gen = client.post(
        "/api/kundlis/generate",
        json={
            "person_name": "Staff Client",
            "birth_date": "1992-01-15",
            "birth_time": "09:30",
            "birth_time_status": "exact",
            "location": prayagraj,
        },
    ).json()
    staff_saved = client.post(
        "/api/kundlis",
        json={"temp_id": staff_gen["temp_id"], "saved_name": "Staff Private Record"},
    ).json()
    client.post("/api/auth/logout")

    # 2. Public user registers with email and password
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Ananya Mishra",
            "email": "Ananya.Mishra@Example.com",
            "password": "MySecretPass99",
        },
    )
    assert reg.status_code == 201
    reg_data = reg.json()
    assert reg_data["user"]["email"] == "ananya.mishra@example.com"
    assert reg_data["user"]["role"] == "user"

    # Password must be stored as Argon2 hash, never plaintext
    stored_user = next(u for u in fake_db["users"].docs if u["email"] == "ananya.mishra@example.com")
    assert stored_user["password_hash"] != "MySecretPass99"
    assert stored_user["password_hash"].startswith("$argon2")

    # Duplicate email registration is rejected cleanly with 409
    dup = client.post(
        "/api/auth/register",
        json={"full_name": "Dup User", "email": "ananya.mishra@example.com", "password": "OtherPassword1"},
    )
    assert dup.status_code == 409

    # 3. Registered user generates and saves their own Kundli
    user_gen = client.post(
        "/api/kundlis/generate",
        json={
            "person_name": "Ananya Mishra",
            "birth_date": "1997-08-22",
            "birth_time": "07:15",
            "birth_time_status": "exact",
            "location": prayagraj,
        },
    )
    assert user_gen.status_code == 200
    user_saved = client.post(
        "/api/kundlis",
        json={"temp_id": user_gen.json()["temp_id"], "saved_name": "Ananya Own Kundli"},
    ).json()

    # 4. Registered user sees only their own Kundli and cannot access/modify staff's Kundli
    own_list = client.get("/api/kundlis").json()
    assert own_list["total"] == 1
    assert own_list["items"][0]["id"] == user_saved["id"]

    search_own = client.get("/api/kundlis?q=Ananya").json()
    assert search_own["total"] == 1

    assert client.get(f"/api/kundlis/{staff_saved['id']}").status_code == 403
    assert client.get(f"/api/kundlis/{staff_saved['id']}/pdf").status_code == 403
    assert client.patch(f"/api/kundlis/{staff_saved['id']}", json={"saved_name": "Hijack"}).status_code == 403
    assert client.delete(f"/api/kundlis/{staff_saved['id']}").status_code == 403

    # 5. Sign out and sign back in next time using registered email + password
    assert client.post("/api/auth/logout").status_code == 200
    relogin = client.post(
        "/api/auth/login",
        json={"identifier": "ananya.mishra@example.com", "password": "MySecretPass99"},
    )
    assert relogin.status_code == 200
    assert relogin.json()["user"]["email"] == "ananya.mishra@example.com"
    assert client.get("/api/kundlis").json()["total"] == 1


def test_settings_branding_scope_and_logo_clear():
    """Verify pdf_only vs site_and_pdf branding isolation and logo clear behavior."""
    from io import BytesIO
    from PIL import Image
    from pypdf import PdfReader

    client, _, _ = _build_test_client()
    assert client.post("/api/auth/login", json={"identifier": "admin1", "password": "TestAdminPass123!"}).status_code == 200

    # Create two small valid PNG logos
    buf_site = BytesIO()
    Image.new("RGBA", (32, 32), (120, 20, 20, 255)).save(buf_site, format="PNG")
    site_png = buf_site.getvalue()

    buf_pdf = BytesIO()
    Image.new("RGBA", (32, 32), (20, 80, 140, 255)).save(buf_pdf, format="PNG")
    pdf_png = buf_pdf.getvalue()

    # 1. Save site_and_pdf logo & org details
    up_site = client.post(
        "/api/settings/logo?scope=site_and_pdf",
        files={"file": ("site.png", site_png, "image/png")},
    )
    assert up_site.status_code == 200
    assert up_site.json()["has_logo"] is True

    put_site = client.put(
        "/api/settings",
        json={
            "organization_name": "Main Site Sansthan",
            "phone": "+91 11111 22222",
            "email": "site@example.org",
            "branding_scope": "site_and_pdf",
            "calculation_conventions": {},
        },
    )
    assert put_site.status_code == 200
    assert client.get("/api/settings/public").json()["organization_name"] == "Main Site Sansthan"

    # 2. Switch to pdf_only: upload PDF-only logo & change PDF org name/phone/email
    up_pdf = client.post(
        "/api/settings/logo?scope=pdf_only",
        files={"file": ("pdf.png", pdf_png, "image/png")},
    )
    assert up_pdf.status_code == 200
    assert up_pdf.json()["pdf_has_logo"] is True
    assert up_pdf.json()["has_logo"] is True

    put_pdf = client.put(
        "/api/settings",
        json={
            "organization_name": "PDF Exclusive Kendra",
            "phone": "+91 99999 88888",
            "email": "pdfonly@example.org",
            "branding_scope": "pdf_only",
            "calculation_conventions": {},
        },
    )
    assert put_pdf.status_code == 200
    data_after_pdf = put_pdf.json()
    # Site branding stays untouched
    assert data_after_pdf["organization_name"] == "Main Site Sansthan"
    assert data_after_pdf["phone"] == "+91 11111 22222"
    assert data_after_pdf["email"] == "site@example.org"
    assert client.get("/api/settings/public").json()["organization_name"] == "Main Site Sansthan"
    # PDF fields saved separately
    assert data_after_pdf["branding_scope"] == "pdf_only"
    assert data_after_pdf["pdf_organization_name"] == "PDF Exclusive Kendra"
    assert data_after_pdf["pdf_phone"] == "+91 99999 88888"
    assert data_after_pdf["pdf_email"] == "pdfonly@example.org"

    # Generate PDF and verify it uses PDF-only org details
    prayagraj = client.post("/api/locations/search", json={"query": "Prayagraj", "limit": 1}).json()["results"][0]
    gen = client.post(
        "/api/kundlis/generate",
        json={
            "person_name": "Scoped Branding Native",
            "birth_date": "1995-03-15",
            "birth_time": "09:30",
            "birth_time_status": "exact",
            "language": "en",
            "location": prayagraj,
        },
    )
    assert gen.status_code == 200
    temp_id = gen.json()["temp_id"]
    pdf_bytes = client.get(f"/api/kundlis/temp/{temp_id}/pdf").content
    text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(pdf_bytes)).pages)
    assert "PDF Exclusive Kendra" in text
    assert "+91 99999 88888" in text
    assert "Main Site Sansthan" not in text

    # 3. Clear PDF-only logo without clearing site logo
    clr_pdf = client.delete("/api/settings/logo?scope=pdf_only")
    assert clr_pdf.status_code == 200
    assert clr_pdf.json()["pdf_logo_cleared"] is True
    assert clr_pdf.json()["has_logo"] is True
    assert client.get("/api/settings/logo?scope=site").status_code == 200
    assert client.get("/api/settings/logo?scope=pdf").status_code == 404

    # 4. Save whole site & PDF and clear site logo
    clr_site = client.delete("/api/settings/logo?scope=site_and_pdf")
    assert clr_site.status_code == 200
    assert clr_site.json()["has_logo"] is False
    put_both = client.put(
        "/api/settings",
        json={
            "organization_name": "Unified Org Name",
            "phone": "+91 77777 66666",
            "email": "both@example.org",
            "branding_scope": "site_and_pdf",
            "calculation_conventions": {},
        },
    )
    assert put_both.status_code == 200
    assert put_both.json()["organization_name"] == "Unified Org Name"
    pub = client.get("/api/settings/public").json()
    assert pub["organization_name"] == "Unified Org Name"
    assert pub["updated_at"] is not None

    # Upload a fresh logo and verify no-store cache header + persistence across logout/register/re-login
    assert (
        client.post(
            "/api/settings/logo?scope=site_and_pdf",
            files={"file": ("site2.png", site_png, "image/png")},
        ).status_code
        == 200
    )
    logo_resp = client.get("/api/settings/logo?scope=site")
    assert logo_resp.status_code == 200
    assert logo_resp.headers.get("cache-control") == "no-store"

    assert client.post("/api/auth/logout").status_code == 200
    assert (
        client.post(
            "/api/auth/register",
            json={
                "full_name": "Returning Member",
                "email": "member@example.org",
                "password": "MemberPass123",
            },
        ).status_code
        == 201
    )
    assert client.post("/api/auth/logout").status_code == 200
    assert (
        client.post(
            "/api/auth/login",
            json={"identifier": "member@example.org", "password": "MemberPass123"},
        ).status_code
        == 200
    )
    after_relogin = client.get("/api/settings").json()
    assert after_relogin["organization_name"] == "Unified Org Name"
    assert after_relogin["has_logo"] is True




