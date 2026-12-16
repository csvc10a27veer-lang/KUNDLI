"""Unified Indic locale bundle builder supporting 11 Indian languages + HarfBuzz PDF text formatting."""

from dataclasses import dataclass
from typing import Callable

from app.services import report_texts_hi as hi_mod
from app.services.report_texts_indic_north import NORTH_INDIC_DATA
from app.services.report_texts_indic_south import SOUTH_INDIC_DATA
from app.services.vedic_tables import NAKSHATRA_NAMES, SIGN_NAMES

WEEKDAYS_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
YOGINI_ORDER_EN = ["Mangala", "Pingala", "Dhanya", "Bhramari", "Bhadrika", "Ulka", "Siddha", "Sankata"]

_SCRIPT_OFFSET = {
    "bn": 0x0080,
    "pa": 0x0100,
    "gu": 0x0180,
    "or": 0x0200,
    "ta": 0x0280,
    "te": 0x0300,
    "kn": 0x0380,
    "ml": 0x0400,
}

# Target script-specific character fallbacks (when exact ISCII slot is unallocated in that block)
_DEVANAGARI_SPECIAL_MAP: dict[str, dict[str, str]] = {
    "bn": {"व": "ব", "ड़": "ড়", "ढ़": "ঢ়", "ः": "ঃ", "ँ": "ঁ", "ॅ": "ে"},
    "pa": {
        "ऋ": "ਰਿ", "ृ": "ਿ", "ष": "ਸ਼", "श": "ਸ਼", "ण": "ਣ",
        "व": "ਵ", "ड़": "ੜ", "ढ़": "ੜ੍ਹ", "ः": "", "ँ": "ਂ", "ॅ": "ੈ",
    },
    "gu": {"ड़": "ડ", "ढ़": "ઢ"},
    "or": {"व": "ବ", "ड़": "ଡ଼", "ढ़": "ଢ଼"},
    "ta": {
        "ख": "க", "ग": "க", "घ": "க", "ङ": "ங",
        "छ": "ச", "झ": "ஜ", "ञ": "ஞ",
        "ठ": "ட", "ड": "ட", "ढ": "ட",
        "थ": "த", "द": "த", "ध": "த",
        "फ": "ப", "ब": "ப", "भ": "ப",
        "श": "ஸ", "ऋ": "ரி", "ृ": "்ரி",
        "ं": "ம்", "ँ": "ம்", "ः": ":", "ड़": "ட", "ढ़": "ட",
    },
    "te": {"ड़": "డ", "ढ़": "ఢ"},
    "kn": {"ड़": "ಡ", "ढ़": "ಢ"},
    "ml": {"ड़": "ഡ", "ढ़": "ഢ"},
}


def _deva_to_script(text: str, lang: str) -> str:
    """Transliterate Sanskrit/Devanagari Jyotish terms into regional Indic Unicode blocks."""
    offset = _SCRIPT_OFFSET.get(lang)
    if not offset:
        return text
    specials = _DEVANAGARI_SPECIAL_MAP.get(lang, {})
    out: list[str] = []
    for ch in text:
        if ch in specials:
            out.append(specials[ch])
            continue
        cp = ord(ch)
        if 0x0901 <= cp <= 0x094D:
            # Handle nasal vowels cleanly in Gurmukhi/Tamil if any fall through
            out.append(chr(cp + offset))
        else:
            out.append(ch)
    return "".join(out)


