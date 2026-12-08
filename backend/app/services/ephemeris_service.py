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
