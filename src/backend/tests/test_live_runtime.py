from datetime import timedelta
import logging
from urllib.parse import parse_qs, urlsplit

import pytest

from app.adapters import CARRIER_FIELDS, EnergyChartsLiveAdapter, LOCATIONS, OpenMeteoLiveAdapter
from app.calibration import REGION_COORDINATES
from app.fixtures import BASE, market_rows, weather_payload
from app.domain import NightInterval
from app.runtime import LiveForecastRuntime


def weather_http_payload():
    recorded = weather_payload(locations=REGION_COORDINATES)
    payloads = {}
    for location in REGION_COORDINATES:
        rows = recorded[location]
        payloads[location] = {"hourly": {"time": [row["ts"].replace("+00:00", "") for row in rows], "temperature_2m": [row["temperature_2m_c"] for row in rows], "cloud_cover": [row["cloud_cover_pct"] for row in rows], "shortwave_radiation": [row["radiation_wm2"] for row in rows], "wind_speed_100m": [row["wind_100m_ms"] for row in rows]}}
    return payloads


def envelope(endpoint, unit, rows):
    return {"endpoint": endpoint, "unit": unit, "data": rows}


def energy_payloads():
    timestamps = [BASE.isoformat(), (BASE + timedelta(minutes=15)).isoformat()]
    power = envelope("public_power", "MW", [{"timestamp": ts, "values": {"load": 50000, **{field: 100 + index for index, field in enumerate(CARRIER_FIELDS.values())}}} for ts in timestamps])
    flow = envelope("cbpf", "GW", [{"timestamp": ts, "values": {"austria": 0.5, "france": -1.0, "sum": -0.5}} for ts in timestamps])
    price = envelope("price", "EUR / MWh", [{"timestamp": ts, "values": {"day_ahead_price": 80.0}} for ts in timestamps])
    return power, flow, price


def test_open_meteo_recorded_payload_normalizes_six_regions_and_168_hours():
    payloads = weather_http_payload()
    calls = []
    def transport(url):
        calls.append(url)
        location = next(location for location, (latitude, _, _) in REGION_COORDINATES.items() if f"latitude={latitude}" in url)
        return payloads[location]
    rows = OpenMeteoLiveAdapter(transport).read()
    assert len(calls) == 6 and len(rows) == 1008
    assert all("wind_speed_unit=ms" in url and "forecast_hours=168" in url and "daily=sunrise%2Csunset" in url for url in calls)
    assert len({row.ts for row in rows if row.location_id == "de_coast"}) == 168


def test_open_meteo_model_selection_default_env_and_override(monkeypatch):
    payloads = weather_http_payload()

    def run_adapter(**kwargs):
        calls = []
        def transport(url):
            calls.append(url)
            location = next(location for location, (latitude, _, _) in REGION_COORDINATES.items() if f"latitude={latitude}" in url)
            return payloads[location]
        OpenMeteoLiveAdapter(transport, **kwargs).read()
        return calls

    monkeypatch.delenv("SEF_OPEN_METEO_MODEL", raising=False)
    default_calls = run_adapter()
    assert len(default_calls) == 6
    assert all(parse_qs(urlsplit(url).query).get("models") == ["ecmwf_ifs025"] for url in default_calls)

    monkeypatch.setenv("SEF_OPEN_METEO_MODEL", " icon_global ")
    env_calls = run_adapter()
    assert all(parse_qs(urlsplit(url).query).get("models") == ["icon_global"] for url in env_calls)

    arg_calls = run_adapter(model=" gfs_seamless ")
    assert all(parse_qs(urlsplit(url).query).get("models") == ["gfs_seamless"] for url in arg_calls)

    empty_arg_calls = run_adapter(model="")
    assert all("models" not in parse_qs(urlsplit(url).query) for url in empty_arg_calls)

    whitespace_arg_calls = run_adapter(model="   ")
    assert all("models" not in parse_qs(urlsplit(url).query) for url in whitespace_arg_calls)

    monkeypatch.setenv("SEF_OPEN_METEO_MODEL", "   ")
    empty_env_calls = run_adapter()
    assert all("models" not in parse_qs(urlsplit(url).query) for url in empty_env_calls)


