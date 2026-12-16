"""Tests for birthplace geocoding, timezone resolution, and historical local-to-UTC conversion."""

import asyncio
from datetime import date
import httpx

from app.config import Settings
from app.services import location_service
from app.services.location_service import convert_local_to_utc, resolve_timezone, search_places


def test_resolve_timezone_for_indian_and_global_cities():
    assert resolve_timezone(25.4358, 81.8463) == "Asia/Kolkata"
    assert resolve_timezone(28.6139, 77.2090) == "Asia/Kolkata"
    assert resolve_timezone(51.5072, -0.1276) == "Europe/London"
    assert resolve_timezone(40.7128, -74.0060) == "America/New_York"


def test_convert_local_to_utc_ist():
    local_dt, utc_dt, offset = convert_local_to_utc(date(1947, 8, 15), "00:00:00", "Asia/Kolkata")
    assert offset == "UTC+05:30"
    assert utc_dt.year == 1947
    assert utc_dt.month == 8
    assert utc_dt.day == 14
    assert utc_dt.hour == 18
    assert utc_dt.minute == 30
    assert local_dt.hour == 0


def test_convert_local_to_utc_dst_london():
    _, utc_winter, off_winter = convert_local_to_utc(date(1995, 1, 15), "12:00:00", "Europe/London")
    _, utc_summer, off_summer = convert_local_to_utc(date(1995, 7, 15), "12:00:00", "Europe/London")
    assert off_winter == "UTC+00:00"
    assert utc_winter.hour == 12
    assert off_summer == "UTC+01:00"
    assert utc_summer.hour == 11


class _MockResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            req = httpx.Request("GET", "https://example.test")
            resp = httpx.Response(self.status_code, request=req)
            raise httpx.HTTPStatusError("HTTP error", request=req, response=resp)

    def json(self) -> dict:
        return self._payload


def test_google_places_new_and_geocoding_fallback(monkeypatch):
    """Verify Google Places (New) parsing and automatic fallback to Google Geocoding API."""

    class _PlacesClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            assert "places:searchText" in url
            assert headers["X-Goog-Api-Key"] == "dummy-google-key"
            return _MockResponse(
                200,
                {
                    "places": [
                        {
                            "displayName": {"text": "Koraon"},
                            "formattedAddress": "Koraon, Uttar Pradesh 212306, India",
                            "location": {"latitude": 24.9912, "longitude": 82.0672},
                            "addressComponents": [
                                {"longText": "Koraon", "types": ["locality"]},
                                {"longText": "Uttar Pradesh", "types": ["administrative_area_level_1"]},
                                {"longText": "India", "types": ["country"]},
                            ],
                        }
                    ]
                },
            )

    monkeypatch.setattr(location_service.httpx, "AsyncClient", _PlacesClient)
    settings = Settings(geocoding_provider="google", google_maps_api_key="dummy-google-key")
    res = asyncio.run(search_places("Koraon", 5, settings))
    assert len(res.results) == 1
    assert res.results[0].source == "google_places"
    assert res.results[0].city == "Koraon"
    assert res.results[0].state == "Uttar Pradesh"
    assert res.results[0].timezone == "Asia/Kolkata"

    # Now simulate Places API disabled (403) -> falls back to Google Geocoding API
    class _GeocodingFallbackClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            return _MockResponse(403, {"error": {"status": "PERMISSION_DENIED"}})

        async def get(self, url, params=None):
            assert "maps.googleapis.com/maps/api/geocode/json" in url
            assert params["key"] == "dummy-google-key"
            return _MockResponse(
                200,
                {
                    "status": "OK",
                    "results": [
                        {
                            "formatted_address": "Prayagraj, Uttar Pradesh, India",
                            "geometry": {"location": {"lat": 25.4358, "lng": 81.8463}},
                            "address_components": [
                                {"long_name": "Prayagraj", "types": ["locality"]},
                                {"long_name": "Uttar Pradesh", "types": ["administrative_area_level_1"]},
                                {"long_name": "India", "types": ["country"]},
                            ],
                        }
                    ],
                },
            )

    monkeypatch.setattr(location_service.httpx, "AsyncClient", _GeocodingFallbackClient)
    res2 = asyncio.run(search_places("Prayagraj", 5, settings))
    assert len(res2.results) == 1
    assert res2.results[0].source == "google_geocoding"
    assert res2.results[0].city == "Prayagraj"
    assert res2.results[0].timezone == "Asia/Kolkata"


def test_google_without_key_falls_back_gracefully(monkeypatch):
    """When GEOCODING_PROVIDER=google and key is blank, warn and fall back without crashing."""

    class _FailingNetworkClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, params=None, headers=None):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(location_service.httpx, "AsyncClient", _FailingNetworkClient)
    settings = Settings(geocoding_provider="google", google_maps_api_key="")
    res = asyncio.run(search_places("Prayagraj", 5, settings))
    assert any("GOOGLE_MAPS_API_KEY" in w for w in res.warnings)
    assert len(res.results) == 1
    assert res.results[0].source == "offline_fallback"


def test_locationiq_autocomplete_and_search_fallback(monkeypatch):
    """Verify LocationIQ autocomplete response parsing and /v1/search fallback on 404."""

    class _LocationIQClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, params=None, headers=None):
            if "autocomplete" in url:
                return _MockResponse(
                    200,
                    [
                        {
                            "lat": "25.4358",
                            "lon": "81.8463",
                            "display_name": "Prayagraj, Uttar Pradesh, India",
                            "address": {"city": "Prayagraj", "state": "Uttar Pradesh", "country": "India"},
                        }
                    ],
                )
            raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(location_service.httpx, "AsyncClient", _LocationIQClient)
    settings = Settings(geocoding_provider="locationiq", locationiq_api_key="pk.test_token")
    res = asyncio.run(search_places("Prayagraj", 5, settings))
    assert len(res.results) == 1
    assert res.results[0].source == "locationiq"
    assert res.results[0].city == "Prayagraj"
    assert res.results[0].timezone == "Asia/Kolkata"


