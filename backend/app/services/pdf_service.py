"""ReportLab A4 PDF generator for full English Vedic Kundli reports matching the organization sample layout."""

from datetime import date
from io import BytesIO
from pathlib import Path
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.kundli import BirthLocationInput, CalculationMetadata, ChartData
from app.models.settings import OrganizationSettings
from app.services.report_texts_en import (
    DASHA_EFFECT_TEMPLATE,
    DETAILED_HOROSCOPE_SECTIONS,
    GOCHAR_NOTE_BY_HOUSE,
    HOUSE_THEME,
    LAGNA_REPORTS,
    LAL_KITAB_REMEDIES,
    NAKSHATRA_PROFILES,
    PLANET_DIGNITY_NOTE,
)
from app.services.vedic_tables import SIGN_LORDS, SIGN_NAMES

SIGN_SHORT = ["Ar", "Ta", "Ge", "Ca", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]


def _format_12h_time(time_str: str) -> str:
    """Format 24-hour HH:MM[:SS] string as 12-hour AM/PM for PDF display."""
    parts = [int(p) for p in time_str.split(":")]
    h, m = parts[0], parts[1]
    s = parts[2] if len(parts) == 3 else 0
    period = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12:02d}:{m:02d} {period}" if s == 0 else f"{h12:02d}:{m:02d}:{s:02d} {period}"


class NumberedCanvas(canvas.Canvas):
    """Canvas drawing cover cleanly on page 1 and consistent header/footer + Page X of Y on all pages."""

    def __init__(
        self,
        *args,
        org_settings: OrganizationSettings,
        person_name: str,
        logo_bytes: bytes | None = None,
        has_cover: bool = True,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._org_settings = org_settings
        self._person_name = person_name
        self._logo_bytes = logo_bytes
        self._has_cover = has_cover

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int):
        width, height = A4
        primary = colors.HexColor(self._org_settings.primary_color)
        secondary = colors.HexColor(self._org_settings.secondary_color)
        muted = colors.HexColor("#57534E")

        self.saveState()
        if self._has_cover and self._pageNumber == 1:
            # Clean ceremonial cover border
            self.setStrokeColor(primary)
            self.setLineWidth(1.5)
            self.rect(10 * mm, 10 * mm, width - 20 * mm, height - 20 * mm)
            self.setStrokeColor(secondary)
            self.setLineWidth(0.6)
            self.rect(12.5 * mm, 12.5 * mm, width - 25 * mm, height - 25 * mm)
            self.restoreState()
            return

        if not self._has_cover:
            # Compact header with organization logo
            top_y = height - 16 * mm
            text_x = 16 * mm
            if self._logo_bytes:
                try:
                    img = ImageReader(BytesIO(self._logo_bytes))
                    self.drawImage(img, 15 * mm, top_y - 12 * mm, width=14 * mm, height=14 * mm, preserveAspectRatio=True, mask="auto")
                    text_x = 32 * mm
                except Exception:
                    pass
            self.setFillColor(primary)
            self.setFont("Helvetica-Bold", 13)
            self.drawString(text_x, top_y - 3 * mm, self._org_settings.organization_name)
            self.setStrokeColor(primary)
            self.setLineWidth(1.0)
            self.line(15 * mm, top_y - 14 * mm, width - 15 * mm, top_y - 14 * mm)
            foot_y = 14.5 * mm
            self.setFillColor(muted)
            self.setFont("Helvetica", 7.5)
            self.drawString(16 * mm, foot_y, f"{self._org_settings.organization_name}")
            self.drawRightString(width - 16 * mm, foot_y, f"Page {self._pageNumber} of {total_pages}")
            self.restoreState()
            return

        # Content pages header: person name + organization header bar
        top_y = height - 13 * mm
        self.setFillColor(colors.HexColor("#1C1917"))
        self.setFont("Helvetica", 9.5)
        self.drawString(15 * mm, top_y, self._person_name)

        self.setFillColor(primary)
        self.setFont("Helvetica-Bold", 8.5)
        self.drawRightString(width - 15 * mm, top_y, self._org_settings.organization_name)

        self.setStrokeColor(colors.HexColor("#44403C"))
        self.setLineWidth(0.6)
        self.line(15 * mm, top_y - 2.5 * mm, width - 15 * mm, top_y - 2.5 * mm)

        # Footer
        foot_y = 11 * mm
        self.setStrokeColor(colors.HexColor("#D6D3D1"))
        self.setLineWidth(0.5)
        self.line(15 * mm, foot_y + 4 * mm, width - 15 * mm, foot_y + 4 * mm)

        self.setFillColor(muted)
        self.setFont("Helvetica", 7.2)
        status_label = (
            "Reviewer Confirmed Conventions"
            if self._org_settings.calculation_conventions.reviewer_confirmed
            else "Provisional Conventions (Pending Reviewer Confirmation)"
        )
        contact_parts = [p for p in [self._org_settings.phone, self._org_settings.email] if p]
        left_text = f"{self._org_settings.organization_name} — {status_label}"
        if contact_parts:
            left_text = f"{self._org_settings.organization_name} ({', '.join(contact_parts)}) — {status_label}"
        self.drawString(15 * mm, foot_y, left_text[:105])
        self.drawRightString(width - 15 * mm, foot_y, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


def _build_north_indian_chart(
    title: str,
    asc_sign_num: int,
    houses: dict[int, list[str]],
    primary_hex: str,
    accent_hex: str,
    size: float = 215.0,
) -> Drawing:
    """Draw a North Indian diamond Kundli chart."""
    d = Drawing(size, size + 16)
    stroke = colors.HexColor(primary_hex)
    fill = colors.HexColor(accent_hex)

    if title:
        d.add(String(size / 2, size + 4, title, fontName="Helvetica-Bold", fontSize=8.5, textAnchor="middle", fillColor=stroke))

    d.add(Rect(0, 0, size, size, fillColor=fill, strokeColor=stroke, strokeWidth=1.0))
    d.add(Line(0, 0, size, size, strokeColor=stroke, strokeWidth=0.75))
    d.add(Line(0, size, size, 0, strokeColor=stroke, strokeWidth=0.75))
    mid = size / 2.0
    d.add(Line(mid, size, size, mid, strokeColor=stroke, strokeWidth=0.75))
    d.add(Line(size, mid, mid, 0, strokeColor=stroke, strokeWidth=0.75))
    d.add(Line(mid, 0, 0, mid, strokeColor=stroke, strokeWidth=0.75))
    d.add(Line(0, mid, mid, size, strokeColor=stroke, strokeWidth=0.75))

    centers = {
        1: (0.50 * size, 0.74 * size),
        2: (0.25 * size, 0.855 * size),
        3: (0.125 * size, 0.74 * size),
        4: (0.26 * size, 0.50 * size),
        5: (0.125 * size, 0.26 * size),
        6: (0.25 * size, 0.145 * size),
        7: (0.50 * size, 0.26 * size),
        8: (0.75 * size, 0.145 * size),
        9: (0.875 * size, 0.26 * size),
        10: (0.74 * size, 0.50 * size),
        11: (0.875 * size, 0.74 * size),
        12: (0.75 * size, 0.855 * size),
    }

    r_fs = 6.5 if size < 175 else 7.2
    p_fs = 6.3 if size < 175 else 7.2
    for house_num in range(1, 13):
        cx, cy = centers[house_num]
        rashi_num = ((asc_sign_num - 1 + (house_num - 1)) % 12) + 1
        d.add(
            String(cx, cy + (5 if size < 175 else 6.5), f"{rashi_num}", fontName="Helvetica-Bold", fontSize=r_fs, textAnchor="middle", fillColor=colors.HexColor("#78716C"))
        )
        occupants = houses.get(house_num, [])
        if occupants:
            line1 = " ".join(occupants[:3])
            line2 = " ".join(occupants[3:6])
            d.add(String(cx, cy - 3, line1, fontName="Helvetica-Bold", fontSize=p_fs, textAnchor="middle", fillColor=colors.HexColor("#1C1917")))
            if line2:
                d.add(String(cx, cy - (10 if size < 175 else 12), line2, fontName="Helvetica-Bold", fontSize=p_fs, textAnchor="middle", fillColor=colors.HexColor("#1C1917")))
    return d


def _build_south_indian_chart(
    title: str,
    asc_sign_num: int,
    houses: dict[int, list[str]],
    primary_hex: str,
    accent_hex: str,
    size: float = 215.0,
) -> Drawing:
    """Draw a South Indian fixed-sign 4x4 grid Kundli chart."""
    d = Drawing(size, size + 16)
    stroke = colors.HexColor(primary_hex)
    fill = colors.HexColor(accent_hex)
    if title:
        d.add(String(size / 2, size + 4, title, fontName="Helvetica-Bold", fontSize=8.5, textAnchor="middle", fillColor=stroke))

    cell = size / 4.0
    d.add(Rect(0, 0, size, size, fillColor=fill, strokeColor=stroke, strokeWidth=1.0))
    for i in range(1, 4):
        pos = i * cell
        d.add(Line(pos, 0, pos, size, strokeColor=stroke, strokeWidth=0.7))
        d.add(Line(0, pos, size, pos, strokeColor=stroke, strokeWidth=0.7))
    d.add(Rect(cell, cell, 2 * cell, 2 * cell, fillColor=colors.white, strokeColor=stroke, strokeWidth=0.8))

    sign_cells = {
        12: (0, 3), 1: (1, 3), 2: (2, 3), 3: (3, 3),
        11: (0, 2),                       4: (3, 2),
        10: (0, 1),                       5: (3, 1),
        9:  (0, 0), 8: (1, 0), 7: (2, 0), 6: (3, 0),
    }
    sign_occupants: dict[int, list[str]] = {s: [] for s in range(1, 13)}
    for house_num, labels in houses.items():
        s_num = ((asc_sign_num - 1 + (house_num - 1)) % 12) + 1
        sign_occupants[s_num].extend(labels)

    for s_num, (col, row) in sign_cells.items():
        x0, y0 = col * cell, row * cell
        label = f"{SIGN_SHORT[s_num - 1]}{' (Lg)' if s_num == asc_sign_num else ''}"
        d.add(String(x0 + 3, y0 + cell - 9, label, fontName="Helvetica-Bold", fontSize=6.2, fillColor=colors.HexColor("#78716C")))
        occ = sign_occupants[s_num]
        if occ:
            d.add(String(x0 + cell / 2, y0 + cell / 2 - 2, " ".join(occ[:3]), fontName="Helvetica-Bold", fontSize=6.5, textAnchor="middle"))
            if len(occ) > 3:
                d.add(String(x0 + cell / 2, y0 + cell / 2 - 10, " ".join(occ[3:6]), fontName="Helvetica-Bold", fontSize=6.5, textAnchor="middle"))
    return d


def _build_ashtakavarga_chart(sarva: list[int], asc_sign_num: int, primary_hex: str, accent_hex: str, size: float = 215.0) -> Drawing:
    houses = {(((s - asc_sign_num) % 12) + 1): [str(sarva[s - 1])] for s in range(1, 13)}
    return _build_north_indian_chart("Sarvashtakavarga Chart", asc_sign_num, houses, primary_hex, accent_hex, size=size)


def _table_style(primary, accent, border, font_size=7.6, header_bg=None) -> TableStyle:
    h_bg = header_bg or colors.HexColor("#D6D3D1")
    h_fg = colors.white if header_bg is not None else colors.HexColor("#1C1917")
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), h_bg),
            ("TEXTCOLOR", (0, 0), (-1, 0), h_fg),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), font_size),
            ("GRID", (0, 0), (-1, -1), 0.45, border),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, accent]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]
    )