def test_open_meteo_night_intervals_cross_midnight_and_degrade_when_absent():
    payloads = weather_http_payload()
    payloads["de_south"]["daily"] = {"time": ["2026-01-01", "2026-01-02", "2026-01-03"], "sunrise": ["2026-01-01T07:02", "2026-01-02T07:01", "2026-01-03T07:00"], "sunset": ["2026-01-01T16:05", "2026-01-02T16:06", "2026-01-03T16:07"]}
    def transport(url):
        location = next(location for location, (latitude, _, _) in REGION_COORDINATES.items() if f"latitude={latitude}" in url)
        return payloads[location]
    adapter = OpenMeteoLiveAdapter(transport)
    adapter.read()
    assert adapter.night_intervals == [NightInterval(BASE, BASE + timedelta(hours=7, minutes=2)), NightInterval(BASE + timedelta(hours=16, minutes=5), BASE + timedelta(days=1, hours=7, minutes=1)), NightInterval(BASE + timedelta(days=1, hours=16, minutes=6), BASE + timedelta(days=2, hours=7)), NightInterval(BASE + timedelta(days=2, hours=16, minutes=7), BASE + timedelta(days=7))]
    payloads["de_south"].pop("daily")
    adapter = OpenMeteoLiveAdapter(transport)
    adapter.read()
    assert adapter.night_intervals == []


def test_open_meteo_eight_daily_rows_clip_trailing_sunset_to_forecast_horizon():
    payloads = weather_http_payload()
    payload = payloads["de_south"]
    payload["daily"] = {
        "time": [(BASE + timedelta(days=index)).date().isoformat() for index in range(8)],
        "sunrise": [(BASE + timedelta(days=index, hours=7)).isoformat().replace("+00:00", "") for index in range(7)] + [None],
        "sunset": [(BASE + timedelta(days=index, hours=16)).isoformat().replace("+00:00", "") for index in range(7)] + [None],
    }
    nights = OpenMeteoLiveAdapter.munich_nights(payload)
    assert len(nights) == 8
    assert nights[-1] == NightInterval(BASE + timedelta(days=6, hours=16), BASE + timedelta(days=7))


def test_energy_charts_recorded_payload_preserves_carriers_units_cbpf_and_next_day_route():
    power, flow, price = energy_payloads()
    calls = []
    def transport(url):
        calls.append(url)
        return power if "public_power" in url else flow if "cbpf" in url else price
    rows = EnergyChartsLiveAdapter(BASE, BASE + timedelta(hours=1), transport).read(next_day=True)
    assert any("price_next_day" in url for url in calls)
    assert {row.series for row in rows} >= {"load", "import", "export", "day_ahead_price", *CARRIER_FIELDS}
    assert all(row.unit == "MW" for row in rows if row.series != "day_ahead_price")
    imports = [row for row in rows if row.series == "import"]
    exports = [row for row in rows if row.series == "export"]
    assert all(row.value == 0 and row.origin == "derived" for row in imports)
    assert all(row.value == 500 and row.origin == "derived" for row in exports)
    assert all(row.value == 80 and row.unit == "EUR_MWH" for row in rows if row.series == "day_ahead_price")


def test_restart_restores_persisted_forecast_stale_then_recovers():
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.domain import ContractError, jsonable
    from app.persistence import SQLiteRepository
    from app.fixtures import fixture_bundle
    repository = SQLiteRepository()
    saved = fixture_bundle()
    repository.replace_forecast(saved["issued_at"], jsonable(saved))
    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()
    class Market:
        calls = 0
        def __init__(self, start, end):
            pass
        def read(self, next_day=False):
            type(self).calls += 1
            if type(self).calls == 1:
                raise ContractError("provider_unavailable", "restart outage")
            return MarketFixtureAdapter(market_rows(192)).read()
    now = [0.0]
    runtime = LiveForecastRuntime(Weather, Market, clock=lambda: now[0], repository=repository)
    restored = runtime.get()
    assert restored["refresh_status"] == "stale_last_good"
    assert "persisted forecast restored after restart/provider failure" in restored["source_limitations"]
    assert len(restored["co2_g_kwh"]) == 672
    now[0] = 301.0
    recovered = runtime.get()
    assert recovered["refresh_status"] == "current"
    assert len(recovered["co2_g_kwh"]) == 672


