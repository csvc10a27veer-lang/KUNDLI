"""Location geocoding and historical IANA timezone conversion service."""

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import httpx
from timezonefinder import TimezoneFinder

from app.config import Settings
from app.models.location import LocationCandidate, LocationSearchResponse

_tf = TimezoneFinder(in_memory=True)

# Curated fallback places used only if external geocoding is unreachable or offline mode is chosen.
_OFFLINE_PLACES: list[dict] = [
    {"city": "Prayagraj", "state": "Uttar Pradesh", "country": "India", "lat": 25.4358, "lon": 81.8463},
    {"city": "Varanasi", "state": "Uttar Pradesh", "country": "India", "lat": 25.3176, "lon": 82.9739},
    {"city": "Lucknow", "state": "Uttar Pradesh", "country": "India", "lat": 26.8467, "lon": 80.9462},
    {"city": "New Delhi", "state": "Delhi", "country": "India", "lat": 28.6139, "lon": 77.2090},
    {"city": "Mumbai", "state": "Maharashtra", "country": "India", "lat": 19.0760, "lon": 72.8777},
    {"city": "Kolkata", "state": "West Bengal", "country": "India", "lat": 22.5726, "lon": 88.3639},
    {"city": "Chennai", "state": "Tamil Nadu", "country": "India", "lat": 13.0827, "lon": 80.2707},
    {"city": "Bengaluru", "state": "Karnataka", "country": "India", "lat": 12.9716, "lon": 77.5946},
    {"city": "Hyderabad", "state": "Telangana", "country": "India", "lat": 17.3850, "lon": 78.4867},
    {"city": "Pune", "state": "Maharashtra", "country": "India", "lat": 18.5204, "lon": 73.8567},
    {"city": "Jaipur", "state": "Rajasthan", "country": "India", "lat": 26.9124, "lon": 75.7873},
    {"city": "Ahmedabad", "state": "Gujarat", "country": "India", "lat": 23.0225, "lon": 72.5714},
    {"city": "Patna", "state": "Bihar", "country": "India", "lat": 25.5941, "lon": 85.1376},
    {"city": "Ayodhya", "state": "Uttar Pradesh", "country": "India", "lat": 26.7922, "lon": 82.1998},
    {"city": "Mathura", "state": "Uttar Pradesh", "country": "India", "lat": 27.4924, "lon": 77.6737},
    {"city": "Haridwar", "state": "Uttarakhand", "country": "India", "lat": 29.9457, "lon": 78.1642},
    {"city": "Ujjain", "state": "Madhya Pradesh", "country": "India", "lat": 23.1765, "lon": 75.7885},
    {"city": "Bhopal", "state": "Madhya Pradesh", "country": "India", "lat": 23.2599, "lon": 77.4126},
    {"city": "Kanpur", "state": "Uttar Pradesh", "country": "India", "lat": 26.4499, "lon": 80.3319},
    {"city": "Agra", "state": "Uttar Pradesh", "country": "India", "lat": 27.1767, "lon": 78.0081},
    {"city": "London", "state": "England", "country": "United Kingdom", "lat": 51.5072, "lon": -0.1276},
    {"city": "New York", "state": "New York", "country": "United States", "lat": 40.7128, "lon": -74.0060},
    {"city": "Toronto", "state": "Ontario", "country": "Canada", "lat": 43.6532, "lon": -79.3832},
    {"city": "Singapore", "state": "Singapore", "country": "Singapore", "lat": 1.3521, "lon": 103.8198},
    {"city": "Dubai", "state": "Dubai", "country": "United Arab Emirates", "lat": 25.2048, "lon": 55.2708},
]


def resolve_timezone(latitude: float, longitude: float) -> str:
    """Resolve IANA timezone name from coordinates."""
    tz_name = _tf.timezone_at(lat=latitude, lng=longitude)
    if not tz_name:
        tz_name = _tf.closest_timezone_at(lat=latitude, lng=longitude)
    if not tz_name:
        raise ValueError("Unable to determine IANA time zone for the selected coordinates.")
    # Verify ZoneInfo recognizes it
    ZoneInfo(tz_name)
    return tz_name


def convert_local_to_utc(
    birth_date: date,
    birth_time_str: str,
    tz_name: str,
) -> tuple[datetime, datetime, str]:
    """Convert local birth date and time to UTC using IANA timezone rules.

    Returns (local_aware_dt, utc_aware_dt, utc_offset_label).
    """
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown IANA time zone: {tz_name}") from exc

    parts = [int(p) for p in birth_time_str.split(":")]
    hour = parts[0]
    minute = parts[1]
    second = parts[2] if len(parts) == 3 else 0

    naive_dt = datetime.combine(birth_date, time(hour=hour, minute=minute, second=second))
    local_dt = naive_dt.replace(tzinfo=tz)
    utc_dt = local_dt.astimezone(timezone.utc)

    offset = local_dt.utcoffset()
    total_seconds = int(offset.total_seconds()) if offset else 0
    sign = "+" if total_seconds >= 0 else "-"
    abs_sec = abs(total_seconds)
    off_h, rem = divmod(abs_sec, 3600)
    off_m = rem // 60
    offset_label = f"UTC{sign}{off_h:02d}:{off_m:02d}"
    return local_dt, utc_dt, offset_label


