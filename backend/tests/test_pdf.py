"""Tests for A4 Kundli PDF generation and layout/content verification."""

from datetime import date
from io import BytesIO
from pypdf import PdfReader

from app.config import Settings
from app.models.kundli import BirthLocationInput, GenerateKundliRequest
from app.models.settings import CalculationConventions, OrganizationSettings
from app.services.ephemeris_service import build_full_report_data, calculate_kundli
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
    assert len(page0.images) >= 1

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


def test_full_english_report_matches_sample_sections():
    """Verify full English report against the uploaded sample birth data (17 May 1998, 12:05 PM, Ratlam)."""
    loc = BirthLocationInput(
        display_name="Ratlam, Madhya Pradesh, India",
        city="Ratlam",
        state="Madhya Pradesh",
        country="India",
        latitude=23.3167,
        longitude=75.0333,
        timezone="Asia/Kolkata",
    )
    org = OrganizationSettings(
        organization_name="Vedic Jyotish Sansthan Prayagraj",
        tagline="Shobhnath Jyotish Sansthan, Koraon, Prayagraj, UP",
        phone="9956058207",
        calculation_conventions=CalculationConventions(reviewer_confirmed=True),
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    req = GenerateKundliRequest(
        person_name="Sample Native",
        gender="male",
        birth_date=date(1998, 5, 17),
        birth_time="12:05:00",
        birth_time_status="exact",
        location=loc,
    )
    meta, chart, _ = calculate_kundli(req, org.calculation_conventions, settings)
    assert chart.ascendant_sign.startswith("Cancer")
    assert chart.moon_sign.startswith("Capricorn")
    assert chart.moon_nakshatra == "Uttara Ashadha"
    assert chart.moon_pada == 4

    full_report = build_full_report_data(req.birth_date, req.location, meta, chart, org.calculation_conventions, settings)
    assert full_report["avakahada"]["paya"] == "Copper"
    assert full_report["avakahada"]["varna"] == "Vaishya"
    assert full_report["avakahada"]["yoni"] == "Mongoose"
    assert full_report["avakahada"]["gana"] == "Manushya"
    assert full_report["avakahada"]["nadi"] == "Antya"
    assert full_report["personal"]["tithi"] == "Shashthi"
    assert full_report["personal"]["paksha"] == "Krishna"
    assert full_report["manglik"]["from_lagna"] is False
    assert full_report["manglik"]["from_moon"] is False
    assert full_report["kaalsarp"]["present"] is False

    pdf_bytes = generate_kundli_pdf(
        person_name=req.person_name,
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        birth_time_status=req.birth_time_status,
        location=req.location,
        reference_number="",
        notes="",
        calc_meta=meta,
        chart_data=chart,
        org_settings=org,
        gender=req.gender,
        full_report=full_report,
    )
    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) >= 20
    all_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    for expected in [
        "Avakahada Chakra",
        "Traditional Horoscope (Paramparik)",
        "Your Ascendant (Lagna)",
        "Nakshatra Report",
        "Manglik Dosha Analysis",
        "Shani Sade Sati Report",
        "Kaalsarp Dosha Analysis",
        "Varshaphal (Tajika Annual Report)",
        "Vimshottari Mahadasha Predictions",
        "Yogini Dasha",
        "Jaimini System",
        "Jaimini Chara Dasha",
        "Transit Report",
        "Lal Kitab Analysis",
        "Planetary Considerations",
        "Shodashvarga",
        "KP System",
        "Friendship Chakra",
        "Shadbala & Bhavabala Tables",
        "Planetary Aspects (Western)",
        "Prastarashtakavarga Tables",
    ]:
        assert expected in all_text, f"Missing section: {expected}"


def test_hindi_report_generates_valid_devanagari_pdf() -> None:
    """Ensure selecting language='hi' renders a full A4 multi-page Devanagari PDF."""
    loc = BirthLocationInput(
        display_name="Ratlam, Madhya Pradesh, India",
        city="Ratlam",
        state="Madhya Pradesh",
        country="India",
        latitude=23.3167,
        longitude=75.0333,
        timezone="Asia/Kolkata",
    )
    org = OrganizationSettings(
        organization_name="Vedic Jyotish Sansthan Prayagraj",
        tagline="Shobhnath Jyotish Sansthan, Koraon, Prayagraj, UP",
        phone="9956058207",
        calculation_conventions=CalculationConventions(reviewer_confirmed=True),
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    req = GenerateKundliRequest(
        person_name="लाखन सिंह चौहान",
        gender="male",
        birth_date=date(1998, 5, 17),
        birth_time="12:05:00",
        birth_time_status="exact",
        location=loc,
        language="hi",
    )
    meta, chart, _ = calculate_kundli(req, org.calculation_conventions, settings)
    full_report = build_full_report_data(req.birth_date, req.location, meta, chart, org.calculation_conventions, settings)

    pdf_bytes = generate_kundli_pdf(
        person_name=req.person_name,
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        birth_time_status=req.birth_time_status,
        location=req.location,
        reference_number="",
        notes="",
        calc_meta=meta,
        chart_data=chart,
        org_settings=org,
        gender=req.gender,
        full_report=full_report,
        language="hi",
    )
    assert pdf_bytes[:4] == b"%PDF"
    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) >= 20
    first_box = reader.pages[0].mediabox
    assert abs(float(first_box.width) - 595.27) < 2.0
    assert abs(float(first_box.height) - 841.89) < 2.0
    all_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    assert "लाखन सिंह चौहान" in all_text
    assert "अवकाहड़ा चक्र" in all_text
    assert "लग्न (D1)" in all_text
    assert "गुरु" in all_text