@dataclass
class IndicLocaleBundle:
    code: str
    org_title: str
    signs: dict[str, str]
    sign_short: list[str]
    planets: dict[str, str]
    planet_short: dict[str, str]
    planet_abbr: dict[str, str]
    nakshatras: dict[str, str]
    yoginis: dict[str, str]
    yogini_abbr: dict[str, str]
    weekdays: dict[str, str]
    terms: dict[str, str]
    divisions: dict[str, tuple[str, str]]
    aspects: dict[str, str]
    house_themes: dict[int, str]
    planet_traits: dict[str, str]
    remedies: dict[str, list[str]]
    ui: dict[str, str]
    lagna_reports: dict[str, dict[str, str]] | None = None
    nakshatra_profiles: dict[str, tuple[str, str, str]] | None = None
    gochar_by_house: dict[int, str] | None = None
    detailed_sections: list[tuple[str, str]] | None = None

    def t(self, value: str) -> str:
        """Translate single or compound astrological tokens cleanly into this locale."""
        if not value:
            return value
        s = value.strip()
        for mp in (self.terms, self.signs, self.planets, self.nakshatras, self.weekdays, self.yoginis):
            if s in mp:
                return mp[s]
        if ", " in s:
            return ", ".join(self.t(part) for part in s.split(", "))
        if " / " in s:
            return " / ".join(self.t(part) for part in s.split(" / "))
        if " - " in s:
            left, right = s.split(" - ", 1)
            return f"{self.t(left)} - {right}"
        if "Y " in s and "M " in s and s.endswith("D"):
            parts = s.split()
            if len(parts) == 4:
                yu = self.terms.get("year_u", "Y")
                mu = self.terms.get("month_u", "M")
                du = self.terms.get("day_u", "D")
                return f"{self.t(parts[0])} {parts[1].replace('Y', ' ' + yu)} {parts[2].replace('M', ' ' + mu)} {parts[3].replace('D', ' ' + du)}"
        if "\n(" in s:
            asp, deg = s.split("\n(", 1)
            return f"{self.aspects.get(asp, asp)}\n({deg}"
        if self.code == "hi":
            return hi_mod.hi_term(s)
        if s in hi_mod.TERM_HI:
            return _deva_to_script(hi_mod.TERM_HI[s], self.code)
        return s

    def lbl(self, deva_label: str) -> str:
        """Return localized technical/table row label (transliterated from Devanagari for regional scripts)."""
        if self.code == "hi":
            return deva_label
        return _deva_to_script(deva_label, self.code)

    def format_12h(self, time_str: str) -> str:
        parts = [int(p) for p in time_str.split(":")]
        h, m = parts[0], parts[1]
        s = parts[2] if len(parts) == 3 else 0
        period = self.terms.get("pm", "PM") if h >= 12 else self.terms.get("am", "AM")
        h12 = h % 12 or 12
        return f"{h12:02d}:{m:02d}:{s:02d} {period}" if s else f"{h12:02d}:{m:02d} {period}"

    def house_map(self, d_houses: dict[int, list[str]] | dict[str, list[str]]) -> dict[int, list[str]]:
        r_tag = f"({self.terms.get('R', 'R')})"
        out: dict[int, list[str]] = {}
        for k, plist in d_houses.items():
            hk = int(k)
            converted: list[str] = []
            for token in plist:
                base = token[:2]
                suffix = token[2:].replace("(R)", r_tag)
                converted.append(f"{self.planet_abbr.get(base, base)}{suffix}")
            out[hk] = converted
        return out

    def dasha_effect(self, lord_en: str, start: str, end: str, house: int, sign_en: str) -> str:
        lord_loc = self.planets.get(lord_en, lord_en)
        sign_loc = self.signs.get(sign_en, sign_en)
        theme = self.house_themes.get(house, "")
        trait = self.planet_traits.get(lord_en, "")
        if self.code == "hi":
            return hi_mod.DASHA_EFFECT_TEMPLATE_HI.format(
                lord=lord_loc, start=start, end=end, house=house, sign=sign_loc, theme=theme, signif=trait
            )
        return f"{lord_loc} ({start} - {end}) — {sign_loc} ({self.ui.get('col_house', 'H')} {house}: {theme}). {trait}."

    def gochar_note(self, house: int) -> str:
        if self.gochar_by_house and house in self.gochar_by_house:
            return self.gochar_by_house[house]
        return self.house_themes.get(house, "")

    def lagna_sections(self, sign_en: str) -> list[tuple[str, str]]:
        sign_loc = self.signs.get(sign_en, sign_en)
        if self.lagna_reports and sign_en in self.lagna_reports:
            rep = self.lagna_reports[sign_en]
            return [
                (f"{sign_loc} — {self.ui.get('lbl_health', 'स्वास्थ्य')}", rep["health"]),
                (f"{sign_loc} — {self.ui.get('lbl_personality', 'स्वभाव एवं व्यक्तित्व')}", rep["personality"]),
                (f"{sign_loc} — {self.ui.get('lbl_appearance', 'शारीरिक गठन')}", rep["appearance"]),
            ]
        return [
            (
                f"{sign_loc} — {self.ui.get('lagna', 'Lagna')}",
                f"{sign_loc} {self.ui.get('lagna', 'Lagna')}: {self.house_themes.get(1, '')}. {self.planet_traits.get('Sun', '')}; {self.planet_traits.get('Moon', '')}.",
            )
        ]

    def nakshatra_sections(self, nak_en: str, lord_en: str) -> list[tuple[str, str]]:
        nak_loc = self.nakshatras.get(nak_en, nak_en)
        lord_loc = self.planets.get(lord_en, lord_en)
        if self.nakshatra_profiles and nak_en in self.nakshatra_profiles:
            traits, career, family = self.nakshatra_profiles[nak_en]
            return [
                (f"{nak_loc} — विशेषताएँ", traits),
                ("शिक्षा एवं आजीविका", career),
                ("पारिवारिक जीवन", family),
            ]
        return [
            (
                f"{nak_loc} ({lord_loc})",
                f"{nak_loc} — {lord_loc}: {self.planet_traits.get(lord_en, '')}.",
            )
        ]

    def detailed_horoscope(self) -> list[tuple[str, str]]:
        if self.detailed_sections:
            return self.detailed_sections
        items: list[tuple[str, str]] = []
        for idx, (h_num, p_key) in enumerate(
            [
                (1, "Sun"), (9, "Jupiter"), (4, "Moon"), (10, "Saturn"),
                (2, "Mercury"), (6, "Mars"), (5, "Venus"), (7, "Venus"),
                (11, "Jupiter"), (5, "Mercury"),
            ],
            start=1,
        ):
            title = f"{idx}. {self.house_themes.get(h_num, '').split(',')[0].split('।')[0]}"
            body = f"{self.house_themes.get(h_num, '')} — {self.planet_traits.get(p_key, '')}."
            items.append((title, body))
        return items


