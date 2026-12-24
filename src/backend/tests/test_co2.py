from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
from typing import Any

import pytest

from app.co2 import MixCO2Model, StorageScenario, guarded_mix_recalibrate
from app.domain import ContractError
from app.persistence import SQLiteRepository


BASE = datetime(2025, 1, 1, tzinfo=timezone.utc)


def mix_row(load=1000, gas=0, coal=0, wind=0, solar=0, imports=0, exports=0):
    return {"load": load, "gas": gas, "coal": coal, "lignite": 0, "biomass": 0, "hydro": 0, "nuclear": 0, "wind_onshore": wind, "wind_offshore": 0, "solar": solar, "import": imports, "export": exports}


def examples(count=96, gas_share=0.8):
    rows = []
    for index in range(count):
        row = mix_row(gas=100 * gas_share, coal=100 * (1 - gas_share), wind=100, solar=50, imports=20, exports=5)
        row["ts"] = BASE + timedelta(hours=index)
        rows.append(row)
    return rows


def test_known_mix_import_export_and_typed_zero_or_missing_data():
    model = MixCO2Model()
    assert model.intensity(mix_row(gas=100))["value"] == 49.0
    assert model.intensity(mix_row(wind=500, solar=300, imports=100, exports=50))["value"] == 39.9
    with pytest.raises(ContractError) as error:
        model.intensity(mix_row(load=0))
    assert error.value.code == "zero_load"
    with pytest.raises(ContractError) as error:
        model.intensity({"load": 100})
    assert error.value.code == "insufficient_input"


def test_forecast_residual_and_changed_fossil_share_have_no_artificial_floor():
    row = mix_row(load=1000)
    row["forecast_residual"] = True
    assert MixCO2Model().intensity(row)["value"] == 556.0
    adapted = MixCO2Model(gas_share=0, coal_share=1)
    assert adapted.intensity(row)["value"] == 820.0
    renewable = mix_row(load=1000, wind=500, solar=500)
    renewable["forecast_residual"] = True
    assert MixCO2Model().intensity(renewable)["value"] == 29.5


def test_bkl034_storage_quarter_hour_vectors_use_separate_sqrt_efficiencies():
    scenario = StorageScenario(capacity_mwh=100, power_mw=4, round_trip_efficiency=0.64)

    charging = scenario.apply(-4, 0, dt_hours=0.25)
    assert charging["charge_mw"] == pytest.approx(4)
    assert charging["discharge_mw"] == 0
    assert charging["soc_mwh"] == pytest.approx(0.8)
    assert charging["adjusted_residual_mw"] == pytest.approx(0)

    discharging = scenario.apply(4, 10, dt_hours=0.25)
    assert discharging["charge_mw"] == 0
    assert discharging["discharge_mw"] == pytest.approx(4)
    assert discharging["soc_mwh"] == pytest.approx(8.75)
    assert discharging["adjusted_residual_mw"] == pytest.approx(0)


def test_bkl034_storage_charge_power_limit_is_uniquely_binding():
    scenario = StorageScenario(capacity_mwh=100, power_mw=4, round_trip_efficiency=0.64)
    charging = scenario.apply(-100, 0, dt_hours=0.25)
    assert charging == pytest.approx({
        "adjusted_residual_mw": -96.0,
        "charge_mw": 4.0,
        "discharge_mw": 0.0,
        "soc_mwh": 0.8,
    })


def test_bkl034_storage_discharge_power_limit_is_uniquely_binding():
    scenario = StorageScenario(capacity_mwh=100, power_mw=4, round_trip_efficiency=0.64)
    discharging = scenario.apply(100, 10, dt_hours=0.25)
    assert discharging == pytest.approx({
        "adjusted_residual_mw": 96.0,
        "charge_mw": 0.0,
        "discharge_mw": 4.0,
        "soc_mwh": 8.75,
    })