def test_multiple_indian_languages_generate_valid_pdfs() -> None:
    """Verify all supported Indian languages render valid A4 PDFs with native script text."""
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
        calculation_conventions=CalculationConventions(reviewer_confirmed=True),
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    req = GenerateKundliRequest(
        person_name="Test Native",
        gender="male",
        birth_date=date(1998, 5, 17),
        birth_time="12:05:00",
        birth_time_status="exact",
        location=loc,
    )
    meta, chart, _ = calculate_kundli(req, org.calculation_conventions, settings)

    expected_tokens = {
        "mr": "लग्न कुंडली (D1)",
        "gu": "લગ્ન કુંડળી (D1)",
        "bn": "লগ্ন কুণ্ডলী (D1)",
        "ta": "லக்ன கட்டம் (D1)",
        "te": "లగ్న కుండలి (D1)",
        "kn": "ಲಗ್ನ ಕುಂಡಲಿ (D1)",
        "ml": "ലഗ്ന ചക്രം (D1)",
        "pa": "ਲਗਨ ਕੁੰਡਲੀ (D1)",
        "or": "ଲଗ୍ନ କୁଣ୍ଡଳୀ (D1)",
        "sa": "लग्नकुण्डली (D1)",
    }
    for lang_code, expected_marker in expected_tokens.items():
        pdf_bytes = generate_kundli_pdf(
            person_name=req.person_name,
            birth_date=req.birth_date,
            birth_time=req.birth_time,
            birth_time_status=req.birth_time_status,
            location=req.location,
            reference_number="",
            notes="",
            calc_meta=meta,
            chart_data=chart,
            org_settings=org,
            gender=req.gender,
            full_report=None,
            language=lang_code,
        )
        assert pdf_bytes[:4] == b"%PDF", f"Invalid PDF header for {lang_code}"
        reader = PdfReader(BytesIO(pdf_bytes))
        assert len(reader.pages) >= 1
        extracted = "\n".join(p.extract_text() or "" for p in reader.pages)
        assert expected_marker in extracted, f"Missing native marker for {lang_code}"


def test_full_gujarati_report_builds_cleanly() -> None:
    """Ensure full multi-page report pipeline succeeds in Gujarati."""
    loc = BirthLocationInput(
        display_name="Ratlam, Madhya Pradesh, India",
        city="Ratlam",
        state="Madhya Pradesh",
        country="India",
        latitude=23.3167,
        longitude=75.0333,
        timezone="Asia/Kolkata",
    )
    org = OrganizationSettings(
        organization_name="Vedic Jyotish Sansthan Prayagraj",
        calculation_conventions=CalculationConventions(reviewer_confirmed=True),
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    req = GenerateKundliRequest(
        person_name="રાહુલ શર્મા",
        gender="male",
        birth_date=date(1998, 5, 17),
        birth_time="12:05:00",
        birth_time_status="exact",
        location=loc,
        language="gu",
    )
    meta, chart, _ = calculate_kundli(req, org.calculation_conventions, settings)
    full_report = build_full_report_data(req.birth_date, req.location, meta, chart, org.calculation_conventions, settings)
    pdf_bytes = generate_kundli_pdf(
        person_name=req.person_name,
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        birth_time_status=req.birth_time_status,
        location=req.location,
        reference_number="",
        notes="",
        calc_meta=meta,
        chart_data=chart,
        org_settings=org,
        gender=req.gender,
        full_report=full_report,
        language="gu",
    )
    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) >= 20
    all_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    assert "વૈદિક જ્યોતિષ સંસ્થાન પ્રયાગરાજ" in all_text
    assert "અવકાહડા ચક્ર" in all_text


def test_hindi_pdf_mixed_latin_and_symbol_font_runs():
    """Verify mixed Devanagari + Latin names, AM/PM, bullets, and degree signs split into proper font runs."""
    from app.services.hindi_renderer import _split_font_runs

    indic_f = object()
    latin_f = object()
    runs = _split_font_runs("जातक का नाम: Rahul Sharma • 14.29° AM", indic_f, latin_f)  # type: ignore[arg-type]
    assert any(f is indic_f and "जातक का नाम" in s for s, f in runs)
    assert any(f is latin_f and "Rahul Sharma" in s for s, f in runs)
    assert any(f is latin_f and "•" in s for s, f in runs)
    assert any(f is latin_f and "°" in s for s, f in runs)
    assert any(f is latin_f and "AM" in s for s, f in runs)

    loc = BirthLocationInput(
        display_name="Davanagere, Karnataka, India",
        city="Davanagere",
        state="Karnataka",
        country="India",
        latitude=14.4644,
        longitude=75.9218,
        timezone="Asia/Kolkata",
    )
    org = OrganizationSettings(
        organization_name="Vedic Jyotish Sansthan Prayagraj",
        calculation_conventions=CalculationConventions(reviewer_confirmed=True),
    )
    settings = Settings(ephemeris_provider="skyfield_jpl", ephemeris_data_path="ephemeris_data")
    req = GenerateKundliRequest(
        person_name="Rahul Sharma",
        gender="male",
        birth_date=date(2005, 12, 23),
        birth_time="02:00:00",
        birth_time_status="exact",
        location=loc,
        language="hi",
    )
    meta, chart, _ = calculate_kundli(req, org.calculation_conventions, settings)
    full_report = build_full_report_data(req.birth_date, req.location, meta, chart, org.calculation_conventions, settings)
    pdf_bytes = generate_kundli_pdf(
        person_name=req.person_name,
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        birth_time_status=req.birth_time_status,
        location=req.location,
        reference_number="",
        notes="",
        calc_meta=meta,
        chart_data=chart,
        org_settings=org,
        gender=req.gender,
        full_report=full_report,
        language="hi",
    )
    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) >= 20
    all_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    assert "Rahul Sharma" in all_text
    assert "Davanagere" in all_text



