from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json

from app.load_price import LoadPriceModel, fit_load_price, fit_merit_order, german_holiday, guarded_load_price_recalibrate, residual_load
from app.merit_order import DEFAULT_STACK, dispatch
from app.persistence import SQLiteRepository


def examples(count=120):
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    rows = []
    for index in range(count):
        ts = base + timedelta(hours=index)
        load = 50000 + (ts.hour % 6) * 1000 + ts.weekday() * 100
        values = {"wind_onshore": 10000 + (index % 97) * 100, "wind_offshore": 3000, "solar": max(0, 5000 - abs(ts.hour - 12) * 500), "biomass": 4000, "hydro": 2000}
        residual = load - sum(values.values())
        price = 50 + 2 * residual / 10000
        rows.append({"ts": ts, "load": load, **values, "day_ahead_price": price})
    return rows


def test_residual_load_preserves_surplus_and_german_holiday_calendar():
    row = {"load": 1000, "wind_onshore": 2000, "wind_offshore": 500, "solar": 300, "biomass": 100, "hydro": 100, "nuclear": 999}
    assert residual_load(row) == -2000  # Nuclear is deliberately not renewable.
    assert german_holiday(datetime(2026, 4, 3).date())  # Good Friday, computed Easter rule.
    assert not german_holiday(datetime(2026, 4, 2).date())


def test_fit_explainable_calendar_load_price_and_empirical_intervals():
    rows = examples()
    model = fit_load_price(rows, "test-candidate")
    ts = rows[-1]["ts"]
    renewable = sum(rows[-1][target] for target in ("wind_onshore", "wind_offshore", "solar"))
    prediction = model.predict_price(ts, renewable, 0)
    assert prediction["load"] > 0 and "residual_load" in prediction
    assert prediction["p10"] <= prediction["value"] <= prediction["p90"]
    assert (model.residual_p10, model.residual_p90) != (-4.0, 4.0)
    assert model.load_profiles


