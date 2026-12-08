"""Location search and validation models."""

from pydantic import BaseModel, Field


class LocationSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=200)
    limit: int = Field(default=6, ge=1, le=15)


class LocationCandidate(BaseModel):
    display_name: str
    city: str
    state: str
    country: str
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone: str
    source: str


class LocationSearchResponse(BaseModel):
    query: str
    results: list[LocationCandidate]
    warnings: list[str] = Field(default_factory=list)
