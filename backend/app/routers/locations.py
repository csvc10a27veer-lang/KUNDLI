"""Birthplace search routes."""

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.deps import get_current_user
from app.models.auth import UserPublic
from app.models.location import LocationSearchRequest, LocationSearchResponse
from app.services.location_service import search_places

router = APIRouter(prefix="/api/locations", tags=["locations"])


@router.post("/search", response_model=LocationSearchResponse)
async def search_locations(
    payload: LocationSearchRequest,
    _: UserPublic = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    """Search for birthplaces and return coordinates plus resolved IANA time zones."""
    return await search_places(payload.query, payload.limit, settings)
