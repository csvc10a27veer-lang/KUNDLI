"""ReportLab A4 PDF generator for branded Vedic Kundli reports."""

from datetime import date
from io import BytesIO
from pathlib import Path
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.kundli import BirthLocationInput, CalculationMetadata, ChartData
from app.models.settings import OrganizationSettings

SIGN_SHORT = ["Ar", "Ta", "Ge", "Ca", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]
_DEFAULT_LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "vjsp-logo.png"
_DEFAULT_LOGO_BYTES: bytes | None = _DEFAULT_LOGO_PATH.read_bytes() if _DEFAULT_LOGO_PATH.exists() else None


class NumberedCanvas(canvas.Canvas):
    """Canvas that draws consistent header, footer, and 'Page X of Y' numbering."""

    def __init__(self, *args, org_settings: OrganizationSettings, logo_bytes: bytes | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._org_settings = org_settings
        self._logo_bytes = logo_bytes if logo_bytes else _DEFAULT_LOGO_BYTES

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

        # Subtle outer A4 border frame
        self.saveState()
        self.setStrokeColor(secondary)
        self.setLineWidth(0.75)
        self.rect(11 * mm, 11 * mm, width - 22 * mm, height - 22 * mm)

        # Header block
        top_y = height - 16 * mm
        text_x = 16 * mm
        if self._logo_bytes:
            try:
                img = ImageReader(BytesIO(self._logo_bytes))
                self.drawImage(
                    img,
                    15 * mm,
                    top_y - 12 * mm,
                    width=13 * mm,
                    height=13 * mm,
                    preserveAspectRatio=True,
                    mask="auto",
                )
                text_x = 30.5 * mm
            except Exception:
                pass

        sub_parts = [p for p in [self._org_settings.tagline, self._org_settings.address] if p]
        title_y = top_y - 4.5 * mm if sub_parts else top_y - 7.1 * mm

        self.setFillColor(primary)
        self.setFont("Helvetica-Bold", 13)
        self.drawString(text_x, title_y, self._org_settings.organization_name)

        if sub_parts:
            self.setFillColor(muted)
            self.setFont("Helvetica", 8)
            self.drawString(text_x, top_y - 9.5 * mm, " | ".join(sub_parts)[:95])

        contact_parts = [p for p in [self._org_settings.phone, self._org_settings.email, self._org_settings.website] if p]
        if contact_parts:
            self.setFillColor(muted)
            self.setFont("Helvetica", 7.5)
            self.drawRightString(width - 16 * mm, title_y, " • ".join(contact_parts)[:70])

        self.setStrokeColor(primary)
        self.setLineWidth(1.0)
        self.line(15 * mm, top_y - 14 * mm, width - 15 * mm, top_y - 14 * mm)

        # Footer block
        foot_y = 14.5 * mm
        self.setStrokeColor(colors.HexColor("#D6D3D1"))
        self.setLineWidth(0.5)
        self.line(15 * mm, foot_y + 4 * mm, width - 15 * mm, foot_y + 4 * mm)

        self.setFillColor(muted)
        self.setFont("Helvetica", 7.5)
        status_label = (
            "Reviewer Confirmed Conventions"
            if self._org_settings.calculation_conventions.reviewer_confirmed
            else "Provisional Conventions (Pending Reviewer Confirmation)"
        )
        self.drawString(16 * mm, foot_y, f"{self._org_settings.organization_name} — {status_label}")
        self.drawRightString(width - 16 * mm, foot_y, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


def _build_north_indian_chart(
    title: str,
    asc_sign_num: int,
    houses: dict[int, list[str]],
    primary_hex: str,
    accent_hex: str,
    size: float = 215.0,
) -> Drawing:
    """Draw a North Indian diamond Kundli chart using vector lines and centered house labels."""
    d = Drawing(size, size + 18)
    stroke = colors.HexColor(primary_hex)
    fill = colors.HexColor(accent_hex)

    # Title above chart
    d.add(String(size / 2, size + 5, title, fontName="Helvetica-Bold", fontSize=9.5, textAnchor="middle", fillColor=stroke))

    # Outer square
    d.add(Rect(0, 0, size, size, fillColor=fill, strokeColor=stroke, strokeWidth=1.2))
    # Diagonals
    d.add(Line(0, 0, size, size, strokeColor=stroke, strokeWidth=0.85))
    d.add(Line(0, size, size, 0, strokeColor=stroke, strokeWidth=0.85))
    # Inner diamond connecting edge midpoints
    mid = size / 2.0
    d.add(Line(mid, size, size, mid, strokeColor=stroke, strokeWidth=0.85))
    d.add(Line(size, mid, mid, 0, strokeColor=stroke, strokeWidth=0.85))
    d.add(Line(mid, 0, 0, mid, strokeColor=stroke, strokeWidth=0.85))
    d.add(Line(0, mid, mid, size, strokeColor=stroke, strokeWidth=0.85))

    # House centers in standard North Indian layout (1=top diamond, counter-clockwise)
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

    for house_num in range(1, 13):
        cx, cy = centers[house_num]
        rashi_num = ((asc_sign_num - 1 + (house_num - 1)) % 12) + 1
        d.add(
            String(
                cx,
                cy + 7,
                f"{rashi_num}",
                fontName="Helvetica-Bold",
                fontSize=7.5,
                textAnchor="middle",
                fillColor=colors.HexColor("#78716C"),
            )
        )
        occupants = houses.get(house_num, [])
        if occupants:
            line1 = " ".join(occupants[:3])
            line2 = " ".join(occupants[3:6])
            d.add(
                String(
                    cx,
                    cy - 3,
                    line1,
                    fontName="Helvetica-Bold",
                    fontSize=7.5,
                    textAnchor="middle",
                    fillColor=colors.HexColor("#1C1917"),
                )
            )
            if line2:
                d.add(
                    String(
                        cx,
                        cy - 12,
                        line2,
                        fontName="Helvetica-Bold",
                        fontSize=7.5,
                        textAnchor="middle",
                        fillColor=colors.HexColor("#1C1917"),
                    )
                )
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
    d = Drawing(size, size + 18)
    stroke = colors.HexColor(primary_hex)
    fill = colors.HexColor(accent_hex)
    d.add(String(size / 2, size + 5, title, fontName="Helvetica-Bold", fontSize=9.5, textAnchor="middle", fillColor=stroke))

    cell = size / 4.0
    d.add(Rect(0, 0, size, size, fillColor=fill, strokeColor=stroke, strokeWidth=1.2))
    # Grid lines around center 2x2 box
    for i in range(1, 4):
        pos = i * cell
        d.add(Line(pos, 0, pos, size, strokeColor=stroke, strokeWidth=0.75))
        d.add(Line(0, pos, size, pos, strokeColor=stroke, strokeWidth=0.75))
    # Clear center 2x2 area
    d.add(Rect(cell, cell, 2 * cell, 2 * cell, fillColor=colors.white, strokeColor=stroke, strokeWidth=0.9))

    # Sign positions (row 0=bottom, col 0=left in ReportLab coordinates)
    sign_cells = {
        12: (0, 3), 1: (1, 3), 2: (2, 3), 3: (3, 3),
        11: (0, 2),                       4: (3, 2),
        10: (0, 1),                       5: (3, 1),
        9:  (0, 0), 8: (1, 0), 7: (2, 0), 6: (3, 0),
    }

    # Map houses back to sign numbers
    sign_occupants: dict[int, list[str]] = {s: [] for s in range(1, 13)}
    for house_num, labels in houses.items():
        s_num = ((asc_sign_num - 1 + (house_num - 1)) % 12) + 1
        sign_occupants[s_num].extend(labels)

    for s_num, (col, row) in sign_cells.items():
        x0 = col * cell
        y0 = row * cell
        label = f"{SIGN_SHORT[s_num - 1]}{' (Lg)' if s_num == asc_sign_num else ''}"
        d.add(String(x0 + 4, y0 + cell - 10, label, fontName="Helvetica-Bold", fontSize=6.8, fillColor=colors.HexColor("#78716C")))
        occ = sign_occupants[s_num]
        if occ:
            d.add(String(x0 + cell / 2, y0 + cell / 2 - 2, " ".join(occ[:3]), fontName="Helvetica-Bold", fontSize=7, textAnchor="middle"))
            if len(occ) > 3:
                d.add(String(x0 + cell / 2, y0 + cell / 2 - 11, " ".join(occ[3:6]), fontName="Helvetica-Bold", fontSize=7, textAnchor="middle"))
    return d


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
) -> bytes:
    """Render an A4 branded Vedic Kundli PDF and return raw bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=33 * mm,
        bottomMargin=21 * mm,
        title=f"Kundli - {person_name}",
        author=org_settings.organization_name,
    )

    styles = getSampleStyleSheet()
    primary = colors.HexColor(org_settings.primary_color)
    accent = colors.HexColor(org_settings.accent_color)
    border = colors.HexColor("#D6D3D1")

    h_section = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=primary,
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#1C1917"),
    )
    warn_style = ParagraphStyle(
        "Warning",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#9A3412"),
    )

    story: list = []
    sections = set(org_settings.calculation_conventions.report_sections)

    if calc_meta.time_reliability_warning:
        warn_tbl = Table([[Paragraph(f"Notice: {calc_meta.time_reliability_warning}", warn_style)]], colWidths=[178 * mm])
        warn_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#D97706")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(warn_tbl)
        story.append(Spacer(1, 5))

    if "birth_details" in sections:
        story.append(Paragraph("Birth & Chart Particulars", h_section))
        time_display = (
            f"{birth_time} ({birth_time_status})"
            if birth_time
            else "Unknown (Noon reference 12:00:00 used)"
        )
        name_display = f"{person_name} ({gender.title()})" if gender else person_name
        details_rows = [
            ["Full Name", name_display, "Reference No.", reference_number or "—"],
            ["Date of Birth", birth_date.strftime("%d %b %Y (%Y-%m-%d)"), "Local Time", time_display],
            ["Birth Place", f"{location.city}, {location.state}, {location.country}".replace(", , ", ", "), "Time Zone", f"{location.timezone} ({calc_meta.utc_offset})"],
            ["Coordinates", f"{location.latitude:.4f}°, {location.longitude:.4f}°", "UTC Time", calc_meta.utc_datetime_iso],
            ["Ascendant (Lagna)", f"{chart_data.ascendant_sign} ({chart_data.ascendant_degree_dms})", "Moon Sign (Rashi)", chart_data.moon_sign],
            ["Janma Nakshatra", f"{chart_data.moon_nakshatra} (Pada {chart_data.moon_pada})", "Ayanamsha", f"{org_settings.calculation_conventions.ayanamsha.title()} ({calc_meta.ayanamsha_value_deg:.4f}°)"],
        ]
        tbl = Table(details_rows, colWidths=[33 * mm, 56 * mm, 33 * mm, 56 * mm])
        tbl.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                    ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                    ("FONTNAME", (3, 0), (3, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BACKGROUND", (0, 0), (0, -1), accent),
                    ("BACKGROUND", (2, 0), (2, -1), accent),
                    ("GRID", (0, 0), (-1, -1), 0.5, border),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 8))

    # Charts side-by-side (D1 and D9)
    chart_builder = (
        _build_north_indian_chart
        if org_settings.calculation_conventions.chart_style == "north_indian"
        else _build_south_indian_chart
    )
    drawings = []
    if "lagna_chart" in sections:
        drawings.append(
            chart_builder(
                "Lagna Chart (D1)",
                chart_data.ascendant_sign_num,
                chart_data.d1_houses,
                org_settings.primary_color,
                org_settings.accent_color,
                size=210.0,
            )
        )
    if "navamsa_chart" in sections and "D9" in org_settings.calculation_conventions.divisional_charts:
        drawings.append(
            chart_builder(
                "Navamsa Chart (D9)",
                chart_data.d9_ascendant_sign_num,
                chart_data.d9_houses,
                org_settings.primary_color,
                org_settings.accent_color,
                size=210.0,
            )
        )
    if drawings:
        chart_row = [drawings] if len(drawings) == 2 else [[drawings[0]]]
        col_widths = [89 * mm, 89 * mm] if len(drawings) == 2 else [178 * mm]
        charts_tbl = Table(chart_row, colWidths=col_widths)
        charts_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(KeepTogether([Paragraph("Vedic Horoscope Charts", h_section), charts_tbl, Spacer(1, 8)]))

    if "planetary_positions" in sections:
        planet_rows = [["Body", "Sign (Rashi)", "Degree", "Nakshatra", "Pada", "House", "Status"]]
        planet_rows.append(
            [
                "Ascendant",
                chart_data.ascendant_sign,
                chart_data.ascendant_degree_dms,
                chart_data.ascendant_nakshatra,
                str(chart_data.ascendant_pada),
                "1",
                "—" if birth_time_status != "unknown" else "Unreliable",
            ]
        )
        for p in chart_data.planets:
            flags = []
            if p.retrograde and p.name not in ("Rahu", "Ketu"):
                flags.append("Retrograde")
            elif p.name in ("Rahu", "Ketu"):
                flags.append("Always Retro")
            if p.is_combust:
                flags.append("Combust")
            planet_rows.append(
                [
                    p.name,
                    p.sign,
                    p.degree_dms,
                    p.nakshatra,
                    str(p.pada),
                    str(p.house),
                    ", ".join(flags) if flags else "Direct",
                ]
            )
        p_tbl = Table(planet_rows, colWidths=[24 * mm, 38 * mm, 24 * mm, 34 * mm, 12 * mm, 14 * mm, 32 * mm], repeatRows=1)
        p_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), primary),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, accent]),
                    ("GRID", (0, 0), (-1, -1), 0.45, border),
                    ("ALIGN", (4, 0), (5, -1), "CENTER"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        story.append(KeepTogether([Paragraph("Sidereal Planetary Positions", h_section), p_tbl, Spacer(1, 8)]))

    if "vimshottari_dasha" in sections:
        dasha_rows = [["Mahadasha Lord", "Start Date", "End Date", "Duration (Years)"]]
        for d_item in chart_data.vimshottari_dasha:
            dasha_rows.append([d_item.lord, d_item.start_date, d_item.end_date, f"{d_item.duration_years:.2f}"])
        d_tbl = Table(dasha_rows, colWidths=[45 * mm, 45 * mm, 45 * mm, 43 * mm], repeatRows=1)
        d_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), primary),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, accent]),
                    ("GRID", (0, 0), (-1, -1), 0.45, border),
                    ("ALIGN", (3, 1), (3, -1), "RIGHT"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        story.append(
            KeepTogether(
                [
                    Paragraph("Vimshottari Mahadasha Periods", h_section),
                    Paragraph(chart_data.dasha_balance_note, body_style),
                    Spacer(1, 3),
                    d_tbl,
                    Spacer(1, 8),
                ]
            )
        )

    if "notes" in sections:
        meta_lines = [
            f"<b>Calculation Source:</b> {calc_meta.source} (Engine v{calc_meta.version})",
            (
                f"<b>Conventions:</b> Sidereal ({org_settings.calculation_conventions.ayanamsha}), "
                f"Houses: {org_settings.calculation_conventions.house_system}, "
                f"Node: {org_settings.calculation_conventions.lunar_node}, "
                f"Dasha Year: {org_settings.calculation_conventions.dasha_year_days} days"
            ),
            f"<b>Generated At (UTC):</b> {calc_meta.calculated_at_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        ]
        if notes:
            meta_lines.insert(0, f"<b>Notes:</b> {notes}")
        story.append(KeepTogether([Paragraph("Calculation Provenance & Notes", h_section), Paragraph("<br/>".join(meta_lines), body_style)]))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedCanvas(
            *args, org_settings=org_settings, logo_bytes=logo_bytes, **kwargs
        ),
    )
    return buf.getvalue()
