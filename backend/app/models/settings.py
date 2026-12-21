"""Organization branding and Vedic calculation convention settings."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CalculationConventions(BaseModel):
    """Explicitly configured Vedic astrology calculation conventions."""

    zodiac_type: Literal["sidereal"] = "sidereal"
    ayanamsha: Literal["lahiri", "true_citra", "raman", "kp", "yukteshwar"] = "lahiri"
    house_system: Literal["whole_sign", "equal_lagna", "bhava_chalit_sripati", "placidus"] = "whole_sign"
    lunar_node: Literal["mean", "true"] = "mean"
    nakshatra_pada_method: Literal["standard_13deg20_pada_3deg20"] = "standard_13deg20_pada_3deg20"
    dasha_system: Literal["vimshottari"] = "vimshottari"
    dasha_year_days: Literal["365.2425", "365.25", "360"] = "365.2425"
    chart_style: Literal["north_indian", "south_indian"] = "north_indian"
    divisional_charts: list[Literal["D1", "D9", "D10"]] = Field(default_factory=lambda: ["D1", "D9"])
    report_sections: list[
        Literal[
            "birth_details",
            "lagna_chart",
            "navamsa_chart",
            "planetary_positions",
            "vimshottari_dasha",
            "notes",
        ]
    ] = Field(
        default_factory=lambda: [
            "birth_details",
            "lagna_chart",
            "navamsa_chart",
            "planetary_positions",
            "vimshottari_dasha",
            "notes",
        ]
    )
    reviewer_confirmed: bool = False
    reviewer_name: str = ""
    reviewer_notes: str = "Awaiting Vedic astrology reviewer sign-off and sample PDF layout alignment."
    confirmed_at: datetime | None = None


BrandingScope = Literal["site_and_pdf", "pdf_only"]
LogoShape = Literal["circle", "square"]


class OrganizationSettings(BaseModel):
    """Editable organization branding and calculation configuration."""

    organization_name: str = Field(default="Vedic Jyotish Sansthan Prayagraj", min_length=2, max_length=160)
    organization_name_hi: str = Field(default="", max_length=200)
    tagline: str = Field(default="", max_length=200)
    address: str = Field(default="", max_length=300)
    phone: str = Field(default="", max_length=60)
    email: str = Field(default="", max_length=120)
    website: str = Field(default="", max_length=160)
    primary_color: str = Field(default="#7C2D12", pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: str = Field(default="#B45309", pattern=r"^#[0-9A-Fa-f]{6}$")
    accent_color: str = Field(default="#FFFBEB", pattern=r"^#[0-9A-Fa-f]{6}$")
    has_logo: bool = False
    logo_shape: LogoShape = "circle"
    branding_scope: BrandingScope = "site_and_pdf"
    pdf_organization_name: str = Field(default="", max_length=160)
    pdf_organization_name_hi: str = Field(default="", max_length=200)
    pdf_tagline: str = Field(default="", max_length=200)
    pdf_address: str = Field(default="", max_length=300)
    pdf_phone: str = Field(default="", max_length=60)
    pdf_email: str = Field(default="", max_length=120)
    pdf_has_logo: bool = False
    pdf_logo_shape: LogoShape = "circle"
    pdf_logo_cleared: bool = False
    ai_explanations_enabled: bool = False
    calculation_conventions: CalculationConventions = Field(default_factory=CalculationConventions)
    updated_at: datetime | None = None


class UpdateOrganizationSettingsRequest(BaseModel):
    organization_name: str = Field(..., min_length=2, max_length=160)
    organization_name_hi: str = Field(default="", max_length=200)
    tagline: str = Field(default="", max_length=200)
    address: str = Field(default="", max_length=300)
    phone: str = Field(default="", max_length=60)
    email: str = Field(default="", max_length=120)
    website: str = Field(default="", max_length=160)
    primary_color: str = Field(default="#7C2D12", pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: str = Field(default="#B45309", pattern=r"^#[0-9A-Fa-f]{6}$")
    accent_color: str = Field(default="#FFFBEB", pattern=r"^#[0-9A-Fa-f]{6}$")
    logo_shape: LogoShape = "circle"
    branding_scope: BrandingScope = "site_and_pdf"
    ai_explanations_enabled: bool = False
    calculation_conventions: CalculationConventions