def test_live_runtime_cache_labels_and_last_good_on_failed_refresh(caplog):
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    class Weather:
        calls = 0
        def read(self):
            type(self).calls += 1
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()
    class Market:
        calls = 0
        def __init__(self, start, end):
            pass
        def read(self, next_day=False):
            type(self).calls += 1
            if type(self).calls > 1:
                from app.domain import ContractError
                raise ContractError(
                    "provider_unavailable",
                    "injected outage with secret-in-message",
                    {
                        "location": "secret-in-location",
                        "endpoint": "https://user:secret-in-endpoint@example.invalid/path",
                        "fields": ["secret-in-fields"],
                        "series": {"nested": "secret-in-series"},
                        "unit": "sensitive provider payload secret-in-unit",
                        "carriers": ["secret-in-carriers"],
                        "url": "https://user:secret-in-url@example.invalid",
                        "api_key": "secret-in-details",
                    },
                )
            return MarketFixtureAdapter(market_rows(192)).read()
    now = [0.0]
    weather, market = Weather(), Market
    weather.night_intervals = [NightInterval(BASE, BASE + timedelta(hours=7))]
    runtime = LiveForecastRuntime(lambda: weather, market, lambda: now[0])
    caplog.set_level(logging.WARNING, logger="app.runtime")
    first = runtime.get()
    assert "Live forecast refresh failed" not in caplog.text
    assert first["night_intervals"] == weather.night_intervals
    assert first["data_mode"] == "live_weather_market_derived_co2"
    assert "Energy-Charts" in first["source_limitations"][0]
    assert "IPCC" in first["source_limitations"][0]
    assert "derived proxy" in first["source_limitations"][0]
    assert "Electricity Maps" not in first["source_limitations"][0]
    now[0] = 3601
    second = runtime.get()
    assert second["refresh_status"] == "stale_last_good"
    assert second["issued_at"] == first["issued_at"]
    assert weather.calls == 1  # Four-hour weather cache survives the hourly failed market refresh.
    assert "refresh_stage=market" in caplog.text
    assert "error_type=ContractError" in caplog.text
    assert "code=provider_unavailable" in caplog.text
    assert "detail_keys=['carriers', 'endpoint', 'fields', 'location', 'series', 'unit']" in caplog.text
    assert "stale_last_good=True" in caplog.text
    assert "secret-in-" not in caplog.text


def test_initial_refresh_logs_os_error_class_without_changing_contract(caplog):
    from app.adapters import MarketFixtureAdapter
    from app.domain import ContractError

    class Weather:
        def read(self):
            raise OSError("sensitive operating-system detail")

    runtime = LiveForecastRuntime(Weather, MarketFixtureAdapter)
    caplog.set_level(logging.WARNING, logger="app.runtime")
    with pytest.raises(ContractError) as error:
        runtime.get()
    assert error.value.code == "provider_unavailable"
    assert "refresh_stage=weather" in caplog.text
    assert "error_type=OSError" in caplog.text
    assert "stale_last_good=False" in caplog.text
    assert "sensitive operating-system detail" not in caplog.text


def test_internal_sqlite_failure_logs_only_safe_cause_and_recovers(monkeypatch, caplog):
    import sqlite3

    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.domain import ContractError, jsonable
    from app.fixtures import fixture_bundle
    from app.persistence import SQLiteRepository

    repository = SQLiteRepository()
    saved = fixture_bundle()
    repository.replace_forecast(saved["issued_at"], jsonable(saved))

    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()

    class Market:
        def __init__(self, start, end):
            pass

        def read(self, next_day=False):
            return MarketFixtureAdapter(market_rows(192)).read()

    original_capture = repository.capture_weather
    calls = 0

    def fail_once(samples, run_id, quality_status="validated"):
        nonlocal calls
        calls += 1
        if calls > 1:
            return original_capture(samples, run_id, quality_status)
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE singleton (id INTEGER PRIMARY KEY CHECK(id=1))")
        try:
            connection.execute("INSERT INTO singleton VALUES (2)")
        except sqlite3.Error as cause:
            connection.close()
            raise ContractError("integrity_error", "sensitive raw sqlite detail") from cause

    monkeypatch.setattr(repository, "capture_weather", fail_once)
    now = [0.0]
    runtime = LiveForecastRuntime(Weather, Market, clock=lambda: now[0], repository=repository)
    caplog.set_level(logging.WARNING, logger="app.runtime")

    stale = runtime.get()
    now[0] = 301.0
    recovered = runtime.get()

    assert stale["refresh_status"] == "stale_last_good"
    assert recovered["refresh_status"] == "current"
    assert caplog.text.count("Live forecast refresh failed") == 1
    assert "refresh_stage=internal" in caplog.text
    assert "error_type=ContractError" in caplog.text
    assert "cause_type=IntegrityError" in caplog.text
    assert "sqlite_category=SQLITE_CONSTRAINT_CHECK" in caplog.text
    assert "sensitive raw sqlite detail" not in caplog.text


