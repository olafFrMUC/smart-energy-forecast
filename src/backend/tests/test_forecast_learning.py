import json
import platform
import time
from datetime import timedelta

import pytest

from app.domain import PriceConfig
from app.fixtures import BASE, fixture_bundle, forecast_input
from app.forecast import WeeklyForecaster
from app.learning import activate, evaluate, sample_weights
from app.persistence import SQLiteRepository


def test_tc008_beh016_complete_prices_and_visible_net_fixed_vat_gross_components():
    bundle = fixture_bundle()
    assert all(len(bundle[name]) == 672 for name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh"))
    assert bundle["exchange_ct_kwh"][3].origin == "source_copy"
    estimated = next(point for point in bundle["exchange_ct_kwh"] if point.origin == "estimated")
    assert estimated.p10 < estimated.value < estimated.p90
    exchange = bundle["exchange_ct_kwh"][3].value
    components = bundle["retail_ct_kwh"][3].components
    assert components["net_energy_ct_kwh"] == pytest.approx(exchange + components["supplier_procurement_net_ct_kwh"], abs=1e-6)
    assert components["net_subtotal_ct_kwh"] == pytest.approx(components["net_energy_ct_kwh"] + components["fixed_net_ct_kwh"], abs=1e-6)
    assert components["vat_ct_kwh"] == pytest.approx(components["net_subtotal_ct_kwh"] * 0.19, abs=1e-6)
    assert bundle["retail_ct_kwh"][3].value == pytest.approx(components["gross_retail_ct_kwh"])
    assert bundle["retail_price_formation"]["vat_rate"] == 0.19
    changed = fixture_bundle(PriceConfig(supplier_ct_kwh=11, grid_ct_kwh=13, taxes_ct_kwh=14, levies_ct_kwh=0, concession_ct_kwh=0, electricity_tax_ct_kwh=0, stromnev_ct_kwh=0, offshore_ct_kwh=0, kwkg_ct_kwh=0))
    assert changed["retail_ct_kwh"][3].value == pytest.approx((changed["exchange_ct_kwh"][3].value + 38) * 1.19)
    config = PriceConfig()
    assert config.fixed_net_ct_kwh == pytest.approx(13.856)
    reference = config.retail_components(10.0)
    assert {name: reference[name] for name in ("supplier_procurement_net_ct_kwh", "grid_net_ct_kwh", "concession_net_ct_kwh", "electricity_tax_net_ct_kwh", "stromnev_net_ct_kwh", "offshore_net_ct_kwh", "kwkg_net_ct_kwh")} == {"supplier_procurement_net_ct_kwh": 2.0, "grid_net_ct_kwh": 6.47, "concession_net_ct_kwh": 2.39, "electricity_tax_net_ct_kwh": 2.05, "stromnev_net_ct_kwh": 1.559, "offshore_net_ct_kwh": 0.941, "kwkg_net_ct_kwh": 0.446}
    for exchange, expected in ((0.0, 18.86864), (10.0, 30.76864), (20.0, 42.66864)):
        assert config.retail_components(exchange)["gross_retail_ct_kwh"] == pytest.approx(expected)
    metadata = config.metadata()
    assert metadata["reference"] == "owner-provided Munich component analysis; configurable, not universal tariff"
    assert metadata["annual_grid_eur_net"] == 63.27 and metadata["metering_supplier_base_fees_included"] is False
    for values in bundle.values():
        if isinstance(values, list) and values and hasattr(values[0], "ts"):
            assert all(b.ts - a.ts == timedelta(minutes=15) for a, b in zip(values, values[1:])) or values is bundle["recommended_windows"]


def test_contiguous_windows_and_48h_bias_anchor_with_negative_bands():
    from dataclasses import replace
    from app.forecast import contiguous_windows
    from app.domain import ForecastPoint
    from app.co2 import MixCO2Model
    points = [ForecastPoint(BASE + timedelta(minutes=15 * index), value, "estimated") for index, value in ((0, 1), (1, 2), (2, 3), (1065, 4))]
    windows = contiguous_windows(points)
    assert len(windows) == 2 and windows[0].start == points[0].ts and windows[0].end == points[2].ts + timedelta(minutes=15)
    assert windows[1].start == points[3].ts and windows[1].end == points[3].ts + timedelta(minutes=15)

    class NegativeModel:
        version = "negative-test"
        status = "test"
        def predict_load(self, ts):
            return 50000.0
        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            return {"value": -2.0, "p10": -4.0, "p90": 0.0}
    data = replace(forecast_input(), price_model=NegativeModel())
    data = replace(data, history=[row for row in data.history if row.ts < BASE + timedelta(hours=24)])
    bundle = WeeklyForecaster().generate(data)
    anchor_index = next(index for index, point in enumerate(bundle["exchange_ct_kwh"]) if point.origin == "source_copy")
    assert bundle["exchange_ct_kwh"][anchor_index].value == 8.0
    last_source = max((point for point in bundle["exchange_ct_kwh"] if point.origin == "source_copy"), key=lambda point: point.ts)
    day = next(point for point in bundle["exchange_ct_kwh"] if point.ts == last_source.ts + timedelta(hours=24))
    later = next(point for point in bundle["exchange_ct_kwh"] if point.ts == last_source.ts + timedelta(hours=48))
    last_value = last_source.value
    expected_offset = (last_value + 2) * (1 - (day.ts - last_source.ts.replace(minute=0)).total_seconds() / (48 * 3600))
    assert day.value == pytest.approx(-2 + expected_offset)
    assert day.p90 == pytest.approx(expected_offset)
    assert later.value == pytest.approx(-2.0) and later.p10 == pytest.approx(-4.0)
    assert len(bundle["load_mw"]) == len(bundle["residual_load_mw"]) == 672
    assert any(point.value < 0 for point in bundle["residual_load_mw"])
    assert bundle["recommended_windows"]


def test_bkl020_skipped_anchor_is_computed_once_before_first_estimate():
    from dataclasses import replace

    class SourceGapModel:
        version = "source-gap-test"
        status = "test"

        def __init__(self):
            self.calls = []

        def predict_load(self, ts):
            return 50000.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            self.calls.append(ts)
            return {"value": 6.8, "p10": 5.8, "p90": 7.8}

    model = SourceGapModel()
    data = replace(forecast_input(), price_model=model)
    last_actual = max((row for row in data.history if row.series == "day_ahead_price"), key=lambda row: row.ts)
    data = replace(data, issued_at=last_actual.ts)
    bundle = WeeklyForecaster().generate(data)
    first = next(point for point in bundle["exchange_ct_kwh"] if point.origin == "estimated")
    actual = last_actual.value * 0.1
    decay = 1 - (first.ts - last_actual.ts).total_seconds() / (48 * 3600)
    offset = (actual - 6.8) * decay
    assert first.ts == last_actual.ts + timedelta(hours=1)
    assert all(point.ts != last_actual.ts for point in bundle["exchange_ct_kwh"])
    assert first.value == pytest.approx(6.8 + offset)
    assert first.value == pytest.approx(actual, abs=0.05)
    assert first.value != pytest.approx(6.8)
    assert first.p10 == pytest.approx(5.8 + offset)
    assert first.p90 == pytest.approx(7.8 + offset)
    assert model.calls.count(last_actual.ts) == 1

    with_sources = WeeklyForecaster().generate(replace(data, issued_at=BASE))
    expected = {row.ts: row.value * 0.1 for row in data.history if row.series == "day_ahead_price"}
    for point in with_sources["exchange_ct_kwh"]:
        if point.origin == "source_copy":
            assert point.value == pytest.approx(expected[point.ts.replace(minute=0)])


def test_bkl025_first_estimate_is_distinct_from_issued_at_and_future_source_copy():
    from dataclasses import replace

    data = replace(forecast_input(), issued_at=BASE)
    last_source_hour = BASE + timedelta(hours=24)
    data = replace(data, history=[row for row in data.history if row.ts <= last_source_hour])
    bundle = WeeklyForecaster().generate(data)
    prices = bundle["exchange_ct_kwh"]
    first_estimate = next(point for point in prices if point.origin == "estimated")
    future_source = next(point for point in prices if point.ts == last_source_hour)

    assert bundle["issued_at"] == BASE
    assert future_source.ts > bundle["issued_at"]
    assert future_source.origin == "source_copy"
    assert future_source.value == pytest.approx(8.0)
    assert first_estimate.ts == last_source_hour + timedelta(hours=1)
    assert all(point.origin == "source_copy" for point in prices if point.ts < first_estimate.ts)


def test_fallback_fossil_is_not_duplicated_in_co2():
    from dataclasses import replace
    from unittest.mock import patch
    from app.co2 import MixCO2Model
    data = forecast_input()
    with patch.object(MixCO2Model, "intensity", autospec=True) as intensity:
        WeeklyForecaster().generate(data)
    fallback_row = intensity.call_args_list[0].args[1]
    assert fallback_row["forecast_residual"] is True
    assert fallback_row["coal"] == fallback_row["gas"] == fallback_row["lignite"] == 0.0


def test_tc010_full_run_performance_on_recorded_hardware(capsys):
    start = time.perf_counter()
    bundle = fixture_bundle()
    elapsed = time.perf_counter() - start
    print(f"TC-010 hardware={platform.platform()} processor={platform.processor()} elapsed_seconds={elapsed:.6f}")
    assert elapsed < 10
    assert all(len(bundle[name]) == 672 for name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh", "wind_mw", "solar_mw"))


def test_tc011_exact_24_metrics_and_recent_weighting():
    observations = [{"target": target, "horizon_hours": horizon, "forecast": 11, "observed": 10, "ts": BASE + timedelta(days=day)} for target in ("price", "grid_demand", "co2") for horizon in (24, 48, 72, 168) for day in (0, 120)]
    metrics = evaluate(observations)
    assert len(metrics) == 24
    assert {(m.target, m.horizon_hours, m.name) for m in metrics} == {(target, horizon, name) for target in ("price", "grid_demand", "co2") for horizon in (24, 48, 72, 168) for name in ("mae", "rmse")}
    weights = sample_weights(observations, BASE + timedelta(days=1))
    assert weights["recent_90d_min"] > weights["older_max"]


def test_tc012_explicit_policy_retain_replace_and_evidence():
    repository = SQLiteRepository()
    repository.set_active_model("old", {})
    assert activate(repository, "new-bad", {"mae": 2}, {"mae": 1}) == "old"
    assert json.loads(repository.get_active_model()["evidence"])["replaced"] is False
    assert activate(repository, "new-good", {"mae": 1}, {"mae": 1}) == "new-good"
    assert repository.get_active_model()["version"] == "new-good"


def test_bkl021_biomass_hydro_complete_derived_and_preserve_model_identity():
    bundle = fixture_bundle()
    for name in ("biomass_mw", "hydro_mw"):
        assert len(bundle[name]) == 672 and len({point.ts for point in bundle[name]}) == 672
        assert all(point.origin == "derived" for point in bundle[name])
    for index in range(672):
        total = sum(bundle[name][index].value for name in ("residual_load_mw", "biomass_mw", "hydro_mw", "wind_mw", "solar_mw"))
        assert total == pytest.approx(bundle["load_mw"][index].value, abs=0.000003)
    assert bundle["night_intervals"] == []


def test_tc015_complete_wind_solar_and_derivation_labels():
    bundle = fixture_bundle()
    for name in ("wind_mw", "solar_mw"):
        assert len(bundle[name]) == 672 and len({point.ts for point in bundle[name]}) == 672
        assert all(point.origin == "derived" for point in bundle[name])


def test_tc016_forecast_module_is_independent_and_complete():
    forecaster = WeeklyForecaster()
    bundle = forecaster.generate(forecast_input())
    assert bundle["horizon_hours"] == 168 and bundle["interval_seconds"] == 900
    assert all(len(bundle[name]) == 672 for name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh"))
    assert bundle["data_mode"] == "fixture_derived_not_live"


def test_bkl062_day_ahead_price_only_future_hour_uses_biomass_hydro_fallback_and_keeps_identity():
    from dataclasses import replace
    from unittest.mock import patch
    from app.co2 import MixCO2Model
    from app.domain import MarketPoint

    base_data = forecast_input()
    future_hour = BASE + timedelta(hours=24)
    # Keep historical rows before BASE+24h, and add a future hour with ONLY day_ahead_price
    history = [row for row in base_data.history if row.ts < future_hour]
    history.append(MarketPoint(future_hour, "day_ahead_price", 85.0, "EUR_MWH", "day_ahead_price"))
    data = replace(base_data, issued_at=BASE, history=history)

    expected_biomass = sum(r.value for r in history if r.series == "biomass") / sum(1 for r in history if r.series == "biomass")
    expected_hydro = sum(r.value for r in history if r.series == "hydro") / sum(1 for r in history if r.series == "hydro")
    assert expected_biomass > 0 and expected_hydro > 0

    real_intensity = MixCO2Model().intensity
    captured_calls = []

    def spy_intensity(self, mix_row, residual_mw, trade_delta_mw=0.0):
        captured_calls.append(dict(mix_row))
        return real_intensity(mix_row, residual_mw, trade_delta_mw=trade_delta_mw)

    with patch.object(MixCO2Model, "intensity", spy_intensity):
        bundle = WeeklyForecaster().generate(data)

    future_indices = [i for i, p in enumerate(bundle["exchange_ct_kwh"]) if p.ts.replace(minute=0, second=0, microsecond=0) == future_hour]
    assert len(future_indices) == 4
    for idx in future_indices:
        assert bundle["exchange_ct_kwh"][idx].origin == "source_copy"
        assert bundle["exchange_ct_kwh"][idx].value == pytest.approx(8.5)
        assert bundle["biomass_mw"][idx].value == pytest.approx(expected_biomass)
        assert bundle["hydro_mw"][idx].value == pytest.approx(expected_hydro)
        total = sum(bundle[name][idx].value for name in ("residual_load_mw", "biomass_mw", "hydro_mw", "wind_mw", "solar_mw"))
        assert total == pytest.approx(bundle["load_mw"][idx].value, abs=0.000003)
        mix_row = captured_calls[idx]
        assert mix_row["forecast_residual"] is True
        assert mix_row["coal"] == mix_row["gas"] == mix_row["lignite"] == 0.0

    # Also verify price_model mean_biomass / mean_hydro fallback when history lacks biomass/hydro series
    class MeanCarrierModel:
        version = "mean-carrier-test"
        status = "test"
        mean_biomass = 4200.0
        mean_hydro = 1900.0

        def predict_load(self, ts):
            return 52000.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            return {"value": 7.0, "p10": 5.0, "p90": 9.0}

    price_only_history = [MarketPoint(future_hour, "day_ahead_price", 85.0, "EUR_MWH", "day_ahead_price")]
    data_model_fallback = replace(base_data, issued_at=BASE, history=price_only_history, price_model=MeanCarrierModel())
    bundle_model = WeeklyForecaster().generate(data_model_fallback)
    for idx in future_indices:
        assert bundle_model["biomass_mw"][idx].value == pytest.approx(4200.0)
        assert bundle_model["hydro_mw"][idx].value == pytest.approx(1900.0)
        total = sum(bundle_model[name][idx].value for name in ("residual_load_mw", "biomass_mw", "hydro_mw", "wind_mw", "solar_mw"))
        assert total == pytest.approx(bundle_model["load_mw"][idx].value, abs=0.000003)
