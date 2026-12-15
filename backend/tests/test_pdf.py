"""Tests for A4 Kundli PDF generation and layout/content verification."""

from datetime import date
from io import BytesIO
from pypdf import PdfReader

from app.config import Settings
from app.models.kundli import BirthLocationInput, GenerateKundliRequest
from app.models.settings import CalculationConventions, OrganizationSettings
from app.services.ephemeris_service import calculate_kundli
from app.services.pdf_service import generate_kundli_pdf


def test_pdf_generation_a4_and_isolation():
    loc = BirthLocationInput(
        display_name="Prayagraj, Uttar Pradesh, India",
        city="Prayagraj",
        state="Uttar Pradesh",
        country="India",
        latitude=25.4358,
        longitude=81.8463,
        timezone="Asia/Kolkata",
    )
    org = OrganizationSettings(
        organization_name="Vedic Jyotish Sansthan Prayagraj",
        address="Civil Lines, Prayagraj",
        phone="+91-0000000000",
        calculation_conventions=CalculationConventions(reviewer_confirmed=True),
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")

    req1 = GenerateKundliRequest(
        person_name="Rahul Sharma",
        birth_date=date(1994, 3, 21),
        birth_time="06:45:00",
        birth_time_status="exact",
        location=loc,
        reference_number="REF-101",
    )
    meta1, chart1, _ = calculate_kundli(req1, org.calculation_conventions, settings)
    pdf1 = generate_kundli_pdf(
        person_name=req1.person_name,
        birth_date=req1.birth_date,
        birth_time=req1.birth_time,
        birth_time_status=req1.birth_time_status,
        location=req1.location,
        reference_number=req1.reference_number,
        notes="",
        calc_meta=meta1,
        chart_data=chart1,
        org_settings=org,
    )

    reader1 = PdfReader(BytesIO(pdf1))
    assert len(reader1.pages) >= 1
    page0 = reader1.pages[0]
    # A4 width ~595pt, height ~842pt
    assert 590 <= float(page0.mediabox.width) <= 600
    assert 838 <= float(page0.mediabox.height) <= 846
    full_text1 = "\n".join(p.extract_text() or "" for p in reader1.pages)
    assert "Rahul Sharma" in full_text1
    assert "06:45 AM" in full_text1
    assert "Vedic Jyotish Sansthan Prayagraj" in full_text1
    assert "Page 1 of" in full_text1

    # Second person must not contain first person's name or reference
    req2 = GenerateKundliRequest(
        person_name="Ananya Gupta",
        birth_date=date(1998, 9, 12),
        birth_time="19:20:00",
        birth_time_status="exact",
        location=loc,
        reference_number="REF-202",
    )
    meta2, chart2, _ = calculate_kundli(req2, org.calculation_conventions, settings)
    pdf2 = generate_kundli_pdf(
        person_name=req2.person_name,
        birth_date=req2.birth_date,
        birth_time=req2.birth_time,
        birth_time_status=req2.birth_time_status,
        location=req2.location,
        reference_number=req2.reference_number,
        notes="",
        calc_meta=meta2,
        chart_data=chart2,
        org_settings=org,
    )
    reader2 = PdfReader(BytesIO(pdf2))
    full_text2 = "\n".join(p.extract_text() or "" for p in reader2.pages)
    assert "Ananya Gupta" in full_text2
    assert "Rahul Sharma" not in full_text2
    assert "REF-101" not in full_text2
