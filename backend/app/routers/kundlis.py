"""Kundli generation, temporary preview/clear, save, search, PDF stream, rename, delete, and WhatsApp routes."""

from datetime import date, datetime, timedelta, timezone
import re
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from gridfs import AsyncGridFSBucket
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.config import Settings, get_settings
from app.deps import (
    _db_dep,
    _gridfs_dep,
    get_current_user,
    load_org_settings_and_logo,
    settings_doc_id_for_user,
)
from app.models.auth import UserPublic
from app.models.kundli import (
    BirthLocationInput,
    CalculationMetadata,
    ChartData,
    CreatorSummary,
    GenerateKundliRequest,
    GenerateKundliResponse,
    RenameKundliRequest,
    SavedKundliDetail,
    SavedKundliListResponse,
    SavedKundliSummary,
    SaveKundliRequest,
    WhatsAppSendRequest,
)
from app.services.auth_service import generate_id, sanitize_kundli_name
from app.services.ephemeris_service import build_full_report_data, calculate_kundli
from app.services.pdf_service import generate_kundli_pdf
from app.services.storage_service import delete_file, download_bytes, upload_bytes
from app.services.whatsapp_service import (
    WhatsAppNotConfiguredError,
    send_kundli_via_whatsapp_business_api,
)

router = APIRouter(prefix="/api/kundlis", tags=["kundlis"])


def _ensure_kundli_access(doc: dict, user: UserPublic) -> None:
    """Restrict self-registered users to their own saved Kundlis; allow staff/admin across org records."""
    if user.role == "user" and doc.get("created_by", {}).get("user_id") != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this Kundli record.",
        )


def _doc_to_summary(doc: dict) -> SavedKundliSummary:
    return SavedKundliSummary(
        id=str(doc["_id"]),
        saved_name=doc["saved_name"],
        filename=doc["filename"],
        person_name=doc["person_name"],
        gender=doc.get("gender"),
        language=doc.get("language", "en"),
        birth_date=date.fromisoformat(doc["birth_date"]),
        birth_time=doc.get("birth_time"),
        birth_time_status=doc["birth_time_status"],
        location_display=doc["location"]["display_name"],
        reference_number=doc.get("reference_number", ""),
        created_by=CreatorSummary(**doc["created_by"]),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def _cleanup_expired_temp_pdfs(db: AsyncDatabase, bucket: AsyncGridFSBucket) -> None:
    """Best-effort cleanup of expired temporary Kundlis and their GridFS PDF files."""
    now = datetime.now(timezone.utc)
    cursor = db["temp_kundlis"].find({"expires_at": {"$lte": now}})
    async for doc in cursor:
        if doc.get("pdf_file_id"):
            await delete_file(bucket, doc["pdf_file_id"])
        await db["temp_kundlis"].delete_one({"_id": doc["_id"]})


_IST = timezone(timedelta(hours=5, minutes=30))


async def _enforce_kundli_quota(db: AsyncDatabase, user: UserPublic, now: datetime) -> tuple[str, str]:
    """Check free total limit or paid daily limit for ordinary users.

    Returns ``(effective_plan, today_ist_iso)``.
    Raises 403 HTTPException with clear upgrade / daily-limit messages when exhausted.
    """
    today_ist = now.astimezone(_IST).strftime("%Y-%m-%d")
    if user.role != "user":
        return "unlimited", today_ist

    user_doc = await db["users"].find_one({"_id": ObjectId(user.id)})
    if not user_doc:
        return "free", today_ist

    raw_plan = str(user_doc.get("plan") or "free")
    exp = user_doc.get("membership_expires_at")
    if isinstance(exp, datetime) and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    if raw_plan in ("personal", "business") and exp is not None and exp > now:
        effective_plan = raw_plan
    else:
        effective_plan = "free"

    from app.routers.admin import ensure_default_plans

    await ensure_default_plans(db)
    plan_doc = await db["plans"].find_one({"slug": effective_plan}) or {}

    if effective_plan == "free":
        free_limit = int(plan_doc.get("free_kundli_limit") if plan_doc.get("free_kundli_limit") is not None else 3)
        stored_total = int(user_doc.get("kundli_generated_count") or 0)
        saved_count = await db["kundlis"].count_documents({"created_by.user_id": user.id})
        used_total = max(stored_total, saved_count)
        if free_limit >= 0 and used_total >= free_limit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"You have reached your Free Plan limit ({free_limit} Kundli"
                    f"{'' if free_limit == 1 else 's'}). Please upgrade your plan to generate more Kundlis."
                ),
            )
        return "free", today_ist

    if bool(plan_doc.get("is_unlimited")):
        return effective_plan, today_ist

    daily_limit = int(plan_doc.get("kundlis_per_day") or 0)
    if daily_limit > 0:
        last_date = str(user_doc.get("kundli_daily_date") or "")
        daily_used = int(user_doc.get("kundli_daily_count") or 0) if last_date == today_ist else 0
        if daily_used >= daily_limit:
            plan_name = str(plan_doc.get("name") or ("Basic Plan" if effective_plan == "personal" else "Premium Plan"))
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Your daily reach is over ({daily_limit} Kundli"
                    f"{'' if daily_limit == 1 else 's'}/day on {plan_name}). Please try again tomorrow."
                ),
            )
    return effective_plan, today_ist


