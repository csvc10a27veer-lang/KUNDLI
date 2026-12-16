"""Organization branding and calculation convention settings routes."""

from datetime import datetime, timezone
from io import BytesIO
from typing import Literal
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from gridfs import AsyncGridFSBucket
from PIL import Image
from pymongo.asynchronous.database import AsyncDatabase

from app.config import Settings, get_settings
from app.deps import (
    _db_dep,
    _gridfs_dep,
    get_current_user,
    load_org_settings_and_logo,
    require_admin,
)
from app.models.auth import UserPublic
from app.models.settings import BrandingScope, OrganizationSettings, UpdateOrganizationSettingsRequest
from app.services.storage_service import delete_file, download_bytes, upload_bytes

router = APIRouter(prefix="/api/settings", tags=["settings"])

MAX_LOGO_BYTES = 2 * 1024 * 1024  # 2 MB


@router.get("/public")
async def get_public_branding(db: AsyncDatabase = Depends(_db_dep)):
    """Public non-sensitive organization branding for login and shell chrome."""
    org_settings, _ = await load_org_settings_and_logo(db)
    return {
        "organization_name": org_settings.organization_name,
        "tagline": org_settings.tagline,
        "primary_color": org_settings.primary_color,
        "secondary_color": org_settings.secondary_color,
        "accent_color": org_settings.accent_color,
        "has_logo": org_settings.has_logo,
        "updated_at": org_settings.updated_at.isoformat() if org_settings.updated_at else None,
    }