def _kv_table(rows: list[list[str]], col_widths, accent, border, font_size=7.6) -> Table:
    t = Table(rows, colWidths=col_widths)
    t.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("BACKGROUND", (0, 0), (0, -1), accent),
                ("GRID", (0, 0), (-1, -1), 0.45, border),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def _build_cover_emblem(primary_hex: str, secondary_hex: str) -> Drawing:
    """Crisp vector Vedic mandala emblem when no custom cover logo is uploaded."""
    d = Drawing(160, 160)
    cx, cy = 80, 80
    primary = colors.HexColor(primary_hex)
    gold = colors.HexColor(secondary_hex)
    d.add(Circle(cx, cy, 74, fillColor=colors.HexColor("#FEF3C7"), strokeColor=primary, strokeWidth=2.5))
    d.add(Circle(cx, cy, 62, fillColor=colors.white, strokeColor=gold, strokeWidth=1.5))
    d.add(Circle(cx, cy, 42, fillColor=colors.HexColor("#FFFBEB"), strokeColor=primary, strokeWidth=1.2))
    # 12 zodiac spoke lines
    import math
    for i in range(12):
        ang = math.radians(i * 30)
        d.add(Line(cx + 42 * math.cos(ang), cy + 42 * math.sin(ang), cx + 62 * math.cos(ang), cy + 62 * math.sin(ang), strokeColor=gold, strokeWidth=0.9))
    d.add(String(cx, cy + 4, "VEDIC", fontName="Helvetica-Bold", fontSize=11, textAnchor="middle", fillColor=primary))
    d.add(String(cx, cy - 10, "KUNDLI", fontName="Helvetica-Bold", fontSize=11, textAnchor="middle", fillColor=primary))
    return d