async def _record_kundli_generation_usage(db: AsyncDatabase, user: UserPublic, today_ist: str) -> None:
    """Increment total and daily Kundli generation counters on the user document."""
    if user.role != "user":
        return
    user_oid = ObjectId(user.id)
    updated = await db["users"].find_one_and_update(
        {"_id": user_oid, "kundli_daily_date": today_ist},
        {"$inc": {"kundli_generated_count": 1, "kundli_daily_count": 1}},
    )
    if not updated:
        await db["users"].update_one(
            {"_id": user_oid},
            {
                "$inc": {"kundli_generated_count": 1},
                "$set": {"kundli_daily_date": today_ist, "kundli_daily_count": 1},
            },
        )


@router.post("/generate", response_model=GenerateKundliResponse)
async def generate_kundli(
    payload: GenerateKundliRequest,
    user: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Validate birth details, run deterministic Vedic calculation, and render a temporary preview PDF."""
    now_check = datetime.now(timezone.utc)
    _, today_ist = await _enforce_kundli_quota(db, user, now_check)
    await _cleanup_expired_temp_pdfs(db, bucket)
    org_settings, logo_bytes = await load_org_settings_and_logo(
        db,
        bucket,
        for_pdf=True,
        doc_id=settings_doc_id_for_user(user),
    )

    try:
        calc_meta, chart_data, warnings = calculate_kundli(
            payload, org_settings.calculation_conventions, settings
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc

    full_report = build_full_report_data(
        payload.birth_date,
        payload.location,
        calc_meta,
        chart_data,
        org_settings.calculation_conventions,
        settings,
    )

    pdf_bytes = generate_kundli_pdf(
        person_name=payload.person_name,
        birth_date=payload.birth_date,
        birth_time=payload.birth_time,
        birth_time_status=payload.birth_time_status,
        location=payload.location,
        reference_number=payload.reference_number,
        notes=payload.notes,
        calc_meta=calc_meta,
        chart_data=chart_data,
        org_settings=org_settings,
        logo_bytes=logo_bytes,
        gender=payload.gender,
        language=payload.language,
        full_report=full_report,
    )

    suggested_name, suggested_filename = sanitize_kundli_name(payload.person_name)
    temp_id = generate_id("tmp_")
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.temp_pdf_expiry_minutes)

    pdf_file_id = await upload_bytes(
        bucket,
        suggested_filename,
        pdf_bytes,
        {"kind": "temp_kundli", "temp_id": temp_id, "user_id": user.id},
    )

    await db["temp_kundlis"].insert_one(
        {
            "temp_id": temp_id,
            "user_id": user.id,
            "person_name": payload.person_name,
            "gender": payload.gender,
            "language": payload.language,
            "birth_date": payload.birth_date.isoformat(),
            "birth_time": payload.birth_time,
            "birth_time_status": payload.birth_time_status,
            "location": payload.location.model_dump(mode="json"),
            "reference_number": payload.reference_number,
            "notes": payload.notes,
            "calculation_meta": calc_meta.model_dump(mode="json"),
            "chart_data": chart_data.model_dump(mode="json"),
            "pdf_file_id": pdf_file_id,
            "created_at": now,
            "expires_at": expires_at,
        }
    )
    await _record_kundli_generation_usage(db, user, today_ist)

    return GenerateKundliResponse(
        temp_id=temp_id,
        suggested_saved_name=suggested_name,
        suggested_filename=suggested_filename,
        person_name=payload.person_name,
        gender=payload.gender,
        language=payload.language,
        birth_date=payload.birth_date,
        birth_time=payload.birth_time,
        birth_time_status=payload.birth_time_status,
        location=payload.location,
        reference_number=payload.reference_number,
        notes=payload.notes,
        warnings=warnings,
        calculation_meta=calc_meta,
        chart_data=chart_data,
        expires_at=expires_at,
    )


@router.get("/temp/{temp_id}/pdf")
async def stream_temp_kundli_pdf(
    temp_id: str,
    download: bool = Query(default=False),
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Stream an unsaved temporary Kundli PDF belonging to the current staff member."""
    temp_doc = await db["temp_kundlis"].find_one({"temp_id": temp_id, "user_id": user.id})
    if not temp_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Temporary Kundli preview not found or has expired. Please generate again.",
        )
    expires_at = temp_doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        await delete_file(bucket, temp_doc["pdf_file_id"])
        await db["temp_kundlis"].delete_one({"_id": temp_doc["_id"]})
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Temporary Kundli preview has expired. Please generate again.",
        )

    pdf_bytes = await download_bytes(bucket, temp_doc["pdf_file_id"])
    _, suggested_filename = sanitize_kundli_name(temp_doc["person_name"])
    disposition = "attachment" if download else "inline"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'{disposition}; filename="{suggested_filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/temp/{temp_id}")
