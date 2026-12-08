"""Tests for deterministic Vedic calculation service and filename sanitization."""

from datetime import date
from app.config import Settings
from app.models.kundli import BirthLocationInput, GenerateKundliRequest
from app.models.settings import CalculationConventions
from app.services.auth_service import sanitize_kundli_name
from app.services.ephemeris_service import calculate_kundli


def _delhi_location() -> BirthLocationInput:
    return BirthLocationInput(
        display_name="New Delhi, Delhi, India",
        city="New Delhi",
        state="Delhi",
        country="India",
        latitude=28.6139,
        longitude=77.2090,
        timezone="Asia/Kolkata",
    )


def _prayagraj_location() -> BirthLocationInput:
    return BirthLocationInput(
        display_name="Prayagraj, Uttar Pradesh, India",
        city="Prayagraj",
        state="Uttar Pradesh",
        country="India",
        latitude=25.4358,
        longitude=81.8463,
        timezone="Asia/Kolkata",
    )


def test_reference_chart_1947_india_independence_lahiri():
    """Verify deterministic chart against the well-known 15 Aug 1947 00:00 IST New Delhi chart."""
    req = GenerateKundliRequest(
        person_name="Reference Chart 1947",
        birth_date=date(1947, 8, 15),
        birth_time="00:00:00",
        birth_time_status="exact",
        location=_delhi_location(),
    )
    conv = CalculationConventions(
        ayanamsha="lahiri",
        house_system="whole_sign",
        lunar_node="mean",
        reviewer_confirmed=True,
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    meta, chart, warnings = calculate_kundli(req, conv, settings)

    assert meta.timezone == "Asia/Kolkata"
    assert meta.utc_offset == "UTC+05:30"
    assert 23.0 < meta.ayanamsha_value_deg < 23.2
    assert chart.ascendant_sign.startswith("Taurus")
    assert chart.moon_sign.startswith("Cancer")
    assert chart.moon_nakshatra == "Pushya"
    assert chart.sun_sign.startswith("Cancer")
    assert chart.sun_sign == chart.moon_sign
    planets_by_name = {p.name: p for p in chart.planets}
    assert planets_by_name["Rahu"].sign.startswith("Taurus")
    assert planets_by_name["Ketu"].sign.startswith("Scorpio")
    assert planets_by_name["Saturn"].sign.startswith("Cancer")
    assert planets_by_name["Jupiter"].sign.startswith("Libra")
    assert planets_by_name["Mars"].sign.startswith("Gemini")
    assert len(chart.vimshottari_dasha) == 9
    assert chart.vimshottari_dasha[0].lord == "Saturn"  # Pushya is ruled by Saturn
    assert warnings == []


def test_unknown_birth_time_emits_explicit_warning():
    req = GenerateKundliRequest(
        person_name="Unknown Time Person",
        birth_date=date(1992, 5, 10),
        birth_time=None,
        birth_time_status="unknown",
        location=_prayagraj_location(),
    )
    conv = CalculationConventions()
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    meta, _, warnings = calculate_kundli(req, conv, settings)

    assert meta.time_reliability_warning is not None
    assert "UNKNOWN" in meta.time_reliability_warning
    assert any("UNKNOWN" in w for w in warnings)


def test_two_people_do_not_bleed_into_each_other():
    conv = CalculationConventions(reviewer_confirmed=True)
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    req_a = GenerateKundliRequest(
        person_name="Aarav Verma",
        birth_date=date(1990, 1, 15),
        birth_time="08:30:00",
        birth_time_status="exact",
        location=_prayagraj_location(),
    )
    req_b = GenerateKundliRequest(
        person_name="Meera Mishra",
        birth_date=date(1996, 11, 22),
        birth_time="21:15:00",
        birth_time_status="exact",
        location=_delhi_location(),
    )
    _, chart_a, _ = calculate_kundli(req_a, conv, settings)
    _, chart_b, _ = calculate_kundli(req_b, conv, settings)

    assert chart_a.sun_sign != chart_b.sun_sign
    assert chart_a.ascendant_sign != chart_b.ascendant_sign


def test_filename_sanitization():
    display, fname = sanitize_kundli_name("  Rahul   Sharma ")
    assert display == "Rahul Sharma"
    assert fname == "Kundli_Rahul_Sharma.pdf"

    display2, fname2 = sanitize_kundli_name("Kundli - Priya/Patel?2026")
    assert display2 == "Kundli - Priya/Patel?2026"
    assert fname2 == "Kundli_Priya_Patel_2026.pdf"
