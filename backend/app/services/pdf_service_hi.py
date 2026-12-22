"""ReportLab + HarfBuzz (Pillow/libraqm) A4 PDF generator for Indic Vedic Kundli reports."""

from datetime import date
from io import BytesIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Image as RLImage, KeepTogether, PageBreak, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.kundli import BirthLocationInput, CalculationMetadata, ChartData
from app.models.settings import OrganizationSettings
from app.services.hindi_renderer import (
    HindiDiamondChart,
    HindiParagraph,
    HindiTable,
    draw_hindi_chrome,
    reset_active_indic_language,
    set_active_indic_language,
)
from app.services.report_texts_locales import IndicLocaleBundle, get_locale_bundle
from app.services.vedic_tables import SIGN_NAMES


class HindiNumberedCanvas(canvas.Canvas):
    """Canvas rendering Indic cover border and running header/footer."""

    def __init__(
        self,
        *args,
        org_settings: OrganizationSettings,
        person_name: str,
        logo_bytes: bytes | None = None,
        has_cover: bool = True,
        page_fmt: str = "पृष्ठ {page} / {total}",
        footer_rule: str = "समीक्षक द्वारा अनुमोदित नियम",
        language: str = "hi",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._org_settings = org_settings
        self._person_name = person_name
        self._logo_bytes = logo_bytes
        self._has_cover = has_cover
        self._page_fmt = page_fmt
        self._footer_rule = footer_rule
        self._language = language

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            draw_hindi_chrome(
                self,
                self._pageNumber,
                num_pages,
                self._org_settings,
                self._person_name,
                self._logo_bytes,
                self._has_cover,
                page_fmt=self._page_fmt,
                footer_rule=self._footer_rule,
                language=self._language,
            )
            super().showPage()
        super().save()


def _hi_heading_page(text: str, primary_hex: str) -> HindiParagraph:
    return HindiParagraph(text, font_size=14.0, bold=True, color_hex=primary_hex, align="center", space_after=6.0)


def _hi_heading_sec(text: str, primary_hex: str) -> HindiParagraph:
    return HindiParagraph(text, font_size=10.5, bold=True, color_hex=primary_hex, align="left", space_before=3.0, space_after=3.0)


def _hi_sub(text: str, primary_hex: str) -> HindiParagraph:
    return HindiParagraph(text, font_size=9.5, bold=True, color_hex=primary_hex, align="left", space_before=3.0, space_after=1.5)


def _hi_body(text: str) -> HindiParagraph:
    return HindiParagraph(text, font_size=8.8, bold=False, color_hex="#1C1917", align="left", line_mult=1.42, space_after=3.0)


def _hi_small(text: str, width_pt: float = 180 * mm) -> HindiParagraph:
    return HindiParagraph(text, font_size=7.9, bold=False, color_hex="#44403C", align="left", line_mult=1.36, space_after=2.5, width_pt=width_pt)


def generate_kundli_pdf_hindi(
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
    language: str = "hi",
) -> bytes:
    """Render the complete Vedic Jyotish Sansthan Prayagraj Kundli PDF in any supported Indic language."""
    lang_token = set_active_indic_language(language)
    try:
        return _generate_kundli_pdf_hindi_impl(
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
    finally:
        reset_active_indic_language(lang_token)


def _generate_kundli_pdf_hindi_impl(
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
    language: str = "hi",
) -> bytes:
    b: IndicLocaleBundle = get_locale_bundle(language)
    ui = b.ui
    if not logo_bytes:
        default_logo = Path(__file__).resolve().parent.parent / "assets" / "vjsp-logo.png"
        if default_logo.exists():
            logo_bytes = default_logo.read_bytes()
    if getattr(org_settings, "logo_shape", "circle") == "square" and logo_bytes:
        from app.services.pdf_service import _fit_logo_to_shape

        logo_bytes = _fit_logo_to_shape(logo_bytes, "square")

    primary_hex = org_settings.primary_color
    accent_hex = org_settings.accent_color
    border_hex = "#D6D3D1"

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=17 * mm,
        bottomMargin=15 * mm,
        title=f"{person_name} - {ui['lagna_chart']} ({org_settings.organization_name})",
        author=org_settings.organization_name,
    )

    story: list = []
    time_display = (
        f"{b.format_12h(birth_time)} ({b.t(birth_time_status)})"
        if birth_time
        else f"{b.t('unknown')} ({b.lbl('मध्याह्न 12:00 संदर्भ समय')})"
    )
    place_short = f"{location.city}, {location.state}, {location.country}".replace(", , ", ", ")
    d1_hi = b.house_map(chart_data.d1_houses)
    d9_hi = b.house_map(chart_data.d9_houses)

    # Compact fallback when called without full_report
    if full_report is None:
        if calc_meta.time_reliability_warning:
            story.append(
                HindiParagraph(
                    f"{b.t('unknown')}: {calc_meta.time_reliability_warning}",
                    font_size=8.4,
                    color_hex="#92400E",
                    bg_hex="#FEF3C7",
                    space_after=6.0,
                )
            )
        story.append(_hi_heading_sec(ui["cover_subtitle"], primary_hex))
        det_rows = [
            [ui["native_name"], f"{person_name}" + (f" ({b.t(gender)})" if gender else ""), b.lbl("संदर्भ संख्या"), reference_number or "—"],
            [ui["birth_date"], birth_date.strftime("%d-%m-%Y"), ui["birth_time"], time_display],
            [ui["birth_place"], place_short, ui["timezone"], f"{location.timezone} ({calc_meta.utc_offset})"],
            [f"{ui['lat']} / {ui['lon']}", f"{location.latitude:.4f}°, {location.longitude:.4f}°", "UTC", calc_meta.utc_datetime_iso],
            [ui["lagna"], f"{b.t(chart_data.ascendant_sign)} ({chart_data.ascendant_degree_dms})", ui["moon_rashi"], b.t(chart_data.moon_sign)],
            [ui["nakshatra"], f"{b.t(chart_data.moon_nakshatra)} ({ui['col_pada']} {chart_data.moon_pada})", b.lbl("अयनांश"), f"{b.t(org_settings.calculation_conventions.ayanamsha.title())} ({calc_meta.ayanamsha_value_deg:.4f}°)"],
        ]
        story.append(HindiTable(det_rows, [33 * mm, 57 * mm, 33 * mm, 57 * mm], primary_hex, accent_hex, border_hex, font_size=7.6, header_rows=0, header_cols={0, 2}))
        story.append(Spacer(1, 6))
        c1 = HindiDiamondChart(ui["lagna_chart"], chart_data.ascendant_sign_num, d1_hi, primary_hex, accent_hex, size_pt=195.0)
        c2 = HindiDiamondChart(ui["navamsa_chart"], chart_data.d9_ascendant_sign_num, d9_hi, primary_hex, accent_hex, size_pt=195.0)
        ct = Table([[c1, c2]], colWidths=[90 * mm, 90 * mm])
        ct.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        story.append(ct)
        doc.build(story, canvasmaker=lambda *a, **kw: HindiNumberedCanvas(*a, org_settings=org_settings, person_name=person_name, logo_bytes=logo_bytes, has_cover=False, page_fmt=ui["page_fmt"], footer_rule=ui["footer_rule"], language=language, **kw))
        return buf.getvalue()

    av = full_report["avakahada"]
    pers = full_report["personal"]
    fav = full_report["favourable"]
    gh = full_report["ghatak"]

    # ==================================================================
    # PAGE 1: COVER PAGE
    # ==================================================================
    story.append(Spacer(1, 16 * mm))
    if logo_bytes:
        try:
            logo_img = RLImage(BytesIO(logo_bytes), width=42 * mm, height=42 * mm)
            logo_tbl = Table([[logo_img]], colWidths=[180 * mm])
            logo_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
            story.append(logo_tbl)
            story.append(Spacer(1, 8 * mm))
        except Exception:
            pass

    org_name_clean = org_settings.organization_name.strip()
    org_name_hi_clean = getattr(org_settings, "organization_name_hi", "").strip()
    if org_name_clean.lower() == "vedic jyotish sansthan prayagraj":
        org_title_loc = b.org_title
    elif language in ("hi", "mr", "sa") and org_name_hi_clean:
        org_title_loc = org_name_hi_clean
    else:
        org_title_loc = org_name_clean
    story.append(HindiParagraph(org_title_loc, font_size=21.0, bold=True, color_hex=primary_hex, align="center", space_after=4.0))
    if org_settings.tagline or org_settings.address:
        sub_line = " • ".join(p for p in [org_settings.tagline, org_settings.address] if p)
        story.append(HindiParagraph(sub_line, font_size=11.0, bold=True, color_hex="#1D4ED8", align="center", space_after=4.0))
    if org_settings.phone:
        story.append(HindiParagraph(org_settings.phone, font_size=14.5, bold=True, color_hex="#DC2626", align="center", space_after=8.0))
    elif org_settings.email or org_settings.website:
        story.append(HindiParagraph(" • ".join(p for p in [org_settings.email, org_settings.website] if p), font_size=10.5, bold=True, color_hex="#1D4ED8", align="center", space_after=8.0))

    story.append(Spacer(1, 10 * mm))
    cover_box = Table(
        [
            [HindiParagraph(ui["cover_subtitle"], font_size=12.5, bold=True, color_hex=primary_hex, align="center", bg_hex=accent_hex, width_pt=154 * mm)],
            [HindiParagraph(f"{ui['native_name']}: {person_name}" + (f" ({b.t(gender)})" if gender else ""), font_size=11.0, bold=True, align="center", bg_hex=accent_hex, width_pt=154 * mm)],
            [HindiParagraph(f"{ui['birth_dt']}: {birth_date.strftime('%d-%m-%Y')} • {time_display}", font_size=9.8, align="center", bg_hex=accent_hex, width_pt=154 * mm)],
            [HindiParagraph(f"{ui['birth_place']}: {place_short} ({pers['lat_dms']}, {pers['lon_dms']})", font_size=9.5, align="center", bg_hex=accent_hex, width_pt=154 * mm)],
            [HindiParagraph(f"{ui['lagna']}: {b.t(av['lagna'])} • {ui['moon_rashi']}: {b.t(av['rashi'])} • {ui['nakshatra']}: {b.t(av['nakshatra_pada'])}", font_size=9.3, bold=True, align="center", bg_hex=accent_hex, width_pt=154 * mm)],
        ],
        colWidths=[160 * mm],
    )
    cover_box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(accent_hex)), ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor(primary_hex)), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    cover_wrap = Table([[cover_box]], colWidths=[180 * mm])
    cover_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(cover_wrap)
    story.append(PageBreak())

    # ==================================================================
    # PAGE 2: AVAKAHADA, PERSONAL, FAVOURABLE, GHATAK
    # ==================================================================
    av_rows = [
        [b.lbl("पाया (नक्षत्र)"), b.t(av["paya"])],
        [b.lbl("वर्ण"), b.t(av["varna"])],
        [b.lbl("योनि"), b.t(av["yoni"])],
        [b.lbl("गण"), b.t(av["gana"])],
        [b.lbl("वश्य"), b.t(av["vashya"])],
        [b.lbl("नाड़ी"), b.t(av["nadi"])],
        [b.lbl("दशा शेष"), b.t(av["dasha_balance"])],
        [ui["lagna"], b.t(av["lagna"])],
        [b.lbl("लग्नेश"), b.t(av["lagna_lord"])],
        [ui["moon_rashi"], b.t(av["rashi"])],
        [b.lbl("राशि स्वामी"), b.t(av["rashi_lord"])],
        [f"{ui['nakshatra']} - {ui['col_pada']}", b.t(av["nakshatra_pada"])],
        [b.lbl("नक्षत्र स्वामी"), b.t(av["nakshatra_lord"])],
        [b.lbl("जूलियन दिवस"), str(av["julian_day"])],
        [b.lbl("सूर्य राशि (भारतीय)"), b.t(av["sun_sign_indian"])],
        [b.lbl("सूर्य राशि (पाश्चात्य)"), b.t(av["sun_sign_western"])],
        [b.lbl("अयनांश अंश"), av["ayanamsha"]],
        [b.lbl("अयनांश पद्धति"), b.t(av["ayanamsha_name"])],
        [b.lbl("क्रांति वृत्त झुकाव"), av["obliquity"]],
        [b.lbl("साम्प्रत (नक्षत्र) समय"), av["sidereal_time"]],
    ]
    pers_rows = [
        [ui["gender"], b.t(gender or "—")],
        [ui["birth_date"], birth_date.strftime("%d : %m : %Y")],
        [ui["birth_time"], time_display],
        [ui["weekday"], b.t(pers["weekday"])],
        [b.lbl("इष्टकाल"), pers["ishtakala"]],
        [ui["birth_place"], place_short],
        [ui["timezone"], f"{location.timezone} ({pers['tz_hours']})"],
        [ui["lat"], pers["lat_dms"]],
        [ui["lon"], pers["lon_dms"]],
        [b.lbl("स्थानीय समय शोधन"), pers["lmt_corr"]],
        [b.lbl("युद्ध समय शोधन"), pers["war_corr"]],
        [b.lbl("स्थानीय मध्य समय"), pers["lmt_time"]],
        [b.lbl("यूटीसी / जीएमटी समय"), pers["gmt_time"]],
        [ui["tithi"], b.t(pers["tithi"])],
        [b.lbl("हिन्दू वार"), b.t(pers["hindu_day"])],
        [ui["paksha"], b.t(pers["paksha"])],
        [ui["yoga"], b.t(pers["yoga"])],
        [ui["karana"], b.t(pers["karana"])],
        [ui["sunrise"], pers["sunrise"]],
        [ui["sunset"], pers["sunset"]],
        [b.lbl("दिनमान"), pers["day_duration"]],
    ]
    fav_rows = [
        [b.lbl("भाग्यांक"), str(pers["bhagyank"])],
        [b.lbl("शुभ अंक"), fav["lucky_nums"]],
        [b.lbl("अशुभ अंक"), fav["unlucky_nums"]],
        [b.lbl("शुभ वर्ष"), "18, 27, 36, 45, 54"],
        [b.lbl("शुभ दिन"), b.t(fav["days"])],
        [b.lbl("शुभ ग्रह"), b.t(fav["planets"])],
        [b.lbl("मित्र राशियाँ"), b.t(fav["friends"])],
        [b.lbl("शुभ लग्न"), b.t(fav["lagnas"])],
        [b.lbl("शुभ धातु"), b.t(fav["metal"])],
        [b.lbl("शुभ रत्न"), b.t(fav["gem"])],
    ]
    gh_rows = [
        [b.lbl("घातक वार"), b.t(gh["day"])],
        [b.lbl("घातक करण"), b.t(gh["karana"])],
        [b.lbl("घातक लग्न"), b.t(gh["lagna"])],
        [b.lbl("घातक मास"), b.t(gh["month"])],
        [b.lbl("घातक नक्षत्र"), b.t(gh["nakshatra"])],
        [b.lbl("घातक प्रहर"), str(gh["prahar"])],
        [b.lbl("घातक राशि"), b.t(gh["rashi"])],
        [b.lbl("घातक तिथि"), str(gh["tithi"])],
        [b.lbl("घातक योग"), b.t(gh["yoga"])],
        [b.lbl("घातक ग्रह"), b.t(gh["planet"])],
    ]

    t_av = HindiTable(av_rows, [36 * mm, 51 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=1.9, header_rows=0, bold_col0=True)
    t_pers = HindiTable(pers_rows, [36 * mm, 51 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=1.8, header_rows=0, bold_col0=True)
    t_fav = HindiTable(fav_rows, [32 * mm, 55 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=1.9, header_rows=0, bold_col0=True)
    t_gh = HindiTable(gh_rows, [32 * mm, 55 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=1.9, header_rows=0, bold_col0=True)

    p2_top = Table([[_hi_heading_sec(ui["sec_avakahada"], primary_hex), _hi_heading_sec(ui["sec_personal"], primary_hex)], [t_av, t_pers]], colWidths=[90 * mm, 90 * mm])
    p2_top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))
    p2_bot = Table([[_hi_heading_sec(ui["sec_fav"], primary_hex), _hi_heading_sec(ui["sec_ghatak"], primary_hex)], [t_fav, t_gh]], colWidths=[90 * mm, 90 * mm])
    p2_bot.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))
    story.extend([p2_top, Spacer(1, 3), p2_bot, PageBreak()])

    # ==================================================================
    # PAGE 3: TRADITIONAL PARAMPARIK + LAGNA & NAVAMSHA CHARTS
    # ==================================================================
    story.append(_hi_heading_page(ui["page_paramparik"], primary_hex))
    sum_rows = [
        [ui["native_name"], person_name, b.lbl("जूलियन दिन"), str(av["julian_day"]), b.lbl("लग्नेश"), b.t(av["lagna_lord"]), b.lbl("दशा शेष"), b.t(av["dasha_balance"])],
        [ui["gender"], b.t(gender or "—"), b.lbl("अयनांश"), b.t(av["ayanamsha_name"]), ui["lagna"], b.t(av["lagna"]), ui["karana"], b.t(pers["karana"])],
        [ui["birth_date"], birth_date.strftime("%d.%m.%Y"), b.lbl("अयनांश अंश"), av["ayanamsha"], ui["yoga"], b.t(pers["yoga"]), b.lbl("नक्षत्रेश"), b.t(av["nakshatra_lord"])],
        [ui["weekday"], b.t(pers["weekday"]), ui["birth_place"], location.city, ui["tithi"], b.t(pers["tithi"]), ui["nakshatra"], b.t(av["nakshatra_pada"])],
        [ui["birth_time"], b.format_12h(birth_time) if birth_time else b.lbl("मध्याह्न"), f"{ui['lon']}/{ui['lat']}", f"{pers['lon_dms']} / {pers['lat_dms']}", ui["sunset"], pers["sunset"], b.lbl("राशीश"), b.t(av["rashi_lord"])],
        [b.lbl("नक्षत्र समय"), av["sidereal_time"], ui["timezone"], calc_meta.utc_offset, ui["sunrise"], pers["sunrise"], ui["col_sign"], b.t(av["rashi"])],
    ]
    story.append(
        HindiTable(
            sum_rows,
            [17 * mm, 28 * mm, 21 * mm, 24 * mm, 16 * mm, 25 * mm, 18 * mm, 31 * mm],
            primary_hex,
            accent_hex,
            border_hex,
            font_size=6.3,
            pad_x=2.2,
            pad_y=2.0,
            header_rows=0,
            header_cols={0, 2, 4, 6},
            alt_rows=False,
        )
    )
    story.append(Spacer(1, 8))
    c_d1 = HindiDiamondChart(ui["lagna_chart"], chart_data.ascendant_sign_num, d1_hi, primary_hex, accent_hex, size_pt=195.0)
    c_d9 = HindiDiamondChart(ui["navamsa_chart"], chart_data.d9_ascendant_sign_num, d9_hi, primary_hex, accent_hex, size_pt=195.0)
    c_row = Table([[c_d1, c_d9]], colWidths=[90 * mm, 90 * mm])
    c_row.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(c_row)
    story.append(PageBreak())

    # ==================================================================
    # PAGE 4: VIMSHOTTARI DASHA + PLANETARY POSITIONS + ASHTAKAVARGA + CHALIT
    # ==================================================================
    yr_short = b.terms.get("year_u", "Y")
    dasha_mini = []
    for blk in full_report["vim_full_blocks"]:
        l_loc = b.planets.get(blk["lord"], blk["lord"])
        rows_b = [[f"{l_loc} ({blk['years']} {yr_short})", f"{blk['start']} - {blk['end']}"]]
        for al, ad in blk["antars"]:
            rows_b.append([b.planets.get(al, al), ad])
        dasha_mini.append(HindiTable(rows_b, [14 * mm, 15 * mm], primary_hex, accent_hex, border_hex, font_size=5.3, pad_x=1.6, pad_y=1.1, header_rows=1, alt_rows=False, space_after=1.0))

    vim_grid = Table([dasha_mini[0:3], dasha_mini[3:6], dasha_mini[6:9]], colWidths=[30 * mm, 30 * mm, 30 * mm])
    vim_grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))

    gp_rows = [[ui["col_planet"], ui["col_sign"], ui["col_deg"], ui["col_nak"], ui["col_pada"]]]
    gp_rows.append([b.planets["Ascendant"], b.signs.get(SIGN_NAMES[chart_data.ascendant_sign_num - 1], ""), chart_data.ascendant_degree_dms, b.nakshatras.get(chart_data.ascendant_nakshatra, chart_data.ascendant_nakshatra), str(chart_data.ascendant_pada)])
    r_tag = f" ({b.terms.get('R', 'R')})"
    for p in chart_data.planets:
        p_label = b.planets.get(p.name, p.name) + (r_tag if p.retrograde and p.name not in ("Rahu", "Ketu") else "")
        gp_rows.append([p_label, b.signs.get(SIGN_NAMES[p.sign_num - 1], ""), p.degree_dms, b.nakshatras.get(p.nakshatra, p.nakshatra), str(p.pada)])
    gp_tbl = HindiTable(gp_rows, [19 * mm, 16 * mm, 18 * mm, 25 * mm, 9 * mm], primary_hex, accent_hex, border_hex, font_size=5.9, pad_x=2.0, pad_y=1.5)

    av_sum_rows = [[ui["col_sign"], "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"]]
    for pname in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        av_sum_rows.append([b.planet_short[pname]] + [str(v) for v in full_report["ashtak"]["bhinna"][pname]])
    av_sum_rows.append([ui["col_total"]] + [str(v) for v in full_report["ashtak"]["sarva"]])
    av_sum_tbl = HindiTable(av_sum_rows, [11 * mm] + [6.3 * mm] * 12, primary_hex, accent_hex, border_hex, font_size=5.6, pad_x=1.5, pad_y=1.4)

    ch_rows = [[ui["col_house"], b.lbl("आरंभ राशि"), b.lbl("आरंभ अंश"), b.lbl("मध्य राशि"), b.lbl("मध्य अंश")]]
    for cr in full_report["chalit_rows"]:
        ch_rows.append([str(cr["house"]), b.signs.get(cr["start_sign"], cr["start_sign"]), cr["start_deg"], b.signs.get(cr["mid_sign"], cr["mid_sign"]), cr["mid_deg"]])
    ch_tbl = HindiTable(ch_rows, [10 * mm, 19 * mm, 19 * mm, 19 * mm, 20 * mm], primary_hex, accent_hex, border_hex, font_size=5.8, pad_x=1.8, pad_y=1.4)

    right_col = Table(
        [
            [HindiParagraph(ui["sec_planets"], font_size=7.8, bold=True, color_hex=primary_hex, width_pt=87 * mm, space_after=1.0)],
            [gp_tbl],
            [HindiParagraph(ui["sec_ashtak"], font_size=7.8, bold=True, color_hex=primary_hex, width_pt=87 * mm, space_after=1.0)],
            [av_sum_tbl],
            [HindiParagraph(ui["sec_chalit"], font_size=7.8, bold=True, color_hex=primary_hex, width_pt=87 * mm, space_after=1.0)],
            [ch_tbl],
        ],
        colWidths=[88 * mm],
    )
    right_col.setStyle(TableStyle([("PADDING", (0, 0), (-1, -1), 1.5)]))

    p4_grid = Table(
        [[HindiParagraph(ui["page_vimshottari"], font_size=8.2, bold=True, color_hex=primary_hex, width_pt=90 * mm), ""], [vim_grid, right_col]],
        colWidths=[92 * mm, 88 * mm],
    )
    p4_grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1)]))
    story.extend([p4_grid, PageBreak()])

    # ==================================================================
    # LAGNA REPORT + NAKSHATRA REPORT
    # ==================================================================
    lagna_en = SIGN_NAMES[chart_data.ascendant_sign_num - 1]
    lagna_loc_name = b.signs[lagna_en]
    story.append(_hi_heading_page(ui["page_lagna"], primary_hex))
    if b.code == "hi":
        story.append(_hi_sub("लग्न क्या होता है?", primary_hex))
        story.append(_hi_body("वैदिक ज्योतिष में जन्म के समय एवं स्थान पर पूर्वी क्षितिज में उदित होने वाली राशि को 'लग्न' कहते हैं। यह जन्म कुंडली का प्रथम भाव होता है और जातक के शरीर, स्वभाव तथा जीवन की दिशा को निर्धारित करता है।"))
    story.append(_hi_sub(f"{ui['lagna']}: {lagna_loc_name} ({chart_data.ascendant_degree_dms})", primary_hex))
    for sub_hdr, sub_body in b.lagna_sections(lagna_en):
        story.append(_hi_sub(f"{sub_hdr}:", primary_hex))
        story.append(_hi_body(sub_body))
    story.append(PageBreak())

    nak_en = chart_data.moon_nakshatra
    nak_loc_name = b.nakshatras.get(nak_en, nak_en)
    story.append(_hi_heading_page(ui["page_nakshatra"], primary_hex))
    story.append(_hi_sub(f"{ui['nakshatra']}: {nak_loc_name}  |  {ui['col_pada']}: {chart_data.moon_pada}  |  {b.planets.get(av['nakshatra_lord'], av['nakshatra_lord'])}", primary_hex))
    for sub_hdr, sub_body in b.nakshatra_sections(nak_en, av["nakshatra_lord"]):
        story.append(_hi_sub(f"{sub_hdr}:", primary_hex))
        story.append(_hi_body(sub_body))
    story.append(PageBreak())

    # ==================================================================
    # DETAILED HOROSCOPE ANALYSIS
    # ==================================================================
    story.append(_hi_heading_page(ui["page_detailed"], primary_hex))
    for sec_title, sec_body in b.detailed_horoscope():
        story.append(_hi_sub(f"{sec_title}:", primary_hex))
        story.append(_hi_body(sec_body))
    story.append(PageBreak())

    # ==================================================================
    # MANGLIK DOSHA ANALYSIS
    # ==================================================================
    mg = full_report["manglik"]
    is_manglik = mg["from_lagna"] or mg["from_moon"]
    story.append(_hi_heading_page(ui["page_manglik"], primary_hex))
    story.append(_hi_body(f"{b.planets['Mars']} — {ui['lagna']}: {ui['col_house']} {mg['mars_h_lagna']} | {b.planets['Moon']}: {ui['col_house']} {mg['mars_h_moon']}"))
    story.append(_hi_sub(ui["manglik_yes"] if is_manglik else ui["manglik_no"], primary_hex))
    for rem_line in b.remedies["Mars"]:
        story.append(_hi_small(f"• {rem_line}"))
    story.append(PageBreak())

    # ==================================================================
    # SHANI SADE SATI REPORT
    # ==================================================================
    story.append(_hi_heading_page(ui["page_sadesati"], primary_hex))
    ss_meta = [
        [ui["native_name"], person_name, ui["birth_date"], birth_date.strftime("%d/%m/%Y")],
        [ui["birth_time"], time_display, ui["birth_place"], place_short],
        [ui["moon_rashi"], b.t(av["rashi"]), ui["nakshatra"], b.t(av["nakshatra_pada"])],
    ]
    story.append(HindiTable(ss_meta, [26 * mm, 64 * mm, 26 * mm, 64 * mm], primary_hex, accent_hex, border_hex, font_size=7.4, header_rows=0, header_cols={0, 2}))
    story.append(Spacer(1, 5))
    ss_rows = [[ui["col_sr"], ui["col_type"], b.planets["Saturn"], ui["col_start"], ui["col_end"], ui["col_phase"]]]
    for idx, row in enumerate(full_report["sade_sati"][:18], start=1):
        ss_rows.append([str(idx), b.t(row["kind"]), b.signs.get(row["sign"], row["sign"]), row["start"], row["end"], b.t(row["phase"]) if row["phase"] else "—"])
    story.append(HindiTable(ss_rows, [10 * mm, 44 * mm, 26 * mm, 36 * mm, 36 * mm, 28 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=2.0))
    story.append(PageBreak())

    # ==================================================================
    # KAALSARP DOSHA
    # ==================================================================
    ks = full_report["kaalsarp"]
    story.append(_hi_heading_page(ui["page_kaalsarp"], primary_hex))
    story.append(_hi_sub(ui["kaalsarp_yes"] if ks["present"] else ui["kaalsarp_no"], primary_hex))
    story.append(Spacer(1, 8))
    ks_wrap = Table([[HindiDiamondChart(ui["lagna_chart"], chart_data.ascendant_sign_num, d1_hi, primary_hex, accent_hex, size_pt=215.0)]], colWidths=[180 * mm])
    ks_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(ks_wrap)
    story.append(PageBreak())

    # ==================================================================
    # VARSHAPHAL (TAJIKA ANNUAL)
    # ==================================================================
    vp = full_report["varshaphal"]
    story.append(_hi_heading_page(ui["page_varshaphal"], primary_hex))
    vp_rows = [
        [ui["lagna_chart"], b.lbl("विवरण"), f"{vp['age']} {yr_short}"],
        [b.t(gender or "—"), ui["gender"], b.t(gender or "—")],
        [birth_date.strftime("%d/%m/%Y"), ui["birth_date"], vp["return_local_dt"].strftime("%d/%m/%Y")],
        [b.format_12h(birth_time) if birth_time else b.lbl("मध्याह्न"), ui["birth_time"], vp["return_local_dt"].strftime("%I:%M:%S %p")],
        [b.t(pers["weekday"]), ui["weekday"], b.t(vp["panchang"]["weekday"])],
        [place_short, ui["birth_place"], place_short],
        [pers["sunrise"], ui["sunrise"], vp["sunrise"]],
        [pers["sunset"], ui["sunset"], vp["sunset"]],
        [b.t(av["lagna"]), ui["lagna"], b.signs.get(vp["asc_sign"], vp["asc_sign"])],
        [b.t(av["lagna_lord"]), b.lbl("लग्नेश"), b.planets.get(vp["asc_lord"], vp["asc_lord"])],
        [b.t(av["rashi"]), ui["col_sign"], b.signs.get(vp["moon_sign"], vp["moon_sign"])],
        [b.t(av["rashi_lord"]), b.lbl("राशीश"), b.planets.get(vp["moon_lord"], vp["moon_lord"])],
        [b.t(av["nakshatra_pada"]), ui["nakshatra"], b.nakshatras.get(vp["moon_nak"], vp["moon_nak"])],
        [b.t(av["nakshatra_lord"]), b.lbl("नक्षत्र स्वामी"), b.planets.get(vp["moon_nak_lord"], vp["moon_nak_lord"])],
        [b.t(pers["yoga"]), ui["yoga"], b.t(vp["panchang"]["yoga"])],
        [b.t(pers["karana"]), ui["karana"], b.t(vp["panchang"]["karana"])],
    ]
    story.append(HindiTable(vp_rows, [60 * mm, 60 * mm, 60 * mm], primary_hex, accent_hex, border_hex, font_size=7.3, pad_y=1.9, header_cols={1}))
    story.append(Spacer(1, 5))
    vp_c_wrap = Table([[HindiDiamondChart(b.lbl("ताजिक वर्षफल कुंडली"), vp["asc_sign_num"], b.house_map(vp["houses"]), primary_hex, accent_hex, size_pt=190.0)]], colWidths=[180 * mm])
    vp_c_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(KeepTogether([vp_c_wrap, Spacer(1, 5)]))
    story.append(_hi_body(f"{b.lbl('मुंथा')}: {b.signs.get(vp['muntha_sign'], vp['muntha_sign'])} ({ui['col_house']} {vp['muntha_house']}) — {b.gochar_note(vp['muntha_house'])}"))
    story.append(_hi_sub(b.lbl("मुद्दा दशा अवधियाँ:"), primary_hex))
    for md in vp["mudda_dasha"]:
        story.append(_hi_small(f"{md['start']} - {md['end']} ({b.planets.get(md['lord'], md['lord'])}, {ui['col_house']} {md['house']}): {b.gochar_note(md['house'])}"))
    story.append(PageBreak())

    # ==================================================================
    # VIMSHOTTARI MAHADASHA PREDICTIONS
    # ==================================================================
    story.append(_hi_heading_page(ui["page_vim_pred"], primary_hex))
    pmap = {p.name: p for p in chart_data.planets}
    for blk in full_report["vim_full_blocks"]:
        p = pmap[blk["lord"]]
        l_loc = b.planets[blk["lord"]]
        s_en = SIGN_NAMES[p.sign_num - 1]
        s_loc = b.signs[s_en]
        txt = b.dasha_effect(blk["lord"], blk["start_long"], blk["end_long"], p.house, s_en)
        story.append(KeepTogether([_hi_sub(f"{l_loc} ({blk['start_long']} - {blk['end_long']}) — {s_loc}, {ui['col_house']} {p.house}:", primary_hex), _hi_body(txt)]))
    story.append(PageBreak())

    # ==================================================================
    # YOGINI DASHA
    # ==================================================================
    story.append(_hi_heading_page(ui["page_yogini"], primary_hex))
    y_cells = []
    for yb in full_report["yogini"]:
        y_name_loc = b.yoginis.get(yb["lord"], yb["lord"])
        yr = [[f"{y_name_loc} — {yb['years']} {yr_short}", ""], [ui["col_start"], yb["start"]], [ui["col_end"], yb["end"]]]
        for an, ad in yb["antars"]:
            yr.append([b.yoginis.get(an, an), ad])
        y_cells.append(HindiTable(yr, [18 * mm, 24 * mm], primary_hex, accent_hex, border_hex, font_size=6.2, pad_x=2.0, pad_y=1.5, header_rows=1, alt_rows=False, space_after=1.5))
    for r_i in range(0, len(y_cells), 4):
        chunk = y_cells[r_i : r_i + 4]
        while len(chunk) < 4:
            chunk.append("")
        yt_row = Table([chunk], colWidths=[45 * mm] * 4)
        yt_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))
        story.append(KeepTogether([yt_row, Spacer(1, 3)]))
    story.append(PageBreak())

    # ==================================================================
    # JAIMINI KARAKAMSHA, SWAMSHA, KARAKAS, AVASTHAS
    # ==================================================================
    jk = full_report["jaimini"]
    story.append(_hi_heading_page(ui["page_jaimini"], primary_hex))
    j_c1 = HindiDiamondChart(b.lbl("कारकांश कुंडली"), jk["karakamsha_sign"], b.house_map(jk["karakamsha_houses"]), primary_hex, accent_hex, size_pt=190.0)
    j_c2 = HindiDiamondChart(b.lbl("स्वांश कुंडली"), jk["karakamsha_sign"], b.house_map(jk["swamsha_houses"]), primary_hex, accent_hex, size_pt=190.0)
    jc_row = Table([[j_c1, j_c2]], colWidths=[90 * mm, 90 * mm])
    jc_row.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(jc_row)
    story.append(Spacer(1, 6))

    k_rows = [[ui["col_karaka"], ui["col_sthira"], ui["col_chara"]]]
    for kr in jk["karakas"]:
        k_rows.append([b.t(kr["karaka"]), b.planets.get(kr["sthira"], kr["sthira"]), b.planets.get(kr["chara"], kr["chara"])])
    av_p_rows = [[ui["col_planet"], b.lbl("जाग्रतादि"), b.lbl("बालादि"), b.lbl("दीप्तादि")]]
    for ar in jk["avasthas"]:
        av_p_rows.append([b.planets.get(ar["planet"], ar["planet"]), b.t(ar["jagrat"]), b.t(ar["baladi"]), b.t(ar["deeptadi"])])

    t_kar = HindiTable(k_rows, [32 * mm, 28 * mm, 28 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=2.0)
    t_avs = HindiTable(av_p_rows, [19 * mm, 21 * mm, 24 * mm, 24 * mm], primary_hex, accent_hex, border_hex, font_size=6.8, pad_y=2.0)
    j_bot = Table([[_hi_heading_sec(ui["col_karaka"], primary_hex), _hi_heading_sec(b.lbl("ग्रह अवस्थाएँ"), primary_hex)], [t_kar, t_avs]], colWidths=[90 * mm, 90 * mm])
    j_bot.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))
    story.extend([j_bot, PageBreak()])

    # ==================================================================
    # JAIMINI CHARA DASHA
    # ==================================================================
    story.append(_hi_heading_page(ui["page_chara"], primary_hex))
    cd_m_rows = [[ui["col_sign"], ui["col_dur"], ui["col_start"], ui["col_end"]]]
    for cd in jk["chara_dasha"]:
        cd_m_rows.append([b.signs.get(cd["sign"], cd["sign"]), f"{cd['years']} {yr_short}", cd["start"], cd["end"]])
    story.append(_hi_heading_sec(b.lbl("चर महादशा"), primary_hex))
    story.append(HindiTable(cd_m_rows, [45 * mm, 40 * mm, 47 * mm, 48 * mm], primary_hex, accent_hex, border_hex, font_size=7.3, pad_y=2.0))
    story.append(Spacer(1, 5))
    story.append(_hi_heading_sec(b.lbl("चर अंतर्दशा तालिका"), primary_hex))
    cd_cells = []
    for cd in jk["chara_dasha"]:
        cr = [[f"{b.signs.get(cd['sign'], cd['sign'])} ({cd['years']} {yr_short})", "", ""]]
        for sub_s, ss, se in cd["antars"]:
            cr.append([b.signs.get(sub_s, sub_s), ss, se])
        cd_cells.append(HindiTable(cr, [19 * mm, 19 * mm, 19 * mm], primary_hex, accent_hex, border_hex, font_size=6.0, pad_x=1.8, pad_y=1.4, header_rows=1, alt_rows=False, space_after=1.5))
    for r_i in range(0, len(cd_cells), 3):
        cr_row = Table([cd_cells[r_i : r_i + 3]], colWidths=[60 * mm] * 3)
        cr_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 1.5)]))
        story.append(KeepTogether([cr_row, Spacer(1, 3)]))
    story.append(PageBreak())

    # ==================================================================
    # TRANSIT GOCHAR + LAL KITAB REMEDIES
    # ==================================================================
    story.append(_hi_heading_page(ui["page_transit"].format(date=calc_meta.calculated_at_utc.strftime("%d-%m-%Y")), primary_hex))
    for gt in full_report["gochar"]:
        story.append(KeepTogether([
            _hi_sub(f"{b.planets.get(gt['planet'], gt['planet'])} — {b.signs.get(gt['sign'], gt['sign'])} ({ui['col_house']} {gt['house_from_moon']}):", primary_hex),
            _hi_body(b.gochar_note(gt["house_from_moon"])),
        ]))
    story.append(PageBreak())

    story.append(_hi_heading_page(ui["page_lalkitab"], primary_hex))
    for p in chart_data.planets:
        rems = b.remedies[p.name]
        s_loc = b.signs[SIGN_NAMES[p.sign_num - 1]]
        p_loc = b.planets[p.name]
        block = [
            _hi_sub(f"{p_loc} — {ui['col_house']} {p.house} ({s_loc}):", primary_hex),
            _hi_small(f"{b.house_themes[p.house]}. {b.planet_traits[p.name]}."),
            _hi_small(f"• {rems[0]}"),
            _hi_small(f"• {rems[1]}"),
        ]
        story.append(KeepTogether(block))
    story.append(PageBreak())

    # ==================================================================
    # LAL KITAB CALCULATIONS + PLANETARY CONSIDERATIONS
    # ==================================================================
    story.append(_hi_heading_page(ui["page_lk_calc"], primary_hex))
    lk = full_report["lal_kitab"]
    lk_rows = [[ui["col_planet"], ui["col_sign"], ui["col_house"], ui["col_soya"], ui["col_wake"], ui["col_nature"]]]
    for lr in lk["planets"]:
        lk_rows.append([b.planets.get(lr["planet"], lr["planet"]), b.signs.get(lr["sign"], lr["sign"]), str(lr["house"]), b.t(lr["sleeping"]), b.t(lr["awakener"]), b.t(lr["nature"])])
    t_lk_tbl = HindiTable(lk_rows, [19 * mm, 21 * mm, 12 * mm, 19 * mm, 26 * mm, 17 * mm], primary_hex, accent_hex, border_hex, font_size=6.8, pad_y=2.0)
    lk_chart = HindiDiamondChart(b.lbl("लाल किताब कुंडली"), 1, d1_hi, primary_hex, accent_hex, size_pt=160.0)
    lk_top = Table([[t_lk_tbl, lk_chart]], colWidths=[116 * mm, 64 * mm])
    lk_top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (1, 0), (1, 0), "CENTER")]))
    story.append(lk_top)
    story.append(Spacer(1, 6))
    story.append(_hi_heading_sec(b.lbl("लाल किताब दशा"), primary_hex))
    lk_d = lk["dashas"]
    half = (len(lk_d) + 1) // 2
    lkd_rows = [[ui["col_planet"], yr_short, ui["col_start"], ui["col_end"], ui["col_planet"], yr_short, ui["col_start"], ui["col_end"]]]
    for i in range(half):
        l1 = lk_d[i]
        l2 = lk_d[i + half] if (i + half) < len(lk_d) else {"lord": "", "years": "", "start": "", "end": ""}
        lkd_rows.append([b.planets.get(l1["lord"], l1["lord"]), str(l1["years"]), l1["start"], l1["end"], b.planets.get(l2["lord"], l2["lord"]) if l2["lord"] else "", str(l2["years"]) if l2["lord"] else "", l2["start"], l2["end"]])
    story.append(HindiTable(lkd_rows, [21 * mm, 12 * mm, 28 * mm, 29 * mm, 21 * mm, 12 * mm, 28 * mm, 29 * mm], primary_hex, accent_hex, border_hex, font_size=6.8, pad_y=1.8))
    story.append(PageBreak())

    story.append(_hi_heading_page(ui["page_consid"], primary_hex))
    for p in chart_data.planets:
        st_loc = b.t("Retro") if p.retrograde and p.name not in ("Rahu", "Ketu") else (b.t("Combust") if p.is_combust else b.t("Direct"))
        p_loc = b.planets[p.name]
        s_loc = b.signs[SIGN_NAMES[p.sign_num - 1]]
        n_loc = b.nakshatras.get(p.nakshatra, p.nakshatra)
        story.append(KeepTogether([
            _hi_sub(f"{p_loc}:", primary_hex),
            _hi_body(f"{p_loc} — {s_loc} ({p.degree_dms}), {ui['col_house']} {p.house}, {n_loc} ({ui['col_pada']} {p.pada}) [{st_loc}]. {b.house_themes[p.house]}. {b.planet_traits[p.name]}."),
        ]))
    story.append(PageBreak())

    # ==================================================================
    # SHODASHVARGA TABLES & 16 DIVISIONAL CHARTS
    # ==================================================================
    sv = full_report["shodashvarga"]
    story.append(_hi_heading_page(ui["page_shodash_tbl"], primary_hex))
    hdr_pl = [b.planet_abbr[x] if x in b.planet_abbr else (b.planet_short["Ascendant"] if x == "Asc" else x) for x in ["Asc", "Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]]
    sv_s_rows = [[ui["col_sr"], ui["col_sign"]] + hdr_pl]
    for r in sv["signs"]:
        d_title_loc = b.divisions.get(r["name"], (r["name"], ""))[0]
        sv_s_rows.append([str(r["num"]), d_title_loc, str(r["asc"])] + [str(r[p.name]) for p in chart_data.planets])
    story.append(HindiTable(sv_s_rows, [8 * mm, 38 * mm] + [13.4 * mm] * 10, primary_hex, accent_hex, border_hex, font_size=6.6, pad_y=1.7))
    story.append(Spacer(1, 5))
    story.append(_hi_heading_sec(ui["col_house"], primary_hex))
    sv_h_rows = [[ui["col_sr"], ui["col_house"]] + hdr_pl]
    for r in sv["houses"]:
        d_title_loc = b.divisions.get(r["name"], (r["name"], ""))[0]
        sv_h_rows.append([str(r["num"]), d_title_loc, str(r["asc"])] + [str(r[p.name]) for p in chart_data.planets])
    story.append(HindiTable(sv_h_rows, [8 * mm, 38 * mm] + [13.4 * mm] * 10, primary_hex, accent_hex, border_hex, font_size=6.6, pad_y=1.7))
    story.append(PageBreak())

    for chunk_start in (0, 6, 12):
        story.append(_hi_heading_page(ui["page_shodash_charts"], primary_hex))
        chunk = sv["charts"][chunk_start : chunk_start + 6]
        for r_i in range(0, len(chunk), 2):
            pair = []
            for item in chunk[r_i : r_i + 2]:
                base_title = item["title"].split(" — ")[0].strip()
                nm, meaning = b.divisions.get(base_title, (item["title"], ""))
                pair.append(HindiDiamondChart(f"{nm} — {meaning}" if meaning else nm, item["asc_sign_num"], b.house_map(item["houses"]), primary_hex, accent_hex, size_pt=180.0))
            if len(pair) == 1:
                pair.append("")
            pt_row = Table([pair], colWidths=[90 * mm, 90 * mm])
            pt_row.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("PADDING", (0, 0), (-1, -1), 3)]))
            story.append(KeepTogether([pt_row, Spacer(1, 3)]))
        story.append(PageBreak())

    # ==================================================================
    # KP SYSTEM + DETAILED VIMSHOTTARI + MAITRI + SHADBALA + ASPECTS + ASHTAKAVARGA
    # ==================================================================
    kp = full_report["kp"]
    story.append(_hi_heading_page(ui["page_kp"].format(aya=kp["ayanamsha"]), primary_hex))
    story.append(_hi_heading_sec(b.lbl("के.पी. भाव मध्य (कस्प) सारणी"), primary_hex))
    kpc_rows = [[ui["col_house"], ui["col_deg"], b.lbl("राशीश"), b.lbl("नक्षत्र स्वामी"), b.lbl("उप-स्वामी"), b.lbl("उप-उप स्वामी")]]
    for row in kp["cusps"]:
        kpc_rows.append([str(row["house"]), row["deg"], b.planets.get(row["sign_lord"], row["sign_lord"]), b.planets.get(row["star_lord"], row["star_lord"]), b.planets.get(row["sub_lord"], row["sub_lord"]), b.planets.get(row["sub_sub_lord"], row["sub_sub_lord"])])
    story.append(HindiTable(kpc_rows, [14 * mm, 28 * mm, 34 * mm, 34 * mm, 35 * mm, 35 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=2.0))
    story.append(Spacer(1, 5))
    story.append(_hi_heading_sec(b.lbl("के.पी. ग्रह स्थिति"), primary_hex))
    kpp_rows = [[ui["col_planet"], ui["col_deg"], b.lbl("राशीश"), b.lbl("नक्षत्र स्वामी"), b.lbl("उप-स्वामी"), b.lbl("उप-उप स्वामी")]]
    for row in kp["planets"]:
        kpp_rows.append([b.planets.get(row["planet"], row["planet"]), row["deg"], b.planets.get(row["sign_lord"], row["sign_lord"]), b.planets.get(row["star_lord"], row["star_lord"]), b.planets.get(row["sub_lord"], row["sub_lord"]), b.planets.get(row["sub_sub_lord"], row["sub_sub_lord"])])
    story.append(HindiTable(kpp_rows, [22 * mm, 26 * mm, 32 * mm, 33 * mm, 33 * mm, 34 * mm], primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=2.0))
    story.append(PageBreak())

    story.append(_hi_heading_page(ui["page_vim_full"], primary_hex))
    full_vim_cells = []
    for blk in full_report["vim_full_blocks"]:
        l_loc = b.planets.get(blk["lord"], blk["lord"])
        rb = [[f"{l_loc} ({blk['start']} - {blk['end']})", ""]]
        for al, ad in blk["antars"]:
            rb.append([b.planets.get(al, al), ad])
        full_vim_cells.append(HindiTable(rb, [28 * mm, 29 * mm], primary_hex, accent_hex, border_hex, font_size=6.7, pad_y=2.0, header_rows=1, alt_rows=False, space_after=1.5))
    for r_i in range(0, len(full_vim_cells), 3):
        vt_row = Table([full_vim_cells[r_i : r_i + 3]], colWidths=[60 * mm] * 3)
        vt_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 3)]))
        story.append(KeepTogether([vt_row, Spacer(1, 4)]))
    story.append(PageBreak())

    # Maitri Chakra
    mt = full_report["maitri"]
    seven = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    seven_loc = [b.planets[p] for p in seven]
    story.append(_hi_heading_page(ui["page_maitri"], primary_hex))
    for title_m, key_m in [(b.lbl("नैसर्गिक मैत्री"), "natural"), (b.lbl("तात्कालिक मैत्री"), "temporary"), (b.lbl("पञ्चधा (संयुक्त) मैत्री"), "panchadha")]:
        mat = mt[key_m]
        m_rows = [[""] + seven_loc]
        for p1 in seven:
            m_rows.append([b.planets[p1]] + [b.t(mat[p1][p2]) for p2 in seven])
        story.append(KeepTogether([_hi_heading_sec(title_m, primary_hex), HindiTable(m_rows, [22 * mm] + [22.5 * mm] * 7, primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=2.0, bold_col0=True), Spacer(1, 4)]))
    story.append(PageBreak())

    # Shadbala & Bhavabala
    sb = full_report["strength"]["shadbala"]
    bb = full_report["strength"]["bhavabala"]
    story.append(_hi_heading_page(ui["page_shadbala"], primary_hex))
    sb_rows = [[b.lbl("बल घटक")] + seven_loc]
    for metric, vals in sb.items():
        sb_rows.append([b.t(metric)] + [str(vals[p]) for p in seven])
    story.append(_hi_heading_sec(b.lbl("षड्बल तालिका"), primary_hex))
    story.append(HindiTable(sb_rows, [47 * mm] + [19 * mm] * 7, primary_hex, accent_hex, border_hex, font_size=6.6, pad_y=1.8))
    story.append(Spacer(1, 5))
    bb_rows = [[ui["col_house"]] + [str(h) for h in range(1, 13)]]
    for metric, vals in bb.items():
        bb_rows.append([b.t(metric)] + [str(v) for v in vals])
    story.append(KeepTogether([_hi_heading_sec(b.lbl("भावबल तालिका"), primary_hex), HindiTable(bb_rows, [38 * mm] + [11.8 * mm] * 12, primary_hex, accent_hex, border_hex, font_size=6.4, pad_y=1.8)]))
    story.append(PageBreak())

    # Western Aspects
    wa = full_report["western_aspects"]
    p9 = [p.name for p in chart_data.planets]
    p9_short_loc = [b.planet_abbr.get(p[:2], p[:2]) for p in p9]
    story.append(_hi_heading_page(ui["page_aspects"], primary_hex))
    p2p_rows = [[ui["col_planet"]] + p9_short_loc]
    for p1 in p9:
        p2p_rows.append([b.planet_short[p1]] + [b.t(wa["p2p"][p1][p2]) for p2 in p9])
    story.append(HindiTable(p2p_rows, [16 * mm] + [18.2 * mm] * 9, primary_hex, accent_hex, border_hex, font_size=5.8, pad_y=1.8))
    story.append(Spacer(1, 5))

    story.append(_hi_heading_sec(b.lbl("भाव मध्य दृष्टियाँ"), primary_hex))
    h_pref = ui["col_house"][0]
    bh_rows = [[ui["col_planet"]] + [f"{h_pref}{h}" for h in range(1, 13)]]
    for p1 in p9:
        bh_rows.append([b.planet_short[p1]] + [b.t(wa["bhava"][p1][h]) for h in range(1, 13)])
    story.append(HindiTable(bh_rows, [12 * mm] + [14 * mm] * 12, primary_hex, accent_hex, border_hex, font_size=5.3, pad_y=1.7))
    story.append(Spacer(1, 5))

    kp_a_rows = [[ui["col_planet"]] + [f"K{h}" for h in range(1, 13)]]
    for p1 in p9:
        kp_a_rows.append([b.planet_short[p1]] + [b.t(wa["kp"][p1][h]) for h in range(1, 13)])
    story.append(KeepTogether([_hi_heading_sec(b.lbl("के.पी. भाव संधि (कस्प) दृष्टियाँ"), primary_hex), HindiTable(kp_a_rows, [12 * mm] + [14 * mm] * 12, primary_hex, accent_hex, border_hex, font_size=5.3, pad_y=1.7)]))
    story.append(PageBreak())

    # Ashtakavarga + Prastarashtakavarga
    story.append(_hi_heading_page(ui["page_sarvashtak"], primary_hex))
    av_p_full = HindiTable(av_sum_rows, [24 * mm] + [13 * mm] * 12, primary_hex, accent_hex, border_hex, font_size=7.0, pad_y=2.2)
    story.append(av_p_full)
    story.append(Spacer(1, 8))
    av_wrap = Table([[HindiDiamondChart(ui["sec_ashtak"], chart_data.ascendant_sign_num, {}, primary_hex, accent_hex, size_pt=215.0, ashtak_sarva=full_report["ashtak"]["sarva"])]], colWidths=[180 * mm])
    av_wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(av_wrap)
    story.append(PageBreak())

    story.append(_hi_heading_page(ui["page_prastara"], primary_hex))
    contribs = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Ascendant"]
    pr_cells = []
    for t_planet in seven:
        mat = full_report["ashtak"]["prastara"][t_planet]
        p_t_rows = [[b.planet_short[t_planet]] + b.sign_short + [ui["col_total"]]]
        for c_name in contribs:
            rv = mat[c_name]
            p_t_rows.append([b.planet_short[c_name]] + [str(v) for v in rv] + [str(sum(rv))])
        tot_row = full_report["ashtak"]["bhinna"][t_planet]
        p_t_rows.append([ui["col_total"]] + [str(v) for v in tot_row] + [str(sum(tot_row))])
        pr_cells.append(HindiTable(p_t_rows, [10 * mm] + [5.8 * mm] * 12 + [7.4 * mm], primary_hex, accent_hex, border_hex, font_size=5.4, pad_x=1.2, pad_y=1.5))

    for r_i in range(0, len(pr_cells), 2):
        p_a = pr_cells[r_i]
        p_b = pr_cells[r_i + 1] if (r_i + 1) < len(pr_cells) else _hi_small(
            ui["disclaimer"].format(org=org_settings.organization_name),
            width_pt=84 * mm,
        )
        pr_row = Table([[p_a, p_b]], colWidths=[90 * mm, 90 * mm])
        pr_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 3)]))
        story.append(KeepTogether([pr_row, Spacer(1, 5)]))

    story.append(Spacer(1, 4))
    story.append(_hi_small(
        f"{ui['calc_source']}: {calc_meta.source} (v{calc_meta.version}) • "
        f"{b.lbl('अयनांश')}: {b.t(org_settings.calculation_conventions.ayanamsha.title())} ({calc_meta.ayanamsha_value_deg:.4f}°) • "
        f"{calc_meta.calculated_at_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: HindiNumberedCanvas(
            *args,
            org_settings=org_settings,
            person_name=person_name,
            logo_bytes=logo_bytes,
            has_cover=True,
            page_fmt=ui["page_fmt"],
            footer_rule=ui["footer_rule"],
            language=language,
            **kwargs,
        ),
    )
    return buf.getvalue()


generate_kundli_pdf_indic = generate_kundli_pdf_hindi