def test_bkl034_storage_converts_15_and_60_minutes_explicitly():
    scenario = StorageScenario(capacity_mwh=100, power_mw=4)
    for dt_hours, charged_mwh in ((0.25, 1.0), (1.0, 4.0)):
        charging = scenario.apply(-4, 0, dt_hours=dt_hours)
        assert charging["soc_mwh"] == pytest.approx(charged_mwh)
        discharging = scenario.apply(4, 10, dt_hours=dt_hours)
        assert discharging["soc_mwh"] == pytest.approx(10 - charged_mwh)


def test_bkl034_storage_multi_cycle_energy_conservation():
    scenario = StorageScenario(capacity_mwh=100, power_mw=4, round_trip_efficiency=0.64)
    soc = 0.0
    charged_mwh = 0.0
    discharged_mwh = 0.0
    for _ in range(3):
        for _ in range(4):
            result = scenario.apply(-4, soc, dt_hours=0.25)
            charged_mwh += result["charge_mw"] * 0.25
            soc = result["soc_mwh"]
        while soc > 0:
            result = scenario.apply(4, soc, dt_hours=0.25)
            discharged_mwh += result["discharge_mw"] * 0.25
            soc = result["soc_mwh"]

    assert soc == pytest.approx(0)
    assert charged_mwh == pytest.approx(12)
    assert discharged_mwh == pytest.approx(7.68)
    assert discharged_mwh / charged_mwh == pytest.approx(0.64)


