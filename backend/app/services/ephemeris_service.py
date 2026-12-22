"""Deterministic Vedic astrology calculation service (Skyfield JPL DE421 / Swiss Ephemeris / Licensed API)."""

from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import numpy as np
from skyfield.api import Loader, Star

from app.config import Settings
from app.models.kundli import (
    CalculationMetadata,
    ChartData,
    DashaPeriod,
    GenerateKundliRequest,
    PlanetPosition,
)
from app.models.settings import CalculationConventions
from app.services.location_service import convert_local_to_utc, resolve_timezone

SIGNS = [
    "Aries (Mesha)",
    "Taurus (Vrishabha)",
    "Gemini (Mithuna)",
    "Cancer (Karka)",
    "Leo (Simha)",
    "Virgo (Kanya)",
    "Libra (Tula)",
    "Scorpio (Vrishchika)",
    "Sagittarius (Dhanu)",
    "Capricorn (Makara)",
    "Aquarius (Kumbha)",
    "Pisces (Meena)",
]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]

DASHA_SEQUENCE: list[tuple[str, int]] = [
    ("Ketu", 7),
    ("Venus", 20),
    ("Sun", 6),
    ("Moon", 10),
    ("Mars", 7),
    ("Rahu", 18),
    ("Jupiter", 16),
    ("Saturn", 19),
    ("Mercury", 17),
]

COMBUST_THRESHOLDS = {
    "Moon": 12.0,
    "Mars": 17.0,
    "Mercury": 14.0,
    "Jupiter": 11.0,
    "Venus": 10.0,
    "Saturn": 15.0,
}

# Spica (Chitra) J2000 catalog coordinates for True Citra ayanamsha
_SPICA = Star(ra_hours=(13, 25, 11.579), dec_degrees=(-11, 9, 40.75))

_SKYFIELD_CACHE: dict[str, tuple] = {}


def _get_skyfield_env(data_path: str):
    key = str(Path(data_path).resolve()) if data_path else str(Path("ephemeris_data").resolve())
    if key not in _SKYFIELD_CACHE:
        Path(key).mkdir(parents=True, exist_ok=True)
        loader = Loader(key)
        ts = loader.timescale()
        eph = loader("de421.bsp")
        _SKYFIELD_CACHE[key] = (ts, eph)
    return _SKYFIELD_CACHE[key]