def restart_active_models(repository, load_price_model=None):
    from dataclasses import asdict, replace
    import json

    from app.calibration import CalibrationModel, model_to_dict
    from app.co2 import MixCO2Model
    from app.load_price import fit_load_price, model_from_evidence
    from test_load_price import examples

    calibration = replace(CalibrationModel.default(), version="restart-renewable-test", status="active")
    load_price = load_price_model or model_from_evidence({"model": asdict(fit_load_price(examples(), "restart-load-price-test"))})
    co2 = MixCO2Model("restart-co2-test", gas_share=0.35, coal_share=0.65, import_factor=375.0, status="active")
    repository.set_active_model(calibration.version, {"model": model_to_dict(calibration)})
    repository.set_config("active_load_price_model", json.dumps({"model": asdict(load_price)}))
    repository.set_config("active_mix_model", json.dumps({"model": asdict(co2)}))
    return calibration, load_price, co2


class RestartWeather:
    def read(self):
        from app.adapters import WeatherFixtureAdapter
        return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()


class RestartMarket:
    calls = 0
    fail_first = False

    def __init__(self, start, end):
        pass

    def read(self, next_day=False):
        from app.adapters import MarketFixtureAdapter
        from app.domain import ContractError

        type(self).calls += 1
        if self.fail_first and type(self).calls == 1:
            raise ContractError("provider_unavailable", "restart outage")
        return MarketFixtureAdapter(market_rows(192)).read()


def assert_restored_bundle(bundle, models):
    calibration, load_price, co2 = models
    assert bundle["calibration_version"] == calibration.version
    assert bundle["calibration_status"] == "active"
    assert bundle["load_price_version"] == load_price.version
    assert bundle["load_price_status"] == "active"
    assert bundle["co2_model_version"] == co2.version
    assert bundle["co2_model_status"] == "active"
    assert len(bundle["load_mw"]) == 672
    loads = {point["value"] if isinstance(point, dict) else point.value for point in bundle["load_mw"]}
    assert len(loads) > 1
    assert loads != {50000.0}


def test_bkl026_restart_restores_active_models_for_stale_health_and_current_recovery():
    from fastapi.testclient import TestClient
    from app.persistence import SQLiteRepository
    from app.service import create_app

    repository = SQLiteRepository()
    models = restart_active_models(repository)
    RestartMarket.calls = 0
    RestartMarket.fail_first = False
    initial = LiveForecastRuntime(
        RestartWeather,
        RestartMarket,
        repository=repository,
        calibration_model=models[0],
        load_price_model=models[1],
        co2_model=models[2],
        recalibration_examples=lambda: [],
        learning_examples=lambda: [],
    )
    initial.get()

    RestartMarket.calls = 0
    RestartMarket.fail_first = True
    now = [0.0]
    restarted = LiveForecastRuntime(
        RestartWeather,
        RestartMarket,
        clock=lambda: now[0],
        repository=repository,
        recalibration_examples=lambda: [],
        learning_examples=lambda: [],
    )
    assert (restarted.calibration_model.version, restarted.calibration_model.status) == (models[0].version, "active")
    assert restarted.load_price_model == models[1]
    assert restarted.co2_model == models[2]

    stale = restarted.get()
    assert stale["refresh_status"] == "stale_last_good"
    assert_restored_bundle(stale, models)
    health = TestClient(create_app(stale)).get("/health").json()
    assert health["calibration_version"] == models[0].version
    assert health["calibration_status"] == "active"
    assert health["load_price_version"] == models[1].version
    assert health["load_price_status"] == "active"
    assert health["co2_model_version"] == models[2].version
    assert health["co2_model_status"] == "active"

    now[0] = 301.0
    recovered = restarted.get()
    assert recovered["refresh_status"] == "current"
    assert_restored_bundle(recovered, models)
    assert restarted.load_price_model.merit_stack == models[1].merit_stack
    assert restarted.load_price_model.model_type == models[1].model_type