def _build_hindi_bundle() -> IndicLocaleBundle:
    return IndicLocaleBundle(
        code="hi",
        org_title="वैदिक ज्योतिष संस्थान प्रयागराज",
        signs=hi_mod.SIGN_HI,
        sign_short=hi_mod.SIGN_SHORT_HI,
        planets=hi_mod.PLANET_HI,
        planet_short=hi_mod.PLANET_SHORT_HI,
        planet_abbr=hi_mod.PLANET_ABBR_HI,
        nakshatras=hi_mod.NAKSHATRA_HI,
        yoginis=hi_mod.YOGINI_HI,
        yogini_abbr={"Mangala": "मं", "Pingala": "पिं", "Dhanya": "धा", "Bhramari": "भ्रा", "Bhadrika": "भ", "Ulka": "उ", "Siddha": "सि", "Sankata": "सं"},
        weekdays=hi_mod.WEEKDAY_HI,
        terms=hi_mod.TERM_HI,
        divisions=hi_mod.DIVISION_HI,
        aspects=hi_mod.ASPECT_HI,
        house_themes=hi_mod.HOUSE_THEME_HI,
        planet_traits=hi_mod.PLANET_DIGNITY_NOTE_HI,
        remedies=hi_mod.LAL_KITAB_REMEDIES_HI,
        lagna_reports=hi_mod.LAGNA_REPORTS_HI,
        nakshatra_profiles=hi_mod.NAKSHATRA_PROFILES_HI,
        gochar_by_house=hi_mod.GOCHAR_NOTE_BY_HOUSE_HI,
        detailed_sections=hi_mod.DETAILED_HOROSCOPE_SECTIONS_HI,
        ui={
            "cover_subtitle": "वैदिक जन्म कुंडली एवं विस्तृत फलादेश प्रतिवेदन",
            "native_name": "जातक का नाम", "birth_dt": "जन्म तिथि एवं समय", "birth_place": "जन्म स्थान",
            "lagna": "लग्न", "moon_rashi": "चन्द्र राशि", "nakshatra": "नक्षत्र", "gender": "लिंग",
            "birth_date": "जन्म तिथि", "birth_time": "जन्म समय", "weekday": "वार (दिन)", "timezone": "समय क्षेत्र",
            "lat": "अक्षांश", "lon": "देशांतर", "tithi": "तिथि", "paksha": "पक्ष", "yoga": "योग",
            "karana": "करण", "sunrise": "सूर्योदय", "sunset": "सूर्यास्त",
            "sec_avakahada": "अवकाहड़ा चक्र", "sec_personal": "व्यक्तिगत एवं पंचांग विवरण",
            "sec_fav": "अनुकूल विवरण", "sec_ghatak": "घातक विचार",
            "page_paramparik": "पारंपरिक जन्म कुंडली (पारम्परिक विवरण)",
            "lagna_chart": "लग्न कुंडली (D1)", "navamsa_chart": "नवांश कुंडली (D9)",
            "page_vimshottari": "विंशोत्तरी महादशा एवं अंतर्दशा",
            "sec_planets": "ग्रह स्थिति एवं नक्षत्र तालिका", "sec_ashtak": "अष्टकवर्ग तालिका", "sec_chalit": "चलित भाव तालिका",
            "page_lagna": "|| आपका लग्न फल ||", "page_nakshatra": "|| नक्षत्र फल ||", "page_detailed": "|| विस्तृत कुंडली विश्लेषण ||",
            "page_manglik": "|| मांगलिक दोष विचार एवं उपाय ||", "page_sadesati": "|| शनि साढ़ेसाती रिपोर्ट ||",
            "page_kaalsarp": "|| कालसर्प दोष विश्लेषण ||", "page_varshaphal": "|| वर्षफल (ताजिक वार्षिक रिपोर्ट) ||",
            "page_vim_pred": "|| विंशोत्तरी महादशा फल ||", "page_yogini": "|| योगिनी दशा ||",
            "page_jaimini": "|| जैमिनी प्रणाली — कारकांश एवं स्वांश ||", "page_chara": "|| जैमिनी चर दशा ||",
            "page_transit": "|| गोचर फल (दिनांक {date} के अनुसार) ||", "page_lalkitab": "|| लाल किताब विश्लेषण एवं उपाय ||",
            "page_lk_calc": "|| लाल किताब गणना एवं वर्ष दशा ||", "page_consid": "|| आपकी कुंडली में ग्रह विचार ||",
            "page_shodash_tbl": "|| षोडशवर्ग (16 वर्ग कुंडली) तालिकाएँ ||", "page_shodash_charts": "|| षोडशवर्ग कुंडलियाँ ||",
            "page_kp": "|| कृष्णमूर्ति पद्धति (के.पी. अयनांश: {aya}) ||", "page_vim_full": "|| विस्तृत विंशोत्तरी महादशा एवं अंतर्दशा ||",
            "page_maitri": "|| मैत्री चक्र (ग्रह मैत्री सारणी) ||", "page_shadbala": "|| षड्बल एवं भावबल तालिकाएँ ||",
            "page_aspects": "|| ग्रह दृष्टि (पाश्चात्य पद्धति) ||", "page_sarvashtak": "|| अष्टकवर्ग तालिका एवं सर्वाष्टकवर्ग चक्र ||",
            "page_prastara": "|| प्रस्तार अष्टकवर्ग तालिकाएँ ||", "footer_rule": "समीक्षक द्वारा अनुमोदित नियम",
            "page_fmt": "पृष्ठ {page} / {total}",
            "col_planet": "ग्रह", "col_sign": "राशि", "col_deg": "अंश", "col_nak": "नक्षत्र", "col_pada": "चरण",
            "col_house": "भाव", "col_total": "योग", "col_start": "आरंभ", "col_end": "समाप्ति", "col_dur": "अवधि",
            "col_type": "प्रकार", "col_phase": "चरण", "col_sr": "क्र.", "col_karaka": "कारक", "col_sthira": "स्थिर कारक",
            "col_chara": "चर कारक", "col_nature": "स्वभाव", "col_soya": "सोया ग्रह", "col_wake": "किस्मत जगाने वाला",
            "manglik_yes": "निष्कर्ष: कुंडली में मांगलिक दोष उपस्थित है।",
            "manglik_no": "निष्कर्ष: आपकी कुंडली मांगलिक दोष से पूर्णतः मुक्त है।",
            "kaalsarp_yes": "निष्कर्ष: कुंडली में कालसर्प योग बन रहा है।",
            "kaalsarp_no": "निष्कर्ष: आपकी कुंडली कालसर्प दोष से पूर्णतः मुक्त है।",
            "disclaimer": "अस्वीकरण ({org}): यह जन्म कुंडली चयनित पंचांग एवं वैदिक गणना नियमों के आधार पर पूर्णतः गणितीय विधि से तैयार की गई है। ज्योतिषीय विवरण पारंपरिक संदर्भ हैं और किसी चिकित्सकीय, विधिक या वित्तीय परामर्श का विकल्प नहीं हैं।",
            "calc_source": "गणना स्रोत",
            "lbl_health": "स्वास्थ्य", "lbl_personality": "स्वभाव एवं व्यक्तित्व", "lbl_appearance": "शारीरिक गठन",
        },
    )