def _fit_logo_to_shape(logo_bytes: bytes | None, logo_shape: str) -> bytes | None:
    if not logo_bytes or logo_shape != "square":
        return logo_bytes
    try:
        from PIL import Image, ImageOps

        with Image.open(BytesIO(logo_bytes)) as img:
            img_rgba = img.convert("RGBA")
            size = max(256, min(768, max(img_rgba.size)))
            fitted = ImageOps.fit(img_rgba, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
            out = BytesIO()
            fitted.save(out, format="PNG")
            return out.getvalue()
    except Exception:
        return logo_bytes


def generate_kundli_pdf(
    person_name: str,
    birth_date: date,
    birth_time: str | None,
    birth_time_status: str,
    location: BirthLocationInput,
    reference_number: str,
    notes: str,
    calc_meta: CalculationMetadata,
    chart_data: ChartData,
    org_settings: OrganizationSettings,
    logo_bytes: bytes | None = None,
    gender: str | None = None,
    full_report: dict | None = None,
    language: str = "en",
) -> bytes:
    """Render a branded A4 Vedic Kundli PDF in English or supported Indian languages."""
    if language != "en":
        from app.services.pdf_service_hi import generate_kundli_pdf_hindi

        return generate_kundli_pdf_hindi(
            person_name=person_name,
            birth_date=birth_date,
            birth_time=birth_time,
            birth_time_status=birth_time_status,
            location=location,
            reference_number=reference_number,
            notes=notes,
            calc_meta=calc_meta,
            chart_data=chart_data,
            org_settings=org_settings,
            logo_bytes=logo_bytes,
            gender=gender,
            full_report=full_report,
            language=language,
        )
    if logo_bytes is None:
        default_logo = Path(__file__).resolve().parent.parent / "assets" / "vjsp-logo.png"
        if default_logo.exists():
            logo_bytes = default_logo.read_bytes()
    logo_bytes = _fit_logo_to_shape(logo_bytes, getattr(org_settings, "logo_shape", "circle"))

    buf = BytesIO()
    has_cover = full_report is not None
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=(20 if has_cover else 33) * mm,
        bottomMargin=(17 if has_cover else 21) * mm,
        title=f"Kundli Report - {person_name}",
        author=org_settings.organization_name,
    )

    styles = getSampleStyleSheet()
    primary = colors.HexColor(org_settings.primary_color)
    accent = colors.HexColor(org_settings.accent_color)
    border = colors.HexColor("#A8A29E")

    h_page = ParagraphStyle(
        "PageTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=colors.HexColor("#1C1917"),
        alignment=1,
        spaceBefore=2,
        spaceAfter=8,
    )
    h_section = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=primary,
        spaceBefore=6,
        spaceAfter=3,
    )
    sub_head = ParagraphStyle(
        "SubHead",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=colors.HexColor("#1C1917"),
        spaceBefore=6,
        spaceAfter=2,
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#1C1917"),
    )
    small_body = ParagraphStyle(
        "SmallBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.6,
        leading=10.5,
        textColor=colors.HexColor("#292524"),
    )
    warn_style = ParagraphStyle(
        "Warn",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#9A3412"),
    )
    cover_org = ParagraphStyle(
        "CoverOrg",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=primary,
        alignment=1,
        spaceAfter=4,
    )
    cover_sub = ParagraphStyle(
        "CoverSub",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=colors.HexColor("#1D4ED8"),
        alignment=1,
        spaceAfter=6,
    )
    cover_contact = ParagraphStyle(
        "CoverContact",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=16,
        textColor=colors.HexColor("#DC2626"),
        alignment=1,
        spaceAfter=14,
    )

    story: list = []
    time_display = (
        f"{_format_12h_time(birth_time)} ({birth_time_status})"
        if birth_time
        else "Unknown (Noon reference 12:00 PM used)"
    )
    place_short = f"{location.city}, {location.state}, {location.country}".replace(", , ", ", ")
    chart_builder = (
        _build_north_indian_chart
        if org_settings.calculation_conventions.chart_style == "north_indian"
        else _build_south_indian_chart
    )

    # ------------------------------------------------------------------
    # Compact fallback when called without full_report (unit tests etc.)
    # ------------------------------------------------------------------
    if full_report is None:
        if calc_meta.time_reliability_warning:
            warn_tbl = Table([[Paragraph(f"Notice: {calc_meta.time_reliability_warning}", warn_style)]], colWidths=[180 * mm])
            warn_tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")), ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#D97706")), ("PADDING", (0, 0), (-1, -1), 6)]))
            story.append(warn_tbl)
            story.append(Spacer(1, 5))

        story.append(Paragraph("Birth &amp; Chart Particulars", h_section))
        name_display = f"{person_name} ({gender.title()})" if gender else person_name
        details_rows = [
            ["Full Name", name_display, "Reference No.", reference_number or "—"],
            ["Date of Birth", birth_date.strftime("%d %b %Y (%Y-%m-%d)"), "Local Time", time_display],
            ["Birth Place", place_short, "Time Zone", f"{location.timezone} ({calc_meta.utc_offset})"],
            ["Coordinates", f"{location.latitude:.4f}°, {location.longitude:.4f}°", "UTC Time", calc_meta.utc_datetime_iso],
            ["Ascendant (Lagna)", f"{chart_data.ascendant_sign} ({chart_data.ascendant_degree_dms})", "Moon Sign (Rashi)", chart_data.moon_sign],
            ["Janma Nakshatra", f"{chart_data.moon_nakshatra} (Pada {chart_data.moon_pada})", "Ayanamsha", f"{org_settings.calculation_conventions.ayanamsha.title()} ({calc_meta.ayanamsha_value_deg:.4f}°)"],
        ]
        t_det = Table(details_rows, colWidths=[33 * mm, 57 * mm, 33 * mm, 57 * mm])
        t_det.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8), ("BACKGROUND", (0, 0), (0, -1), accent), ("BACKGROUND", (2, 0), (2, -1), accent), ("GRID", (0, 0), (-1, -1), 0.45, border), ("PADDING", (0, 0), (-1, -1), 4)]))
        story.append(t_det)
        story.append(Spacer(1, 8))

        d1 = chart_builder("Lagna Chart (D1)", chart_data.ascendant_sign_num, chart_data.d1_houses, org_settings.primary_color, org_settings.accent_color, size=210.0)
        d9 = chart_builder("Navamsa Chart (D9)", chart_data.d9_ascendant_sign_num, chart_data.d9_houses, org_settings.primary_color, org_settings.accent_color, size=210.0)
        charts_tbl = Table([[d1, d9]], colWidths=[90 * mm, 90 * mm])
        charts_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        story.append(KeepTogether([Paragraph("Vedic Horoscope Charts", h_section), charts_tbl, Spacer(1, 8)]))

        p_rows = [["Body", "Sign (Rashi)", "Degree", "Nakshatra", "Pada", "House", "Status"]]
        p_rows.append(["Ascendant", chart_data.ascendant_sign, chart_data.ascendant_degree_dms, chart_data.ascendant_nakshatra, str(chart_data.ascendant_pada), "1", "—"])
        for p in chart_data.planets:
            st = "Retrograde" if p.retrograde else ("Combust" if p.is_combust else "Direct")
            p_rows.append([p.name, p.sign, p.degree_dms, p.nakshatra, str(p.pada), str(p.house), st])
        pt = Table(p_rows, colWidths=[24 * mm, 38 * mm, 24 * mm, 34 * mm, 12 * mm, 14 * mm, 34 * mm], repeatRows=1)
        pt.setStyle(_table_style(primary, accent, border, font_size=7.8, header_bg=primary))
        story.append(KeepTogether([Paragraph("Sidereal Planetary Positions", h_section), pt, Spacer(1, 8)]))

        doc.build(story, canvasmaker=lambda *a, **kw: NumberedCanvas(*a, org_settings=org_settings, person_name=person_name, logo_bytes=logo_bytes, has_cover=False, **kw))
        return buf.getvalue()

    # ==================================================================
    # FULL ENGLISH MULTI-PAGE REPORT (ALL SAMPLE SECTIONS)
    # ==================================================================
    av = full_report["avakahada"]
    pers = full_report["personal"]
    fav = full_report["favourable"]
    gh = full_report["ghatak"]

    # --- PAGE 1: COVER PAGE ---
    story.append(Spacer(1, 18 * mm))
    if logo_bytes:
        try:
            from reportlab.platypus import Image as RLImage
            logo_img = RLImage(BytesIO(logo_bytes), width=42 * mm, height=42 * mm)
            logo_tbl = Table([[logo_img]], colWidths=[180 * mm])
            logo_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
            story.append(logo_tbl)
            story.append(Spacer(1, 8 * mm))
        except Exception:
            pass
    else:
        emb = _build_cover_emblem(org_settings.primary_color, org_settings.secondary_color)
        emb_tbl = Table([[emb]], colWidths=[180 * mm])
        emb_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        story.append(emb_tbl)
        story.append(Spacer(1, 8 * mm))

    story.append(Paragraph(org_settings.organization_name, cover_org))
    if org_settings.tagline or org_settings.address:
        sub_line = " • ".join(p for p in [org_settings.tagline, org_settings.address] if p)
        story.append(Paragraph(sub_line, cover_sub))
    if org_settings.phone:
        story.append(Paragraph(org_settings.phone, cover_contact))
    elif org_settings.email or org_settings.website:
        story.append(Paragraph(" • ".join(p for p in [org_settings.email, org_settings.website] if p), cover_sub))

    story.append(Spacer(1, 14 * mm))
    cover_box = Table(
        [
            [Paragraph("<b>VEDIC BIRTH HOROSCOPE (KUNDLI REPORT)</b>", ParagraphStyle("CBH", parent=body, fontName="Helvetica-Bold", fontSize=12, alignment=1, textColor=primary))],
            [Paragraph(f"<b>Name:</b> {person_name}" + (f" ({gender.title()})" if gender else ""), ParagraphStyle("CB1", parent=body, fontSize=11, alignment=1))],
            [Paragraph(f"<b>Date &amp; Time of Birth:</b> {birth_date.strftime('%d %B %Y')} • {time_display}", ParagraphStyle("CB2", parent=body, fontSize=10, alignment=1))],
            [Paragraph(f"<b>Place of Birth:</b> {place_short} ({pers['lat_dms']}, {pers['lon_dms']})", ParagraphStyle("CB3", parent=body, fontSize=10, alignment=1))],
            [Paragraph(f"<b>Ascendant (Lagna):</b> {av['lagna']} • <b>Moon Sign (Rashi):</b> {av['rashi']} • <b>Nakshatra:</b> {av['nakshatra_pada']}", ParagraphStyle("CB4", parent=body, fontSize=9.5, alignment=1))],
        ],
        colWidths=[160 * mm],
    )
    cover_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), accent),
                ("BOX", (0, 0), (-1, -1), 1.0, primary),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    cover_wrap = Table([[cover_box]], colWidths=[180 * mm])
    cover_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(cover_wrap)

    if calc_meta.time_reliability_warning:
        story.append(Spacer(1, 8 * mm))
        story.append(Paragraph(f"Note: {calc_meta.time_reliability_warning}", warn_style))

    story.append(PageBreak())

    # --- PAGE 2: AVAKAHADA, PERSONAL DETAILS, FAVOURABLE POINTS, GHATAK ---
    av_rows = [
        ["Paya (Nakshatra)", av["paya"]],
        ["Varna", av["varna"]],
        ["Yoni", av["yoni"]],
        ["Gana", av["gana"]],
        ["Vashya", av["vashya"]],
        ["Nadi", av["nadi"]],
        ["Dasha Balance", av["dasha_balance"]],
        ["Lagna (Ascendant)", av["lagna"]],
        ["Lagna Lord", av["lagna_lord"]],
        ["Rashi (Moon Sign)", av["rashi"]],
        ["Rashi Lord", av["rashi_lord"]],
        ["Nakshatra - Pada", av["nakshatra_pada"]],
        ["Nakshatra Lord", av["nakshatra_lord"]],
        ["Julian Day", str(av["julian_day"])],
        ["Sun Sign (Indian)", av["sun_sign_indian"]],
        ["Sun Sign (Western)", av["sun_sign_western"]],
        ["Ayanamsha", av["ayanamsha"]],
        ["Ayanamsha Name", av["ayanamsha_name"]],
        ["Obliquity", av["obliquity"]],
        ["Sidereal Time", av["sidereal_time"]],
    ]
    pers_rows = [
        ["Gender", (gender or "—").title()],
        ["Date of Birth", birth_date.strftime("%d : %m : %Y")],
        ["Birth Time", time_display],
        ["Day of Week", pers["weekday"]],
        ["Ishtakala", pers["ishtakala"]],
        ["Birth Place", place_short],
        ["Time Zone", f"{location.timezone} ({pers['tz_hours']})"],
        ["Latitude", pers["lat_dms"]],
        ["Longitude", pers["lon_dms"]],
        ["Local Time Correction", pers["lmt_corr"]],
        ["War Time Correction", pers["war_corr"]],
        ["Local Mean Time", pers["lmt_time"]],
        ["Birth Time (UTC/GMT)", pers["gmt_time"]],
        ["Tithi", pers["tithi"]],
        ["Hindu Day", pers["hindu_day"]],
        ["Paksha", pers["paksha"]],
        ["Yoga", pers["yoga"]],
        ["Karana", pers["karana"]],
        ["Sunrise", pers["sunrise"]],
        ["Sunset", pers["sunset"]],
        ["Day Duration", pers["day_duration"]],
    ]
    fav_rows = [
        ["Destiny Number", str(pers["bhagyank"])],
        ["Lucky Numbers", fav["lucky_nums"]],
        ["Unlucky Numbers", fav["unlucky_nums"]],
        ["Lucky Years", "18, 27, 36, 45, 54"],
        ["Lucky Days", fav["days"]],
        ["Lucky Planets", fav["planets"]],
        ["Friendly Signs", fav["friends"]],
        ["Lucky Lagnas", fav["lagnas"]],
        ["Lucky Metal", fav["metal"]],
        ["Lucky Gemstone", fav["gem"]],
    ]
    gh_rows = [
        ["Day", gh["day"]],
        ["Karana", gh["karana"]],
        ["Lagna", gh["lagna"]],
        ["Month", gh["month"]],
        ["Nakshatra", gh["nakshatra"]],
        ["Prahar", gh["prahar"]],
        ["Rashi", gh["rashi"]],
        ["Tithi", gh["tithi"]],
        ["Yoga", gh["yoga"]],
        ["Planet", gh["planet"]],
    ]

    p2_top = Table(
        [
            [Paragraph("<b>Avakahada Chakra</b>", h_section), Paragraph("<b>Personal Details</b>", h_section)],
            [_kv_table(av_rows, [38 * mm, 49 * mm], accent, border, 7.3), _kv_table(pers_rows, [38 * mm, 49 * mm], accent, border, 7.3)],
        ],
        colWidths=[90 * mm, 90 * mm],
    )
    p2_top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    p2_bot = Table(
        [
            [Paragraph("<b>Favourable Points</b>", h_section), Paragraph("<b>Ghatak (Inauspicious) Factors</b>", h_section)],
            [_kv_table(fav_rows, [34 * mm, 53 * mm], accent, border, 7.3), _kv_table(gh_rows, [34 * mm, 53 * mm], accent, border, 7.3)],
        ],
        colWidths=[90 * mm, 90 * mm],
    )
    p2_bot.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    story.extend([p2_top, Spacer(1, 6), p2_bot, PageBreak()])

    # --- PAGE 3: TRADITIONAL (PARAMPARIK) OVERVIEW ---
    story.append(Paragraph("Traditional Horoscope (Paramparik)", h_page))
    sum_rows = [
        ["Name", person_name, "Julian Day", str(av["julian_day"]), "Lagna Lord", av["lagna_lord"], "Dasha Bal.", av["dasha_balance"]],
        ["Gender", (gender or "—").title(), "Ayanamsha", av["ayanamsha_name"], "Lagna", av["lagna"], "Karana", pers["karana"]],
        ["DOB", birth_date.strftime("%d.%m.%Y"), "Ayan. Deg", av["ayanamsha"], "Yoga", pers["yoga"], "Nak. Lord", av["nakshatra_lord"]],
        ["Day", pers["weekday"], "Place", location.city, "Tithi", pers["tithi"], "Nakshatra", av["nakshatra_pada"]],
        ["Time", _format_12h_time(birth_time) if birth_time else "Noon Ref", "Lon / Lat", f"{pers['lon_dms']} / {pers['lat_dms']}", "Sunset", pers["sunset"], "Rashi Lord", av["rashi_lord"]],
        ["Sid. Time", av["sidereal_time"], "Time Zone", calc_meta.utc_offset, "Sunrise", pers["sunrise"], "Rashi", av["rashi"]],
    ]
    st_tbl = Table(sum_rows, colWidths=[16 * mm, 29 * mm, 18 * mm, 27 * mm, 16 * mm, 25 * mm, 18 * mm, 31 * mm])
    st_tbl.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"), ("FONTNAME", (4, 0), (4, -1), "Helvetica-Bold"), ("FONTNAME", (6, 0), (6, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 6.6), ("BOX", (0, 0), (-1, -1), 0.75, border), ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E7E5E4")), ("PADDING", (0, 0), (-1, -1), 2.2)]))
    story.append(st_tbl)
    story.append(Spacer(1, 4))

    d1_p3 = chart_builder("Lagna Chart (D1)", chart_data.ascendant_sign_num, chart_data.d1_houses, org_settings.primary_color, org_settings.accent_color, size=200.0)
    d9_p3 = chart_builder("Navamsa Chart (D9)", chart_data.d9_ascendant_sign_num, chart_data.d9_houses, org_settings.primary_color, org_settings.accent_color, size=200.0)
    c_row = Table([[d1_p3, d9_p3]], colWidths=[90 * mm, 90 * mm])
    c_row.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(c_row)
    story.append(PageBreak())

    # Left: Vimshottari compact 9 blocks; Right: Planetary Positions + Ashtakavarga + Chalit
    dasha_mini_cells = []
    for blk in full_report["vim_full_blocks"]:
        rows_b = [[f"{blk['lord']} — {blk['years']} Yr\n{blk['start']} to {blk['end']}", ""]]
        for al, ad in blk["antars"]:
            rows_b.append([al, ad])
        bt = Table(rows_b, colWidths=[14.5 * mm, 14.5 * mm])
        bt.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#E7E5E4")), ("FONTNAME", (0, 0), (1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 5.4), ("GRID", (0, 0), (-1, -1), 0.35, border), ("TOPPADDING", (0, 0), (-1, -1), 1.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2), ("LEFTPADDING", (0, 0), (-1, -1), 1.8), ("RIGHTPADDING", (0, 0), (-1, -1), 1.8)]))
        dasha_mini_cells.append(bt)
    vim_grid = Table([dasha_mini_cells[0:3], dasha_mini_cells[3:6], dasha_mini_cells[6:9]], colWidths=[30 * mm, 30 * mm, 30 * mm])
    vim_grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))

    gp_rows = [["Planet", "Sign", "Degrees", "Nakshatra", "Pada"]]
    gp_rows.append(["Ascendant", SIGN_NAMES[chart_data.ascendant_sign_num - 1], chart_data.ascendant_degree_dms, chart_data.ascendant_nakshatra, str(chart_data.ascendant_pada)])
    for p in chart_data.planets:
        gp_rows.append([f"{p.name}{'(R)' if p.retrograde and p.name not in ('Rahu','Ketu') else ''}", SIGN_NAMES[p.sign_num - 1], p.degree_dms, p.nakshatra, str(p.pada)])
    gp_tbl = Table(gp_rows, colWidths=[18 * mm, 18 * mm, 18 * mm, 24 * mm, 9 * mm])
    gp_tbl.setStyle(_table_style(primary, accent, border, font_size=6.0))

    av_sum_rows = [["Sign", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"]]
    for pname in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        av_sum_rows.append([pname[:3]] + [str(v) for v in full_report["ashtak"]["bhinna"][pname]])
    av_sum_rows.append(["Total"] + [str(v) for v in full_report["ashtak"]["sarva"]])
    av_sum_tbl = Table(av_sum_rows, colWidths=[11 * mm] + [6.3 * mm] * 12)
    av_sum_tbl.setStyle(_table_style(primary, accent, border, font_size=5.6))

    ch_rows = [["Bhava", "Start Sign", "Start Deg", "Mid Sign", "Mid Deg"]]
    for cr in full_report["chalit_rows"]:
        ch_rows.append([str(cr["house"]), cr["start_sign"], cr["start_deg"], cr["mid_sign"], cr["mid_deg"]])
    ch_tbl = Table(ch_rows, colWidths=[10 * mm, 19 * mm, 19 * mm, 19 * mm, 20 * mm])
    ch_tbl.setStyle(_table_style(primary, accent, border, font_size=5.8))

    right_col = Table(
        [
            [Paragraph("<b>Planetary Positions</b>", ParagraphStyle("MH", parent=body, fontName="Helvetica-Bold", fontSize=7.5))],
            [gp_tbl],
            [Paragraph("<b>Ashtakavarga Table</b>", ParagraphStyle("MH2", parent=body, fontName="Helvetica-Bold", fontSize=7.5))],
            [av_sum_tbl],
            [Paragraph("<b>Chalit Table</b>", ParagraphStyle("MH3", parent=body, fontName="Helvetica-Bold", fontSize=7.5))],
            [ch_tbl],
        ],
        colWidths=[88 * mm],
    )
    right_col.setStyle(TableStyle([("PADDING", (0, 0), (-1, -1), 1.5)]))

    p3_bottom = Table(
        [[Paragraph("<b>Vimshottari Dasha</b>", ParagraphStyle("MH0", parent=body, fontName="Helvetica-Bold", fontSize=8)), ""], [vim_grid, right_col]],
        colWidths=[92 * mm, 88 * mm],
    )
    p3_bottom.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1)]))
    story.extend([p3_bottom, PageBreak()])

    # --- PAGE 4: YOUR ASCENDANT (LAGNA REPORT) ---
    lagna_en = SIGN_NAMES[chart_data.ascendant_sign_num - 1]
    l_rep = LAGNA_REPORTS[lagna_en]
    story.append(Paragraph("|| Your Ascendant (Lagna) ||", h_page))
    story.append(Paragraph("What is Ascendant (Lagna)?", sub_head))
    story.append(Paragraph("In Vedic astrology, the Ascendant (Lagna) is the zodiac sign rising on the eastern horizon at the exact moment and place of birth. It forms the first house of the birth chart and shapes constitution, temperament, and life direction.", body))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Your Ascendant (Lagna): {lagna_en}</b> ({chart_data.ascendant_degree_dms})", body))
    story.append(Spacer(1, 6))
    for label, key in [("Health", "health"), ("Nature & Personality", "personality"), ("Physical Appearance", "appearance")]:
        story.append(Paragraph(f"{label} for {lagna_en} Lagna:", sub_head))
        story.append(Paragraph(l_rep[key], body))
        story.append(Spacer(1, 4))
    story.append(PageBreak())

    # --- PAGE 5: NAKSHATRA REPORT ---
    nak_name = chart_data.moon_nakshatra
    n_char, n_career, n_fam = NAKSHATRA_PROFILES.get(nak_name, ("Balanced, thoughtful, and steady.", "Varied professional paths.", "Supportive family life."))
    story.append(Paragraph("|| Nakshatra Report ||", h_page))
    story.append(Paragraph("Nakshatras divide the 360° zodiac into 27 equal lunar mansions of 13°20' each, and each Nakshatra into 4 Padas of 3°20'. The Moon's Nakshatra and Pada at birth reflect innate temperament and govern the starting Vimshottari Dasha.", body))
    story.append(Spacer(1, 5))
    story.append(Paragraph(f"<b>Your Janma Nakshatra:</b> {nak_name} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Pada (Charan):</b> {chart_data.moon_pada} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Lord:</b> {av['nakshatra_lord']}", body))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"{nak_name} Nakshatra Characteristics:", sub_head))
    story.append(Paragraph(n_char, body))
    story.append(Paragraph("Education &amp; Income:", sub_head))
    story.append(Paragraph(n_career, body))
    story.append(Paragraph("Family Life:", sub_head))
    story.append(Paragraph(n_fam, body))
    story.append(PageBreak())

    # --- PAGES 6-9: DETAILED HOROSCOPE PREDICTIONS ---
    story.append(Paragraph("|| Detailed Horoscope Analysis ||", h_page))
    for sec_title, sec_text in DETAILED_HOROSCOPE_SECTIONS:
        story.append(KeepTogether([Paragraph(f"{sec_title}:", sub_head), Paragraph(sec_text, body), Spacer(1, 4)]))
    story.append(PageBreak())

    # --- PAGE 10: MANGLIK DOSHA ANALYSIS ---
    mg = full_report["manglik"]
    is_manglik = mg["from_lagna"] or mg["from_moon"]
    story.append(Paragraph("|| Manglik Dosha Analysis ||", h_page))
    story.append(Paragraph("Generally, Mangal (Kuja) Dosha is evaluated from both the Lagna (Ascendant) chart and the Chandra (Moon) chart when Mars occupies houses 1, 2, 4, 7, 8, or 12.", body))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"In your Kundli, Mars is in <b>House {mg['mars_h_lagna']}</b> from Lagna and <b>House {mg['mars_h_moon']}</b> from the Moon.", body))
    story.append(Spacer(1, 4))
    if is_manglik:
        story.append(Paragraph("<b>Result: Mangal Dosha indications are present in your chart (from Lagna and/or Moon).</b> Consultation with a qualified astrologer is advised for compatibility and planetary pacification.", body))
    else:
        story.append(Paragraph("<b>Result: Mangal Dosha is NOT present in either the Lagna Chart or the Moon Chart.</b>", body))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Traditional Planetary Peace Remedies (If Mangal Dosha Applies):", sub_head))
    story.append(Paragraph("• <b>Pre-Marriage:</b> Traditional Kumbh Vivah, Vishnu Vivah, or Ashwattha Vivah rituals as guided by family traditions.", body))
    story.append(Paragraph("• <b>Post-Marriage:</b> Daily prayers to Lord Ganesha, reciting Hanuman Chalisa, and Mahamrityunjaya Mantra.", body))
    story.append(Paragraph("• <b>Lal Kitab Guidelines:</b> Feed sweet items to birds, maintain patience in speech, and honor elders.", body))
    story.append(Spacer(1, 4))
    story.append(Paragraph("<i>Note: Consult a qualified Vedic astrologer before performing specific remedial rituals.</i>", small_body))
    story.append(PageBreak())

    # --- SADE SATI REPORT ---
    story.append(Paragraph("|| Shani Sade Sati Report ||", h_page))
    ss_info = [
        ["Name", person_name],
        ["Date of Birth", birth_date.strftime("%d/%m/%Y")],
        ["Birth Time", time_display],
        ["Birth Place", place_short],
        ["Gender", (gender or "—").title()],
        ["Moon Sign (Rashi)", av["rashi"]],
        ["Tithi", pers["tithi"]],
        ["Nakshatra", av["nakshatra_pada"]],
    ]
    story.append(_kv_table(ss_info, [45 * mm, 135 * mm], accent, border, 8))
    story.append(Spacer(1, 6))
    ss_rows = [["Sr. No.", "Sade Sati / Panoti", "Saturn Sign", "Start Date", "End Date", "Phase"]]
    for idx_s, s_item in enumerate(full_report["sade_sati"], 1):
        ss_rows.append([str(idx_s), s_item["kind"], s_item["sign"], s_item["start"], s_item["end"], s_item["phase"]])
    ss_tbl = Table(ss_rows, colWidths=[15 * mm, 40 * mm, 32 * mm, 35 * mm, 35 * mm, 23 * mm], repeatRows=1)
    ss_tbl.setStyle(_table_style(primary, accent, border, font_size=7.6))
    story.append(ss_tbl)
    story.append(Spacer(1, 8))
    story.append(KeepTogether([
        Paragraph("Shani Sade Sati Phase Explanations", h_section),
        Paragraph("<b>Rising Phase (12th from Moon):</b> Marks the beginning of the 7.5-year transit. Encourages financial discipline, avoiding unnecessary disputes, and patient steady work.", small_body),
        Spacer(1, 3),
        Paragraph("<b>Peak Phase (Over Natal Moon):</b> Tests endurance, health routines, and clarity of judgment. Regular exercise, patience, and ethical action help navigate delays.", small_body),
        Spacer(1, 3),
        Paragraph("<b>Setting Phase (2nd from Moon):</b> Gradually eases pressure while calling for mindful budgeting, family care, and cautious travel.", small_body),
        Spacer(1, 3),
        Paragraph("<i>Note: Sade Sati outcomes depend strongly on Saturn's natal dignity, Ashtakavarga bindus, and the active Mahadasha.</i>", small_body),
    ]))
    story.append(PageBreak())

    # --- KAALSARP DOSHA ---
    ks = full_report["kaalsarp"]
    story.append(Paragraph("|| Kaalsarp Dosha Analysis ||", h_page))
    story.append(Paragraph("Kaalsarp Yoga occurs when all seven major planets (Sun through Saturn) lie strictly on one side of the Rahu–Ketu nodal axis. Its actual effect depends on planetary strength, house lordships, and yogas in the horoscope.", body))
    story.append(Spacer(1, 5))
    ks_res = "Kaalsarp Yoga is PRESENT in your horoscope." if ks["present"] else "Your Kundli is FREE from Kaalsarp Dosha."
    story.append(Paragraph(f"<b>Result:</b> {ks_res}", body))
    story.append(Spacer(1, 8))
    ks_chart = chart_builder("Lagna Chart (D1)", chart_data.ascendant_sign_num, chart_data.d1_houses, org_settings.primary_color, org_settings.accent_color, size=220.0)
    ks_wrap = Table([[ks_chart]], colWidths=[180 * mm])
    ks_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(ks_wrap)
    story.append(PageBreak())

    # --- VARSHAPHAL (TAJIKA ANNUAL) ---
    vp = full_report["varshaphal"]
    story.append(Paragraph("|| Varshaphal (Tajika Annual Report) ||", h_page))
    vp_rows = [
        ["Natal", "Particular", f"Annual Year (Age {vp['age']})"],
        [(gender or "—").title(), "Gender", (gender or "—").title()],
        [birth_date.strftime("%d/%m/%Y"), "Date", vp["return_local_dt"].strftime("%d/%m/%Y")],
        [_format_12h_time(birth_time) if birth_time else "Noon Ref", "Time", vp["return_local_dt"].strftime("%I:%M:%S %p")],
        [pers["weekday"], "Day", vp["panchang"]["weekday"]],
        [place_short, "Place", place_short],
        [pers["sunrise"], "Sunrise", vp["sunrise"]],
        [pers["sunset"], "Sunset", vp["sunset"]],
        [av["lagna"], "Lagna", vp["asc_sign"]],
        [av["lagna_lord"], "Lagna Lord", vp["asc_lord"]],
        [av["rashi"], "Rashi", vp["moon_sign"]],
        [av["rashi_lord"], "Rashi Lord", vp["moon_lord"]],
        [av["nakshatra_pada"], "Nakshatra", vp["moon_nak"]],
        [av["nakshatra_lord"], "Nakshatra Lord", vp["moon_nak_lord"]],
        [pers["yoga"], "Yoga", vp["panchang"]["yoga"]],
        [pers["karana"], "Karana", vp["panchang"]["karana"]],
    ]
    vp_tbl = Table(vp_rows, colWidths=[60 * mm, 60 * mm, 60 * mm])
    vp_tbl.setStyle(_table_style(primary, accent, border, font_size=7.6))
    story.append(vp_tbl)
    story.append(Spacer(1, 6))
    vp_chart = chart_builder("Tajika Varshaphal Kundli", vp["asc_sign_num"], vp["houses"], org_settings.primary_color, org_settings.accent_color, size=195.0)
    vp_c_wrap = Table([[vp_chart]], colWidths=[180 * mm])
    vp_c_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(KeepTogether([vp_c_wrap, Spacer(1, 6)]))
    story.append(Paragraph(f"<b>Muntha Placement:</b> Muntha is in <b>{vp['muntha_sign']}</b> (House {vp['muntha_house']} of the annual chart). {GOCHAR_NOTE_BY_HOUSE.get(vp['muntha_house'], '')}", body))
    story.append(Spacer(1, 4))
    story.append(Paragraph("Mudda Dasha Periods (Current Solar Year):", sub_head))
    for md in vp["mudda_dasha"]:
        story.append(Paragraph(f"<b>{md['start']} – {md['end']} ({md['lord']} Dasha, House {md['house']}):</b> {GOCHAR_NOTE_BY_HOUSE.get(md['house'], '')}", small_body))
    story.append(PageBreak())

    # --- VIMSHOTTARI MAHADASHA PREDICTIONS ---
    story.append(Paragraph("|| Vimshottari Mahadasha Predictions ||", h_page))
    p_by_name = {p.name: p for p in chart_data.planets}
    for blk in full_report["vim_full_blocks"]:
        pl = p_by_name[blk["lord"]]
        txt = DASHA_EFFECT_TEMPLATE.format(
            lord=blk["lord"],
            start=blk["start_long"],
            end=blk["end_long"],
            sign=SIGN_NAMES[pl.sign_num - 1],
            house=pl.house,
            theme=HOUSE_THEME[pl.house],
            signif=PLANET_DIGNITY_NOTE[blk["lord"]],
        )
        story.append(KeepTogether([Paragraph(f"<b>{blk['lord']} Mahadasha ({blk['start_long']} to {blk['end_long']})</b> — {SIGN_NAMES[pl.sign_num - 1]}, House {pl.house}:", sub_head), Paragraph(txt, body), Spacer(1, 3)]))
    story.append(PageBreak())

    # --- YOGINI DASHA (24 BLOCKS) ---
    story.append(Paragraph("|| Yogini Dasha ||", h_page))
    yog_cells = []
    for yb in full_report["yogini"]:
        y_rows = [[f"{yb['lord']} — {yb['years']} Yr", ""], ["Start", yb["start"]], ["End", yb["end"]]]
        for al, ad in yb["antars"]:
            y_rows.append([al, ad])
        yt = Table(y_rows, colWidths=[19 * mm, 22 * mm])
        yt.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#E7E5E4")), ("FONTNAME", (0, 0), (1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 6.2), ("GRID", (0, 0), (-1, -1), 0.35, border), ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
        yog_cells.append(yt)
    for row_start in range(0, len(yog_cells), 4):
        chunk = yog_cells[row_start:row_start + 4]
        while len(chunk) < 4:
            chunk.append("")
        yg_row = Table([chunk], colWidths=[45 * mm] * 4)
        yg_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 2)]))
        story.append(yg_row)
    story.append(PageBreak())

    # --- JAIMINI SYSTEM: KARAKAMSHA, SWAMSHA, KARAKAS, AVASTHAS ---
    jm = full_report["jaimini"]
    story.append(Paragraph("|| Jaimini System — Karakamsha &amp; Swamsha ||", h_page))
    k_chart = chart_builder("Karakamsha Chart", jm["karakamsha_sign"], jm["karakamsha_houses"], org_settings.primary_color, org_settings.accent_color, size=195.0)
    s_chart = chart_builder("Swamsha Chart", jm["karakamsha_sign"], jm["swamsha_houses"], org_settings.primary_color, org_settings.accent_color, size=195.0)
    jm_charts = Table([[k_chart, s_chart]], colWidths=[90 * mm, 90 * mm])
    jm_charts.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(KeepTogether([jm_charts, Spacer(1, 8)]))

    kar_rows = [["Karaka", "Fixed (Sthira)", "Variable (Chara)"]]
    for kr in jm["karakas"]:
        kar_rows.append([kr["karaka"], kr["sthira"], kr["chara"]])
    kar_tbl = Table(kar_rows, colWidths=[32 * mm, 27 * mm, 27 * mm])
    kar_tbl.setStyle(_table_style(primary, accent, border, font_size=7.4))

    av_rows_jm = [["Planet", "Jagrat", "Baladi", "Deeptadi"]]
    for ar in jm["avasthas"]:
        av_rows_jm.append([ar["planet"], ar["jagrat"], ar["baladi"], ar["deeptadi"]])
    av_tbl_jm = Table(av_rows_jm, colWidths=[18 * mm, 24 * mm, 24 * mm, 22 * mm])
    av_tbl_jm.setStyle(_table_style(primary, accent, border, font_size=7.0))

    jm_bot = Table(
        [[Paragraph("<b>Jaimini Karakas</b>", h_section), Paragraph("<b>Planetary Avasthas</b>", h_section)], [kar_tbl, av_tbl_jm]],
        colWidths=[90 * mm, 90 * mm],
    )
    jm_bot.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 2)]))
    story.extend([jm_bot, PageBreak()])

    # --- JAIMINI CHARA DASHA ---
    story.append(Paragraph("|| Jaimini Chara Dasha ||", h_page))
    story.append(Paragraph("Chara Mahadasha Summary", h_section))
    cd_sum_rows = [["Sign", "Duration", "Start Date", "End Date"]]
    for cd in jm["chara_dasha"]:
        yr_lbl = "Year" if cd["years"] == 1 else "Years"
        cd_sum_rows.append([cd["sign"], f"{cd['years']} {yr_lbl}", cd["start"], cd["end"]])
    cd_sum_tbl = Table(cd_sum_rows, colWidths=[45 * mm, 45 * mm, 45 * mm, 45 * mm])
    cd_sum_tbl.setStyle(_table_style(primary, accent, border, font_size=7.6))
    story.append(cd_sum_tbl)
    story.append(Spacer(1, 6))
    story.append(Paragraph("Chara Antardasha Periods", h_section))
    cd_cells = []
    for cd in jm["chara_dasha"]:
        c_rows = [[f"{cd['sign']} ({cd['years']} Yr)", "", ""]]
        for asgn, a_s, a_e in cd["antars"]:
            c_rows.append([asgn, a_s, a_e])
        ct = Table(c_rows, colWidths=[20 * mm, 18 * mm, 18 * mm])
        ct.setStyle(TableStyle([("SPAN", (0, 0), (2, 0)), ("BACKGROUND", (0, 0), (2, 0), colors.HexColor("#E7E5E4")), ("FONTNAME", (0, 0), (2, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 5.8), ("GRID", (0, 0), (-1, -1), 0.35, border), ("TOPPADDING", (0, 0), (-1, -1), 1.3), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.3)]))
        cd_cells.append(ct)
    for r_i in range(0, 12, 3):
        c_row_tbl = Table([cd_cells[r_i:r_i + 3]], colWidths=[60 * mm] * 3)
        c_row_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 2)]))
        story.append(KeepTogether([c_row_tbl]))
    story.append(PageBreak())

    # --- TRANSIT REPORT (GOCHAR PHAL) ---
    story.append(Paragraph(f"|| Transit Report (Gochar as of {calc_meta.calculated_at_utc.strftime('%d-%m-%Y')}) ||", h_page))
    for g_item in full_report["gochar"]:
        h_m = g_item["house_from_moon"]
        story.append(KeepTogether([
            Paragraph(f"{g_item['planet']} in {g_item['sign']} (House {h_m} from Natal Moon):", sub_head),
            Paragraph(GOCHAR_NOTE_BY_HOUSE.get(h_m, ""), body),
            Spacer(1, 3),
        ]))
    story.append(PageBreak())

    # --- LAL KITAB PREDICTIONS & CALCULATIONS ---
    story.append(Paragraph("|| Lal Kitab Analysis &amp; Remedies ||", h_page))
    for p in chart_data.planets:
        rems = LAL_KITAB_REMEDIES.get(p.name, [])
        rem_html = "<br/>".join(f"• {r}" for r in rems)
        story.append(KeepTogether([
            Paragraph(f"{p.name} in House {p.house} ({SIGN_NAMES[p.sign_num - 1]}):", sub_head),
            Paragraph(f"House theme: {HOUSE_THEME[p.house].capitalize()}. Focus areas: {PLANET_DIGNITY_NOTE[p.name]}.<br/><b>Remedial Guidelines:</b><br/>{rem_html}", small_body),
            Spacer(1, 3),
        ]))
    story.append(PageBreak())

    story.append(Paragraph("|| Lal Kitab Calculations ||", h_page))
    lk = full_report["lal_kitab"]
    lk_rows = [["Planet", "Sign", "House", "Sleeping", "Kismat Awakener", "Nature"]]
    for lp in lk["planets"]:
        lk_rows.append([lp["planet"], lp["sign"], str(lp["house"]), lp["sleeping"], lp["awakener"], lp["nature"]])
    lk_tbl = Table(lk_rows, colWidths=[22 * mm, 24 * mm, 14 * mm, 16 * mm, 24 * mm, 20 * mm])
    lk_tbl.setStyle(_table_style(primary, accent, border, font_size=7.0))
    lk_chart = chart_builder("Lal Kitab Chart", 1, chart_data.d1_houses, org_settings.primary_color, org_settings.accent_color, size=150.0)
    lk_top = Table([[lk_tbl, lk_chart]], colWidths=[122 * mm, 58 * mm])
    lk_top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (1, 0), (1, 0), "CENTER")]))
    story.append(lk_top)
    story.append(Spacer(1, 6))
    story.append(Paragraph("Lal Kitab Dasha Timeline", h_section))
    lk_d_rows = [["Planet", "Years", "Start Date", "End Date", "Planet", "Years", "Start Date", "End Date"]]
    ld_list = lk["dashas"]
    half = (len(ld_list) + 1) // 2
    for i in range(half):
        a = ld_list[i]
        b = ld_list[i + half] if (i + half) < len(ld_list) else {"lord": "", "years": "", "start": "", "end": ""}
        lk_d_rows.append([a["lord"], str(a["years"]), a["start"], a["end"], b["lord"], str(b["years"]), b["start"], b["end"]])
    lk_d_tbl = Table(lk_d_rows, colWidths=[20 * mm, 14 * mm, 28 * mm, 28 * mm] * 2)
    lk_d_tbl.setStyle(_table_style(primary, accent, border, font_size=6.8))
    story.append(lk_d_tbl)
    story.append(PageBreak())

    # --- PLANETARY CONSIDERATIONS (GRAHA VICHAR) ---
    story.append(Paragraph("|| Planetary Considerations in Your Kundli ||", h_page))
    for p in chart_data.planets:
        s_name = SIGN_NAMES[p.sign_num - 1]
        status_note = "Retrograde" if p.retrograde and p.name not in ("Rahu", "Ketu") else ("Combust" if p.is_combust else "Direct")
        story.append(KeepTogether([
            Paragraph(f"{p.name} Consideration:", sub_head),
            Paragraph(
                f"In your Kundli, <b>{p.name}</b> is positioned in <b>{s_name}</b> ({p.degree_dms}) in <b>House {p.house}</b>, "
                f"in Nakshatra <b>{p.nakshatra} (Pada {p.pada})</b> [{status_note}]. "
                f"It activates themes of {HOUSE_THEME[p.house]}, including {PLANET_DIGNITY_NOTE[p.name]}.",
                body,
            ),
            Spacer(1, 4),
        ]))
    story.append(PageBreak())

    # --- SHODASHVARGA (16 DIVISIONAL CHARTS) TABLES & CHARTS ---
    sv = full_report["shodashvarga"]
    story.append(Paragraph("|| Shodashvarga (16 Divisional) Tables ||", h_page))
    p_cols = ["Asc"] + [p.name[:2] for p in chart_data.planets]
    sv_s_rows = [["Sr.", "Division"] + p_cols]
    for r in sv["signs"]:
        sv_s_rows.append([str(r["num"]), r["name"], str(r["asc"])] + [str(r[p.name]) for p in chart_data.planets])
    sv_h_rows = [["Sr.", "Division"] + p_cols]
    for r in sv["houses"]:
        sv_h_rows.append([str(r["num"]), r["name"], str(r["asc"])] + [str(r[p.name]) for p in chart_data.planets])
    sv_col_w = [9 * mm, 36 * mm] + [13.5 * mm] * 10
    story.append(Paragraph("Shodashvarga Sign Table", h_section))
    sv_st = Table(sv_s_rows, colWidths=sv_col_w)
    sv_st.setStyle(_table_style(primary, accent, border, font_size=6.8))
    story.append(sv_st)
    story.append(Spacer(1, 8))
    story.append(Paragraph("Shodashvarga House Table", h_section))
    sv_ht = Table(sv_h_rows, colWidths=sv_col_w)
    sv_ht.setStyle(_table_style(primary, accent, border, font_size=6.8))
    story.append(sv_ht)
    story.append(PageBreak())

    # 16 Divisional Charts (6 per page, then 4 on last)
    for page_idx, start_c in enumerate((0, 6, 12)):
        story.append(Paragraph("|| Shodashvarga Divisional Charts ||", h_page))
        batch = sv["charts"][start_c:start_c + 6]
        for row_i in range(0, len(batch), 2):
            pair = batch[row_i:row_i + 2]
            c1 = chart_builder(pair[0]["title"], pair[0]["asc_sign_num"], pair[0]["houses"], org_settings.primary_color, org_settings.accent_color, size=185.0)
            c2 = chart_builder(pair[1]["title"], pair[1]["asc_sign_num"], pair[1]["houses"], org_settings.primary_color, org_settings.accent_color, size=185.0) if len(pair) > 1 else ""
            t_pair = Table([[c1, c2]], colWidths=[90 * mm, 90 * mm])
            t_pair.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
            story.append(KeepTogether([t_pair, Spacer(1, 6)]))
        story.append(PageBreak())

    # --- KP SYSTEM ---
    kp = full_report["kp"]
    story.append(Paragraph(f"|| KP System (KP Ayanamsha: {kp['ayanamsha']}) ||", h_page))
    kp_c_rows = [["House", "Degree", "Sign Lord", "Star Lord", "Sub Lord", "Sub-Sub Lord"]]
    for kc in kp["cusps"]:
        kp_c_rows.append([str(kc["house"]), kc["deg"], kc["sign_lord"], kc["star_lord"], kc["sub_lord"], kc["sub_sub_lord"]])
    kp_p_rows = [["Planet", "Degree", "Sign Lord", "Star Lord", "Sub Lord", "Sub-Sub Lord"]]
    for kpl in kp["planets"]:
        kp_p_rows.append([kpl["planet"], kpl["deg"], kpl["sign_lord"], kpl["star_lord"], kpl["sub_lord"], kpl["sub_sub_lord"]])
    story.append(Paragraph("KP House Cusps", h_section))
    kp_ct = Table(kp_c_rows, colWidths=[18 * mm, 28 * mm, 33 * mm, 33 * mm, 34 * mm, 34 * mm])
    kp_ct.setStyle(_table_style(primary, accent, border, font_size=7.4))
    story.append(kp_ct)
    story.append(Spacer(1, 6))
    story.append(Paragraph("KP Planetary Positions", h_section))
    kp_pt = Table(kp_p_rows, colWidths=[22 * mm, 26 * mm, 33 * mm, 33 * mm, 33 * mm, 33 * mm])
    kp_pt.setStyle(_table_style(primary, accent, border, font_size=7.4))
    story.append(kp_pt)
    story.append(PageBreak())

    # --- DETAILED VIMSHOTTARI MAHADASHA-ANTARDASHA ---
    story.append(Paragraph("|| Detailed Vimshottari Mahadasha &amp; Antardasha ||", h_page))
    det_vim_cells = []
    for blk in full_report["vim_full_blocks"]:
        d_rows = [[f"{blk['lord']} ({blk['start']} to {blk['end']})", ""]]
        for al, ad in blk["antars"]:
            d_rows.append([al, ad])
        dt_tbl = Table(d_rows, colWidths=[25 * mm, 31 * mm])
        dt_tbl.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#E7E5E4")), ("FONTNAME", (0, 0), (1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 7.0), ("GRID", (0, 0), (-1, -1), 0.4, border), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        det_vim_cells.append(dt_tbl)
    for r_i in range(0, 9, 3):
        dv_row = Table([det_vim_cells[r_i:r_i + 3]], colWidths=[60 * mm] * 3)
        dv_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 3)]))
        story.append(KeepTogether([dv_row, Spacer(1, 5)]))
    story.append(PageBreak())

    # --- MAITRI CHAKRA (FRIENDSHIP TABLES) ---
    mt = full_report["maitri"]
    seven = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    story.append(Paragraph("|| Friendship Chakra (Maitri Chakra) ||", h_page))
    for title_m, key_m in [("Natural Friendship (Naisargik Maitri)", "natural"), ("Temporary Friendship (Tatkalik Maitri)", "temporary"), ("Five-Fold Friendship (Panchadha Maitri)", "panchadha")]:
        m_rows = [[""] + seven]
        for p1 in seven:
            m_rows.append([p1] + [mt[key_m][p1][p2] for p2 in seven])
        m_tbl = Table(m_rows, colWidths=[22.5 * mm] * 8)
        m_tbl.setStyle(_table_style(primary, accent, border, font_size=7.4))
        story.append(KeepTogether([Paragraph(title_m, h_section), m_tbl, Spacer(1, 6)]))
    story.append(PageBreak())

    # --- SHADBALA & BHAVABALA TABLES ---
    sb = full_report["strength"]["shadbala"]
    bb = full_report["strength"]["bhavabala"]
    story.append(Paragraph("|| Shadbala &amp; Bhavabala Tables ||", h_page))
    sb_rows = [["Strength Component"] + seven]
    for metric, vals in sb.items():
        sb_rows.append([metric] + [str(vals[p]) for p in seven])
    sb_tbl = Table(sb_rows, colWidths=[47 * mm] + [19 * mm] * 7)
    sb_tbl.setStyle(_table_style(primary, accent, border, font_size=6.8))
    story.append(Paragraph("Shadbala Table", h_section))
    story.append(sb_tbl)
    story.append(Spacer(1, 6))
    bb_rows = [["House"] + [str(h) for h in range(1, 13)]]
    for metric, vals in bb.items():
        bb_rows.append([metric] + [str(v) for v in vals])
    bb_tbl = Table(bb_rows, colWidths=[36 * mm] + [12 * mm] * 12)
    bb_tbl.setStyle(_table_style(primary, accent, border, font_size=6.5))
    story.append(KeepTogether([Paragraph("Bhavabala Table", h_section), bb_tbl]))
    story.append(PageBreak())

    # --- WESTERN ASPECTS (PLANETARY, BHAVA MADHYA, KP CUSPS) ---
    wa = full_report["western_aspects"]
    p9 = [p.name for p in chart_data.planets]
    p9_short = [p[:2] for p in p9]
    story.append(Paragraph("|| Planetary Aspects (Western) ||", h_page))
    p2p_rows = [["Planet"] + p9_short]
    for p1 in p9:
        p2p_rows.append([p1[:4]] + [wa["p2p"][p1][p2] for p2 in p9])
    p2p_tbl = Table(p2p_rows, colWidths=[16 * mm] + [18.2 * mm] * 9)
    p2p_tbl.setStyle(_table_style(primary, accent, border, font_size=5.8))
    story.append(p2p_tbl)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Aspects on Bhava Madhya", h_section))
    bh_rows = [["Planet"] + [f"H{h}" for h in range(1, 13)]]
    for p1 in p9:
        bh_rows.append([p1[:4]] + [wa["bhava"][p1][h] for h in range(1, 13)])
    bh_tbl = Table(bh_rows, colWidths=[12 * mm] + [14 * mm] * 12)
    bh_tbl.setStyle(_table_style(primary, accent, border, font_size=5.2))
    story.append(bh_tbl)
    story.append(Spacer(1, 6))

    kp_a_rows = [["Planet"] + [f"C{h}" for h in range(1, 13)]]
    for p1 in p9:
        kp_a_rows.append([p1[:4]] + [wa["kp"][p1][h] for h in range(1, 13)])
    kp_a_tbl = Table(kp_a_rows, colWidths=[12 * mm] + [14 * mm] * 12)
    kp_a_tbl.setStyle(_table_style(primary, accent, border, font_size=5.2))
    story.append(KeepTogether([Paragraph("Aspects on KP Cusps", h_section), kp_a_tbl]))
    story.append(PageBreak())

    # --- ASHTAKAVARGA CHART & PRASTARASHTAKAVARGA ---
    story.append(Paragraph("|| Ashtakavarga Table &amp; Chart ||", h_page))
    story.append(av_sum_tbl)
    story.append(Spacer(1, 8))
    av_chart = _build_ashtakavarga_chart(full_report["ashtak"]["sarva"], chart_data.ascendant_sign_num, org_settings.primary_color, org_settings.accent_color, size=215.0)
    av_wrap = Table([[av_chart]], colWidths=[180 * mm])
    av_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(av_wrap)
    story.append(PageBreak())

    story.append(Paragraph("|| Prastarashtakavarga Tables ||", h_page))
    pr_cells = []
    contribs = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Ascendant"]
    for t_planet in seven:
        mat = full_report["ashtak"]["prastara"][t_planet]
        p_t_rows = [[t_planet] + SIGN_SHORT + ["Tot"]]
        for c_name in contribs:
            row_vals = mat[c_name]
            p_t_rows.append([c_name[:3]] + [str(v) for v in row_vals] + [str(sum(row_vals))])
        tot_row = full_report["ashtak"]["bhinna"][t_planet]
        p_t_rows.append(["Tot"] + [str(v) for v in tot_row] + [str(sum(tot_row))])
        pt_mini = Table(p_t_rows, colWidths=[9 * mm] + [5.8 * mm] * 12 + [7.5 * mm])
        pt_mini.setStyle(_table_style(primary, accent, border, font_size=5.6))
        pr_cells.append(pt_mini)

    for r_i in range(0, len(pr_cells), 2):
        p_a = pr_cells[r_i]
        p_b = pr_cells[r_i + 1] if (r_i + 1) < len(pr_cells) else Paragraph(
            f"<b>Disclaimer ({org_settings.organization_name}):</b><br/>"
            "Calculations are generated deterministically from the selected ephemeris and Vedic conventions. "
            "Astrological interpretations are traditional references and do not substitute for licensed medical, "
            "legal, or financial advice.",
            small_body,
        )
        pr_row = Table([[p_a, p_b]], colWidths=[90 * mm, 90 * mm])
        pr_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 3)]))
        story.append(KeepTogether([pr_row, Spacer(1, 5)]))

    # Calculation provenance footer block
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"<b>Calculation Provenance:</b> {calc_meta.source} (v{calc_meta.version}) • "
        f"Ayanamsha: {org_settings.calculation_conventions.ayanamsha} ({calc_meta.ayanamsha_value_deg:.4f}°) • "
        f"Generated: {calc_meta.calculated_at_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        small_body,
    ))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedCanvas(
            *args, org_settings=org_settings, person_name=person_name, logo_bytes=logo_bytes, has_cover=True, **kwargs
        ),
    )
    return buf.getvalue()