def test_guarded_load_price_retains_linear_when_merit_candidate_is_worse():
    repository = SQLiteRepository()
    result = guarded_load_price_recalibrate(repository, examples(), datetime(2025, 1, 7, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["target_decisions"]["load"]["status"] == "activated"
    assert result["evidence"]["target_decisions"]["price"]["status"] == "retained"
    assert result["evidence"]["model"]["model_type"] == "linear_residual_calendar"
    metrics = result["evidence"]["metrics"]
    assert metrics["load"]["candidate"] <= metrics["load"]["same_weekday_hour_baseline"]
    assert metrics["price"]["candidate"] > metrics["price"]["linear_candidate"]
    assert set(result["evidence"]["price_horizons"]) == {"24", "48", "72", "168"}
    assert result["evidence"]["holdout_rows"] == 36
    assert repository.get_config("active_load_price_model") is not None
    assert guarded_load_price_recalibrate(repository, examples(47), datetime(2025, 1, 8, tzinfo=timezone.utc))["status"] == "insufficient_data"


def merit_examples():
    rows = examples(720)
    for row in rows:
        residual = residual_load(row)
        merit = dispatch(residual, DEFAULT_STACK, -5.0, 30.0)["merit_cost_ct_kwh"]
        row["day_ahead_price"] = 10 * (2.0 + 1.1 * merit + 0.5 * residual / 10000)
    return rows


def test_merit_order_dispatch_calibration_and_guarded_activation():
    rows = merit_examples()
    model = fit_merit_order(rows[:84], "merit-test")
    prediction = model.predict_price(rows[0]["ts"], rows[0]["wind_onshore"] + rows[0]["wind_offshore"], rows[0]["solar"])
    assert model.model_type == "residual_merit_order" and prediction["marginal_unit"]
    assert model.merit_spread > 0 and {unit["carrier"] for unit in model.merit_stack} == {"nuclear", "hydro", "biomass", "wind", "solar", "lignite", "coal", "gas", "imports"}
    negative = model.predict_price(rows[0]["ts"], 100000, 0, residual_override=-10000)
    assert negative["marginal_unit"] == "surplus_export_curtailment" and negative["merit_cost_ct_kwh"] < 0
    result = guarded_load_price_recalibrate(SQLiteRepository(), rows, datetime(2025, 1, 7, tzinfo=timezone.utc))
    assert result["status"] == "activated" and result["evidence"]["plausible_nonconstant"]
    assert result["evidence"]["metrics"]["price"]["candidate"] <= result["evidence"]["metrics"]["price"]["linear_candidate"]


def test_initial_training_uses_seasonal_not_constant_baseline_and_no_activation_without_data():
    repository = SQLiteRepository()
    result = guarded_load_price_recalibrate(repository, examples(), datetime(2025, 1, 7, tzinfo=timezone.utc))
    assert result["status"] in {"activated", "retained"}
    model = fit_load_price(examples(), "profile-check")
    prices = {round(model.predict_price(row["ts"], 0, 0)["value"], 6) for row in examples()[:24]}
    assert len(prices) > 1 and model.load_profiles
    empty = SQLiteRepository()
    insufficient = guarded_load_price_recalibrate(empty, examples(47), datetime(2025, 1, 8, tzinfo=timezone.utc))
    assert insufficient["status"] == "insufficient_data"
    assert empty.get_config("active_load_price_model") is None


def test_guarded_load_price_retains_better_previous_model():
    repository = SQLiteRepository()
    rows = examples()
    previous = fit_load_price(rows, "previous-good")
    repository.set_config("active_load_price_model", json.dumps({"model": asdict(previous)}))
    result = guarded_load_price_recalibrate(repository, rows, datetime(2025, 1, 7, tzinfo=timezone.utc))
    assert result["status"] == "retained"
    assert result["version"] == "previous-good"


def _three_regime_examples(count=600):
    from zoneinfo import ZoneInfo
    from app.domain import WeatherSample

    berlin = ZoneInfo("Europe/Berlin")
    base = datetime(2025, 3, 1, tzinfo=timezone.utc)
    rows = []
    for index in range(count):
        ts = base + timedelta(hours=index)
        local = ts.astimezone(berlin)
        is_weekend = local.weekday() >= 5
        load = 52000.0 + (2000.0 if not is_weekend else -4000.0) + 3000.0 * ((local.hour % 12) / 11.0)
        wind_onshore = 8000.0 + 9000.0 * ((index % 19) / 18.0)
        wind_offshore = 2500.0 + 1500.0 * ((index % 7) / 6.0)
        solar = max(0.0, 7000.0 - abs(local.hour - 13) * 1100.0)
        biomass = 4000.0
        hydro = 2000.0
        residual = load - wind_onshore - wind_offshore - solar - biomass - hydro
        # Regime-dependent price structure + weekday/weekend profile
        if residual <= 22000.0:
            ct = -1.5 + 0.4 * (residual / 10000.0)
        elif residual > 38000.0:
            ct = 14.0 + 2.5 * ((residual - 38000.0) / 10000.0)
        else:
            ct = 5.5 + 0.8 * (residual / 10000.0) + (1.8 if not is_weekend and 17 <= local.hour <= 20 else -0.6 if is_weekend else 0.0)
        weather = [
            WeatherSample("de_coast", ts, 100.0, 9.0 if index % 2 == 0 else 5.0, 10.0, 40.0),
            WeatherSample("de_inland_north", ts, 100.0, 7.0, 10.0, 40.0),
            WeatherSample("offshore", ts, 100.0, 11.0, 10.0, 40.0),
            WeatherSample("de_south", ts, 150.0, 3.0, 11.0, 30.0),
        ]
        rows.append({
            "ts": ts,
            "load": load,
            "wind_onshore": wind_onshore,
            "wind_offshore": wind_offshore,
            "solar": solar,
            "biomass": biomass,
            "hydro": hydro,
            "day_ahead_price": ct * 10.0,
            "weather": weather,
        })
    return rows


def test_bkl050_three_regime_fit_cutoffs_berlin_profile_zero_anchor_and_roundtrip():
    from app.load_price import fit_three_regime_price, model_from_evidence

    rows = _three_regime_examples(360)
    model = fit_three_regime_price(rows, "three-regime-test")
    assert model.model_type == "three_regime_zero_anchor"
    assert model.low_q == 0.15 and model.high_q == 0.85
    assert model.alpha_normal == 1000.0 and model.alpha_extreme == 500.0
    assert model.anchor_weight == 0.0
    assert model.low_cutoff is not None and model.high_cutoff is not None
    assert model.low_cutoff < model.high_cutoff
    assert len(model.weights_low) == 3
    assert len(model.weights_normal) == 9
    assert len(model.weights_high) == 3
    assert any(k.startswith("weekday:") for k in model.weekday_hour_offsets)
    assert any(k.startswith("weekend:") for k in model.weekday_hour_offsets)

    # Single-point backward-compatible predict_price without series context
    single = model.predict_price(rows[50]["ts"], rows[50]["wind_onshore"] + rows[50]["wind_offshore"], rows[50]["solar"])
    assert single["model_type"] == "three_regime_zero_anchor"
    assert single["p10"] <= single["value"] <= single["p90"]

    # Deterministic JSON round-trip via asdict -> json -> model_from_evidence
    payload = json.loads(json.dumps({"model": asdict(model)}, sort_keys=True))
    restored = model_from_evidence(payload)
    assert restored.model_type == "three_regime_zero_anchor"
    assert restored.weights_normal == model.weights_normal
    assert restored.weekday_hour_offsets == model.weekday_hour_offsets
    single_restored = restored.predict_price(rows[50]["ts"], rows[50]["wind_onshore"] + rows[50]["wind_offshore"], rows[50]["solar"])
    assert single_restored["value"] == single["value"]


def test_bkl050_three_regime_zero_future_leakage_and_missing_weather():
    from app.load_price import compute_causal_regime_contexts, fit_three_regime_price

    rows = _three_regime_examples(240)
    # Missing weather field must work cleanly
    no_weather_rows = [{k: v for k, v in row.items() if k != "weather"} for row in rows]
    model = fit_three_regime_price(no_weather_rows, "no-weather-test")
    assert model.model_type == "three_regime_zero_anchor"

    # Mutating future rows must not change earlier causal contexts or predictions
    contexts_orig = compute_causal_regime_contexts(rows[:100], load_predictor=model.predict_load, mean_biomass=model.mean_biomass, mean_hydro=model.mean_hydro)
    mutated = [dict(r) for r in rows[:100]]
    for i in range(60, 100):
        mutated[i]["wind_onshore"] = 99999.0
        mutated[i]["day_ahead_price"] = -500.0
    contexts_mut = compute_causal_regime_contexts(mutated, load_predictor=model.predict_load, mean_biomass=model.mean_biomass, mean_hydro=model.mean_hydro)
    for i in range(60):
        assert contexts_orig[i] == contexts_mut[i]


def test_bkl050_guarded_recalibration_activates_three_regime_and_retains_on_regression():
    rows = _three_regime_examples(600)
    repository = SQLiteRepository()
    result = guarded_load_price_recalibrate(repository, rows, datetime(2025, 3, 26, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["model"]["model_type"] == "three_regime_zero_anchor"
    assert result["evidence"]["metrics"]["price"]["candidate"] <= result["evidence"]["metrics"]["price"]["linear_candidate"]
    assert result["evidence"]["metrics"]["price"]["candidate"] <= result["evidence"]["metrics"]["price"]["hour_baseline"]

    # Retention when previous active model is better on holdout
    worse_rows = examples(120)
    prev_repo = SQLiteRepository()
    prev_good = fit_load_price(worse_rows, "previous-good-v1")
    prev_repo.set_config("active_load_price_model", json.dumps({"model": asdict(prev_good)}))
    retained = guarded_load_price_recalibrate(prev_repo, worse_rows, datetime(2025, 1, 7, tzinfo=timezone.utc))
    assert retained["status"] == "retained"
    assert retained["version"] == "previous-good-v1"


def test_bkl050_legacy_load_price_model_deserializes_and_predicts_on_runtime():
    from app.load_price import model_from_evidence

    legacy_payload = {
        "model": {
            "version": "merit-order-20261106T220000Z",
            "load_profiles": {"hour:12": 52000.0},
            "recent_load": 51000.0,
            "price_intercept": 2.5,
            "residual_coefficient": 0.4,
            "price_hour_offsets": {"12": 0.5},
            "price_month_offsets": {"11": 0.2},
            "residual_p10": -2.0,
            "residual_p90": 2.0,
            "mean_biomass": 4000.0,
            "mean_hydro": 2000.0,
            "status": "candidate",
            "model_type": "residual_merit_order",
            "merit_stack": DEFAULT_STACK,
            "merit_spread": 1.0,
            "surplus_price_ct_kwh": -5.0,
            "scarcity_price_ct_kwh": 30.0,
        }
    }
    restored = model_from_evidence(legacy_payload)
    assert restored.version == "merit-order-20261106T220000Z"
    assert restored.model_type == "residual_merit_order"
    assert restored.status == "active"
    pred = restored.predict_price(datetime(2025, 11, 6, 12, tzinfo=timezone.utc), 10000.0, 2000.0)
    assert pred["model_type"] == "residual_merit_order"
    assert pred["p10"] < pred["value"] < pred["p90"]

    # Also verify LiveForecastRuntime loads legacy JSON from config
    from app.runtime import LiveForecastRuntime
    repo = SQLiteRepository()
    repo.set_config("active_load_price_model", json.dumps(legacy_payload))
    runtime = LiveForecastRuntime(repository=repo)
    assert runtime.load_price_model.version == "merit-order-20261106T220000Z"
    assert runtime.load_price_model.model_type == "residual_merit_order"


def test_bkl050_preserves_storage_trade_bias_anchor_source_copy_and_retail():
    from dataclasses import replace
    import pytest
    from app.co2 import StorageScenario, TradeScenario
    from app.fixtures import BASE, forecast_input
    from app.forecast import WeeklyForecaster
    from app.load_price import fit_three_regime_price

    model = fit_three_regime_price(_three_regime_examples(360), "three-regime-forecast")
    fi = forecast_input()
    base_data = replace(fi, price_model=model, history=[row for row in fi.history if row.ts < BASE + timedelta(hours=24)])
    base_bundle = WeeklyForecaster().generate(base_data)

    # source_copy preserved, 48h bias anchor applied to estimated points, retail components preserved
    assert any(p.origin == "source_copy" for p in base_bundle["exchange_ct_kwh"])
    assert any(p.origin == "estimated" for p in base_bundle["exchange_ct_kwh"])
    first_est_idx = next(i for i, p in enumerate(base_bundle["exchange_ct_kwh"]) if p.origin == "estimated")
    ex = base_bundle["exchange_ct_kwh"][first_est_idx].value
    comp = base_bundle["retail_ct_kwh"][first_est_idx].components
    assert comp["gross_retail_ct_kwh"] == pytest.approx((ex + comp["supplier_procurement_net_ct_kwh"] + comp["fixed_net_ct_kwh"]) * 1.19, abs=1e-4)

    # Storage + Trade scenario residual_override propagates into three-regime prices
    sc_data = replace(
        base_data,
        storage_scenario=StorageScenario(capacity_mwh=4000.0, power_mw=1000.0, round_trip_efficiency=0.9, initial_soc_mwh=2000.0, name="test-storage"),
        trade_scenario=TradeScenario(net_import_delta_mw=1500.0, name="test-trade"),
    )
    sc_bundle = WeeklyForecaster().generate(sc_data)
    last_est_idx = max(i for i, p in enumerate(sc_bundle["exchange_ct_kwh"]) if p.origin == "estimated")
    assert sc_bundle["residual_load_mw"][last_est_idx].value != base_bundle["residual_load_mw"][last_est_idx].value
    assert sc_bundle["exchange_ct_kwh"][last_est_idx].value != base_bundle["exchange_ct_kwh"][last_est_idx].value


def test_bkl062_fit_load_price_populates_monthly_recency_profiles_and_predict_fallback():
    from zoneinfo import ZoneInfo

    berlin = ZoneInfo("Europe/Berlin")
    rows = []
    # Old November 2024 (lower load ~46 GW)
    nov_2024 = datetime(2024, 11, 1, tzinfo=timezone.utc)
    for h in range(24 * 14):
        ts = nov_2024 + timedelta(hours=h)
        rows.append({"ts": ts, "load": 46000.0, "wind_onshore": 10000.0, "wind_offshore": 3000.0, "solar": 1000.0, "biomass": 4000.0, "hydro": 2000.0, "day_ahead_price": 70.0})
    # Summer July 2025 (low load ~42 GW)
    jul_2025 = datetime(2025, 7, 1, tzinfo=timezone.utc)
    for h in range(24 * 14):
        ts = jul_2025 + timedelta(hours=h)
        rows.append({"ts": ts, "load": 42000.0, "wind_onshore": 6000.0, "wind_offshore": 2000.0, "solar": 6000.0, "biomass": 4000.0, "hydro": 2000.0, "day_ahead_price": 50.0})
    # Recent November 2025 (higher winter load ~62 GW)
    nov_2025 = datetime(2025, 11, 1, tzinfo=timezone.utc)
    for h in range(24 * 14):
        ts = nov_2025 + timedelta(hours=h)
        rows.append({"ts": ts, "load": 62000.0, "wind_onshore": 12000.0, "wind_offshore": 3000.0, "solar": 1000.0, "biomass": 4000.0, "hydro": 2000.0, "day_ahead_price": 90.0})

    model = fit_load_price(rows, "monthly-recency-test")
    nov_ts = datetime(2025, 11, 20, 12, tzinfo=timezone.utc)
    nov_local = nov_ts.astimezone(berlin)
    jul_ts = datetime(2025, 7, 20, 12, tzinfo=timezone.utc)
    jul_local = jul_ts.astimezone(berlin)

    nov_month_key = f"month:{nov_local.month}:weekday:{nov_local.weekday()}:hour:{nov_local.hour}:holiday:False"
    nov_base_key = f"weekday:{nov_local.weekday()}:hour:{nov_local.hour}:holiday:False"
    assert nov_month_key in model.load_profiles
    assert nov_base_key in model.load_profiles
    assert f"hour:{nov_local.hour}" in model.load_profiles

    # Monthly + recency-weighted profile must reflect recent Nov 2025 (~62 GW), not July (~42 GW) or stale Nov 2024 (~46 GW)
    nov_pred = model.predict_load(nov_ts)
    assert nov_pred > 58000.0
    jul_pred = model.predict_load(jul_ts)
    assert jul_pred < 45000.0
    assert jul_local.month == 7

    # Fallback compatibility: unseen month falls back to weekday:hour:holiday, and legacy model without monthly keys works
    mar_ts = datetime(2025, 3, 20, 12, tzinfo=timezone.utc)
    assert model.predict_load(mar_ts) > 0.0
    legacy_only = LoadPriceModel(version="legacy-weekday-only", load_profiles={nov_base_key: 51234.0}, recent_load=50000.0)
    assert legacy_only.predict_load(nov_ts) == 51234.0


def test_bkl065_guarded_recalibrate_activates_load_only_composite():
    from app.load_price import model_from_evidence

    rows = examples(240)
    split = int(len(rows) * 0.7)
    for idx in range(split):
        rows[idx] = {**rows[idx], "day_ahead_price": rows[idx]["day_ahead_price"] + 150.0}

    previous = LoadPriceModel(
        version="previous-price-good",
        load_profiles={"hour:0": 90000.0},
        recent_load=90000.0,
        price_intercept=5.5,
        residual_coefficient=0.0,
        price_hour_offsets={"0": 0.1},
        price_month_offsets={"1": 0.05},
        residual_p10=-1.5,
        residual_p90=1.5,
        mean_biomass=3900.0,
        mean_hydro=1900.0,
        status="active",
        model_type="linear_residual_calendar",
        merit_stack=DEFAULT_STACK,
        merit_spread=0.8,
        surplus_price_ct_kwh=-4.0,
        scarcity_price_ct_kwh=28.0,
    )
    repository = SQLiteRepository()
    repository.set_config("active_load_price_model", json.dumps({"model": asdict(previous)}))

    result = guarded_load_price_recalibrate(repository, rows, datetime(2025, 1, 12, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["target_decisions"] == {
        "load": {"status": "activated", "selected_version": result["version"]},
        "price": {"status": "retained", "selected_version": "previous-price-good"},
    }
    assert result["evidence"]["target_versions"] == {
        "load": result["version"],
        "price": "previous-price-good",
    }

    stored = json.loads(repository.get_config("active_load_price_model"))
    active = model_from_evidence(stored)
    assert active.version == result["version"]
    assert active.recent_load != previous.recent_load
    assert active.load_profiles != previous.load_profiles
    assert active.model_type == "linear_residual_calendar"
    assert active.price_intercept == 5.5
    assert active.residual_coefficient == 0.0
    assert active.price_hour_offsets == {"0": 0.1}
    assert active.price_month_offsets == {"1": 0.05}
    assert active.merit_spread == 0.8
    assert active.surplus_price_ct_kwh == -4.0
    assert active.scarcity_price_ct_kwh == 28.0


def test_bkl065_guarded_recalibrate_activates_price_only_composite():
    from app.load_price import model_from_evidence

    rows = _three_regime_examples(600)
    split = int(len(rows) * 0.7)
    for idx in range(split, len(rows)):
        rows[idx] = {**rows[idx], "load": rows[idx]["load"] + 15000.0}

    holdout_load_model = fit_load_price(rows[split:], "previous-load-good")
    previous = LoadPriceModel(
        version="previous-load-good",
        load_profiles=holdout_load_model.load_profiles,
        recent_load=holdout_load_model.recent_load,
        price_intercept=40.0,
        residual_coefficient=0.0,
        model_type="linear_residual_calendar",
        status="active",
    )
    repository = SQLiteRepository()
    repository.set_config("active_load_price_model", json.dumps({"model": asdict(previous)}))

    result = guarded_load_price_recalibrate(repository, rows, datetime(2025, 3, 26, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["target_decisions"] == {
        "load": {"status": "retained", "selected_version": "previous-load-good"},
        "price": {"status": "activated", "selected_version": result["version"]},
    }
    assert result["evidence"]["target_versions"] == {
        "load": "previous-load-good",
        "price": result["version"],
    }

    stored = json.loads(repository.get_config("active_load_price_model"))
    active = model_from_evidence(stored)
    assert active.version == result["version"]
    assert active.load_profiles == previous.load_profiles
    assert active.recent_load == previous.recent_load
    assert active.model_type == "three_regime_zero_anchor"
    assert active.weights_normal
    assert active.weekday_hour_offsets


def test_bkl065_guarded_recalibrate_retains_when_both_fail():
    rows = examples(240)
    split = int(len(rows) * 0.7)
    for idx in range(split):
        rows[idx] = {**rows[idx], "day_ahead_price": rows[idx]["day_ahead_price"] + 150.0}
    for idx in range(split, len(rows)):
        rows[idx] = {**rows[idx], "load": rows[idx]["load"] + 15000.0}

    holdout_load_model = fit_load_price(rows[split:], "previous-both-good")
    previous = LoadPriceModel(
        version="previous-both-good",
        load_profiles=holdout_load_model.load_profiles,
        recent_load=holdout_load_model.recent_load,
        price_intercept=5.5,
        residual_coefficient=0.0,
        model_type="linear_residual_calendar",
        status="active",
    )
    repository = SQLiteRepository()
    before_json = json.dumps({"model": asdict(previous)})
    repository.set_config("active_load_price_model", before_json)

    result = guarded_load_price_recalibrate(repository, rows, datetime(2025, 1, 12, tzinfo=timezone.utc))
    assert result["status"] == "retained"
    assert result["version"] == "previous-both-good"
    assert result["evidence"]["target_decisions"] == {
        "load": {"status": "retained", "selected_version": "previous-both-good"},
        "price": {"status": "retained", "selected_version": "previous-both-good"},
    }
    assert repository.get_config("active_load_price_model") == before_json


def test_bkl065_guarded_recalibrate_activates_full_candidate_when_both_pass():
    from app.load_price import model_from_evidence

    rows = _three_regime_examples(600)
    repository = SQLiteRepository()
    result = guarded_load_price_recalibrate(repository, rows, datetime(2025, 3, 26, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["target_decisions"] == {
        "load": {"status": "activated", "selected_version": result["version"]},
        "price": {"status": "activated", "selected_version": result["version"]},
    }
    assert result["evidence"]["target_versions"] == {
        "load": result["version"],
        "price": result["version"],
    }
    active = model_from_evidence(json.loads(repository.get_config("active_load_price_model")))
    assert active.version == result["version"]
    assert active.model_type == "three_regime_zero_anchor"
    assert active.load_profiles
    assert active.weights_normal


def test_bkl065_runtime_orchestrator_surfaces_load_price_selected_target_versions():
    from app.load_price import model_from_evidence
    from app.runtime import RecalibrationOrchestrator

    rows = examples(240)
    split = int(len(rows) * 0.7)
    for idx in range(split):
        rows[idx] = {**rows[idx], "day_ahead_price": rows[idx]["day_ahead_price"] + 150.0}

    previous = LoadPriceModel(
        version="previous-price-good",
        load_profiles={"hour:0": 90000.0},
        recent_load=90000.0,
        price_intercept=5.5,
        residual_coefficient=0.0,
        model_type="linear_residual_calendar",
        status="active",
    )
    repository = SQLiteRepository()
    repository.set_config("active_load_price_model", json.dumps({"model": asdict(previous)}))

    orchestrator = RecalibrationOrchestrator(repository, wall_clock=lambda: datetime(2025, 1, 11, 0, tzinfo=timezone.utc))
    run = orchestrator.run("2025-01-11", datetime(2025, 1, 11, 0, tzinfo=timezone.utc), lambda: [], lambda: rows)
    assert run["status"] == "completed"
    lp_family = run["families"]["load_price"]
    assert lp_family["status"] == "activated"
    health = orchestrator.health()
    lp_targets = health["selected_target_versions"]["load_price"]
    assert lp_targets["load"] == lp_family["selected_active_version"]
    assert lp_targets["price"] == "previous-price-good"
    restored = model_from_evidence(json.loads(repository.get_config("active_load_price_model")))
    assert restored.model_type == "linear_residual_calendar"
    assert restored.recent_load != 90000.0