async def search_places(query: str, limit: int, settings: Settings) -> LocationSearchResponse:
    """Search for birthplaces using configured geocoding provider with safe fallback."""
    cleaned = query.strip()
    warnings: list[str] = []

    if settings.geocoding_provider == "google":
        if settings.google_maps_api_key.strip():
            try:
                return await _search_google(cleaned, limit, settings.google_maps_api_key.strip())
            except Exception:
                warnings.append("Google Maps search was unavailable; showing fallback results. Please verify coordinates.")
        else:
            warnings.append("Google Maps API key is not configured yet; using OpenStreetMap / offline fallback until GOOGLE_MAPS_API_KEY is set.")

    if settings.geocoding_provider == "locationiq":
        if settings.locationiq_api_key.strip():
            try:
                return await _search_locationiq(cleaned, limit, settings.locationiq_api_key.strip())
            except Exception:
                warnings.append("LocationIQ search was unavailable; showing fallback results. Please verify coordinates.")
        else:
            warnings.append("LocationIQ API key is not configured yet; using OpenStreetMap / offline fallback until LOCATIONIQ_API_KEY is set.")

    if settings.geocoding_provider == "opencage" and settings.opencage_api_key:
        try:
            return await _search_opencage(cleaned, limit, settings.opencage_api_key)
        except Exception:
            warnings.append("Primary geocoding service was unreachable; showing fallback results. Please verify coordinates.")

    if settings.geocoding_provider in ("nominatim", "google", "locationiq"):
        try:
            res = await _search_nominatim(cleaned, limit, settings.geocoding_user_agent)
            return LocationSearchResponse(query=res.query, results=res.results, warnings=warnings + res.warnings)
        except Exception:
            warnings.append("Online place search is temporarily unavailable; showing built-in major cities. Please verify coordinates.")

    # Offline fallback search
    q_lower = cleaned.lower()
    matches: list[LocationCandidate] = []
    for place in _OFFLINE_PLACES:
        haystack = f"{place['city']} {place['state']} {place['country']}".lower()
        if q_lower in haystack:
            tz = resolve_timezone(place["lat"], place["lon"])
            matches.append(
                LocationCandidate(
                    display_name=f"{place['city']}, {place['state']}, {place['country']}",
                    city=place["city"],
                    state=place["state"],
                    country=place["country"],
                    latitude=place["lat"],
                    longitude=place["lon"],
                    timezone=tz,
                    source="offline_fallback",
                )
            )
    return LocationSearchResponse(query=cleaned, results=matches[:limit], warnings=warnings)


def _extract_google_place_parts(
    components: list[dict],
    name_key: str,
    fallback_city: str,
) -> tuple[str, str, str]:
    """Extract (city, state, country) from Google Places/Geocoding address components."""
    by_type: dict[str, str] = {}
    for comp in components:
        val = str(comp.get(name_key) or "").strip()
        if not val:
            continue
        for t in comp.get("types", []):
            by_type.setdefault(t, val)

    city = (
        by_type.get("locality")
        or by_type.get("postal_town")
        or by_type.get("sublocality_level_1")
        or by_type.get("administrative_area_level_3")
        or by_type.get("administrative_area_level_2")
        or fallback_city
    )
    state = by_type.get("administrative_area_level_1") or ""
    country = by_type.get("country") or ""
    return city, state, country


async def _search_google(query: str, limit: int, api_key: str) -> LocationSearchResponse:
    """Search via Google Places API (New), falling back to Google Maps Geocoding API."""
    try:
        return await _search_google_places_new(query, limit, api_key)
    except Exception:
        return await _search_google_geocoding(query, limit, api_key)


async def _search_google_places_new(query: str, limit: int, api_key: str) -> LocationSearchResponse:
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.addressComponents,places.location",
    }
    body = {"textQuery": query, "maxResultCount": max(1, min(limit, 15))}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.post(url, json=body, headers=headers)
        resp.raise_for_status()
        payload = resp.json()

    results: list[LocationCandidate] = []
    for item in payload.get("places", [])[:limit]:
        loc = item.get("location") or {}
        if "latitude" not in loc or "longitude" not in loc:
            continue
        lat = float(loc["latitude"])
        lon = float(loc["longitude"])
        disp_title = str((item.get("displayName") or {}).get("text") or "").strip()
        city, state, country = _extract_google_place_parts(
            item.get("addressComponents") or [],
            name_key="longText",
            fallback_city=disp_title or query,
        )
        formatted = str(item.get("formattedAddress") or "").strip()
        display_name = formatted or ", ".join(p for p in [city, state, country] if p)
        tz = resolve_timezone(lat, lon)
        results.append(
            LocationCandidate(
                display_name=display_name,
                city=city,
                state=state,
                country=country,
                latitude=round(lat, 6),
                longitude=round(lon, 6),
                timezone=tz,
                source="google_places",
            )
        )
    return LocationSearchResponse(query=query, results=results, warnings=[])