def test_bkl026_retained_recalibration_keeps_restored_active_model_objects():
    from dataclasses import asdict
    from app.load_price import fit_load_price, model_from_evidence
    from app.persistence import SQLiteRepository
    from test_load_price import examples

    rows = examples()
    previous = model_from_evidence({"model": asdict(fit_load_price(rows, "restart-retained-load-price"))})
    repository = SQLiteRepository()
    models = restart_active_models(repository, previous)
    RestartMarket.calls = 0
    RestartMarket.fail_first = False
    restarted = LiveForecastRuntime(
        RestartWeather,
        RestartMarket,
        repository=repository,
        recalibration_examples=lambda: [],
        learning_examples=lambda: rows,
    )
    restored_objects = (restarted.calibration_model, restarted.load_price_model, restarted.co2_model)
    assert tuple(model.version for model in restored_objects) == tuple(model.version for model in models)
    assert tuple(model.status for model in restored_objects) == ("active", "active", "active")

    current = restarted.get()
    assert current["refresh_status"] == "current"
    assert_restored_bundle(current, models)
    assert (restarted.calibration_model, restarted.load_price_model, restarted.co2_model) == restored_objects
    assert restarted.load_price_model is restored_objects[1]
    assert restarted.calibration_model is restored_objects[0]
    assert restarted.co2_model is restored_objects[2]
    assert restarted.load_price_model.merit_stack == previous.merit_stack
    assert restarted.load_price_model.model_type == previous.model_type


def test_bkl029_restart_restores_active_composite_and_health_without_target_leakage():
    from fastapi.testclient import TestClient

    from app.calibration import CalibrationModel, TargetCalibration, model_to_dict
    from app.persistence import SQLiteRepository
    from app.service import create_app

    repository = SQLiteRepository()
    models = restart_active_models(repository)
    previous = models[0]
    composite = CalibrationModel(
        "national-real-case-composite",
        {
            "wind_onshore": previous.targets["wind_onshore"],
            "wind_offshore": previous.targets["wind_offshore"],
            "solar": TargetCalibration(0.7841747403949847, capacity_mw=130000.0),
        },
        "2025-08-10T02:00:00+00:00",
        "active",
        "physical_capacity_v2",
    )
    repository.set_active_model(composite.version, {"model": model_to_dict(composite)})
    RestartMarket.calls = 0
    RestartMarket.fail_first = False
    restarted = LiveForecastRuntime(
        RestartWeather,
        RestartMarket,
        repository=repository,
        recalibration_examples=lambda: [],
        learning_examples=lambda: [],
    )

    assert model_to_dict(restarted.calibration_model) == model_to_dict(composite)
    assert restarted.calibration_model.targets["wind_onshore"] == previous.targets["wind_onshore"]
    assert restarted.calibration_model.targets["wind_offshore"] == previous.targets["wind_offshore"]
    assert restarted.calibration_model.solar_form == "physical_capacity_v2"
    current = restarted.get()
    assert current["calibration_version"] == composite.version
    assert current["calibration_status"] == "active"
    health = TestClient(create_app(current)).get("/health").json()
    assert health["calibration_version"] == composite.version
    assert health["calibration_status"] == "active"


def test_bkl026_explicitly_injected_models_take_precedence_over_persisted_active():
    from dataclasses import replace
    from app.calibration import CalibrationModel
    from app.co2 import MixCO2Model
    from app.load_price import LoadPriceModel
    from app.persistence import SQLiteRepository

    repository = SQLiteRepository()
    restart_active_models(repository)
    calibration = replace(CalibrationModel.default(), version="injected-renewable")
    load_price = LoadPriceModel(version="injected-load-price")
    co2 = MixCO2Model(version="injected-co2")
    runtime = LiveForecastRuntime(
        RestartWeather,
        RestartMarket,
        repository=repository,
        calibration_model=calibration,
        load_price_model=load_price,
        co2_model=co2,
    )
    assert runtime.calibration_model is calibration
    assert runtime.load_price_model is load_price
    assert runtime.co2_model is co2