async def discard_temp_kundli(
    temp_id: str,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Immediately delete a temporary unsaved Kundli preview and its GridFS PDF."""
    temp_doc = await db["temp_kundlis"].find_one({"temp_id": temp_id, "user_id": user.id})
    if temp_doc:
        if temp_doc.get("pdf_file_id"):
            await delete_file(bucket, temp_doc["pdf_file_id"])
        await db["temp_kundlis"].delete_one({"_id": temp_doc["_id"]})
    return {"message": "Temporary Kundli cleared."}


@router.post("", response_model=SavedKundliSummary, status_code=status.HTTP_201_CREATED)
async def save_kundli(
    payload: SaveKundliRequest,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Promote a temporary generated Kundli into Saved Kundlis under a sanitized user-given name."""
    try:
        saved_name, filename = sanitize_kundli_name(payload.saved_name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    temp_doc = await db["temp_kundlis"].find_one({"temp_id": payload.temp_id, "user_id": user.id})
    if not temp_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generated preview not found or expired. Please generate the Kundli again before saving.",
        )

    # Copy PDF cleanly under final sanitized filename so temp cleanup never removes the saved file
    pdf_bytes = await download_bytes(bucket, temp_doc["pdf_file_id"])
    saved_pdf_id = await upload_bytes(
        bucket,
        filename,
        pdf_bytes,
        {"kind": "saved_kundli", "saved_name": saved_name, "user_id": user.id},
    )

    now = datetime.now(timezone.utc)
    record = {
        "saved_name": saved_name,
        "filename": filename,
        "person_name": temp_doc["person_name"],
        "gender": temp_doc.get("gender"),
        "language": temp_doc.get("language", "en"),
        "birth_date": temp_doc["birth_date"],
        "birth_time": temp_doc.get("birth_time"),
        "birth_time_status": temp_doc["birth_time_status"],
        "location": temp_doc["location"],
        "reference_number": temp_doc.get("reference_number", ""),
        "notes": temp_doc.get("notes", ""),
        "calculation_meta": temp_doc["calculation_meta"],
        "chart_data": temp_doc["chart_data"],
        "pdf_file_id": saved_pdf_id,
        "created_by": {
            "user_id": user.id,
            "username": user.username,
            "full_name": user.full_name,
        },
        "created_at": now,
        "updated_at": now,
    }
    insert_res = await db["kundlis"].insert_one(record)
    record["_id"] = insert_res.inserted_id

    # Remove temporary preview doc and temp PDF
    await delete_file(bucket, temp_doc["pdf_file_id"])
    await db["temp_kundlis"].delete_one({"_id": temp_doc["_id"]})

    return _doc_to_summary(record)


@router.get("", response_model=SavedKundliListResponse)
async def list_saved_kundlis(
    q: str = Query(default="", max_length=120),
    sort_by: str = Query(default="created_at", pattern=r"^(created_at|saved_name|person_name|birth_date)$"),
    sort_order: str = Query(default="desc", pattern=r"^(asc|desc)$"),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Search and sort saved Kundlis (scoped to own records for registered users)."""
    clauses: list[dict] = []
    if user.role == "user":
        clauses.append({"created_by.user_id": user.id})

    cleaned_q = q.strip()
    if cleaned_q:
        escaped = re.escape(cleaned_q)
        clauses.append(
            {
                "$or": [
                    {"saved_name": {"$regex": escaped, "$options": "i"}},
                    {"person_name": {"$regex": escaped, "$options": "i"}},
                    {"reference_number": {"$regex": escaped, "$options": "i"}},
                    {"created_by.full_name": {"$regex": escaped, "$options": "i"}},
                ]
            }
        )

    if len(clauses) == 0:
        filt: dict = {}
    elif len(clauses) == 1:
        filt = clauses[0]
    else:
        filt = {"$and": clauses}

    direction = ASCENDING if sort_order == "asc" else DESCENDING
    total = await db["kundlis"].count_documents(filt)
    cursor = (
        db["kundlis"]
        .find(filt)
        .sort([(sort_by, direction), ("_id", direction)])
        .skip(skip)
        .limit(limit)
    )
    items = [_doc_to_summary(doc) async for doc in cursor]
    return SavedKundliListResponse(items=items, total=total)


@router.get("/{kundli_id}")
async def get_saved_kundli(
    kundli_id: str,
    format: str = Query(default="json", pattern=r"^(json|pdf)$"),
    download: bool = Query(default=False),
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Get saved Kundli metadata or stream its stored PDF (?format=pdf)."""
    try:
        oid = ObjectId(kundli_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.") from exc

    doc = await db["kundlis"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.")
    _ensure_kundli_access(doc, user)

    if format == "pdf":
        pdf_bytes = await download_bytes(bucket, doc["pdf_file_id"])
        disposition = "attachment" if download else "inline"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'{disposition}; filename="{doc["filename"]}"',
                "Cache-Control": "no-store",
            },
        )

    return SavedKundliDetail(
        **_doc_to_summary(doc).model_dump(),
        location=BirthLocationInput(**doc["location"]),
        notes=doc.get("notes", ""),
        calculation_meta=CalculationMetadata(**doc["calculation_meta"]),
        chart_data=ChartData(**doc["chart_data"]),
    )


@router.get("/{kundli_id}/pdf")
async def stream_saved_kundli_pdf(
    kundli_id: str,
    download: bool = Query(default=False),
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Convenience route to view or download a saved Kundli PDF."""
    return await get_saved_kundli(
        kundli_id=kundli_id,
        format="pdf",
        download=download,
        user=user,
        db=db,
        bucket=bucket,
    )


@router.patch("/{kundli_id}", response_model=SavedKundliSummary)
async def rename_saved_kundli(
    kundli_id: str,
    payload: RenameKundliRequest,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
):
    """Rename a saved Kundli and update its sanitized download filename consistently."""
    try:
        oid = ObjectId(kundli_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.") from exc

    existing = await db["kundlis"].find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.")
    _ensure_kundli_access(existing, user)

    try:
        saved_name, filename = sanitize_kundli_name(payload.saved_name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    updated = await db["kundlis"].find_one_and_update(
        {"_id": oid},
        {"$set": {"saved_name": saved_name, "filename": filename, "updated_at": now}},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.")

    return _doc_to_summary(updated)


@router.delete("/{kundli_id}")
async def delete_saved_kundli(
    kundli_id: str,
    user: UserPublic = Depends(get_current_user),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Delete a saved Kundli record and its stored GridFS PDF."""
    try:
        oid = ObjectId(kundli_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.") from exc

    doc = await db["kundlis"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.")
    _ensure_kundli_access(doc, user)

    if doc.get("pdf_file_id"):
        await delete_file(bucket, doc["pdf_file_id"])
    await db["kundlis"].delete_one({"_id": oid})
    return {"message": "Saved Kundli deleted successfully."}


@router.post("/{kundli_id}/whatsapp")
async def send_saved_kundli_whatsapp(
    kundli_id: str,
    payload: WhatsAppSendRequest,
    user: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: AsyncDatabase = Depends(_db_dep),
    bucket: AsyncGridFSBucket = Depends(_gridfs_dep),
):
    """Send a saved Kundli PDF via official Meta WhatsApp Business Cloud API if configured."""
    try:
        oid = ObjectId(kundli_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.") from exc

    doc = await db["kundlis"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved Kundli not found.")
    _ensure_kundli_access(doc, user)

    pdf_bytes = await download_bytes(bucket, doc["pdf_file_id"])
    try:
        return await send_kundli_via_whatsapp_business_api(
            payload=payload,
            pdf_bytes=pdf_bytes,
            filename=doc["filename"],
            person_name=doc["person_name"],
            settings=settings,
        )
    except WhatsAppNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
