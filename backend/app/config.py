"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "Vedic Jyotish Sansthan Prayagraj"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    port: int = 8000
    cors_origins: str = "http://localhost:3000"

    # Security & Sessions
    jwt_secret_key: str = Field(
        default="CHANGE_ME_IN_PRODUCTION_USE_AT_LEAST_32_CHARS",
        min_length=16,
    )
    session_timeout_minutes: int = 60
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "vjsp_kundli"
    temp_pdf_expiry_minutes: int = 30

    # Geocoding & Calculation
    geocoding_provider: Literal["google", "locationiq", "nominatim", "opencage", "offline_fallback"] = "nominatim"
    geocoding_user_agent: str = "VedicJyotishSansthanPrayagraj/1.0"
    google_maps_api_key: str = ""
    locationiq_api_key: str = ""
    opencage_api_key: str = ""
    ephemeris_provider: Literal["skyfield_jpl", "pyswisseph", "licensed_api"] = "skyfield_jpl"
    ephemeris_data_path: str = "ephemeris_data"
    licensed_astrology_api_url: str = ""
    licensed_astrology_api_key: str = ""

    # Optional WhatsApp Business Cloud API (disabled unless explicitly configured)
    whatsapp_api_enabled: bool = False
    whatsapp_phone_number_id: str = ""
    whatsapp_access_token: str = ""
    whatsapp_api_version: str = "v21.0"
    whatsapp_template_name: str = ""

    # Cashfree Payment Gateway (defaults to disabled + sandbox)
    cashfree_enabled: bool = False
    cashfree_mode: Literal["sandbox", "production"] = "sandbox"
    cashfree_api_version: str = "2026-01-01"
    cashfree_base_url: str = ""
    cashfree_app_id: str = ""
    cashfree_secret_key: str = ""
    cashfree_timeout_seconds: float = 15.0
    cashfree_order_ttl_minutes: int = 20
    cashfree_reconcile_enabled: bool = True
    cashfree_reconcile_interval_seconds: int = 120
    frontend_public_url: str = "http://localhost:3000"
    cashfree_notify_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_cashfree_base_url(self) -> str:
        if self.cashfree_base_url.strip():
            return self.cashfree_base_url.strip().rstrip("/")
        if self.cashfree_mode == "production":
            return "https://api.cashfree.com/pg"
        return "https://sandbox.cashfree.com/pg"

    @property
    def cashfree_gateway_env(self) -> str:
        return "PRODUCTION" if self.cashfree_mode == "production" else "SANDBOX"

    @property
    def cashfree_configured(self) -> bool:
        return bool(self.cashfree_app_id.strip() and self.cashfree_secret_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