def test_bkl085_fresh_empty_sqlite_seeds_initial_calibrated_models():
    import json
    from app.persistence import SQLiteRepository

    repository = SQLiteRepository()
    assert repository.get_active_model() is None
    assert repository.get_config("active_load_price_model") is None
    assert repository.get_config("active_mix_model") is None

    runtime = LiveForecastRuntime(RestartWeather, RestartMarket, repository=repository)

    assert runtime.calibration_model.version.startswith("national-20261223")
    assert runtime.calibration_model.status == "active"
    assert runtime.calibration_model.targets["solar"].solar_mode == "allsky_shifted_v2"
    assert runtime.calibration_model.targets["wind_onshore"].wind_mode == "tanh_sat_v1"
    assert runtime.calibration_model.targets["wind_offshore"].wind_mode == "tanh_sat_v1"
    assert runtime.load_price_model.version.startswith("merit-order-20261223")
    assert runtime.load_price_model.status == "active"
    assert runtime.load_price_model.model_type == "three_regime_zero_anchor"
    assert runtime.co2_model.version.startswith("mix-20261223")
    assert runtime.co2_model.status == "active"

    persisted_cal = repository.get_active_model()
    assert persisted_cal is not None
    assert persisted_cal["version"] == runtime.calibration_model.version
    persisted_lp = json.loads(repository.get_config("active_load_price_model"))
    assert persisted_lp["model"]["version"] == runtime.load_price_model.version
    persisted_co2 = json.loads(repository.get_config("active_mix_model"))
    assert persisted_co2["model"]["version"] == runtime.co2_model.version


def test_bkl085_seed_does_not_overwrite_existing_or_injected_models():
    from dataclasses import replace
    from app.calibration import CalibrationModel
    from app.co2 import MixCO2Model
    from app.load_price import LoadPriceModel
    from app.persistence import SQLiteRepository

    existing_repo = SQLiteRepository()
    models = restart_active_models(existing_repo)
    restarted = LiveForecastRuntime(RestartWeather, RestartMarket, repository=existing_repo)
    assert restarted.calibration_model.version == models[0].version
    assert restarted.load_price_model.version == models[1].version
    assert restarted.co2_model.version == models[2].version
    assert existing_repo.get_active_model()["version"] == models[0].version

    fresh_repo = SQLiteRepository()
    calibration = replace(CalibrationModel.default(), version="injected-only-renewable")
    load_price = LoadPriceModel(version="injected-only-load-price")
    co2 = MixCO2Model(version="injected-only-co2")
    injected = LiveForecastRuntime(
        RestartWeather,
        RestartMarket,
        repository=fresh_repo,
        calibration_model=calibration,
        load_price_model=load_price,
        co2_model=co2,
    )
    assert injected.calibration_model is calibration
    assert injected.load_price_model is load_price
    assert injected.co2_model is co2
    assert fresh_repo.get_active_model() is None
    assert fresh_repo.get_config("active_load_price_model") is None
    assert fresh_repo.get_config("active_mix_model") is None


def test_bkl088_failure_backoff_returns_stale_without_calling_provider():
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.domain import ContractError

    weather_calls = 0
    market_calls = 0

    class Weather:
        def read(self):
            nonlocal weather_calls
            weather_calls += 1
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()

    class Market:
        def __init__(self, start, end):
            pass

        def read(self, next_day=False):
            nonlocal market_calls
            market_calls += 1
            if market_calls == 2:
                raise ContractError("provider_unavailable", "timeout")
            return MarketFixtureAdapter(market_rows(192)).read()

    now = [0.0]
    runtime = LiveForecastRuntime(Weather, Market, clock=lambda: now[0], failure_backoff_seconds=300.0)
    first = runtime.get()
    assert first["refresh_status"] == "current"
    assert market_calls == 1

    now[0] = 3601.0
    failed = runtime.get()
    assert failed["refresh_status"] == "stale_last_good"
    assert "Latest refresh failed; showing last good live weather/market forecast." in failed["source_limitations"]
    assert market_calls == 2

    now[0] = 3700.0
    during_backoff = runtime.get()
    assert during_backoff["refresh_status"] == "stale_last_good"
    assert "Latest refresh failed; showing last good live weather/market forecast." in during_backoff["source_limitations"]
    assert market_calls == 2
    assert weather_calls == 1