async def _search_google_geocoding(query: str, limit: int, api_key: str) -> LocationSearchResponse:
    url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {"address": query, "key": api_key}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        payload = resp.json()

    status_val = payload.get("status")
    if status_val not in ("OK", "ZERO_RESULTS"):
        raise RuntimeError(f"Google Geocoding API returned status: {status_val}")

    results: list[LocationCandidate] = []
    for item in payload.get("results", [])[:limit]:
        loc = (item.get("geometry") or {}).get("location") or {}
        if "lat" not in loc or "lng" not in loc:
            continue
        lat = float(loc["lat"])
        lon = float(loc["lng"])
        city, state, country = _extract_google_place_parts(
            item.get("address_components") or [],
            name_key="long_name",
            fallback_city=query,
        )
        display_name = str(item.get("formatted_address") or ", ".join(p for p in [city, state, country] if p))
        tz = resolve_timezone(lat, lon)
        results.append(
            LocationCandidate(
                display_name=display_name,
                city=city,
                state=state,
                country=country,
                latitude=round(lat, 6),
                longitude=round(lon, 6),
                timezone=tz,
                source="google_geocoding",
            )
        )
    return LocationSearchResponse(query=query, results=results, warnings=[])


def _parse_osm_candidates(data: list[dict], query: str, source: str) -> list[LocationCandidate]:
    """Parse Nominatim / LocationIQ addressdetails payloads into LocationCandidate objects."""
    results: list[LocationCandidate] = []
    for item in data:
        lat = float(item["lat"])
        lon = float(item["lon"])
        addr = item.get("address", {})
        city = (
            addr.get("city")
            or addr.get("town")
            or addr.get("village")
            or addr.get("municipality")
            or addr.get("county")
            or addr.get("name")
            or item.get("name")
            or item.get("display_place")
            or query
        )
        state = addr.get("state") or addr.get("region") or ""
        country = addr.get("country") or ""
        tz = resolve_timezone(lat, lon)
        fallback_disp = ", ".join(p for p in [city, state, country] if p)
        results.append(
            LocationCandidate(
                display_name=item.get("display_name") or fallback_disp,
                city=city,
                state=state,
                country=country,
                latitude=round(lat, 6),
                longitude=round(lon, 6),
                timezone=tz,
                source=source,
            )
        )
    return results


async def _search_locationiq(query: str, limit: int, api_key: str) -> LocationSearchResponse:
    """Search via LocationIQ Autocomplete (with /v1/search fallback for full addresses)."""
    base_params = {
        "key": api_key,
        "q": query,
        "addressdetails": 1,
        "limit": max(1, min(limit, 15)),
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(
            "https://api.locationiq.com/v1/autocomplete",
            params={**base_params, "dedupe": 1},
        )
        if resp.status_code == 404:
            resp = await client.get(
                "https://us1.locationiq.com/v1/search",
                params={**base_params, "format": "json"},
            )
        if resp.status_code == 404:
            return LocationSearchResponse(query=query, results=[], warnings=[])
        resp.raise_for_status()
        data = resp.json()

    return LocationSearchResponse(
        query=query,
        results=_parse_osm_candidates(data if isinstance(data, list) else [], query, "locationiq"),
        warnings=[],
    )


async def _search_nominatim(query: str, limit: int, user_agent: str) -> LocationSearchResponse:
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": limit,
    }
    headers = {"User-Agent": user_agent}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(url, params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    return LocationSearchResponse(
        query=query,
        results=_parse_osm_candidates(data, query, "nominatim"),
        warnings=[],
    )


async def _search_opencage(query: str, limit: int, api_key: str) -> LocationSearchResponse:
    url = "https://api.opencagedata.com/geocode/v1/json"
    params = {"q": query, "key": api_key, "limit": limit, "no_annotations": 0}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        payload = resp.json()

    results: list[LocationCandidate] = []
    for item in payload.get("results", []):
        geom = item.get("geometry", {})
        lat = float(geom["lat"])
        lon = float(geom["lng"])
        comp = item.get("components", {})
        city = (
            comp.get("city")
            or comp.get("town")
            or comp.get("village")
            or comp.get("county")
            or query
        )
        state = comp.get("state") or ""
        country = comp.get("country") or ""
        tz = (
            item.get("annotations", {}).get("timezone", {}).get("name")
            or resolve_timezone(lat, lon)
        )
        results.append(
            LocationCandidate(
                display_name=item.get("formatted", f"{city}, {state}, {country}"),
                city=city,
                state=state,
                country=country,
                latitude=round(lat, 6),
                longitude=round(lon, 6),
                timezone=tz,
                source="opencage",
            )
        )
    return LocationSearchResponse(query=query, results=results, warnings=[])
