from datetime import datetime, timedelta, timezone
import re

import pytest

from app.adapters import (
    EnergyChartsLiveAdapter,
    FallbackMarketAdapter,
    SMARD_SERIES,
    SmardLiveAdapter,
    WeatherFixtureAdapter,
)
from app.calibration import REGION_COORDINATES
from app.domain import CarbonPoint, ContractError
from app.fixtures import BASE, weather_payload
from app.forecast import ForecastInput, WeeklyForecaster
from app.runtime import LiveForecastRuntime, SMARD_FALLBACK_LIMITATION, default_market_factory


def _ms(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


def _smard_transport(
    chunk_start: datetime,
    values_by_filter: dict[int, list[tuple[datetime, float | None]]],
    extra_chunks: list[datetime] | None = None,
    requested_urls: list[str] | None = None,
):
    timestamps = [_ms(dt) for dt in (extra_chunks or [])] + [_ms(chunk_start)]
    chunk_ms = _ms(chunk_start)

    def transport(url: str) -> dict:
        if requested_urls is not None:
            requested_urls.append(url)
        index_match = re.search(r"/chart_data/(\d+)/DE/index_quarterhour\.json$", url)
        if index_match:
            return {"timestamps": timestamps}
        chunk_match = re.search(r"/chart_data/(\d+)/DE/\1_DE_quarterhour_(\d+)\.json$", url)
        if chunk_match:
            filter_id = int(chunk_match.group(1))
            ts_ms = int(chunk_match.group(2))
            if ts_ms != chunk_ms:
                return {"series": []}
            return {"series": [[_ms(dt), val] for dt, val in values_by_filter.get(filter_id, [])]}
        raise AssertionError(f"Unexpected SMARD URL: {url}")

    return transport


def _sample_values(
    base: datetime,
    *,
    include_solar: bool = True,
    omit_series: set[str] | tuple[str, ...] = (),
    include_next_day_price: bool = False,
):
    raw_by_series = {
        "load": 8500.0,
        "wind_onshore": 4000.0,
        "wind_offshore": 1000.0,
        "solar": 250.0,
        "biomass": 1000.0,
        "hydro": 400.0,
        "gas": 900.0,
        "coal": 500.0,
        "lignite": 600.0,
        "day_ahead_price": 75.5,
    }
    omitted = set(omit_series)
    if not include_solar:
        omitted.add("solar")
    values: dict[int, list[tuple[datetime, float | None]]] = {}
    for series, filter_id, _, _ in SMARD_SERIES:
        if series in omitted:
            values[filter_id] = [(base, None), (base + timedelta(minutes=15), None)]
            continue
        entries: list[tuple[datetime, float | None]] = [
            (base, raw_by_series[series]),
            (base + timedelta(minutes=15), None),  # gap must be skipped, never zeroed
            (base + timedelta(minutes=30), raw_by_series[series] + 10.0),
        ]
        if series == "day_ahead_price" and include_next_day_price:
            entries.append((base + timedelta(hours=60), 99.25))
        values[filter_id] = entries
    return values, raw_by_series


def test_smard_adapter_converts_mwh_quarterhour_to_mw_and_preserves_price_unit():
    requested: list[str] = []
    old_chunk = BASE - timedelta(days=14)
    values, raw = _sample_values(BASE)
    transport = _smard_transport(BASE - timedelta(hours=2), values, extra_chunks=[old_chunk], requested_urls=requested)

    points = SmardLiveAdapter(BASE, BASE + timedelta(hours=1), transport=transport).read()

    # Only the overlapping latest chunk is downloaded, never the old historical chunk.
    assert not any(str(_ms(old_chunk)) in url for url in requested)
    assert len([u for u in requested if "index_quarterhour.json" in u]) == len(SMARD_SERIES)
    assert len([u for u in requested if "_DE_quarterhour_" in u]) == len(SMARD_SERIES)

    for series, filter_id, factor, unit in SMARD_SERIES:
        series_points = [p for p in points if p.series == series]
        assert len(series_points) == 2  # None gap skipped
        assert all(p.source_field == f"smard:{filter_id}" for p in series_points)
        assert all(p.unit == unit for p in series_points)
        assert all(p.origin == "source_copy" for p in series_points)
        assert all(p.ts.tzinfo == timezone.utc for p in series_points)
        expected_carrier = series if series not in ("load", "day_ahead_price") else None
        assert all(p.carrier == expected_carrier for p in series_points)
        assert series_points[0].value == pytest.approx(raw[series] * factor)
        assert series_points[1].value == pytest.approx((raw[series] + 10.0) * factor)

    load_point = next(p for p in points if p.series == "load")
    price_point = next(p for p in points if p.series == "day_ahead_price")
    assert load_point.value == pytest.approx(34000.0)  # 8500 MWh/15min * 4 = 34000 MW
    assert price_point.value == pytest.approx(75.5)  # EUR/MWh, no * 4
    assert price_point.unit == "EUR_MWH"


def test_smard_adapter_respects_next_day_cutoff_for_prices():
    values, _ = _sample_values(BASE, include_next_day_price=True)
    transport = _smard_transport(BASE - timedelta(hours=2), values)
    adapter = SmardLiveAdapter(BASE, BASE + timedelta(hours=48), transport=transport)

    same_day_prices = [p for p in adapter.read(next_day=False) if p.series == "day_ahead_price"]
    next_day_prices = [p for p in adapter.read(next_day=True) if p.series == "day_ahead_price"]

    assert len(same_day_prices) == 2
    assert len(next_day_prices) == 3
    assert next_day_prices[-1].value == pytest.approx(99.25)
    assert next_day_prices[-1].ts == BASE + timedelta(hours=60)


def test_smard_adapter_allows_lagging_solar_without_fabricating_zeros():
    values, _ = _sample_values(BASE, include_solar=False)
    transport = _smard_transport(BASE - timedelta(hours=2), values)

    adapter = SmardLiveAdapter(BASE, BASE + timedelta(hours=1), transport=transport)
    points = adapter.read()

    assert not any(p.series == "solar" for p in points)
    assert adapter.delayed_series == ["solar"]
    assert any(p.series == "wind_onshore" for p in points)
    assert any(p.series == "load" for p in points)


def test_smard_adapter_allows_lagging_wind_and_solar_without_fabricating_zeros():
    delayed = ("wind_onshore", "wind_offshore", "solar")
    values, _ = _sample_values(BASE, omit_series=delayed)
    transport = _smard_transport(BASE - timedelta(hours=2), values)

    adapter = SmardLiveAdapter(BASE, BASE + timedelta(hours=1), transport=transport)
    points = adapter.read()

    assert adapter.delayed_series == ["solar", "wind_offshore", "wind_onshore"]
    for series in delayed:
        assert not any(p.series == series for p in points)
    for series in ("load", "day_ahead_price", "biomass", "hydro", "gas", "coal", "lignite"):
        assert any(p.series == series for p in points)

    weather = WeatherFixtureAdapter(weather_payload()).read()
    carbon = [CarbonPoint(BASE + timedelta(hours=i), 0.0, "derived", "derived") for i in range(168)]
    forecast = WeeklyForecaster().generate(ForecastInput(BASE, weather, points, carbon))
    assert len(forecast["retail_ct_kwh"]) == 672
    assert len(forecast["co2_g_kwh"]) == 672


@pytest.mark.parametrize("series,filter_id", [("load", 410), ("day_ahead_price", 4169)])
def test_smard_adapter_raises_when_required_core_series_missing(series: str, filter_id: int):
    values, _ = _sample_values(BASE)
    values[filter_id] = [(BASE, None)]
    transport = _smard_transport(BASE - timedelta(hours=2), values)

    with pytest.raises(ContractError) as exc_info:
        SmardLiveAdapter(BASE, BASE + timedelta(hours=1), transport=transport).read()
    assert exc_info.value.code == "missing_required_series"
    assert series in exc_info.value.details["series"]


def test_fallback_market_adapter_primary_fallback_and_schema_passthrough():
    class StubAdapter:
        def __init__(self, result=None, error=None, delayed_series=()):
            self.result = result
            self.error = error
            self.calls = 0
            self.delayed_series = list(delayed_series)

        def read(self, next_day: bool = False):
            self.calls += 1
            if self.error is not None:
                raise self.error
            return self.result

    primary_ok = StubAdapter(result=[])
    fallback_unused = StubAdapter(result=[], delayed_series=["solar"])
    adapter = FallbackMarketAdapter(primary_ok, fallback_unused)
    assert adapter.read(next_day=True) == []
    assert adapter.used_fallback is False
    assert adapter.provider_name == "energy_charts"
    assert adapter.delayed_series == []
    assert primary_ok.calls == 1
    assert fallback_unused.calls == 0

    primary_down = StubAdapter(error=ContractError("provider_unavailable", "timeout"))
    fallback_ok = StubAdapter(result=[], delayed_series=["solar", "wind_offshore", "wind_onshore"])
    adapter = FallbackMarketAdapter(primary_down, fallback_ok)
    assert adapter.read(next_day=False) == []
    assert adapter.used_fallback is True
    assert adapter.provider_name == "smard"
    assert adapter.delayed_series == ["solar", "wind_offshore", "wind_onshore"]
    assert primary_down.calls == 1
    assert fallback_ok.calls == 1

    primary_bad = StubAdapter(error=ContractError("schema_error", "bad payload"))
    fallback_not_called = StubAdapter(result=[])
    adapter = FallbackMarketAdapter(primary_bad, fallback_not_called)
    with pytest.raises(ContractError) as exc_info:
        adapter.read()
    assert exc_info.value.code == "schema_error"
    assert fallback_not_called.calls == 0


def test_smard_fallback_end_to_end_with_forecaster_and_runtime_limitation():
    values, _ = _sample_values(BASE, include_solar=False)
    smard_transport = _smard_transport(BASE - timedelta(hours=2), values)

    def failing_energy_charts(url: str):
        raise ContractError("provider_unavailable", "simulated outage")

    def market_factory(start, end):
        return FallbackMarketAdapter(
            EnergyChartsLiveAdapter(start, end, transport=failing_energy_charts),
            SmardLiveAdapter(start, end, transport=smard_transport),
        )

    # Direct WeeklyForecaster compatibility check
    smard_points = SmardLiveAdapter(BASE, BASE + timedelta(hours=1), transport=smard_transport).read()
    weather = WeatherFixtureAdapter(weather_payload()).read()
    carbon = [CarbonPoint(BASE + timedelta(hours=i), 0.0, "derived", "derived") for i in range(168)]
    forecast = WeeklyForecaster().generate(ForecastInput(BASE, weather, smard_points, carbon))
    assert len(forecast["retail_ct_kwh"]) == 672
    assert len(forecast["co2_g_kwh"]) == 672

    # LiveForecastRuntime integration and honest limitation attribution
    now = [1000.0]
    six_region_weather = weather_payload(locations=REGION_COORDINATES)
    runtime = LiveForecastRuntime(
        weather_factory=lambda: WeatherFixtureAdapter(six_region_weather, locations=REGION_COORDINATES),
        market_factory=market_factory,
        clock=lambda: now[0],
        wall_clock=lambda: BASE + timedelta(minutes=30),
        request_recalibration_enabled=False,
    )
    bundle = runtime.get()
    assert bundle["refresh_status"] == "current"
    assert SMARD_FALLBACK_LIMITATION in bundle["source_limitations"]
    expected_delayed = "SMARD.de fallback omitted delayed series: solar; wind/solar forecasts use Open-Meteo."
    assert expected_delayed in bundle["source_limitations"]

    # Stale fallback preserves the SMARD attribution and delayed-series limitation
    runtime.market_factory = lambda start, end: (_ for _ in ()).throw(ContractError("provider_unavailable", "down"))
    now[0] += 3601.0
    stale = runtime.get()
    assert stale["refresh_status"] == "stale_last_good"
    assert SMARD_FALLBACK_LIMITATION in stale["source_limitations"]
    assert expected_delayed in stale["source_limitations"]


def test_smard_fallback_delayed_wind_and_solar_runtime_attribution():
    values, _ = _sample_values(BASE, omit_series=("wind_onshore", "wind_offshore", "solar"))
    smard_transport = _smard_transport(BASE - timedelta(hours=2), values)

    def failing_energy_charts(url: str):
        raise ContractError("provider_unavailable", "simulated outage")

    def market_factory(start, end):
        return FallbackMarketAdapter(
            EnergyChartsLiveAdapter(start, end, transport=failing_energy_charts),
            SmardLiveAdapter(start, end, transport=smard_transport),
        )

    now = [1000.0]
    six_region_weather = weather_payload(locations=REGION_COORDINATES)
    runtime = LiveForecastRuntime(
        weather_factory=lambda: WeatherFixtureAdapter(six_region_weather, locations=REGION_COORDINATES),
        market_factory=market_factory,
        clock=lambda: now[0],
        wall_clock=lambda: BASE + timedelta(minutes=30),
        request_recalibration_enabled=False,
    )
    bundle = runtime.get()
    assert bundle["refresh_status"] == "current"
    expected_delayed = (
        "SMARD.de fallback omitted delayed series: solar, wind_offshore, wind_onshore; "
        "wind/solar forecasts use Open-Meteo."
    )
    assert SMARD_FALLBACK_LIMITATION in bundle["source_limitations"]
    assert expected_delayed in bundle["source_limitations"]
    assert len(bundle["retail_ct_kwh"]) == 672
    assert len(bundle["co2_g_kwh"]) == 672

    runtime.market_factory = lambda start, end: (_ for _ in ()).throw(ContractError("provider_unavailable", "down"))
    now[0] += 3601.0
    stale = runtime.get()
    assert stale["refresh_status"] == "stale_last_good"
    assert expected_delayed in stale["source_limitations"]


def test_default_market_factory_wires_fallback_adapter():
    adapter = default_market_factory(BASE, BASE + timedelta(hours=24))
    assert isinstance(adapter, FallbackMarketAdapter)
    assert isinstance(adapter.primary, EnergyChartsLiveAdapter)
    assert isinstance(adapter.fallback, SmardLiveAdapter)