def test_bkl088_recovery_after_backoff_resets_failure_state():
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.domain import ContractError

    market_calls = 0

    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()

    class Market:
        def __init__(self, start, end):
            pass

        def read(self, next_day=False):
            nonlocal market_calls
            market_calls += 1
            if market_calls == 2:
                raise ContractError("provider_unavailable", "timeout")
            return MarketFixtureAdapter(market_rows(192)).read()

    now = [0.0]
    runtime = LiveForecastRuntime(Weather, Market, clock=lambda: now[0], failure_backoff_seconds=300.0)
    assert runtime.get()["refresh_status"] == "current"

    now[0] = 3601.0
    assert runtime.get()["refresh_status"] == "stale_last_good"
    assert runtime.last_refresh_failed is True

    now[0] = 3901.0
    recovered = runtime.get()
    assert recovered["refresh_status"] == "current"
    assert market_calls == 3
    assert runtime.last_refresh_failed is False
    assert runtime.refresh_retry_after == float("-inf")


def test_bkl088_concurrent_get_returns_cached_bundle_without_blocking():
    import threading
    import time
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter

    entered_refresh = threading.Event()
    release_refresh = threading.Event()
    market_calls = 0

    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()

    class Market:
        def __init__(self, start, end):
            pass

        def read(self, next_day=False):
            nonlocal market_calls
            market_calls += 1
            if market_calls == 2:
                entered_refresh.set()
                release_refresh.wait(timeout=5.0)
            return MarketFixtureAdapter(market_rows(192)).read()

    now = [0.0]
    runtime = LiveForecastRuntime(Weather, Market, clock=lambda: now[0])
    initial = runtime.get()
    assert initial["refresh_status"] == "current"

    now[0] = 3601.0
    worker_result = {}

    def run_forced():
        worker_result["bundle"] = runtime.get(force=True)

    worker = threading.Thread(target=run_forced)
    worker.start()
    try:
        assert entered_refresh.wait(timeout=2.0)
        start = time.monotonic()
        concurrent = runtime.get()
        elapsed = time.monotonic() - start
        assert elapsed < 0.5
        assert concurrent["issued_at"] == initial["issued_at"]
        assert market_calls == 2
    finally:
        release_refresh.set()
        worker.join(timeout=5.0)

    assert worker_result["bundle"]["refresh_status"] == "current"


def test_bkl088_health_endpoint_does_not_block_or_trigger_provider_refresh():
    import threading
    import time
    from fastapi.testclient import TestClient
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.service import create_app

    entered_refresh = threading.Event()
    release_refresh = threading.Event()
    market_calls = 0

    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()

    class Market:
        def __init__(self, start, end):
            pass

        def read(self, next_day=False):
            nonlocal market_calls
            market_calls += 1
            if market_calls == 2:
                entered_refresh.set()
                release_refresh.wait(timeout=5.0)
            return MarketFixtureAdapter(market_rows(192)).read()

    now = [0.0]
    runtime = LiveForecastRuntime(Weather, Market, clock=lambda: now[0])
    initial = runtime.get()
    app = create_app(bundle=initial)
    app.state.runtime = runtime
    client = TestClient(app)

    now[0] = 3601.0
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert market_calls == 1

    worker = threading.Thread(target=lambda: runtime.get(force=True))
    worker.start()
    try:
        assert entered_refresh.wait(timeout=2.0)
        start = time.monotonic()
        blocked_health = client.get("/health")
        elapsed = time.monotonic() - start
        assert elapsed < 0.5
        assert blocked_health.status_code == 200
        assert blocked_health.json()["status"] == "ready"
    finally:
        release_refresh.set()
        worker.join(timeout=5.0)