def format_dms(deg_in_sign: float) -> str:
    """Format degrees within a 30-degree sign as DD°MM'SS\"."""
    d = int(deg_in_sign)
    rem = (deg_in_sign - d) * 60.0
    m = int(rem)
    s = int(round((rem - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def get_nakshatra_and_pada(longitude: float) -> tuple[str, int, int, float]:
    """Return (nakshatra_name, pada_1_to_4, nakshatra_index_0_to_26, fraction_elapsed)."""
    lon = longitude % 360.0
    nak_span = 360.0 / 27.0
    pada_span = nak_span / 4.0
    nak_idx = int(lon // nak_span) % 27
    offset_in_nak = lon - (nak_idx * nak_span)
    pada = min(4, int(offset_in_nak // pada_span) + 1)
    fraction_elapsed = offset_in_nak / nak_span
    return NAKSHATRAS[nak_idx], pada, nak_idx, fraction_elapsed


def get_navamsa_sign_num(sidereal_lon: float) -> int:
    """Compute Parashari D9 Navamsa sign number (1..12) from sidereal longitude."""
    lon = sidereal_lon % 360.0
    sign_idx = int(lon // 30.0)
    deg_in_sign = lon - (sign_idx * 30.0)
    pada_in_sign = min(8, int(deg_in_sign // (30.0 / 9.0)))
    element_mod = sign_idx % 4
    start_sign_idx = {0: 0, 1: 9, 2: 6, 3: 3}[element_mod]
    return ((start_sign_idx + pada_in_sign) % 12) + 1


def angular_diff(lon_a: float, lon_b: float) -> float:
    diff = abs((lon_a - lon_b) % 360.0)
    return min(diff, 360.0 - diff)


def _mean_obliquity_deg(jd_tt: float) -> float:
    """IAU 2006 / Laskar mean obliquity of the ecliptic in degrees."""
    t = (jd_tt - 2451545.0) / 36525.0
    arcsec = (
        84381.406
        - 46.836769 * t
        - 0.0001831 * (t ** 2)
        + 0.00200340 * (t ** 3)
    )
    return arcsec / 3600.0


def _compute_ayanamsha_deg(ayanamsha: str, t_sf, earth, jd_tt: float) -> float:
    """Compute sidereal ayanamsha offset in degrees."""
    t_cent = (jd_tt - 2451545.0) / 36525.0
    # General precession in longitude from J2000 in degrees
    prec_deg = (5028.796195 * t_cent + 1.1054348 * (t_cent ** 2)) / 3600.0

    if ayanamsha == "true_citra":
        _, spica_lon, _ = earth.at(t_sf).observe(_SPICA).apparent().ecliptic_latlon("date")
        return (float(spica_lon.degrees) - 180.0) % 360.0

    j2000_offsets = {
        "lahiri": 23.857092,       # Chitra Paksha / Lahiri at J2000.0
        "kp": 23.758611,           # Krishnamurti at J2000.0
        "raman": 22.460278,        # B.V. Raman at J2000.0
        "yukteshwar": 22.456944,   # Sri Yukteshwar at J2000.0
    }
    base = j2000_offsets[ayanamsha]
    return base + prec_deg


def _compute_tropical_asc_and_mc(ramc_deg: float, eps_deg: float, lat_deg: float) -> tuple[float, float]:
    """Compute tropical Ascendant and Midheaven (MC) in degrees."""
    ramc = math.radians(ramc_deg % 360.0)
    eps = math.radians(eps_deg)
    lat = math.radians(lat_deg)

    # Tropical Ascendant
    asc_rad = math.atan2(
        math.cos(ramc),
        -(math.sin(ramc) * math.cos(eps) + math.tan(lat) * math.sin(eps)),
    )
    asc_deg = math.degrees(asc_rad) % 360.0

    # Tropical Midheaven (MC)
    mc_rad = math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))
    mc_deg = math.degrees(mc_rad) % 360.0
    return asc_deg, mc_deg


def _porphyry_cusps(asc_lon: float, mc_lon: float) -> list[float]:
    """Compute 12 house cusps using Porphyry / Sripati quadrant trisection."""
    dsc_lon = (asc_lon + 180.0) % 360.0
    ic_lon = (mc_lon + 180.0) % 360.0

    def arc(start: float, end: float) -> float:
        return (end - start) % 360.0

    q1 = arc(asc_lon, ic_lon) / 3.0
    q2 = arc(ic_lon, dsc_lon) / 3.0
    q3 = arc(dsc_lon, mc_lon) / 3.0
    q4 = arc(mc_lon, asc_lon) / 3.0

    return [
        asc_lon % 360.0,
        (asc_lon + q1) % 360.0,
        (asc_lon + 2 * q1) % 360.0,
        ic_lon % 360.0,
        (ic_lon + q2) % 360.0,
        (ic_lon + 2 * q2) % 360.0,
        dsc_lon % 360.0,
        (dsc_lon + q3) % 360.0,
        (dsc_lon + 2 * q3) % 360.0,
        mc_lon % 360.0,
        (mc_lon + q4) % 360.0,
        (mc_lon + 2 * q4) % 360.0,
    ]


def _mean_lunar_node_trop(jd_tt: float) -> float:
    """Mean longitude of Moon's ascending node (Meeus ELP-2000)."""
    t = (jd_tt - 2451545.0) / 36525.0
    omega = (
        125.0445479
        - 1934.1362891 * t
        + 0.0020754 * (t ** 2)
        + (t ** 3) / 467441.0
        - (t ** 4) / 60616000.0
    )
    return omega % 360.0


def _true_lunar_node_trop(t_sf, earth, moon, eps_deg: float) -> float:
    """Osculating lunar ascending node computed from geocentric Moon position & velocity."""
    geo = (moon - earth).at(t_sf)
    r_eq = geo.position.au
    v_eq = geo.velocity.au_per_d

    # Rotate equatorial J2000 vectors to ecliptic of date approximation via obliquity
    eps = math.radians(eps_deg)
    cos_e, sin_e = math.cos(eps), math.sin(eps)
    rot = np.array([[1.0, 0.0, 0.0], [0.0, cos_e, sin_e], [0.0, -sin_e, cos_e]])
    r_ecl = rot @ r_eq
    v_ecl = rot @ v_eq
    h = np.cross(r_ecl, v_ecl)
    node_vec = np.array([-h[1], h[0], 0.0])
    return math.degrees(math.atan2(node_vec[1], node_vec[0])) % 360.0


def _calculate_with_skyfield(
    request: GenerateKundliRequest,
    conventions: CalculationConventions,
    settings: Settings,
    utc_dt: datetime,
) -> tuple[str, str, float, float, float, list[float], dict[str, tuple[float, bool]]]:
    """Compute sidereal Ascendant, cusps, and planetary positions using Skyfield + JPL DE421."""
    if not (1900 <= utc_dt.year <= 2050):
        raise ValueError(
            "Built-in NASA JPL DE421 ephemeris covers birth years 1900 through 2050. "
            "Configure Swiss Ephemeris or DE440 for dates outside 1900-2050."
        )

    ts, eph = _get_skyfield_env(settings.ephemeris_data_path)
    t_sf = ts.from_datetime(utc_dt)
    t_next = ts.from_datetime(utc_dt + timedelta(hours=1))
    jd_ut = float(t_sf.ut1)
    jd_tt = float(t_sf.tt)

    earth = eph["earth"]
    moon = eph["moon"]
    ayanamsha_deg = _compute_ayanamsha_deg(conventions.ayanamsha, t_sf, earth, jd_tt)
    eps_deg = _mean_obliquity_deg(jd_tt)

    # Local Apparent Sidereal Time -> Ascendant & MC
    gast_hours = float(t_sf.gast)
    ramc_deg = (gast_hours * 15.0 + request.location.longitude) % 360.0
    asc_trop, mc_trop = _compute_tropical_asc_and_mc(ramc_deg, eps_deg, request.location.latitude)
    asc_lon = (asc_trop - ayanamsha_deg) % 360.0
    mc_lon = (mc_trop - ayanamsha_deg) % 360.0
    cusps = _porphyry_cusps(asc_lon, mc_lon)

    body_keys = {
        "Sun": "sun",
        "Moon": "moon",
        "Mars": "mars",
        "Mercury": "mercury",
        "Jupiter": "jupiter barycenter",
        "Venus": "venus",
        "Saturn": "saturn barycenter",
    }

    planet_raw: dict[str, tuple[float, bool]] = {}
    for p_name, eph_key in body_keys.items():
        body = eph[eph_key]
        _, lon_now, _ = earth.at(t_sf).observe(body).apparent().ecliptic_latlon("date")
        _, lon_nxt, _ = earth.at(t_next).observe(body).apparent().ecliptic_latlon("date")
        ay_next = _compute_ayanamsha_deg(conventions.ayanamsha, t_next, earth, float(t_next.tt))

        sid_now = (float(lon_now.degrees) - ayanamsha_deg) % 360.0
        sid_nxt = (float(lon_nxt.degrees) - ay_next) % 360.0
        dlon = ((sid_nxt - sid_now + 180.0) % 360.0) - 180.0
        planet_raw[p_name] = (sid_now, dlon < 0.0)

    if conventions.lunar_node == "mean":
        rahu_trop = _mean_lunar_node_trop(jd_tt)
    else:
        rahu_trop = _true_lunar_node_trop(t_sf, earth, moon, eps_deg)

    rahu_sid = (rahu_trop - ayanamsha_deg) % 360.0
    ketu_sid = (rahu_sid + 180.0) % 360.0
    planet_raw["Rahu"] = (rahu_sid, True)
    planet_raw["Ketu"] = (ketu_sid, True)

    import skyfield
    return (
        "NASA JPL DE421 via Skyfield (MIT License)",
        str(skyfield.__version__),
        jd_ut,
        ayanamsha_deg,
        asc_lon,
        cusps,
        planet_raw,
    )


def _calculate_with_pyswisseph(
    request: GenerateKundliRequest,
    conventions: CalculationConventions,
    settings: Settings,
    utc_dt: datetime,
) -> tuple[str, str, float, float, float, list[float], dict[str, tuple[float, bool]]]:
    """Compute sidereal Ascendant, cusps, and planetary positions using Swiss Ephemeris."""
    # pyrefly: ignore[missing-import]
    import swisseph as swe

    ayanamsha_map = {
        "lahiri": swe.SIDM_LAHIRI,
        "true_citra": swe.SIDM_TRUE_CITRA,
        "raman": swe.SIDM_RAMAN,
        "kp": swe.SIDM_KRISHNAMURTI,
        "yukteshwar": swe.SIDM_YUKTESHWAR,
    }

    ephe_mode_flag = swe.FLG_MOSEPH
    ephe_source = f"Swiss Ephemeris v{swe.version} (Moshier)"
    if settings.ephemeris_data_path and Path(settings.ephemeris_data_path).exists():
        swe.set_ephe_path(settings.ephemeris_data_path)
        ephe_mode_flag = swe.FLG_SWIEPH
        ephe_source = f"Swiss Ephemeris v{swe.version} (Ephemeris files)"
    else:
        swe.set_ephe_path("")

    swe.set_sid_mode(ayanamsha_map[conventions.ayanamsha], 0.0, 0.0)
    ut_hour = utc_dt.hour + (utc_dt.minute / 60.0) + (utc_dt.second / 3600.0)
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)
    ayanamsha_deg = float(swe.get_ayanamsa_ut(jd_ut))

    hsys_bytes = b"P" if conventions.house_system == "placidus" else b"O"
    cusps_tuple, ascmc = swe.houses_ex(
        jd_ut,
        request.location.latitude,
        request.location.longitude,
        hsys_bytes,
        swe.FLG_SIDEREAL | ephe_mode_flag,
    )
    asc_lon = float(ascmc[0]) % 360.0
    cusps = [float(c) % 360.0 for c in cusps_tuple[:12]]

    node_id = swe.MEAN_NODE if conventions.lunar_node == "mean" else swe.TRUE_NODE
    pids = {
        "Sun": swe.SUN,
        "Moon": swe.MOON,
        "Mars": swe.MARS,
        "Mercury": swe.MERCURY,
        "Jupiter": swe.JUPITER,
        "Venus": swe.VENUS,
        "Saturn": swe.SATURN,
        "Rahu": node_id,
    }
    flags = ephe_mode_flag | swe.FLG_SIDEREAL | swe.FLG_SPEED
    planet_raw: dict[str, tuple[float, bool]] = {}
    for p_name, pid in pids.items():
        res, _ = swe.calc_ut(jd_ut, pid, flags)
        lon = float(res[0]) % 360.0
        retro = True if p_name == "Rahu" else (float(res[3]) < 0.0)
        planet_raw[p_name] = (lon, retro)
    planet_raw["Ketu"] = ((planet_raw["Rahu"][0] + 180.0) % 360.0, True)

    return ephe_source, str(swe.version), float(jd_ut), ayanamsha_deg, asc_lon, cusps, planet_raw


def calculate_kundli(
    request: GenerateKundliRequest,
    conventions: CalculationConventions,
    settings: Settings,
) -> tuple[CalculationMetadata, ChartData, list[str]]:
    """Run deterministic Vedic chart calculation using configured ephemeris engine."""
    if settings.ephemeris_provider == "licensed_api":
        raise NotImplementedError(
            "External licensed astrology API provider is selected but not configured with a vendor adapter."
        )

    warnings: list[str] = []
    if not conventions.reviewer_confirmed:
        warnings.append(
            "Calculation conventions are currently provisional and pending Vedic astrology reviewer confirmation."
        )

    resolved_tz = resolve_timezone(request.location.latitude, request.location.longitude)
    tz_to_use = request.location.timezone or resolved_tz

    time_warning: str | None = None
    effective_time = request.birth_time
    if request.birth_time_status == "unknown":
        effective_time = "12:00:00"
        time_warning = (
            "Birth time is UNKNOWN. Calculated using 12:00:00 local noon reference; "
            "Ascendant (Lagna), House cusps, Navamsa (D9) Lagna, and Moon/Dasha boundaries may be unreliable."
        )
        warnings.append(time_warning)
    elif request.birth_time_status == "approximate":
        time_warning = (
            "Birth time is marked APPROXIMATE. Time-sensitive elements (Lagna, house cusps, and D9 chart) "
            "should be treated with caution."
        )
        warnings.append(time_warning)

    assert effective_time is not None
    local_dt, utc_dt, utc_offset = convert_local_to_utc(request.birth_date, effective_time, tz_to_use)

    if settings.ephemeris_provider == "pyswisseph":
        source_name, engine_ver, jd_ut, ayanamsha_deg, asc_lon, cusps, planet_raw = _calculate_with_pyswisseph(
            request, conventions, settings, utc_dt
        )
    else:
        source_name, engine_ver, jd_ut, ayanamsha_deg, asc_lon, cusps, planet_raw = _calculate_with_skyfield(
            request, conventions, settings, utc_dt
        )

    asc_sign_num = int(asc_lon // 30.0) + 1
    asc_deg_in_sign = asc_lon % 30.0
    asc_nak, asc_pada, _, _ = get_nakshatra_and_pada(asc_lon)
    d9_asc_sign_num = get_navamsa_sign_num(asc_lon)

    def assign_house(planet_lon: float) -> int:
        p_sign_num = int((planet_lon % 360.0) // 30.0) + 1
        if conventions.house_system == "whole_sign":
            return ((p_sign_num - asc_sign_num) % 12) + 1
        if conventions.house_system == "equal_lagna":
            return int(((planet_lon - asc_lon) % 360.0) // 30.0) + 1
        for idx in range(12):
            c_start = cusps[idx] % 360.0
            c_end = cusps[(idx + 1) % 12] % 360.0
            if c_start <= c_end:
                if c_start <= planet_lon < c_end:
                    return idx + 1
            else:
                if planet_lon >= c_start or planet_lon < c_end:
                    return idx + 1
        return ((p_sign_num - asc_sign_num) % 12) + 1

    ordered_bodies = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    sun_lon = planet_raw["Sun"][0]
    moon_lon = planet_raw["Moon"][0]

    planets: list[PlanetPosition] = []
    for name in ordered_bodies:
        lon, retro = planet_raw[name]
        sign_num = int(lon // 30.0) + 1
        deg_in_sign = lon % 30.0
        nak, pada, _, _ = get_nakshatra_and_pada(lon)
        threshold = COMBUST_THRESHOLDS.get(name)
        is_combust = bool(threshold is not None and angular_diff(lon, sun_lon) <= threshold)
        planets.append(
            PlanetPosition(
                name=name,
                longitude=round(lon, 6),
                sign=SIGNS[sign_num - 1],
                sign_num=sign_num,
                degree_in_sign=round(deg_in_sign, 6),
                degree_dms=format_dms(deg_in_sign),
                house=assign_house(lon),
                nakshatra=nak,
                pada=pada,
                retrograde=retro,
                is_combust=is_combust,
            )
        )

    d1_houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    d9_houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    abbr = {
        "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me",
        "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
    }
    for p in planets:
        label = f"{abbr[p.name]}{'(R)' if p.retrograde and p.name not in ('Rahu', 'Ketu') else ''}"
        d1_houses[p.house].append(label)
        p_d9_sign = get_navamsa_sign_num(p.longitude)
        p_d9_house = ((p_d9_sign - d9_asc_sign_num) % 12) + 1
        d9_houses[p_d9_house].append(label)

    moon_nak, moon_pada, moon_nak_idx, frac_elapsed = get_nakshatra_and_pada(moon_lon)
    start_dasha_idx = moon_nak_idx % 9
    first_lord, first_total_years = DASHA_SEQUENCE[start_dasha_idx]
    remaining_fraction = max(0.0, 1.0 - frac_elapsed)
    balance_years = first_total_years * remaining_fraction
    year_days = float(conventions.dasha_year_days)

    dasha_periods: list[DashaPeriod] = []
    cursor_dt = local_dt
    for offset in range(9):
        idx = (start_dasha_idx + offset) % 9
        lord, full_years = DASHA_SEQUENCE[idx]
        dur_years = balance_years if offset == 0 else float(full_years)
        end_dt = cursor_dt + timedelta(days=dur_years * year_days)
        dasha_periods.append(
            DashaPeriod(
                lord=lord,
                start_date=cursor_dt.strftime("%Y-%m-%d"),
                end_date=end_dt.strftime("%Y-%m-%d"),
                duration_years=round(dur_years, 2),
            )
        )
        cursor_dt = end_dt

    moon_sign = next(p.sign for p in planets if p.name == "Moon")
    sun_sign = next(p.sign for p in planets if p.name == "Sun")

    meta = CalculationMetadata(
        source=source_name,
        version=engine_ver,
        conventions=conventions.model_dump(mode="json"),
        calculated_at_utc=datetime.now(timezone.utc),
        local_datetime_iso=local_dt.isoformat(),
        utc_datetime_iso=utc_dt.isoformat(),
        timezone=tz_to_use,
        utc_offset=utc_offset,
        julian_day_ut=round(jd_ut, 6),
        ayanamsha_value_deg=round(ayanamsha_deg, 6),
        time_reliability_warning=time_warning,
    )

    chart = ChartData(
        ascendant_sign=SIGNS[asc_sign_num - 1],
        ascendant_sign_num=asc_sign_num,
        ascendant_degree=round(asc_deg_in_sign, 6),
        ascendant_degree_dms=format_dms(asc_deg_in_sign),
        ascendant_nakshatra=asc_nak,
        ascendant_pada=asc_pada,
        moon_sign=moon_sign,
        moon_nakshatra=moon_nak,
        moon_pada=moon_pada,
        sun_sign=sun_sign,
        planets=planets,
        d1_houses=d1_houses,
        d9_houses=d9_houses,
        d9_ascendant_sign_num=d9_asc_sign_num,
        vimshottari_dasha=dasha_periods,
        dasha_balance_note=(
            f"Balance of {first_lord} Mahadasha at birth: {balance_years:.2f} years "
            f"(Moon in {moon_nak}, Pada {moon_pada})."
        ),
    )
    return meta, chart, warnings


def build_full_report_data(
    birth_date_val,
    location,
    calc_meta: CalculationMetadata,
    chart_data: ChartData,
    conventions: CalculationConventions,
    settings: Settings,
) -> dict:
    """Compute all extended Vedic tables deterministically for the multi-page English report."""
    from app.services.vedic_tables import (
        DASHA_ORDER,
        DASHA_YEARS,
        FAVOURABLE_BY_RASHI,
        GHATAK_BY_RASHI,
        NAKSHATRA_GANA,
        NAKSHATRA_LORDS,
        NAKSHATRA_NADI,
        NAKSHATRA_NAMES,
        NAKSHATRA_PAYA,
        NAKSHATRA_YONI,
        PLANET_ABBR,
        RASHI_VARNA,
        RASHI_VASHYA,
        SHODASHVARGA_DEFS,
        SIGN_LORDS,
        SIGN_NAMES,
        compute_ashtakavarga,
        compute_chara_dasha,
        compute_maitri,
        compute_panchang,
        compute_sade_sati_periods,
        compute_shadbala_and_bhavabala,
        compute_sunrise_sunset,
        compute_varshaphal,
        compute_western_aspect,
        compute_yogini_dasha,
        format_dms_colon,
        format_ghati_pal,
        get_kp_lords,
        get_varga_sign_num,
    )

    local_dt = datetime.fromisoformat(calc_meta.local_datetime_iso)
    utc_dt = datetime.fromisoformat(calc_meta.utc_datetime_iso)
    ts, eph = _get_skyfield_env(settings.ephemeris_data_path)
    t_sf = ts.from_datetime(utc_dt)
    jd_tt = float(t_sf.tt)
    eps_deg = _mean_obliquity_deg(jd_tt)

    planet_lons = {p.name: p.longitude for p in chart_data.planets}
    planet_retro = {p.name: p.retrograde for p in chart_data.planets}
    planet_sign_nums = {p.name: p.sign_num for p in chart_data.planets}
    asc_lon = ((chart_data.ascendant_sign_num - 1) * 30.0) + chart_data.ascendant_degree
    asc_sign_num = chart_data.ascendant_sign_num
    moon_lon = planet_lons["Moon"]
    sun_lon = planet_lons["Sun"]

    # Sidereal Time (RAMC) & LMT corrections
    gast_hours = float(t_sf.gast)
    ramc_deg = (gast_hours * 15.0 + location.longitude) % 360.0
    sidereal_hours = ramc_deg / 15.0
    sh = int(sidereal_hours)
    sm = int((sidereal_hours - sh) * 60.0)
    ss = int(round((((sidereal_hours - sh) * 60.0) - sm) * 60.0)) % 60

    tz_offset_hours = (local_dt.utcoffset().total_seconds() / 3600.0) if local_dt.utcoffset() else 5.5
    std_lon = tz_offset_hours * 15.0
    lmt_diff_min = (location.longitude - std_lon) * 4.0
    lmt_dt = local_dt + timedelta(minutes=lmt_diff_min)
    sign_lmt = "-" if lmt_diff_min < 0 else "+"
    abs_sec_lmt = abs(int(round(lmt_diff_min * 60)))
    lh, lrem = divmod(abs_sec_lmt, 3600)
    lm, ls = divmod(lrem, 60)

    sunrise_str, sunset_str, day_dur_str, isht_ghati = compute_sunrise_sunset(
        local_dt, location.latitude, location.longitude, ts, eph
    )
    is_day_birth = sunrise_str <= local_dt.strftime("%H:%M:%S") <= sunset_str
    panchang = compute_panchang(sun_lon, moon_lon, local_dt)

    # Moon Nakshatra & Dasha Balance (Y M D)
    _, moon_pada, moon_nak_idx, frac_elapsed = get_nakshatra_and_pada(moon_lon)
    moon_sign_idx = planet_sign_nums["Moon"] - 1
    first_lord = NAKSHATRA_LORDS[moon_nak_idx]
    rem_years_float = DASHA_YEARS[first_lord] * max(0.0, 1.0 - frac_elapsed)
    by = int(rem_years_float)
    bm = int((rem_years_float - by) * 12)
    bd = int(round((((rem_years_float - by) * 12) - bm) * 30))
    dasha_bal_ymd = f"{first_lord} {by}Y {bm}M {bd}D"

    # Numerology Bhagyank (sum of DOB digits)
    dob_digits = [int(ch) for ch in birth_date_val.strftime("%d%m%Y") if ch.isdigit()]
    bhagyank = sum(dob_digits)
    while bhagyank > 9:
        bhagyank = sum(int(c) for c in str(bhagyank))

    # Tropical Sun sign
    sun_trop_sign_idx = int(((sun_lon + calc_meta.ayanamsha_value_deg) % 360.0) // 30.0)

    avakahada = {
        "paya": NAKSHATRA_PAYA[moon_nak_idx],
        "varna": RASHI_VARNA[moon_sign_idx],
        "yoni": NAKSHATRA_YONI[moon_nak_idx],
        "gana": NAKSHATRA_GANA[moon_nak_idx],
        "vashya": RASHI_VASHYA[moon_sign_idx],
        "nadi": NAKSHATRA_NADI[moon_nak_idx],
        "dasha_balance": dasha_bal_ymd,
        "lagna": SIGN_NAMES[asc_sign_num - 1],
        "lagna_lord": SIGN_LORDS[asc_sign_num - 1],
        "rashi": SIGN_NAMES[moon_sign_idx],
        "rashi_lord": SIGN_LORDS[moon_sign_idx],
        "nakshatra_pada": f"{NAKSHATRA_NAMES[moon_nak_idx]} - {moon_pada}",
        "nakshatra_lord": first_lord,
        "julian_day": int(round(calc_meta.julian_day_ut)),
        "sun_sign_indian": SIGN_NAMES[planet_sign_nums["Sun"] - 1],
        "sun_sign_western": SIGN_NAMES[sun_trop_sign_idx],
        "ayanamsha": format_dms_colon(calc_meta.ayanamsha_value_deg),
        "ayanamsha_name": conventions.ayanamsha.replace("_", " ").title(),
        "obliquity": format_dms_colon(eps_deg),
        "sidereal_time": f"{sh:02d}:{sm:02d}:{ss:02d}",
    }

    personal = {
        "weekday": panchang["weekday"],
        "ishtakala": format_ghati_pal(isht_ghati),
        "tz_hours": f"{tz_offset_hours:+.2f}".rstrip("0").rstrip(".") if tz_offset_hours != 5.5 else "+5.5",
        "lat_dms": f"{abs(location.latitude):.2f} {'N' if location.latitude >= 0 else 'S'}",
        "lon_dms": f"{abs(location.longitude):.2f} {'E' if location.longitude >= 0 else 'W'}",
        "lmt_corr": f"{sign_lmt}{lh:02d}:{lm:02d}:{ls:02d}",
        "war_corr": "00:00:00",
        "lmt_time": lmt_dt.strftime("%I:%M:%S %p"),
        "gmt_time": utc_dt.strftime("%I:%M:%S %p"),
        "tithi": panchang["tithi"],
        "hindu_day": panchang["weekday"],
        "paksha": panchang["paksha"],
        "yoga": panchang["yoga"],
        "karana": panchang["karana"],
        "sunrise": sunrise_str,
        "sunset": sunset_str,
        "day_duration": day_dur_str,
        "bhagyank": bhagyank,
    }

    favourable = FAVOURABLE_BY_RASHI[moon_sign_idx]
    ghatak = GHATAK_BY_RASHI[moon_sign_idx]

    # Bhava Chalit cusps (Sripati/Porphyry)
    asc_t, mc_t = _compute_tropical_asc_and_mc(ramc_deg, eps_deg, location.latitude)
    mid_cusps = _porphyry_cusps((asc_t - calc_meta.ayanamsha_value_deg) % 360.0, (mc_t - calc_meta.ayanamsha_value_deg) % 360.0)
    chalit_rows = []
    for i in range(12):
        prev_mid = mid_cusps[(i - 1) % 12]
        cur_mid = mid_cusps[i]
        span = (cur_mid - prev_mid) % 360.0
        start_lon = (prev_mid + span / 2.0) % 360.0
        s_sign = SIGN_NAMES[int(start_lon // 30.0)]
        m_sign = SIGN_NAMES[int(cur_mid // 30.0)]
        chalit_rows.append({
            "house": i + 1,
            "start_sign": s_sign,
            "start_deg": format_dms_colon(start_lon % 30.0),
            "mid_sign": m_sign,
            "mid_deg": format_dms_colon(cur_mid % 30.0),
            "start_lon": start_lon,
            "mid_lon": cur_mid,
        })

    # Ashtakavarga & Prastarashtakavarga
    ashtak = compute_ashtakavarga(planet_sign_nums, asc_sign_num)

    # Full 81 Vimshottari Mahadasha -> Antardasha sub-periods
    year_days = float(conventions.dasha_year_days)
    start_d_idx = DASHA_ORDER.index(first_lord)
    vim_full_blocks = []
    m_cur = local_dt
    for m_off in range(9):
        m_lord = DASHA_ORDER[(start_d_idx + m_off) % 9]
        full_m_yrs = DASHA_YEARS[m_lord]
        m_dur_yrs = rem_years_float if m_off == 0 else float(full_m_yrs)
        m_end = m_cur + timedelta(days=m_dur_yrs * year_days)

        # Antardasha starts from Mahadasha lord; if first Mahadasha, skip antars before birth
        a_start_idx = DASHA_ORDER.index(m_lord)
        antar_rows = []
        a_cur_full = m_end - timedelta(days=full_m_yrs * year_days)
        for a_off in range(9):
            a_lord = DASHA_ORDER[(a_start_idx + a_off) % 9]
            a_dur_yrs = full_m_yrs * (DASHA_YEARS[a_lord] / 120.0)
            a_end_full = a_cur_full + timedelta(days=a_dur_yrs * year_days)
            if m_off == 0 and a_end_full <= local_dt:
                antar_rows.append((a_lord, "00-00-00"))
            else:
                antar_rows.append((a_lord, a_end_full.strftime("%d-%m-%y")))
            a_cur_full = a_end_full

        vim_full_blocks.append({
            "lord": m_lord,
            "years": full_m_yrs,
            "start": m_cur.strftime("%d-%m-%y"),
            "end": m_end.strftime("%d-%m-%y"),
            "start_long": m_cur.strftime("%b %d, %Y"),
            "end_long": m_end.strftime("%b %d, %Y"),
            "antars": antar_rows,
        })
        m_cur = m_end

    # Manglik Dosha check (Mars in houses 1, 2, 4, 7, 8, 12 from Lagna or Moon)
    mars_house_lagna = next(p.house for p in chart_data.planets if p.name == "Mars")
    mars_house_moon = ((planet_sign_nums["Mars"] - planet_sign_nums["Moon"]) % 12) + 1
    manglik_lagna = mars_house_lagna in (1, 2, 4, 7, 8, 12)
    manglik_moon = mars_house_moon in (1, 2, 4, 7, 8, 12)

    # Kaalsarp Dosha check (all 7 visible planets strictly on one arc between Rahu and Ketu)
    rahu_l = planet_lons["Rahu"]
    ketu_l = planet_lons["Ketu"]
    vis_lons = [planet_lons[p] for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    arc1 = all(((l - rahu_l) % 360.0) < ((ketu_l - rahu_l) % 360.0) for l in vis_lons)
    arc2 = all(((l - ketu_l) % 360.0) < ((rahu_l - ketu_l) % 360.0) for l in vis_lons)
    has_kaalsarp = arc1 or arc2

    # Shani Sade Sati & Panoti
    sade_sati = compute_sade_sati_periods(
        planet_sign_nums["Moon"], birth_date_val, calc_meta.ayanamsha_value_deg, ts, eph
    )

    # Varshaphal (Tajika Annual Chart)
    varshaphal = compute_varshaphal(
        sun_lon, utc_dt, location.latitude, location.longitude, calc_meta.timezone,
        calc_meta.ayanamsha_value_deg, asc_sign_num, ts, eph
    )

    # Yogini Dasha
    yogini = compute_yogini_dasha(moon_nak_idx, frac_elapsed, local_dt, year_days)

    # Jaimini Karakas, Karakamsha, Swamsha, Avasthas, Chara Dasha
    seven_karaka_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    sorted_by_deg = sorted(seven_karaka_planets, key=lambda n: planet_lons[n] % 30.0, reverse=True)
    karaka_labels = ["Atmakaraka", "Amatyakaraka", "Bhratrukaraka", "Matrukaraka", "Pitrukaraka", "Gnatikaraka", "Darakaraka"]
    sthira_karakas = ["Sun", "Mercury", "Mars", "Moon", "Jupiter", "Saturn", "Venus"]
    jaimini_karakas = [
        {"karaka": lbl, "sthira": st, "chara": ch}
        for lbl, st, ch in zip(karaka_labels, sthira_karakas, sorted_by_deg)
    ]
    atmakaraka = sorted_by_deg[0]
    ak_navamsa_sign = get_varga_sign_num(planet_lons[atmakaraka], 9)
    karakamsha_houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    swamsha_houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for p in chart_data.planets:
        lbl = PLANET_ABBR[p.name]
        h_k = ((p.sign_num - ak_navamsa_sign) % 12) + 1
        karakamsha_houses[h_k].append(lbl)
        p_d9_s = get_varga_sign_num(p.longitude, 9)
        h_s = ((p_d9_s - ak_navamsa_sign) % 12) + 1
        swamsha_houses[h_s].append(lbl)

    avasthas = []
    for p in chart_data.planets[:7]:
        deg = p.degree_in_sign
        is_odd_sign = (p.sign_num % 2 == 1)
        idx_b = min(4, int(deg // 6.0))
        baladi_names = ["Bala (Infant)", "Kumara (Youth)", "Yuva (Adult)", "Vriddha (Aged)", "Mrita (Dead)"]
        if not is_odd_sign:
            baladi_names = list(reversed(baladi_names))
        jagrat = "Jagrat (Awake)" if p.sign_num in (1, 4, 5, 7, 9, 11) else "Sushupti (Asleep)"
        deeptadi = "Deepta (Bright)" if p.sign_num == planet_sign_nums["Moon"] else ("Swastha" if deg > 10 and deg < 20 else "Shanta (Calm)")
        avasthas.append({"planet": p.name, "jagrat": jagrat, "baladi": baladi_names[idx_b], "deeptadi": deeptadi})

    chara_dasha = compute_chara_dasha(asc_sign_num, planet_sign_nums, local_dt)

    # Current Transits (Gochar) as of generation UTC date
    now_utc = datetime.now(timezone.utc)
    if now_utc.year > 2050:
        now_utc = datetime(2050, 1, 1, 12, 0, tzinfo=timezone.utc)
    t_now = ts.from_datetime(now_utc)
    ay_now = _compute_ayanamsha_deg(conventions.ayanamsha, t_now, eph["earth"], float(t_now.tt))
    gochar_bodies = {
        "Sun": "sun", "Moon": "moon", "Mars": "mars", "Mercury": "mercury",
        "Jupiter": "jupiter barycenter", "Venus": "venus", "Saturn": "saturn barycenter",
    }
    gochar = []
    for p_name, key in gochar_bodies.items():
        _, l_g, _ = eph["earth"].at(t_now).observe(eph[key]).apparent().ecliptic_latlon("date")
        sid_g = (float(l_g.degrees) - ay_now) % 360.0
        s_g = int(sid_g // 30.0) + 1
        h_from_moon = ((s_g - planet_sign_nums["Moon"]) % 12) + 1
        gochar.append({"planet": p_name, "sign": SIGN_NAMES[s_g - 1], "house_from_moon": h_from_moon})
    rahu_now = (_mean_lunar_node_trop(float(t_now.tt)) - ay_now) % 360.0
    ketu_now = (rahu_now + 180.0) % 360.0
    for n_name, n_lon in (("Rahu", rahu_now), ("Ketu", ketu_now)):
        s_g = int(n_lon // 30.0) + 1
        h_from_moon = ((s_g - planet_sign_nums["Moon"]) % 12) + 1
        gochar.append({"planet": n_name, "sign": SIGN_NAMES[s_g - 1], "house_from_moon": h_from_moon})

    # Lal Kitab Table & Dasha (house-based planets from Lagna)
    lk_benefic_houses = {
        "Sun": {1, 2, 5, 9, 11}, "Moon": {1, 2, 4, 7, 9}, "Mars": {1, 3, 6, 10, 11},
        "Mercury": {1, 2, 4, 5, 7, 10}, "Jupiter": {1, 2, 4, 5, 8, 9, 12}, "Venus": {1, 2, 3, 4, 7, 12},
        "Saturn": {1, 3, 7, 10, 11}, "Rahu": {3, 4, 6}, "Ketu": {6, 9, 12},
    }
    lk_planets = []
    for p in chart_data.planets:
        lk_planets.append({
            "planet": p.name,
            "sign": SIGN_NAMES[p.sign_num - 1],
            "house": p.house,
            "sleeping": "No" if p.house in (1, 4, 7, 10) else "Yes",
            "awakener": "Yes" if p.house == 10 else "No",
            "nature": "Benefic" if p.house in lk_benefic_houses.get(p.name, set()) else "Malefic",
        })
    lk_cycle = [("Saturn", 6), ("Rahu", 6), ("Ketu", 3), ("Jupiter", 6), ("Sun", 2), ("Moon", 1), ("Venus", 3), ("Mars", 6), ("Mercury", 2)]
    lk_dashas = []
    lk_cur = local_dt
    for round_i in range(3):
        for l_lord, l_yrs in lk_cycle:
            l_end = datetime(lk_cur.year + l_yrs, lk_cur.month, min(28, lk_cur.day), tzinfo=lk_cur.tzinfo)
            lk_dashas.append({
                "lord": l_lord,
                "years": l_yrs,
                "start": lk_cur.strftime("%d/%m/%Y"),
                "end": l_end.strftime("%d/%m/%Y"),
            })
            lk_cur = l_end

    # Shodashvarga (16 Divisional Charts)
    varga_table_signs = []
    varga_table_houses = []
    varga_charts = []
    for idx_v, (code, label, desc) in enumerate(SHODASHVARGA_DEFS, 1):
        div_num = int(code[1:])
        asc_v = get_varga_sign_num(asc_lon, div_num)
        sign_row = {"num": idx_v, "code": code, "name": label, "asc": asc_v}
        house_row = {"num": idx_v, "code": code, "name": label, "asc": 1}
        v_houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
        for p in chart_data.planets:
            p_v = get_varga_sign_num(p.longitude, div_num)
            p_h = ((p_v - asc_v) % 12) + 1
            sign_row[p.name] = p_v
            house_row[p.name] = p_h
            v_houses[p_h].append(PLANET_ABBR[p.name])
        varga_table_signs.append(sign_row)
        varga_table_houses.append(house_row)
        varga_charts.append({"code": code, "title": f"{label} — {desc}", "asc_sign_num": asc_v, "houses": v_houses})

    # KP System (using KP New ayanamsha offset)
    kp_ay = _compute_ayanamsha_deg("kp", t_sf, eph["earth"], jd_tt)
    kp_delta = calc_meta.ayanamsha_value_deg - kp_ay  # shift from active ayanamsha to KP
    kp_cusps = []
    for c_row in chalit_rows:
        c_kp_lon = (c_row["start_lon"] + kp_delta) % 360.0
        s_l, st_l, sb_l, ssb_l = get_kp_lords(c_kp_lon)
        kp_cusps.append({
            "house": c_row["house"],
            "deg": f"{c_kp_lon:06.2f}°",
            "sign_lord": s_l, "star_lord": st_l, "sub_lord": sb_l, "sub_sub_lord": ssb_l,
        })
    kp_planets = []
    for p in chart_data.planets:
        p_kp_lon = (p.longitude + kp_delta) % 360.0
        s_l, st_l, sb_l, ssb_l = get_kp_lords(p_kp_lon)
        kp_planets.append({
            "planet": p.name,
            "deg": f"{p_kp_lon:06.2f}°",
            "sign_lord": s_l, "star_lord": st_l, "sub_lord": sb_l, "sub_sub_lord": ssb_l,
        })

    # Maitri, Shadbala, Bhavabala, Western Aspects
    maitri = compute_maitri(planet_sign_nums)
    strength = compute_shadbala_and_bhavabala(
        planet_lons, planet_retro, planet_sign_nums, asc_lon,
        (mc_t - calc_meta.ayanamsha_value_deg) % 360.0,
        ashtak["bhinna"], maitri, local_dt, is_day_birth,
    )

    p_order_9 = [p.name for p in chart_data.planets]
    western_p2p: dict[str, dict[str, str]] = {}
    for p1 in p_order_9:
        p1_w = {}
        for p2 in p_order_9:
            val = "—" if p1 == p2 else compute_western_aspect(planet_lons[p1], planet_lons[p2])
            p1_w[p2] = val.replace(" (", "\n(")
        western_p2p[p1] = p1_w
    western_bhava = {
        p1: {h_r["house"]: compute_western_aspect(planet_lons[p1], h_r["mid_lon"]).replace(" (", "\n(") for h_r in chalit_rows}
        for p1 in p_order_9
    }
    western_kp = {
        p1: {h_r["house"]: compute_western_aspect(planet_lons[p1], (h_r["start_lon"] + kp_delta) % 360.0).replace(" (", "\n(") for h_r in chalit_rows}
        for p1 in p_order_9
    }

    return {
        "avakahada": avakahada,
        "personal": personal,
        "favourable": favourable,
        "ghatak": ghatak,
        "chalit_rows": chalit_rows,
        "ashtak": ashtak,
        "vim_full_blocks": vim_full_blocks,
        "manglik": {"from_lagna": manglik_lagna, "from_moon": manglik_moon, "mars_h_lagna": mars_house_lagna, "mars_h_moon": mars_house_moon},
        "kaalsarp": {"present": has_kaalsarp},
        "sade_sati": sade_sati,
        "varshaphal": varshaphal,
        "yogini": yogini,
        "jaimini": {
            "atmakaraka": atmakaraka,
            "karakamsha_sign": ak_navamsa_sign,
            "karakamsha_houses": karakamsha_houses,
            "swamsha_houses": swamsha_houses,
            "karakas": jaimini_karakas,
            "avasthas": avasthas,
            "chara_dasha": chara_dasha,
        },
        "gochar": gochar,
        "lal_kitab": {"planets": lk_planets, "dashas": lk_dashas},
        "shodashvarga": {"signs": varga_table_signs, "houses": varga_table_houses, "charts": varga_charts},
        "kp": {"ayanamsha": format_dms_colon(kp_ay), "cusps": kp_cusps, "planets": kp_planets},
        "maitri": maitri,
        "strength": strength,
        "western_aspects": {"p2p": western_p2p, "bhava": western_bhava, "kp": western_kp},
    }
