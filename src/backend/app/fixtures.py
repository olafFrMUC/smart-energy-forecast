"""Deterministic recorded-development fixtures; no provider or network access."""
from datetime import datetime, timedelta, timezone

from .adapters import LOCATIONS, REQUIRED_CARRIERS
from .forecast import ForecastInput, WeeklyForecaster

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def weather_payload(gap_hours: int = 0, locations=LOCATIONS):
    payload = {}
    for location_index, location in enumerate(locations):
        rows = []
        for index in range(168):
            wind = 7.0 + ((index + location_index) % 7)
            rows.append({"ts": (BASE + timedelta(hours=index)).isoformat(), "radiation_wm2": 500.0 if 8 <= index % 24 <= 16 else 0.0, "wind_100m_ms": None if 10 <= index < 10 + gap_hours else wind, "temperature_2m_c": 8.0 + location_index, "cloud_cover_pct": 35.0})
        payload[location] = rows
    return payload


def market_rows(hours: int = 17520, omit: str | None = None):
    names = ("load", "import", "export", "day_ahead_price", *REQUIRED_CARRIERS)
    rows = []
    for index in range(hours):
        ts = (BASE + timedelta(hours=index)).isoformat()
        for series in names:
            if series == omit:
                continue
            unit = "EUR_MWH" if series == "day_ahead_price" else "MW"
            value = 80.0 + index % 12 if unit == "EUR_MWH" else 1000.0 + index % 24
            if series == "import":
                value = abs(value)
            if series == "export":
                value = abs(value)
            rows.append({"ts": ts, "series": series, "value": value, "unit": unit, "source_field": "cbpf" if series in ("import", "export") else series, "carrier": series if series in REQUIRED_CARRIERS else None})
    return rows


def carbon_rows(hours: int = 17520, derived: bool = False):
    return [{"ts": (BASE + timedelta(hours=index)).isoformat(), "co2_g_kwh": 300.0 + index % 40, "source": "derived-development" if derived else "recorded-fixture", "origin": "derived" if derived else "source_copy"} for index in range(hours)]


def forecast_input(config=None):
    from .adapters import CarbonFixtureAdapter, MarketFixtureAdapter, WeatherFixtureAdapter
    return ForecastInput(BASE - timedelta(hours=1), WeatherFixtureAdapter(weather_payload()).read(), MarketFixtureAdapter(market_rows(192)).read(), CarbonFixtureAdapter(carbon_rows(192)).read(), config) if config else ForecastInput(BASE - timedelta(hours=1), WeatherFixtureAdapter(weather_payload()).read(), MarketFixtureAdapter(market_rows(192)).read(), CarbonFixtureAdapter(carbon_rows(192)).read())


def fixture_bundle(config=None):
    return WeeklyForecaster().generate(forecast_input(config))
