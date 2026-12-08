"""Tests for birthplace timezone resolution and historical local-to-UTC conversion."""

from datetime import date
from app.services.location_service import convert_local_to_utc, resolve_timezone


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
