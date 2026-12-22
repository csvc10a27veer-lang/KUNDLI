"""Kundli input, calculation result, and persistence models."""

from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field, model_validator


BirthTimeStatus = Literal["exact", "approximate", "unknown"]
ReportLanguage = Literal["en", "hi", "mr", "gu", "bn", "ta", "te", "kn", "ml", "pa", "or", "sa"]


class BirthLocationInput(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=250)
    city: str = Field(..., min_length=1, max_length=120)
    state: str = Field(default="", max_length=120)
    country: str = Field(..., min_length=1, max_length=120)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone: str = Field(..., min_length=1, max_length=80)


class GenerateKundliRequest(BaseModel):
    person_name: str = Field(..., min_length=2, max_length=120)
    gender: Literal["male", "female", "other"] | None = None
    language: ReportLanguage = "en"
    birth_date: date
    birth_time_status: Literal["exact", "approximate", "unknown"] = "exact"
    birth_time: str | None = Field(
        default=None,
        description="24-hour HH:MM or HH:MM:SS local time; required when birth_time_status is exact or approximate.",
    )
    location: BirthLocationInput
    reference_number: str = Field(default="", max_length=60)
    notes: str = Field(default="", max_length=600)

    @model_validator(mode="after")
    def validate_birth_time_and_date(self) -> "GenerateKundliRequest":
        if self.birth_date.year < 1800 or self.birth_date.year > 2150:
            raise ValueError("Birth date year must be between 1800 and 2150.")
        if self.birth_time_status in ("exact", "approximate"):
            if not self.birth_time:
                raise ValueError("Local birth time is required unless birth time is marked unknown.")
            parts = self.birth_time.strip().split(":")
            if len(parts) not in (2, 3):
                raise ValueError("Birth time must be in HH:MM or HH:MM:SS format.")
            try:
                hour = int(parts[0])
                minute = int(parts[1])
                second = int(parts[2]) if len(parts) == 3 else 0
            except ValueError as exc:
                raise ValueError("Birth time contains non-numeric values.") from exc
            if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
                raise ValueError("Birth time is out of valid 24-hour range.")
            self.birth_time = f"{hour:02d}:{minute:02d}:{second:02d}"
        else:
            self.birth_time = None
        self.person_name = " ".join(self.person_name.strip().split())
        self.reference_number = self.reference_number.strip()
        self.notes = self.notes.strip()
        return self


class PlanetPosition(BaseModel):
    name: str
    longitude: float
    sign: str
    sign_num: int
    degree_in_sign: float
    degree_dms: str
    house: int
    nakshatra: str
    pada: int
    retrograde: bool
    is_combust: bool = False


class DashaPeriod(BaseModel):
    lord: str
    start_date: str
    end_date: str
    duration_years: float


class CalculationMetadata(BaseModel):
    source: str
    version: str
    conventions: dict
    calculated_at_utc: datetime
    local_datetime_iso: str
    utc_datetime_iso: str
    timezone: str
    utc_offset: str
    julian_day_ut: float
    ayanamsha_value_deg: float
    time_reliability_warning: str | None = None


class ChartData(BaseModel):
    ascendant_sign: str
    ascendant_sign_num: int
    ascendant_degree: float
    ascendant_degree_dms: str
    ascendant_nakshatra: str
    ascendant_pada: int
    moon_sign: str
    moon_nakshatra: str
    moon_pada: int
    sun_sign: str
    planets: list[PlanetPosition]
    d1_houses: dict[int, list[str]]
    d9_houses: dict[int, list[str]]
    d9_ascendant_sign_num: int
    vimshottari_dasha: list[DashaPeriod]
    dasha_balance_note: str


class GenerateKundliResponse(BaseModel):
    temp_id: str
    suggested_saved_name: str
    suggested_filename: str
    person_name: str
    gender: Literal["male", "female", "other"] | None = None
    language: ReportLanguage = "en"
    birth_date: date
    birth_time: str | None
    birth_time_status: Literal["exact", "approximate", "unknown"]
    location: BirthLocationInput
    reference_number: str
    notes: str
    warnings: list[str]
    calculation_meta: CalculationMetadata
    chart_data: ChartData
    expires_at: datetime


class SaveKundliRequest(BaseModel):
    temp_id: str = Field(..., min_length=8, max_length=120)
    saved_name: str = Field(..., min_length=2, max_length=120)


class RenameKundliRequest(BaseModel):
    saved_name: str = Field(..., min_length=2, max_length=120)


class CreatorSummary(BaseModel):
    user_id: str
    username: str
    full_name: str


class SavedKundliSummary(BaseModel):
    id: str
    saved_name: str
    filename: str
    person_name: str
    gender: Literal["male", "female", "other"] | None = None
    language: ReportLanguage = "en"
    birth_date: date
    birth_time: str | None
    birth_time_status: Literal["exact", "approximate", "unknown"]
    location_display: str
    reference_number: str
    created_by: CreatorSummary
    created_at: datetime
    updated_at: datetime


class SavedKundliDetail(SavedKundliSummary):
    location: BirthLocationInput
    notes: str
    calculation_meta: CalculationMetadata
    chart_data: ChartData


class SavedKundliListResponse(BaseModel):
    items: list[SavedKundliSummary]
    total: int


class WhatsAppSendRequest(BaseModel):
    recipient_phone: str = Field(..., pattern=r"^\+[1-9]\d{7,14}$", description="E.164 phone number")
    recipient_consent_confirmed: bool = False