@router.get("/capabilities")
async def get_server_capabilities(
    _: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    """Report non-sensitive server capabilities (e.g. whether official WhatsApp Business API is configured)."""
    wa_ready = bool(
        settings.whatsapp_api_enabled
        and settings.whatsapp_phone_number_id
        and settings.whatsapp_access_token
        and settings.whatsapp_template_name
    )
    return {
        "ephemeris_provider": settings.ephemeris_provider,
        "geocoding_provider": settings.geocoding_provider,
        "whatsapp_business_api_configured": wa_ready,
    }


@router.get("", response_model=OrganizationSettings)
async def get_organization_settings(
    _: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Get full organization branding and Vedic calculation settings."""
    org_settings, _ = await load_org_settings_and_logo(db)
    return org_settings


@router.put("", response_model=OrganizationSettings)
async def update_organization_settings(
    payload: UpdateOrganizationSettingsRequest,
    admin_user: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Update organization details, scoped branding, and Vedic calculation conventions (admin only)."""
    now = datetime.now(timezone.utc)
    conv = payload.calculation_conventions.model_copy()
    if conv.reviewer_confirmed and not conv.confirmed_at:
        conv.confirmed_at = now
    if not conv.reviewer_confirmed:
        conv.confirmed_at = None

    existing = await db["organization_settings"].find_one({"_id": "default"}) or {}
    scope = payload.branding_scope

    updates: dict = {
        "branding_scope": scope,
        "website": payload.website.strip(),
        "primary_color": payload.primary_color,
        "secondary_color": payload.secondary_color,
        "accent_color": payload.accent_color,
        "ai_explanations_enabled": payload.ai_explanations_enabled,
        "calculation_conventions": conv.model_dump(mode="json"),
        "updated_at": now,
        "updated_by": admin_user.username,
    }

    if scope == "pdf_only":
        updates["pdf_organization_name"] = payload.organization_name.strip()
        updates["pdf_tagline"] = payload.tagline.strip()
        updates["pdf_address"] = payload.address.strip()
        updates["pdf_phone"] = payload.phone.strip()
        updates["pdf_email"] = payload.email.strip()
        if "organization_name" not in existing:
            updates["organization_name"] = "Vedic Jyotish Sansthan Prayagraj"
    else:
        org_name = payload.organization_name.strip()
        tagline = payload.tagline.strip()
        address = payload.address.strip()
        phone = payload.phone.strip()
        email = payload.email.strip()
        updates.update(
            {
                "organization_name": org_name,
                "tagline": tagline,
                "address": address,
                "phone": phone,
                "email": email,
                "pdf_organization_name": org_name,
                "pdf_tagline": tagline,
                "pdf_address": address,
                "pdf_phone": phone,
                "pdf_email": email,
            }
        )
        if existing.get("branding_scope") == "pdf_only":
            if existing.get("pdf_logo_file_id"):
                old_site_logo = existing.get("logo_file_id")
                if old_site_logo and old_site_logo != existing["pdf_logo_file_id"]:
                    await delete_file(bucket, old_site_logo)
                updates["logo_file_id"] = existing["pdf_logo_file_id"]
                updates["logo_mime_type"] = existing.get("pdf_logo_mime_type", "image/png")
                updates["pdf_logo_file_id"] = None
                updates["pdf_logo_cleared"] = False
            elif existing.get("pdf_logo_cleared"):
                if existing.get("logo_file_id"):
                    await delete_file(bucket, existing["logo_file_id"])
                updates["logo_file_id"] = None
                updates["pdf_logo_file_id"] = None
                updates["pdf_logo_cleared"] = False

    await db["organization_settings"].update_one(
        {"_id": "default"},
        {"$set": updates},
        upsert=True,
    )
    org_settings, _ = await load_org_settings_and_logo(db)
    return org_settings


@router.post("/logo", response_model=OrganizationSettings)
async def upload_organization_logo(
    file: UploadFile = File(...),
    scope: BrandingScope = Query(default="site_and_pdf"),
    admin_user: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Upload and validate an organization or PDF-only logo image (PNG, JPEG, or WEBP, max 2 MB)."""
    raw = await file.read()
    if not raw or len(raw) > MAX_LOGO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Logo file must be non-empty and under 2 MB.",
        )

    try:
        with Image.open(BytesIO(raw)) as img:
            img.verify()
        with Image.open(BytesIO(raw)) as img2:
            if img2.format not in ("PNG", "JPEG", "WEBP"):
                raise ValueError("Unsupported image format")
            out_buf = BytesIO()
            img2.save(out_buf, format="PNG")
            png_bytes = out_buf.getvalue()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file. Please upload a PNG, JPEG, or WEBP logo.",
        ) from exc

    existing = await db["organization_settings"].find_one({"_id": "default"})
    file_id = await upload_bytes(bucket, "organization_logo.png", png_bytes, {"kind": "org_logo", "scope": scope})
    now = datetime.now(timezone.utc)

    if scope == "pdf_only":
        if existing and existing.get("pdf_logo_file_id"):
            await delete_file(bucket, existing["pdf_logo_file_id"])
        logo_updates = {
            "pdf_logo_file_id": file_id,
            "pdf_logo_mime_type": "image/png",
            "pdf_logo_cleared": False,
            "updated_at": now,
            "updated_by": admin_user.username,
        }
    else:
        if existing and existing.get("logo_file_id"):
            await delete_file(bucket, existing["logo_file_id"])
        if existing and existing.get("pdf_logo_file_id"):
            await delete_file(bucket, existing["pdf_logo_file_id"])
        logo_updates = {
            "logo_file_id": file_id,
            "logo_mime_type": "image/png",
            "pdf_logo_file_id": None,
            "pdf_logo_cleared": False,
            "updated_at": now,
            "updated_by": admin_user.username,
        }

    await db["organization_settings"].update_one(
        {"_id": "default"},
        {"$set": logo_updates},
        upsert=True,
    )
    org_settings, _ = await load_org_settings_and_logo(db)
    return org_settings


@router.delete("/logo", response_model=OrganizationSettings)
async def clear_organization_logo(
    scope: BrandingScope = Query(default="site_and_pdf"),
    admin_user: UserPublic = Depends(require_admin),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Clear the custom uploaded logo for whole site + PDF or PDF-only (reverts to default)."""
    existing = await db["organization_settings"].find_one({"_id": "default"})
    now = datetime.now(timezone.utc)

    if scope == "pdf_only":
        if existing and existing.get("pdf_logo_file_id"):
            await delete_file(bucket, existing["pdf_logo_file_id"])
        updates = {
            "pdf_logo_file_id": None,
            "pdf_logo_cleared": True,
            "updated_at": now,
            "updated_by": admin_user.username,
        }
    else:
        if existing and existing.get("logo_file_id"):
            await delete_file(bucket, existing["logo_file_id"])
        if existing and existing.get("pdf_logo_file_id"):
            await delete_file(bucket, existing["pdf_logo_file_id"])
        updates = {
            "logo_file_id": None,
            "pdf_logo_file_id": None,
            "pdf_logo_cleared": False,
            "updated_at": now,
            "updated_by": admin_user.username,
        }

    await db["organization_settings"].update_one(
        {"_id": "default"},
        {"$set": updates},
        upsert=True,
    )
    org_settings, _ = await load_org_settings_and_logo(db)
    return org_settings


@router.get("/logo")
async def get_organization_logo(
    scope: Literal["site", "pdf"] = Query(default="site"),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Stream the configured organization logo image (site or PDF-specific override)."""
    doc = await db["organization_settings"].find_one({"_id": "default"})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No organization logo uploaded yet.")

    if scope == "pdf" and doc.get("branding_scope") == "pdf_only":
        if doc.get("pdf_logo_cleared"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF logo cleared.")
        logo_id = doc.get("pdf_logo_file_id") or doc.get("logo_file_id")
        mime = doc.get("pdf_logo_mime_type") if doc.get("pdf_logo_file_id") else doc.get("logo_mime_type", "image/png")
    else:
        logo_id = doc.get("logo_file_id")
        mime = doc.get("logo_mime_type", "image/png")

    if not logo_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No organization logo uploaded yet.")
    data = await download_bytes(bucket, logo_id)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "no-store"})