def test_bkl034_storage_validates_configuration_state_and_interval():
    invalid_configs: tuple[dict[str, Any], ...] = (
        {"capacity_mwh": -1}, {"capacity_mwh": float("inf")}, {"capacity_mwh": float("nan")},
        {"power_mw": -1}, {"power_mw": float("inf")}, {"power_mw": float("nan")},
        {"initial_soc_mwh": -1}, {"initial_soc_mwh": float("inf")}, {"initial_soc_mwh": float("nan")},
        {"round_trip_efficiency": 0}, {"round_trip_efficiency": -0.1},
        {"round_trip_efficiency": 1.01}, {"round_trip_efficiency": float("inf")},
        {"round_trip_efficiency": float("nan")},
        {"capacity_mwh": 1, "initial_soc_mwh": 1.1},
    )
    for config in invalid_configs:
        with pytest.raises(ValueError):
            StorageScenario(**config)

    scenario = StorageScenario(capacity_mwh=10, power_mw=5)
    for soc in (-0.1, 10.1, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            scenario.apply(1, soc, dt_hours=0.25)
    for dt_hours in (0, -0.25, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            scenario.apply(1, 0, dt_hours=dt_hours)
    for residual in (float("inf"), float("nan")):
        with pytest.raises(ValueError):
            scenario.apply(residual, 0, dt_hours=0.25)


def test_bkl034_storage_soc_power_headroom_and_no_simultaneous_operation():
    scenario = StorageScenario(capacity_mwh=1, power_mw=4, round_trip_efficiency=0.64)

    near_full = scenario.apply(-4, 0.9, dt_hours=0.25)
    assert near_full["charge_mw"] == pytest.approx(0.5)
    assert near_full["soc_mwh"] == pytest.approx(1)
    assert near_full["adjusted_residual_mw"] == pytest.approx(-3.5)

    nearly_empty = scenario.apply(4, 0.5, dt_hours=0.25)
    assert nearly_empty["discharge_mw"] == pytest.approx(1.6)
    assert nearly_empty["soc_mwh"] == pytest.approx(0)
    assert nearly_empty["adjusted_residual_mw"] == pytest.approx(2.4)

    idle = scenario.apply(0, 0.5, dt_hours=0.25)
    assert idle == {"adjusted_residual_mw": 0, "charge_mw": 0.0, "discharge_mw": 0.0, "soc_mwh": 0.5}
    for result in (near_full, nearly_empty, idle):
        assert not (result["charge_mw"] > 0 and result["discharge_mw"] > 0)


def test_bkl034_zero_default_storage_is_exact_identity():
    scenario = StorageScenario()
    for residual in (-100, 0, 100):
        assert scenario.apply(residual, 0, dt_hours=0.25) == {
            "adjusted_residual_mw": residual,
            "charge_mw": 0.0,
            "discharge_mw": 0.0,
            "soc_mwh": 0,
        }


def test_bkl034_forecast_integrates_quarter_hour_storage_soc_across_intervals():
    from dataclasses import replace
    from unittest.mock import patch

    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster

    class RenewableModel:
        version = "storage-integration"
        status = "test"

        def predict(self, weather, ts):
            minute = (ts - data.issued_at).total_seconds() / 60
            wind = {15: 104.0, 30: 104.0, 45: 96.0, 60: 96.0}.get(minute, 100.0)
            return {"wind_onshore": wind, "wind_offshore": 0.0, "solar": 0.0}

    class PriceModel:
        version = "storage-integration"
        status = "test"

        def predict_load(self, ts):
            return 100.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            return {"value": 10.0, "p10": 9.0, "p90": 11.0}

    data = replace(
        forecast_input(),
        history=[],
        renewable_model=RenewableModel(),
        price_model=PriceModel(),
        storage_scenario=StorageScenario(capacity_mwh=2, power_mw=4, name="quarter-hour-test"),
    )
    calls = []
    original_apply = StorageScenario.apply

    def recording_apply(self, residual_mw, soc_mwh, dt_hours):
        calls.append((residual_mw, soc_mwh, dt_hours))
        return original_apply(self, residual_mw, soc_mwh, dt_hours)

    with patch.object(StorageScenario, "apply", recording_apply):
        bundle = WeeklyForecaster().generate(data)

    assert len(calls) == 672
    assert all(dt_hours == 0.25 for _, _, dt_hours in calls)
    assert [call[0] for call in calls[:5]] == pytest.approx([-4, -4, 4, 4, 0])
    assert [call[1] for call in calls[:5]] == pytest.approx([0, 1, 2, 1, 0])
    assert [point.value for point in bundle["residual_load_mw"][:5]] == pytest.approx([0, 0, 0, 0, 0])
    assert bundle["storage_scenario"] == "quarter-hour-test"


def test_actual_coal_gas_is_not_added_again_as_forecast_residual():
    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster
    from unittest.mock import patch
    from dataclasses import replace
    data = forecast_input()
    model = MixCO2Model()
    with patch.object(MixCO2Model, "intensity", autospec=True) as intensity:
        WeeklyForecaster().generate(replace(data, co2_model=model))
    first_row = intensity.call_args_list[3].args[1]
    assert first_row["forecast_residual"] is False
    direct = mix_row(load=1000, gas=100, coal=100)
    direct["forecast_residual"] = False
    assert model.intensity(direct)["value"] == 131.0
    direct["forecast_residual"] = True
    assert model.intensity(direct)["value"] > 131.0


def test_renewable_model_predict_is_called_once_per_interval_and_once_for_anchor():
    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster
    from dataclasses import replace
    class CountingModel:
        version = "counting"
        status = "test"
        calls = 0
        def predict(self, weather, ts):
            self.calls += 1
            return {"wind_onshore": 0.0, "wind_offshore": 0.0, "solar": 0.0}
    model = CountingModel()
    WeeklyForecaster().generate(replace(forecast_input(), renewable_model=model))
    assert model.calls == 673  # One out-of-horizon anchor plus 672 distinct interval evaluations.


def test_incomplete_history_is_skipped_without_aborting_fresh_runtime():
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.calibration import REGION_COORDINATES
    from app.fixtures import market_rows, weather_payload
    from app.runtime import LiveForecastRuntime
    incomplete = []
    for index in range(48):
        row = mix_row()
        row.pop("coal")
        row["ts"] = BASE + timedelta(hours=index)
        incomplete.append(row)
    repository = SQLiteRepository()
    result = guarded_mix_recalibrate(repository, incomplete, BASE + timedelta(days=2))
    assert result["status"] == "insufficient_data" and result["observations"] == 0 and result["skipped"] == 48

    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()
    class Market:
        def __init__(self, start, end):
            pass
        def read(self, next_day=False):
            return [row for row in MarketFixtureAdapter(market_rows(192)).read() if row.series != "coal"]
    runtime = LiveForecastRuntime(Weather, Market, repository=SQLiteRepository())
    seeded_mix = runtime.repository.get_config("active_mix_model")
    bundle = runtime.get()
    assert bundle["co2_guard_status"] == "insufficient_data"
    assert len(bundle["co2_g_kwh"]) == 672
    assert runtime.repository.get_config("active_mix_model") == seeded_mix


def test_guarded_rolling_mix_activation_and_retention():
    repository = SQLiteRepository()
    result = guarded_mix_recalibrate(repository, examples(), BASE + timedelta(days=7))
    assert result["status"] in {"activated", "retained"}
    assert result["evidence"]["holdout_rows"] == 29
    assert "proxy_mae" in result["evidence"]
    assert guarded_mix_recalibrate(repository, examples(47), BASE + timedelta(days=8))["status"] == "insufficient_data"
    previous = MixCO2Model(gas_share=0, coal_share=1)
    repository.set_config("active_mix_model", json.dumps({"model": asdict(previous)}))
    changed = guarded_mix_recalibrate(repository, examples(gas_share=0.8), BASE + timedelta(days=9))
    assert changed["status"] in {"activated", "retained"}


def test_bkl035_trade_scenario_is_immutable_finite_and_zero_by_default():
    from dataclasses import FrozenInstanceError

    from app.co2 import TradeScenario

    scenario = TradeScenario()
    assert scenario.name == "none"
    assert scenario.net_import_delta_mw == 0
    with pytest.raises(FrozenInstanceError):
        scenario.net_import_delta_mw = 100
    for value in (float("inf"), float("-inf"), float("nan")):
        with pytest.raises(ValueError, match="net_import_delta_mw must be finite"):
            TradeScenario(net_import_delta_mw=value)


def test_bkl035_trade_co2_sign_and_explicit_zero_identity():
    model = MixCO2Model(import_factor=400)
    row = mix_row(load=1000, gas=100)
    baseline = model.intensity(row)["value"]
    assert baseline == 49.0
    assert model.intensity(row, trade_delta_mw=0)["value"] == baseline
    assert model.intensity(row, trade_delta_mw=100)["value"] == pytest.approx(89.0)
    assert model.intensity(row, trade_delta_mw=-100)["value"] == pytest.approx(9.0)


def test_bkl035_forecast_residual_co2_uses_trade_adjusted_residual_and_import_term():
    from dataclasses import replace

    from app.co2 import TradeScenario
    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster

    class ZeroRenewableModel:
        version = "trade-co2-composition"
        status = "test"

        def predict(self, weather, ts):
            return {"wind_onshore": 0.0, "wind_offshore": 0.0, "solar": 0.0}

    class PriceModel:
        version = "trade-co2-composition"
        status = "test"

        def predict_load(self, ts):
            return 50000.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            return {"value": 10.0, "p10": 9.0, "p90": 11.0}

    def generate(net_import_delta_mw):
        data = replace(
            forecast_input(),
            history=[],
            renewable_model=ZeroRenewableModel(),
            price_model=PriceModel(),
            co2_model=MixCO2Model(),
            trade_scenario=TradeScenario(net_import_delta_mw=net_import_delta_mw),
        )
        return WeeklyForecaster().generate(data)

    baseline = generate(0)
    imported = generate(1000)
    exported = generate(-1000)
    assert baseline["residual_load_mw"][0].value == 50000
    assert imported["residual_load_mw"][0].value == 49000
    assert exported["residual_load_mw"][0].value == 51000
    assert baseline["co2_g_kwh"][0].value == pytest.approx(556.0)
    assert imported["co2_g_kwh"][0].value == pytest.approx(552.88)
    assert exported["co2_g_kwh"][0].value == pytest.approx(559.12)


def _run_bkl035_trade_forecast(net_import_delta_mw):
    from dataclasses import replace

    from app.co2 import TradeScenario
    from app.fixtures import BASE, forecast_input
    from app.forecast import WeeklyForecaster

    class ResidualPriceModel:
        version = "trade-recording"
        status = "test"

        def __init__(self):
            self.residuals = {}

        def predict_load(self, ts):
            return 50000.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            self.residuals[ts] = residual_override
            value = residual_override / 1000
            return {"value": value, "p10": value - 1, "p90": value + 1}

    model = ResidualPriceModel()
    data = replace(
        forecast_input(),
        issued_at=BASE,
        history=[row for row in forecast_input().history if row.ts <= BASE + timedelta(hours=24)],
        price_model=model,
        trade_scenario=TradeScenario(net_import_delta_mw=net_import_delta_mw),
    )
    return WeeklyForecaster().generate(data), model, data


def test_bkl035_trade_forecast_direction_anchor_co2_source_copy_and_stack():
    from app.fixtures import BASE

    baseline, baseline_model, data = _run_bkl035_trade_forecast(0)
    imported, import_model, _ = _run_bkl035_trade_forecast(1000)
    exported, export_model, _ = _run_bkl035_trade_forecast(-1000)
    anchor = max(row.ts for row in data.history if row.series == "day_ahead_price")

    for index in range(672):
        assert imported["residual_load_mw"][index].value == pytest.approx(baseline["residual_load_mw"][index].value - 1000, abs=0.000001)
        assert exported["residual_load_mw"][index].value == pytest.approx(baseline["residual_load_mw"][index].value + 1000, abs=0.000001)
        for bundle, delta in ((baseline, 0), (imported, 1000), (exported, -1000)):
            stack = sum(bundle[name][index].value for name in ("residual_load_mw", "biomass_mw", "hydro_mw", "wind_mw", "solar_mw"))
            assert stack + delta == pytest.approx(bundle["load_mw"][index].value, abs=0.00001)

    assert import_model.residuals[anchor] == pytest.approx(baseline_model.residuals[anchor] - 1000)
    assert export_model.residuals[anchor] == pytest.approx(baseline_model.residuals[anchor] + 1000)
    late_ts = BASE + timedelta(hours=96)
    baseline_late = next(point for point in baseline["exchange_ct_kwh"] if point.ts == late_ts)
    import_late = next(point for point in imported["exchange_ct_kwh"] if point.ts == late_ts)
    export_late = next(point for point in exported["exchange_ct_kwh"] if point.ts == late_ts)
    assert baseline_late.origin == import_late.origin == export_late.origin == "estimated"
    assert import_late.value == pytest.approx(baseline_late.value - 1)
    assert export_late.value == pytest.approx(baseline_late.value + 1)
    assert import_late.p10 == pytest.approx(baseline_late.p10 - 1)
    assert export_late.p90 == pytest.approx(baseline_late.p90 + 1)

    for bundle in (baseline, imported, exported):
        source_copy = [(point.ts, point.value, point.origin, point.p10, point.p90) for point in bundle["exchange_ct_kwh"] if point.origin == "source_copy"]
        assert source_copy == [(point.ts, point.value, point.origin, point.p10, point.p90) for point in baseline["exchange_ct_kwh"] if point.origin == "source_copy"]
    assert imported["co2_g_kwh"][0].value == pytest.approx(baseline["co2_g_kwh"][0].value + 8, abs=0.000001)
    assert exported["co2_g_kwh"][0].value == pytest.approx(baseline["co2_g_kwh"][0].value - 8, abs=0.000001)


def test_bkl035_storage_runs_before_trade_and_preserves_soc_trajectory():
    from dataclasses import replace
    from unittest.mock import patch

    from app.co2 import TradeScenario
    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster

    class RenewableModel:
        version = "storage-trade-composition"
        status = "test"

        def predict(self, weather, ts):
            minute = (ts - data.issued_at).total_seconds() / 60
            wind = {15: 104.0, 30: 104.0, 45: 96.0, 60: 96.0}.get(minute, 100.0)
            return {"wind_onshore": wind, "wind_offshore": 0.0, "solar": 0.0}

    class PriceModel:
        version = "storage-trade-composition"
        status = "test"

        def predict_load(self, ts):
            return 100.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            return {"value": 10.0, "p10": 9.0, "p90": 11.0}

    data = replace(
        forecast_input(),
        history=[],
        renewable_model=RenewableModel(),
        price_model=PriceModel(),
        storage_scenario=StorageScenario(capacity_mwh=2, power_mw=4, name="composition"),
    )
    original_apply = StorageScenario.apply

    def generate(data_input):
        calls = []

        def recording_apply(self, residual_mw, soc_mwh, dt_hours):
            calls.append((residual_mw, soc_mwh, dt_hours))
            return original_apply(self, residual_mw, soc_mwh, dt_hours)

        with patch.object(StorageScenario, "apply", recording_apply):
            bundle = WeeklyForecaster().generate(data_input)
        return bundle, calls

    storage_only, storage_calls = generate(data)
    joint, joint_calls = generate(replace(data, trade_scenario=TradeScenario(name="joint", net_import_delta_mw=1)))
    assert joint_calls == storage_calls
    assert [call[0] for call in joint_calls[:5]] == pytest.approx([-4, -4, 4, 4, 0])
    assert [call[1] for call in joint_calls[:5]] == pytest.approx([0, 1, 2, 1, 0])
    assert all(joint["residual_load_mw"][index].value == pytest.approx(point.value - 1) for index, point in enumerate(storage_only["residual_load_mw"]))


def test_bkl035_explicit_zero_trade_is_exact_default_identity():
    from dataclasses import replace

    from app.co2 import TradeScenario
    from app.domain import jsonable
    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster

    data = forecast_input()
    implicit = WeeklyForecaster().generate(data)
    explicit = WeeklyForecaster().generate(replace(data, trade_scenario=TradeScenario()))
    assert jsonable(explicit) == jsonable(implicit)


def _tiered_rows(count: int = 80, offset_hours: int = 0) -> list[dict]:
    rows = []
    for index in range(count):
        regime = index % 3
        if regime == 0:
            # Low residual (1000 MW), 50% domestic fossil coverage, high gas share
            load, wind, solar = 2000.0, 700.0, 300.0
            lignite, coal, gas = 100.0, 100.0, 300.0
        elif regime == 1:
            # Mid residual (4000 MW), 70% domestic fossil coverage, balanced fossil mix
            load, wind, solar = 5000.0, 700.0, 300.0
            lignite, coal, gas = 1200.0, 600.0, 1000.0
        else:
            # High residual (8000 MW), 85% domestic fossil coverage, lignite-heavy
            load, wind, solar = 9000.0, 700.0, 300.0
            lignite, coal, gas = 4000.0, 1400.0, 1400.0
        row = mix_row(load=load, gas=gas, coal=coal, wind=wind, solar=solar, imports=100.0, exports=50.0)
        row["lignite"] = lignite
        row["ts"] = BASE + timedelta(hours=offset_hours + index)
        rows.append(row)
    return rows


def test_bkl045_lignite_is_included_in_observed_emissions_and_omitting_key_is_backward_compatible():
    model = MixCO2Model()
    row = mix_row(load=1000, gas=100, coal=100)
    row["lignite"] = 200
    assert model.intensity(row)["value"] == pytest.approx(311.0)

    minimal_row = {"load": 1000, "gas": 100, "coal": 0, "biomass": 0, "hydro": 0, "nuclear": 0, "wind_onshore": 0, "wind_offshore": 0, "solar": 0}
    assert model.intensity(minimal_row)["value"] == pytest.approx(49.0)


def test_bkl045_fit_rolling_mix_calibrates_covered_residual_tiers_and_round_trips():
    from app.co2 import fit_rolling_mix

    train = _tiered_rows(60)
    model = fit_rolling_mix(train, "mix-bkl045-tiers")
    assert len(model.residual_tiers) == 3
    assert [tier["upper_mw"] for tier in model.residual_tiers] == [1000.0, 4000.0, None]
    assert model.residual_tiers[0]["fossil_coverage_ratio"] == pytest.approx(0.5)
    assert model.residual_tiers[1]["fossil_coverage_ratio"] == pytest.approx(0.7)
    assert model.residual_tiers[2]["fossil_coverage_ratio"] == pytest.approx(0.85)
    assert model.lignite_share > 0.0

    low_forecast = mix_row(load=2000, wind=700, solar=300, imports=100, exports=50)
    low_forecast["forecast_residual"] = True
    high_forecast = mix_row(load=9000, wind=700, solar=300, imports=100, exports=50)
    high_forecast["forecast_residual"] = True
    assert model.intensity(low_forecast)["value"] == pytest.approx(
        (700 * 11.0 + 300 * 48.0 + 1000 * model.residual_tiers[0]["effective_intensity_g_kwh"]) / 2000.0
    )
    assert model.intensity(high_forecast)["value"] == pytest.approx(
        (700 * 11.0 + 300 * 48.0 + 8000 * model.residual_tiers[2]["effective_intensity_g_kwh"]) / 9000.0
    )

    serialized = model.to_dict()
    assert json.loads(json.dumps(serialized)) == serialized
    restored = MixCO2Model.from_dict(serialized)
    assert restored == model
    assert restored.intensity(high_forecast)["value"] == pytest.approx(model.intensity(high_forecast)["value"])


def test_bkl045_guarded_recalibration_activates_on_improvement_and_retains_on_regression():
    repository = SQLiteRepository()
    rows = _tiered_rows(90)
    activated = guarded_mix_recalibrate(repository, rows, BASE + timedelta(days=5))
    assert activated["status"] == "activated"
    evidence = activated["evidence"]
    assert evidence["proxy_mae"] <= evidence["previous_proxy_mae"]
    assert evidence["proxy_mae"] <= evidence["baseline_proxy_mae"]
    assert evidence["proxy_mae"] < 10.0
    assert evidence["baseline_proxy_mae"] > 50.0
    stored = json.loads(repository.get_config("active_mix_model"))
    assert stored["model"]["version"] == activated["version"]
    assert len(stored["model"]["residual_tiers"]) == 3

    # Later holdout that shifts to 80% gas / 20% coal should retain the baseline-matching model or reject regression.
    regressing_rows = _tiered_rows(70, offset_hours=0)
    for index in range(30):
        row = mix_row(load=2000, gas=800, coal=200, wind=700, solar=300, imports=0, exports=0)
        row["ts"] = BASE + timedelta(hours=70 + index)
        regressing_rows.append(row)
    retained = guarded_mix_recalibrate(repository, regressing_rows, BASE + timedelta(days=6))
    assert retained["status"] == "retained"
    assert json.loads(repository.get_config("active_mix_model"))["model"]["version"] == activated["version"]


def test_bkl045_legacy_mix_factors_v1_deserializes_and_restores_in_runtime():
    from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
    from app.calibration import REGION_COORDINATES
    from app.co2 import model_from_evidence
    from app.fixtures import market_rows, weather_payload
    from app.runtime import LiveForecastRuntime

    legacy_payload = {
        "model": {
            "version": "mix-factors-v1",
            "factors": {
                "coal": 820.0, "lignite": 900.0, "gas": 490.0, "biomass": 230.0,
                "hydro": 24.0, "nuclear": 12.0, "wind_onshore": 11.0,
                "wind_offshore": 11.0, "solar": 48.0,
            },
            "gas_share": 0.8,
            "coal_share": 0.2,
            "import_factor": 400.0,
            "status": "active",
        }
    }
    restored = model_from_evidence(legacy_payload)
    assert restored.version == "mix-factors-v1"
    assert restored.residual_tiers == ()
    assert restored.lignite_share == 0.0
    row = mix_row(load=1000)
    row["forecast_residual"] = True
    assert restored.intensity(row)["value"] == pytest.approx(556.0)

    repository = SQLiteRepository()
    repository.set_config("active_mix_model", json.dumps(legacy_payload))

    class Weather:
        def read(self):
            return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()

    class Market:
        def __init__(self, start, end):
            pass

        def read(self, next_day=False):
            return MarketFixtureAdapter(market_rows(192)).read()

    runtime = LiveForecastRuntime(Weather, Market, repository=repository)
    assert runtime.co2_model.version == "mix-factors-v1"
    assert runtime.co2_model.residual_tiers == ()


def test_bkl045_storage_and_trade_compose_with_tiered_model_and_preserve_zero_default_identity():
    from dataclasses import replace

    from app.co2 import TradeScenario, fit_rolling_mix
    from app.domain import jsonable
    from app.fixtures import forecast_input
    from app.forecast import WeeklyForecaster

    class ZeroRenewableModel:
        version = "bkl045-compose"
        status = "test"

        def predict(self, weather, ts):
            return {"wind_onshore": 0.0, "wind_offshore": 0.0, "solar": 0.0}

    class FixedLoadPriceModel:
        version = "bkl045-compose"
        status = "test"

        def predict_load(self, ts):
            return 50000.0

        def predict_price(self, ts, wind, solar, history=(), residual_override=None):
            return {"value": 10.0, "p10": 9.0, "p90": 11.0}

    tiered_model = fit_rolling_mix(_tiered_rows(60), "mix-tiered-compose")
    base_data = replace(
        forecast_input(),
        history=[],
        renewable_model=ZeroRenewableModel(),
        price_model=FixedLoadPriceModel(),
        co2_model=tiered_model,
    )
    implicit = WeeklyForecaster().generate(base_data)
    explicit_zero = WeeklyForecaster().generate(
        replace(base_data, storage_scenario=StorageScenario(), trade_scenario=TradeScenario())
    )
    assert jsonable(explicit_zero) == jsonable(implicit)

    imported = WeeklyForecaster().generate(
        replace(base_data, trade_scenario=TradeScenario(net_import_delta_mw=1000.0))
    )
    for index in range(672):
        assert imported["load_mw"][index].value == pytest.approx(implicit["load_mw"][index].value)
        assert imported["residual_load_mw"][index].value == pytest.approx(
            implicit["residual_load_mw"][index].value - 1000.0,
            abs=0.000001,
        )
    assert imported["co2_g_kwh"][0].value != pytest.approx(implicit["co2_g_kwh"][0].value)


def test_bkl075_missing_nuclear_is_optional_in_intensity_fit_and_guarded_recalibrate():
    from app.co2 import ACCOUNTED_CARRIERS, REQUIRED, fit_rolling_mix

    assert "nuclear" not in REQUIRED
    assert "nuclear" in ACCOUNTED_CARRIERS

    rows_without_nuclear = []
    for row in examples(count=96, gas_share=0.8):
        clean = {k: v for k, v in row.items() if k != "nuclear"}
        rows_without_nuclear.append(clean)

    # MixCO2Model.intensity() accepts rows without nuclear (defaults to 0.0)
    # and still accounts for nuclear emissions (12.0 g/kWh) when present.
    model = MixCO2Model()
    without_nuclear = {k: v for k, v in mix_row(load=1000, gas=100).items() if k != "nuclear"}
    with_nuclear = mix_row(load=1000, gas=100)
    with_nuclear["nuclear"] = 500
    assert model.intensity(without_nuclear)["value"] == pytest.approx(49.0)
    assert model.intensity(with_nuclear)["value"] == pytest.approx(49.0 + (500 * 12.0) / 1000.0)

    # fit_rolling_mix() handles omitted nuclear safely.
    fitted = fit_rolling_mix(rows_without_nuclear[:60], "mix-bkl075-no-nuclear")
    assert fitted.gas_share == pytest.approx(0.8)
    assert fitted.coal_share == pytest.approx(0.2)
    assert fitted.intensity(without_nuclear)["value"] == pytest.approx(49.0)

    # guarded_mix_recalibrate() accepts >= 48 rows omitting nuclear without insufficient_data.
    repository = SQLiteRepository()
    result = guarded_mix_recalibrate(repository, rows_without_nuclear, BASE + timedelta(days=7))
    assert result["status"] in {"activated", "retained"}
    assert result["evidence"]["train_rows"] == 67
    assert result["evidence"]["holdout_rows"] == 29

    # Still rejects rows missing a genuinely required carrier (e.g. coal).
    missing_coal = [{k: v for k, v in row.items() if k != "coal"} for row in rows_without_nuclear]
    rejected = guarded_mix_recalibrate(repository, missing_coal, BASE + timedelta(days=8))
    assert rejected["status"] == "insufficient_data"
    assert rejected["observations"] == 0
    assert rejected["skipped"] == 96