def _build_regional_bundle(code: str, raw: dict) -> IndicLocaleBundle:
    signs_map = {SIGN_NAMES[i]: raw["signs"][i] for i in range(12)}
    nak_map = {NAKSHATRA_NAMES[i]: raw["nakshatras"][i] for i in range(27)}
    yog_map = {YOGINI_ORDER_EN[i]: raw["yoginis"][i] for i in range(8)}
    yog_abbr_map = {YOGINI_ORDER_EN[i]: raw["yogini_abbr"][i] for i in range(8)}
    wk_map = {WEEKDAYS_EN[i]: raw["weekdays"][i] for i in range(7)}

    # Inherit Hindi domain terms as base only for unmapped specialized Sanskrit metric tokens when regional override isn't set,
    # keeping regional terms authoritative for all common tokens.
    merged_terms = dict(raw["terms"])

    return IndicLocaleBundle(
        code=code,
        org_title=raw["org_title"],
        signs=signs_map,
        sign_short=raw["sign_short"],
        planets=raw["planets"],
        planet_short=raw["planet_short"],
        planet_abbr=raw["planet_abbr"],
        nakshatras=nak_map,
        yoginis=yog_map,
        yogini_abbr=yog_abbr_map,
        weekdays=wk_map,
        terms=merged_terms,
        divisions=raw["divisions"],
        aspects=raw["aspects"],
        house_themes=raw["house_themes"],
        planet_traits=raw["planet_traits"],
        remedies=raw["remedies"],
        ui=raw["ui"],
    )


LOCALE_BUNDLES: dict[str, IndicLocaleBundle] = {"hi": _build_hindi_bundle()}
for _code, _data in {**NORTH_INDIC_DATA, **SOUTH_INDIC_DATA}.items():
    LOCALE_BUNDLES[_code] = _build_regional_bundle(_code, _data)


def get_locale_bundle(language: str) -> IndicLocaleBundle:
    """Return the IndicLocaleBundle for the requested language code (defaults to Hindi)."""
    return LOCALE_BUNDLES.get(language, LOCALE_BUNDLES["hi"])
