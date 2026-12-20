import json
import math
from datetime import datetime, timedelta, timezone

import pytest

from app.calibration import CalibrationModel, DEFAULT_CAPACITY_MW, REGION_COORDINATES, TargetCalibration, fit_candidate, guarded_recalibrate, model_from_dict, model_to_dict
from app.domain import WeatherSample
from app.persistence import SQLiteRepository


def weather_at(ts, wind=8.0, radiation=500.0):
    return [WeatherSample(name, ts, radiation if name != "offshore" else 0.0, wind + (1 if name == "offshore" else 0), 10.0, 25.0) for name in REGION_COORDINATES]


def examples(count=96, observed_scale=1.0):
    model = CalibrationModel.default()
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = []
    for index in range(count):
        ts = base + timedelta(hours=index)
        weather = weather_at(ts, wind=7 + index % 5, radiation=400 + index % 100)
        prediction = model.predict(weather, ts)
        rows.append({"ts": ts, "weather": weather, **{target: prediction[target] * observed_scale for target in prediction}})
    return rows


TARGETS = ("wind_onshore", "wind_offshore", "solar")
REAL_CASE_SCORES = {
    "wind_onshore": {"candidate": 3825.123315, "previous": 3637.522253, "seasonal_baseline": 8054.461046},
    "wind_offshore": {"candidate": 6364.778197, "previous": 10007.869889, "seasonal_baseline": 1855.695630},
    "solar": {"candidate": 2621.608508, "previous": 4754.520300, "seasonal_baseline": 8661.260770},
}


def guard_models():
    previous = CalibrationModel(
        "national-legacy-250",
        {**CalibrationModel.default().targets, "solar": TargetCalibration(250.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"])},
        "2025-08-10T02:00:00+00:00",
        "active",
        "legacy_scale_v1",
    )
    candidate = CalibrationModel(
        "candidate-placeholder",
        {
            "wind_onshore": TargetCalibration(41.0, 3.0, tuple(1.0 + index / 100 for index in range(12)), 71000.0),
            "wind_offshore": TargetCalibration(61.0, 4.0, tuple(1.1 + index / 100 for index in range(12)), 16000.0),
            "solar": TargetCalibration(
                0.7841747403949847,
                0.0,
                (1.3876271316169027, 1.172073555280337, 0.9196081577740942, 0.8865861572603068, 0.8684108603958106, 0.8265709966419417, 1.0072796410197908, 1.2633349244846348, 1.0, 1.0, 1.6368124478667734, 1.6602686500232244),
                DEFAULT_CAPACITY_MW["solar"],
            ),
        },
        "2025-08-10T02:00:00+00:00",
        "candidate",
    )
    return previous, candidate


def run_guard_with_scores(monkeypatch, scores):
    from dataclasses import replace

    from app import calibration

    repository = SQLiteRepository()
    previous, candidate = guard_models()
    repository.set_active_model(previous.version, {"model": model_to_dict(previous)})
    fit_rows = []
    evaluations = []

    def fake_fit(rows, version):
        fit_rows.extend(rows)
        return replace(candidate, version=version)

    def fake_mae(model, rows, target):
        source = "seasonal_baseline" if model.version == "seasonal-baseline" else "previous" if model.version == previous.version else "candidate"
        evaluations.append((source, target, rows))
        return scores[target][source]

    monkeypatch.setattr(calibration, "fit_candidate", fake_fit)
    monkeypatch.setattr(calibration, "mae", fake_mae)
    result = guarded_recalibrate(repository, examples(), datetime(2026, 11, 7, tzinfo=timezone.utc))
    return result, repository, previous, candidate, fit_rows, evaluations


def passing_scores(*passed):
    return {target: {"candidate": 2.0 if target in passed else 3.0, "previous": 2.0, "seasonal_baseline": 2.0} for target in TARGETS}


def active_composite(repository):
    row = repository.get_active_model()
    return model_from_dict(json.loads(row["evidence"])["model"])


def test_representative_regions_separate_offshore_and_seasonal_day_night():
    model = CalibrationModel.default()
    summer = datetime(2026, 6, 21, 12, tzinfo=timezone.utc)
    winter = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
    night = datetime(2026, 6, 21, 0, tzinfo=timezone.utc)
    summer_prediction = model.predict(weather_at(summer), summer)
    winter_prediction = model.predict(weather_at(winter), winter)
    assert summer_prediction["solar"] > winter_prediction["solar"] > 0
    assert model.predict(weather_at(night, radiation=0), night)["solar"] == 0
    offshore = weather_at(summer, wind=3)
    changed = weather_at(summer, wind=3)
    changed[-1] = WeatherSample("offshore", summer, 0, 6, 10, 25)
    assert model.predict(changed, summer)["wind_offshore"] > model.predict(offshore, summer)["wind_offshore"]
    assert model.predict(changed, summer)["wind_onshore"] == model.predict(offshore, summer)["wind_onshore"]
    assert all(value >= 0 for value in summer_prediction.values())


def test_bkl027_physical_capacity_model_and_legacy_recorded_scale_preserve_wind():
    ts = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
    recorded = {
        "de_coast": (107.0, 4.82, 91.0),
        "de_inland_north": (84.0, 2.71, 100.0),
        "de_east": (246.0, 1.31, 30.0),
        "de_west": (276.0, 1.77, 100.0),
        "de_south": (294.0, 0.79, 80.0),
        "offshore": (62.0, 5.97, 100.0),
    }
    weather = [WeatherSample(name, ts, radiation, wind, 4.0, cloud) for name, (radiation, wind, cloud) in recorded.items()]
    model = CalibrationModel.default()
    previous = CalibrationModel("recorded-previous", {**model.targets, "solar": TargetCalibration(18.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"])}, solar_form="legacy_scale_v1")
    patched = CalibrationModel("recorded-patched", {**model.targets, "solar": TargetCalibration(250.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"])}, solar_form="legacy_scale_v1")
    prediction = model.predict(weather, ts)
    old_prediction = previous.predict(weather, ts)
    patched_prediction = patched.predict(weather, ts)

    # Persisted Energy-Charts actual at this UTC hour: 12,943 MW.
    assert old_prediction["solar"] == pytest.approx(916.0673090181266)
    assert patched_prediction["solar"] == pytest.approx(12_723.157069696203)
    assert model.solar_form == "physical_capacity_v2"
    assert model.targets["solar"].scale == 1.0
    assert 5_000 < prediction["solar"] < 20_000
    assert prediction["wind_onshore"] == old_prediction["wind_onshore"]
    assert prediction["wind_offshore"] == old_prediction["wind_offshore"]


def test_bkl027_capacity_is_the_physical_multiplier_and_legacy_evidence_is_unchanged():
    ts = datetime(2026, 6, 21, 12, tzinfo=timezone.utc)
    model = CalibrationModel.default()
    half_capacity = CalibrationModel("half-capacity", dict(model.targets), solar_form="physical_capacity_v2")
    half_capacity.targets["solar"] = TargetCalibration(1.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"] / 2)
    assert half_capacity.predict(weather_at(ts), ts)["solar"] * 2 == pytest.approx(model.predict(weather_at(ts), ts)["solar"])

    legacy_payload = model_to_dict(model)
    legacy_payload["targets"]["solar"]["scale"] = 250.0
    del legacy_payload["solar_form"]
    restored = model_from_dict(legacy_payload)
    assert restored.solar_form == "legacy_scale_v1"
    assert restored.predict(weather_at(ts), ts)["solar"] == pytest.approx(model.predict(weather_at(ts), ts)["solar"] * 250.0 / (DEFAULT_CAPACITY_MW["solar"] / 1000.0))


def test_extreme_weather_and_fit_candidate_respect_configurable_target_caps():
    model = CalibrationModel.default()
    assert {name: target.capacity_mw for name, target in model.targets.items()} == DEFAULT_CAPACITY_MW
    ts = datetime(2026, 6, 21, 12, tzinfo=timezone.utc)
    prediction = model.predict(weather_at(ts, wind=10000, radiation=1_000_000_000), ts)
    assert prediction == DEFAULT_CAPACITY_MW
    custom = CalibrationModel("custom-caps", {**model.targets, "wind_onshore": TargetCalibration(35.0, capacity_mw=123.0)})
    assert custom.predict(weather_at(ts, wind=10000), ts)["wind_onshore"] == 123.0
    candidate = fit_candidate(examples(), "fitted-caps")
    assert {name: target.capacity_mw for name, target in candidate.targets.items()} == DEFAULT_CAPACITY_MW


def test_legacy_model_evidence_uses_target_default_caps():
    payload = model_to_dict(CalibrationModel.default())
    for values in payload["targets"].values():
        values.pop("capacity_mw")
    restored = model_from_dict(payload)
    assert {name: target.capacity_mw for name, target in restored.targets.items()} == DEFAULT_CAPACITY_MW
    ts = datetime(2026, 6, 21, 12, tzinfo=timezone.utc)
    assert restored.predict(weather_at(ts, wind=10000, radiation=1_000_000_000), ts) == DEFAULT_CAPACITY_MW


def test_guarded_daily_recalibration_activates_only_on_later_holdout_improvement():
    repository = SQLiteRepository()
    rows = examples(observed_scale=1.2)
    result = guarded_recalibrate(repository, rows, datetime(2026, 1, 5, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    evidence = repository.get_active_model()
    assert evidence["version"] == result["version"]
    assert set(evidence) == {"version", "evidence"}
    assert all(set(scores) == {"candidate", "previous", "seasonal_baseline"} for scores in result["evidence"]["metrics"].values())
    assert repository.connection.execute("SELECT COUNT(*) FROM candidate_models").fetchone()[0] == 1
    insufficient = guarded_recalibrate(repository, rows[:47], datetime(2026, 1, 6, tzinfo=timezone.utc))
    assert insufficient["status"] == "insufficient_data"


def test_guarded_recalibration_retains_when_seasonal_baseline_wins():
    repository = SQLiteRepository()
    base = CalibrationModel.default()
    already_sat = CalibrationModel(
        "national-already-sat",
        {
            **base.targets,
            "wind_onshore": TargetCalibration(35.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(55.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
        },
        "2026-01-01T00:00:00+00:00",
        "active",
    )
    repository.set_active_model(already_sat.version, {"model": model_to_dict(already_sat)})
    rows = examples()
    for row in rows:
        for target in ("wind_onshore", "wind_offshore", "solar"):
            row[target] = 100.0
    result = guarded_recalibrate(repository, rows, datetime(2026, 1, 5, tzinfo=timezone.utc))
    assert result["status"] == "retained"
    assert repository.get_active_model()["version"] == "national-already-sat"


def test_bkl029_real_case_activates_solar_only_and_retains_identical_wind_calibrations(monkeypatch):
    result, repository, previous, candidate, fit_rows, evaluations = run_guard_with_scores(monkeypatch, REAL_CASE_SCORES)

    assert result["status"] == "activated"
    assert result["version"] == "national-20261107T000000Z"
    assert result["evidence"]["metrics"] == REAL_CASE_SCORES
    assert result["evidence"]["previous_version"] == previous.version
    assert result["evidence"]["candidate_version"] == result["version"]
    assert {target: decision["status"] for target, decision in result["evidence"]["target_decisions"].items()} == {
        "wind_onshore": "retained",
        "wind_offshore": "retained",
        "solar": "activated",
    }
    active = active_composite(repository)
    assert active.version == result["version"] and active.status == "active"
    assert active.solar_form == "physical_capacity_v2"
    assert active.targets["solar"] == candidate.targets["solar"]
    for target in ("wind_onshore", "wind_offshore"):
        assert active.targets[target] == previous.targets[target]
        assert model_to_dict(active)["targets"][target] == model_to_dict(previous)["targets"][target]
        assert result["evidence"]["target_decisions"][target]["selected_version"] == previous.version
    assert result["evidence"]["target_decisions"]["solar"]["selected_version"] == result["version"]

    ts = datetime(2026, 6, 21, 12, tzinfo=timezone.utc)
    weather = weather_at(ts)
    assert {target: active.predict(weather, ts)[target] for target in ("wind_onshore", "wind_offshore")} == {target: previous.predict(weather, ts)[target] for target in ("wind_onshore", "wind_offshore")}
    assert model_from_dict(json.loads(json.dumps(model_to_dict(active)))) == active
    assert len(fit_rows) == 67
    assert len(evaluations) == 9
    holdout = evaluations[0][2]
    assert len(holdout) == 29 and max(row["ts"] for row in fit_rows) < min(row["ts"] for row in holdout)
    assert all(rows == holdout for _, _, rows in evaluations)


@pytest.mark.parametrize("passed_target", ["wind_onshore", "wind_offshore"])
def test_bkl029_each_wind_only_pass_retains_other_targets_and_legacy_solar(monkeypatch, passed_target):
    result, repository, previous, candidate, _, _ = run_guard_with_scores(monkeypatch, passing_scores(passed_target))

    assert result["status"] == "activated"
    active = active_composite(repository)
    assert active.solar_form == "legacy_scale_v1"
    for target in TARGETS:
        expected = candidate if target == passed_target else previous
        assert active.targets[target] == expected.targets[target]
        decision = result["evidence"]["target_decisions"][target]
        assert decision["status"] == ("activated" if target == passed_target else "retained")
        assert decision["selected_version"] == (result["version"] if target == passed_target else previous.version)
    assert model_from_dict(json.loads(json.dumps(model_to_dict(active)))) == active


def test_bkl029_all_fail_retains_previous_active_row_and_version(monkeypatch):
    result, repository, previous, _, _, _ = run_guard_with_scores(monkeypatch, passing_scores())
    before = {"version": previous.version, "evidence": json.dumps({"model": model_to_dict(previous)})}

    assert result["status"] == "retained"
    assert result["version"] == previous.version
    assert result["candidate"] == "national-20261107T000000Z"
    assert repository.get_active_model() == before
    assert all(decision["status"] == "retained" for decision in result["evidence"]["target_decisions"].values())
    assert repository.connection.execute("SELECT COUNT(*) FROM candidate_models").fetchone()[0] == 1


def test_bkl029_all_pass_activates_complete_candidate_with_inclusive_thresholds(monkeypatch):
    result, repository, _, candidate, _, _ = run_guard_with_scores(monkeypatch, passing_scores(*TARGETS))

    assert result["status"] == "activated"
    active = active_composite(repository)
    assert active.version == result["version"] and active.status == "active"
    assert active.solar_form == "physical_capacity_v2"
    assert active.targets == candidate.targets
    assert all(decision["status"] == "activated" for decision in result["evidence"]["target_decisions"].values())
    assert all(decision["selected_version"] == result["version"] for decision in result["evidence"]["target_decisions"].values())


def test_reusable_raw_capture_idempotency_model_separation_and_csv_export():
    from app.adapters import MarketFixtureAdapter
    from app.fixtures import market_rows
    repository = SQLiteRepository()
    ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
    weather = weather_at(ts)
    market = MarketFixtureAdapter(market_rows(2)).read()
    repository.capture_weather(weather, "run-1")
    repository.capture_weather(weather, "run-1")
    repository.capture_market(market, "run-1")
    repository.capture_market(market, "run-1")
    assert repository.connection.execute("SELECT COUNT(*) FROM raw_observations").fetchone()[0] == len(weather) * 4 + len(market)
    assert repository.connection.execute("SELECT COUNT(*) FROM observation_runs").fetchone()[0] == 1
    repository.replace_forecast(ts, {"model_version": "separate-forecast"})
    assert repository.load_forecast()["model_version"] == "separate-forecast"
    csv = repository.export_analysis_csv()
    assert csv.startswith("provider,location,carrier,ts,value,unit,origin,run_id,quality_status")
    assert "open-meteo" in csv and "energy-charts" in csv


def _hourly_weather_series(start: datetime, hours: int, rad_fn, cloud_pct: float = 80.0, wind: float = 7.0) -> list[WeatherSample]:
    samples: list[WeatherSample] = []
    for offset in range(hours):
        ts = start + timedelta(hours=offset)
        rad = float(rad_fn(offset))
        for name in REGION_COORDINATES:
            samples.append(
                WeatherSample(
                    name,
                    ts,
                    0.0 if name == "offshore" else rad,
                    wind + (1.0 if name == "offshore" else 0.0),
                    10.0,
                    cloud_pct,
                )
            )
    return samples


def test_bkl058_allsky_shifted_v2_removes_double_damping_and_shifts_plus_30m():
    start = datetime(2026, 11, 7, 11, tzinfo=timezone.utc)
    # 11:00 -> 100, 12:00 -> 200, 13:00 -> 400 W/m²
    rad_by_hour = {0: 100.0, 1: 200.0, 2: 400.0}
    weather_cloudy = _hourly_weather_series(start, 3, lambda h: rad_by_hour[h], cloud_pct=85.0)
    weather_clear = _hourly_weather_series(start, 3, lambda h: rad_by_hour[h], cloud_pct=0.0)

    base = CalibrationModel.default()
    v2_model = CalibrationModel(
        "allsky-v2-test",
        {**base.targets, "solar": TargetCalibration(1.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2")},
        solar_form="physical_capacity_v2",
    )
    ts_12 = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
    pred_cloudy = v2_model.predict(weather_cloudy, ts_12)
    pred_clear = v2_model.predict(weather_clear, ts_12)

    # At 12:00Z, +30m shift evaluates at 12:30Z -> midpoint of 200 and 400 = 300 W/m², no cloud or seasonal damping.
    expected_solar = (DEFAULT_CAPACITY_MW["solar"] / 1000.0) * 300.0
    assert pred_cloudy["solar"] == pytest.approx(expected_solar)
    assert pred_clear["solar"] == pytest.approx(expected_solar)
    assert pred_cloudy["wind_onshore"] == pytest.approx(base.predict(weather_cloudy, ts_12)["wind_onshore"])
    assert pred_cloudy["wind_offshore"] == pytest.approx(base.predict(weather_cloudy, ts_12)["wind_offshore"])

    # Boundary fallback at last sample (13:00Z + 30m > 13:00Z -> clamps to 400 W/m²).
    ts_13 = datetime(2026, 11, 7, 13, tzinfo=timezone.utc)
    assert v2_model.predict(weather_cloudy, ts_13)["solar"] == pytest.approx((DEFAULT_CAPACITY_MW["solar"] / 1000.0) * 400.0)


def test_bkl058_legacy_payload_without_solar_mode_deserializes_and_preserves_legacy_solar_raw():
    start = datetime(2026, 11, 7, 11, tzinfo=timezone.utc)
    rad_by_hour = {0: 100.0, 1: 200.0, 2: 400.0}
    weather = _hourly_weather_series(start, 3, lambda h: rad_by_hour[h], cloud_pct=80.0)
    ts_12 = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)

    legacy_payload = model_to_dict(CalibrationModel.default())
    legacy_payload["version"] = "national-20261107T220000Z"
    legacy_payload["targets"]["solar"]["scale"] = 0.8
    for target_data in legacy_payload["targets"].values():
        target_data.pop("solar_mode", None)

    restored = model_from_dict(legacy_payload)
    assert restored.targets["solar"].solar_mode == "legacy"

    explicit_legacy = CalibrationModel(
        "national-20261107T220000Z",
        {**CalibrationModel.default().targets, "solar": TargetCalibration(0.8, capacity_mw=DEFAULT_CAPACITY_MW["solar"])},
        solar_form="physical_capacity_v2",
    )
    assert restored.predict(weather, ts_12)["solar"] == pytest.approx(explicit_legacy.predict(weather, ts_12)["solar"])


def test_bkl058_guarded_recalibrate_fits_allsky_shifted_v2_and_guards_against_legacy_previous():
    start = datetime(2026, 11, 1, 0, tzinfo=timezone.utc)
    hours = 72
    # Diurnal radiation curve with cloud cover where legacy double-damping strongly underpredicts.
    weather_all = _hourly_weather_series(
        start,
        hours + 1,
        lambda h: max(0.0, 600.0 * ((h % 24) in range(7, 17)) * (1.0 - abs((h % 24) - 12) / 6.0)),
        cloud_pct=75.0,
        wind=7.0,
    )
    base = CalibrationModel.default()
    truth_v2 = CalibrationModel(
        "truth-v2",
        {**base.targets, "solar": TargetCalibration(0.9, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2")},
        solar_form="physical_capacity_v2",
    )
    rows = []
    for h in range(hours):
        ts = start + timedelta(hours=h)
        pred = truth_v2.predict(weather_all, ts)
        rows.append({"ts": ts, "weather": weather_all, **pred})

    # Seed legacy active model without solar_mode in JSON.
    repository = SQLiteRepository()
    legacy_payload = model_to_dict(base)
    legacy_payload["version"] = "national-20261107T220000Z"
    legacy_payload["targets"]["solar"]["scale"] = 0.5
    for target_data in legacy_payload["targets"].values():
        target_data.pop("solar_mode", None)
    repository.set_active_model("national-20261107T220000Z", {"model": legacy_payload})

    result = guarded_recalibrate(repository, rows, datetime(2026, 11, 5, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["target_decisions"]["solar"]["status"] == "activated"
    active = active_composite(repository)
    assert active.targets["solar"].solar_mode == "allsky_shifted_v2"
    assert model_from_dict(json.loads(json.dumps(model_to_dict(active)))) == active

    # Regression guard: if holdout observations are constant 100 MW under varying weather so seasonal baseline wins,
    # legacy previous solar_mode is retained without leaking into wind (with wind already on tanh_sat_v1).
    repo_ret = SQLiteRepository()
    solar_legacy_payload = json.loads(json.dumps(legacy_payload))
    solar_legacy_payload["targets"]["wind_onshore"]["wind_mode"] = "tanh_sat_v1"
    solar_legacy_payload["targets"]["wind_onshore"]["wind_rated_ms"] = 11.0
    solar_legacy_payload["targets"]["wind_offshore"]["wind_mode"] = "tanh_sat_v1"
    solar_legacy_payload["targets"]["wind_offshore"]["wind_rated_ms"] = 10.0
    repo_ret.set_active_model("national-20261107T220000Z", {"model": solar_legacy_payload})
    varying_weather = _hourly_weather_series(
        start,
        hours + 1,
        lambda h: max(0.0, 600.0 * ((h % 24) in range(7, 17)) * (1.0 - abs((h % 24) - 12) / 6.0)),
        cloud_pct=75.0,
        wind=7.0,
    )
    # Vary wind across hours so wind candidate cannot match constant 100 MW either.
    varying_weather = [
        WeatherSample(w.location_id, w.ts, w.radiation_wm2, w.wind_100m_ms + ((w.ts.hour) % 5), w.temperature_2m_c, w.cloud_cover_pct)
        for w in varying_weather
    ]
    bad_rows = [{"ts": r["ts"], "weather": varying_weather, "wind_onshore": 100.0, "wind_offshore": 100.0, "solar": 100.0} for r in rows]
    ret_result = guarded_recalibrate(repo_ret, bad_rows, datetime(2026, 11, 5, tzinfo=timezone.utc))
    assert ret_result["status"] == "retained"
    assert ret_result["evidence"]["target_decisions"]["solar"]["status"] == "retained"
    retained_active = model_from_dict(json.loads(repo_ret.get_active_model()["evidence"])["model"])
    assert retained_active.targets["solar"].solar_mode == "legacy"


def test_bkl068_tanh_sat_v1_wind_raw_flattens_high_wind_and_is_monotonic_nonnegative():
    ts = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
    base = CalibrationModel.default()
    sat_model = CalibrationModel(
        "tanh-sat-v1-test",
        {
            **base.targets,
            "wind_onshore": TargetCalibration(1.0, capacity_mw=1_000_000.0, wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(1.0, capacity_mw=1_000_000.0, wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
        },
    )
    legacy_unit = CalibrationModel(
        "legacy-unit-test",
        {
            **base.targets,
            "wind_onshore": TargetCalibration(1.0, capacity_mw=1_000_000.0, wind_mode="legacy"),
            "wind_offshore": TargetCalibration(1.0, capacity_mw=1_000_000.0, wind_mode="legacy"),
        },
    )

    # Non-negative for negative wind speeds
    neg_pred = sat_model.predict(weather_at(ts, wind=-5.0), ts)
    assert neg_pred["wind_onshore"] == 0.0
    assert neg_pred["wind_offshore"] == 0.0

    # Exact tanh_sat_v1 formula at high wind (onshore=15 m/s, offshore=16 m/s)
    pred_15 = sat_model.predict(weather_at(ts, wind=15.0), ts)
    leg_15 = legacy_unit.predict(weather_at(ts, wind=15.0), ts)
    expected_onshore = (11.0 * math.tanh(15.0 / 11.0)) ** 3
    expected_offshore = (10.0 * math.tanh(16.0 / 10.0)) ** 3
    assert pred_15["wind_onshore"] == pytest.approx(expected_onshore)
    assert pred_15["wind_offshore"] == pytest.approx(expected_offshore)
    assert pred_15["wind_onshore"] < leg_15["wind_onshore"]
    assert pred_15["wind_offshore"] < leg_15["wind_offshore"]
    assert pred_15["solar"] == pytest.approx(base.predict(weather_at(ts, wind=15.0), ts)["solar"])

    # Monotonic non-decreasing across wind speeds
    speeds = [0.0, 5.0, 10.0, 15.0, 20.0, 30.0]
    onshore_vals = [sat_model.predict(weather_at(ts, wind=s), ts)["wind_onshore"] for s in speeds]
    offshore_vals = [sat_model.predict(weather_at(ts, wind=s), ts)["wind_offshore"] for s in speeds]
    assert all(a <= b for a, b in zip(onshore_vals, onshore_vals[1:]))
    assert all(a <= b for a, b in zip(offshore_vals, offshore_vals[1:]))


def test_bkl068_legacy_payload_without_wind_mode_deserializes_and_preserves_cubic_v3():
    ts = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
    weather = weather_at(ts, wind=14.0)

    legacy_payload = model_to_dict(CalibrationModel.default())
    legacy_payload["version"] = "national-20261107T220000Z"
    for target_data in legacy_payload["targets"].values():
        target_data.pop("wind_mode", None)
        target_data.pop("wind_rated_ms", None)

    restored = model_from_dict(legacy_payload)
    assert restored.targets["wind_onshore"].wind_mode == "legacy"
    assert restored.targets["wind_onshore"].wind_rated_ms is None
    assert restored.targets["wind_offshore"].wind_mode == "legacy"
    assert restored.targets["wind_offshore"].wind_rated_ms is None

    explicit_legacy = CalibrationModel.default()
    restored_pred = restored.predict(weather, ts)
    explicit_pred = explicit_legacy.predict(weather, ts)
    assert restored_pred["wind_onshore"] == pytest.approx(explicit_pred["wind_onshore"])
    assert restored_pred["wind_offshore"] == pytest.approx(explicit_pred["wind_offshore"])


def test_bkl068_guarded_recalibrate_fits_tanh_sat_v1_and_guards_against_legacy_previous():
    start = datetime(2026, 11, 1, 0, tzinfo=timezone.utc)
    hours = 72
    weather_all: list[WeatherSample] = []
    for h in range(hours + 1):
        ts = start + timedelta(hours=h)
        # Sweep wind from 3 m/s to 23 m/s so tanh saturation diverges strongly from cubic v^3
        wind = 3.0 + (h % 21)
        for name in REGION_COORDINATES:
            weather_all.append(
                WeatherSample(
                    name,
                    ts,
                    0.0 if name == "offshore" else 200.0 + 100.0 * (h % 5),
                    wind + (1.0 if name == "offshore" else 0.0),
                    10.0,
                    25.0,
                )
            )

    base = CalibrationModel.default()
    truth_sat = CalibrationModel(
        "truth-tanh-sat",
        {
            **base.targets,
            "wind_onshore": TargetCalibration(45.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(60.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
        },
    )
    rows = []
    for h in range(hours):
        ts = start + timedelta(hours=h)
        pred = truth_sat.predict(weather_all, ts)
        rows.append({"ts": ts, "weather": weather_all, **pred})

    # Seed legacy active model without wind_mode / wind_rated_ms in JSON
    repository = SQLiteRepository()
    legacy_payload = model_to_dict(base)
    legacy_payload["version"] = "national-20261107T220000Z"
    for target_data in legacy_payload["targets"].values():
        target_data.pop("wind_mode", None)
        target_data.pop("wind_rated_ms", None)
    repository.set_active_model("national-20261107T220000Z", {"model": legacy_payload})

    result = guarded_recalibrate(repository, rows, datetime(2026, 11, 5, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    assert result["evidence"]["target_decisions"]["wind_onshore"]["status"] == "activated"
    assert result["evidence"]["target_decisions"]["wind_offshore"]["status"] == "activated"
    active = active_composite(repository)
    assert active.targets["wind_onshore"].wind_mode == "tanh_sat_v1"
    assert active.targets["wind_onshore"].wind_rated_ms == pytest.approx(11.0)
    assert active.targets["wind_offshore"].wind_mode == "tanh_sat_v1"
    assert active.targets["wind_offshore"].wind_rated_ms == pytest.approx(10.0)
    assert model_from_dict(json.loads(json.dumps(model_to_dict(active)))) == active

    # BKL-076: under constant 100 MW wind, legacy cubic v^3 previous has huge MAE so tanh_sat_v1 candidate migrates
    # with migration_reason="legacy_to_tanh_sat_v1". Once wind is already tanh_sat_v1, seasonal_baseline wins and retains.
    repo_mig = SQLiteRepository()
    repo_mig.set_active_model("national-20261107T220000Z", {"model": legacy_payload})
    bad_rows = [{"ts": r["ts"], "weather": weather_all, "wind_onshore": 100.0, "wind_offshore": 100.0, "solar": 100.0} for r in rows]
    mig_result = guarded_recalibrate(repo_mig, bad_rows, datetime(2026, 11, 5, tzinfo=timezone.utc))
    assert mig_result["status"] == "activated"
    for wind_target in ("wind_onshore", "wind_offshore"):
        assert mig_result["evidence"]["target_decisions"][wind_target]["status"] == "activated"
        assert mig_result["evidence"]["target_decisions"][wind_target]["migration_reason"] == "legacy_to_tanh_sat_v1"
    migrated_active = active_composite(repo_mig)
    assert migrated_active.targets["wind_onshore"].wind_mode == "tanh_sat_v1"
    assert migrated_active.targets["wind_offshore"].wind_mode == "tanh_sat_v1"

    # Regression guard after migration: already-tanh_sat_v1 previous retains when seasonal_baseline wins.
    repo_ret = SQLiteRepository()
    already_sat_payload = json.loads(json.dumps(legacy_payload))
    already_sat_payload["targets"]["wind_onshore"]["wind_mode"] = "tanh_sat_v1"
    already_sat_payload["targets"]["wind_onshore"]["wind_rated_ms"] = 11.0
    already_sat_payload["targets"]["wind_offshore"]["wind_mode"] = "tanh_sat_v1"
    already_sat_payload["targets"]["wind_offshore"]["wind_rated_ms"] = 10.0
    repo_ret.set_active_model("national-20261107T220000Z", {"model": already_sat_payload})
    ret_result = guarded_recalibrate(repo_ret, bad_rows, datetime(2026, 11, 5, tzinfo=timezone.utc))
    assert ret_result["status"] == "retained"
    assert ret_result["evidence"]["target_decisions"]["wind_onshore"]["status"] == "retained"
    assert ret_result["evidence"]["target_decisions"]["wind_offshore"]["status"] == "retained"
    retained_active = model_from_dict(json.loads(repo_ret.get_active_model()["evidence"])["model"])
    assert retained_active.targets["wind_onshore"].wind_mode == "tanh_sat_v1"
    assert retained_active.targets["wind_offshore"].wind_mode == "tanh_sat_v1"

    # Target isolation: legacy wind_onshore improves while already-tanh_sat_v1 wind_offshore is constant 100 MW
    # -> only wind_onshore activates tanh_sat_v1.
    repo_iso = SQLiteRepository()
    iso_payload = json.loads(json.dumps(legacy_payload))
    iso_payload["targets"]["wind_offshore"]["wind_mode"] = "tanh_sat_v1"
    iso_payload["targets"]["wind_offshore"]["wind_rated_ms"] = 10.0
    repo_iso.set_active_model("national-20261107T220000Z", {"model": iso_payload})
    iso_rows = [{**r, "wind_offshore": 100.0, "solar": 100.0} for r in rows]
    iso_result = guarded_recalibrate(repo_iso, iso_rows, datetime(2026, 11, 5, tzinfo=timezone.utc))
    assert iso_result["status"] == "activated"
    assert iso_result["evidence"]["target_decisions"]["wind_onshore"]["status"] == "activated"
    assert iso_result["evidence"]["target_decisions"]["wind_offshore"]["status"] == "retained"
    iso_active = active_composite(repo_iso)
    assert iso_active.targets["wind_onshore"].wind_mode == "tanh_sat_v1"
    assert iso_active.targets["wind_onshore"].wind_rated_ms == pytest.approx(11.0)
    assert iso_active.targets["wind_offshore"].wind_mode == "tanh_sat_v1"
    assert iso_active.targets["wind_offshore"].wind_rated_ms == pytest.approx(10.0)


def test_bkl076_legacy_wind_migrates_to_tanh_sat_v1_when_better_than_previous(monkeypatch):
    from dataclasses import replace
    from app import calibration

    base = CalibrationModel.default()
    previous = CalibrationModel(
        "national-20261214T000000Z",
        base.targets,
        "2026-12-13T23:00:00+00:00",
        "active",
    )
    candidate = CalibrationModel(
        "candidate-placeholder",
        {
            "wind_onshore": TargetCalibration(32.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(48.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
            "solar": TargetCalibration(0.8, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        "2026-12-18T23:00:00+00:00",
        "candidate",
    )
    # wind_offshore mirrors Pi evidence: candidate beats previous (4.1x) but misses seasonal_baseline by 157.8 MW.
    # wind_onshore beats both previous and seasonal_baseline (no migration_reason needed).
    # solar fails baseline and is not a wind target (still retained).
    scores = {
        "wind_onshore": {"candidate": 2900.0, "previous": 3800.0, "seasonal_baseline": 3100.0},
        "wind_offshore": {"candidate": 2300.26, "previous": 9568.72, "seasonal_baseline": 2142.45},
        "solar": {"candidate": 2000.0, "previous": 4000.0, "seasonal_baseline": 1800.0},
    }
    repository = SQLiteRepository()
    repository.set_active_model(previous.version, {"model": model_to_dict(previous)})
    monkeypatch.setattr(calibration, "fit_candidate", lambda rows, version: replace(candidate, version=version))
    monkeypatch.setattr(
        calibration,
        "mae",
        lambda model, rows, target: scores[target][
            "seasonal_baseline" if model.version == "seasonal-baseline" else "previous" if model.version == previous.version else "candidate"
        ],
    )

    result = guarded_recalibrate(repository, examples(), datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    decisions = result["evidence"]["target_decisions"]
    assert decisions["wind_offshore"]["status"] == "activated"
    assert decisions["wind_offshore"]["migration_reason"] == "legacy_to_tanh_sat_v1"
    assert decisions["wind_onshore"]["status"] == "activated"
    assert "migration_reason" not in decisions["wind_onshore"]
    assert decisions["solar"]["status"] == "retained"
    active = active_composite(repository)
    assert active.targets["wind_offshore"].wind_mode == "tanh_sat_v1"
    assert active.targets["wind_onshore"].wind_mode == "tanh_sat_v1"
    assert active.targets["solar"].solar_mode == "legacy"


def test_bkl076_wind_onshore_legacy_migrates_when_better_than_previous(monkeypatch):
    from dataclasses import replace
    from app import calibration

    base = CalibrationModel.default()
    previous = CalibrationModel("national-legacy-onshore", base.targets, "2026-12-13T23:00:00+00:00", "active")
    candidate = CalibrationModel(
        "candidate-placeholder",
        {
            "wind_onshore": TargetCalibration(32.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(48.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
            "solar": TargetCalibration(0.8, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        "2026-12-18T23:00:00+00:00",
        "candidate",
    )
    scores = {
        "wind_onshore": {"candidate": 3500.0, "previous": 9000.0, "seasonal_baseline": 3200.0},
        "wind_offshore": {"candidate": 2500.0, "previous": 2000.0, "seasonal_baseline": 2200.0},
        "solar": {"candidate": 2500.0, "previous": 2000.0, "seasonal_baseline": 2200.0},
    }
    repository = SQLiteRepository()
    repository.set_active_model(previous.version, {"model": model_to_dict(previous)})
    monkeypatch.setattr(calibration, "fit_candidate", lambda rows, version: replace(candidate, version=version))
    monkeypatch.setattr(
        calibration,
        "mae",
        lambda model, rows, target: scores[target][
            "seasonal_baseline" if model.version == "seasonal-baseline" else "previous" if model.version == previous.version else "candidate"
        ],
    )

    result = guarded_recalibrate(repository, examples(), datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    decisions = result["evidence"]["target_decisions"]
    assert decisions["wind_onshore"]["status"] == "activated"
    assert decisions["wind_onshore"]["migration_reason"] == "legacy_to_tanh_sat_v1"
    assert decisions["wind_offshore"]["status"] == "retained"
    assert "migration_reason" not in decisions["wind_offshore"]


def test_bkl076_tanh_sat_v1_previous_still_retained_when_worse_than_baseline(monkeypatch):
    from dataclasses import replace
    from app import calibration

    previous = CalibrationModel(
        "national-already-sat",
        {
            "wind_onshore": TargetCalibration(30.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(45.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
            "solar": TargetCalibration(0.8, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        "2026-12-13T23:00:00+00:00",
        "active",
    )
    candidate = CalibrationModel(
        "candidate-placeholder",
        {
            "wind_onshore": TargetCalibration(32.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(48.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
            "solar": TargetCalibration(0.85, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        "2026-12-18T23:00:00+00:00",
        "candidate",
    )
    scores = {
        "wind_onshore": {"candidate": 3100.0, "previous": 4000.0, "seasonal_baseline": 3000.0},
        "wind_offshore": {"candidate": 2300.26, "previous": 9568.72, "seasonal_baseline": 2142.45},
        "solar": {"candidate": 2000.0, "previous": 3000.0, "seasonal_baseline": 1800.0},
    }
    repository = SQLiteRepository()
    repository.set_active_model(previous.version, {"model": model_to_dict(previous)})
    monkeypatch.setattr(calibration, "fit_candidate", lambda rows, version: replace(candidate, version=version))
    monkeypatch.setattr(
        calibration,
        "mae",
        lambda model, rows, target: scores[target][
            "seasonal_baseline" if model.version == "seasonal-baseline" else "previous" if model.version == previous.version else "candidate"
        ],
    )

    result = guarded_recalibrate(repository, examples(), datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert result["status"] == "retained"
    for target in TARGETS:
        assert result["evidence"]["target_decisions"][target]["status"] == "retained"
        assert "migration_reason" not in result["evidence"]["target_decisions"][target]
    assert repository.get_active_model()["version"] == previous.version


@pytest.mark.parametrize("cand_mae", [9568.72, 10000.0])
def test_bkl076_legacy_wind_retained_when_candidate_not_strictly_better(monkeypatch, cand_mae):
    from dataclasses import replace
    from app import calibration

    base = CalibrationModel.default()
    previous = CalibrationModel("national-legacy", base.targets, "2026-12-13T23:00:00+00:00", "active")
    candidate = CalibrationModel(
        "candidate-placeholder",
        {
            "wind_onshore": TargetCalibration(32.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(48.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
            "solar": TargetCalibration(0.8, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        "2026-12-18T23:00:00+00:00",
        "candidate",
    )
    scores = {
        "wind_onshore": {"candidate": 5000.0, "previous": 5000.0, "seasonal_baseline": 4000.0},
        "wind_offshore": {"candidate": cand_mae, "previous": 9568.72, "seasonal_baseline": 2142.45},
        "solar": {"candidate": 5000.0, "previous": 4000.0, "seasonal_baseline": 3000.0},
    }
    repository = SQLiteRepository()
    repository.set_active_model(previous.version, {"model": model_to_dict(previous)})
    monkeypatch.setattr(calibration, "fit_candidate", lambda rows, version: replace(candidate, version=version))
    monkeypatch.setattr(
        calibration,
        "mae",
        lambda model, rows, target: scores[target][
            "seasonal_baseline" if model.version == "seasonal-baseline" else "previous" if model.version == previous.version else "candidate"
        ],
    )

    result = guarded_recalibrate(repository, examples(), datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert result["status"] == "retained"
    for target in TARGETS:
        assert result["evidence"]["target_decisions"][target]["status"] == "retained"
        assert "migration_reason" not in result["evidence"]["target_decisions"][target]
    assert repository.get_active_model()["version"] == previous.version


def _solar_shoulder_midday_rows(month: int = 12, days: int = 3, midday_ratio: float = 0.65, shoulder_ratio: float = 0.35, wind: float = 7.0) -> list[dict]:
    """Build hourly rows with many low-irradiance shoulder hours (low ratio) and fewer high-irradiance midday hours."""
    start = datetime(2026, month, 1, 0, tzinfo=timezone.utc)
    cap_factor = DEFAULT_CAPACITY_MW["solar"] / 1000.0
    hours = days * 24

    def rad_at_hour(h: int) -> float:
        hod = h % 24
        if hod in (10, 11, 12, 13):
            return 400.0
        if hod in (6, 7, 8, 9, 14, 15, 16, 17, 18):
            return 10.0
        return 0.0

    weather = _hourly_weather_series(start, hours + 1, rad_at_hour, cloud_pct=50.0, wind=wind)
    base_v2 = CalibrationModel(
        "ref-v2",
        {
            **CalibrationModel.default().targets,
            "solar": TargetCalibration(1.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        solar_form="physical_capacity_v2",
    )
    rows = []
    for h in range(hours):
        ts = start + timedelta(hours=h)
        raw_solar = base_v2.predict(weather, ts)["solar"]
        raw_wm2 = raw_solar / cap_factor if cap_factor > 0 else 0.0
        ratio = midday_ratio if raw_wm2 >= 200.0 else shoulder_ratio
        base_pred = base_v2.predict(weather, ts)
        rows.append(
            {
                "ts": ts,
                "weather": weather,
                "wind_onshore": base_pred["wind_onshore"],
                "wind_offshore": base_pred["wind_offshore"],
                "solar": raw_solar * ratio,
            }
        )
    return rows


def test_bkl078_solar_fit_candidate_uses_energy_weighted_ratio_instead_of_unweighted_median():
    nov_rows = _solar_shoulder_midday_rows(month=11, days=3, midday_ratio=0.80, shoulder_ratio=0.35)
    dec_rows = _solar_shoulder_midday_rows(month=12, days=3, midday_ratio=0.65, shoulder_ratio=0.35)
    rows = nov_rows + dec_rows

    base_v2 = CalibrationModel(
        "ref-v2",
        {
            **CalibrationModel.default().targets,
            "solar": TargetCalibration(1.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        solar_form="physical_capacity_v2",
    )

    def energy_weighted_ratio(subset):
        num = sum(max(0.0, float(r["solar"])) for r in subset)
        den = sum(base_v2.predict(r["weather"], r["ts"])["solar"] for r in subset)
        return num / den

    expected_scale = energy_weighted_ratio(rows)
    expected_nov_weight = energy_weighted_ratio(nov_rows) / expected_scale
    expected_dec_weight = energy_weighted_ratio(dec_rows) / expected_scale

    # Sanity check: unweighted median would be dragged down to ~0.35.
    assert expected_scale > 0.65

    candidate = fit_candidate(rows, "bkl078-solar-ew")
    solar = candidate.targets["solar"]
    assert solar.solar_mode == "allsky_shifted_v2"
    assert solar.capacity_mw == DEFAULT_CAPACITY_MW["solar"]
    assert solar.scale == pytest.approx(expected_scale, rel=1e-4)
    assert solar.monthly_weights[10] == pytest.approx(expected_nov_weight, rel=1e-4)
    assert solar.monthly_weights[11] == pytest.approx(expected_dec_weight, rel=1e-4)
    # Months with no daytime rows remain at neutral 1.0.
    assert solar.monthly_weights[0] == 1.0


def test_bkl078_guarded_recalibrate_evaluates_energy_weighted_solar_without_leaking_to_wind():
    rows = _solar_shoulder_midday_rows(month=12, days=4, midday_ratio=0.65, shoulder_ratio=0.35)
    # Pin wind observations to a constant so seasonal baseline beats wind candidate on holdout.
    for row in rows:
        row["wind_onshore"] = 100.0
        row["wind_offshore"] = 100.0

    # Seed previous model with solar stuck at shoulder-dragged scale (0.35) and wind already on tanh_sat_v1.
    previous = CalibrationModel(
        "national-prev-shoulder",
        {
            "wind_onshore": TargetCalibration(35.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
            "wind_offshore": TargetCalibration(55.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
            "solar": TargetCalibration(0.35, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
        },
        "2026-12-01T00:00:00+00:00",
        "active",
    )
    repository = SQLiteRepository()
    repository.set_active_model(previous.version, {"model": model_to_dict(previous)})

    result = guarded_recalibrate(repository, rows, datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert result["status"] == "activated"
    decisions = result["evidence"]["target_decisions"]
    assert decisions["solar"]["status"] == "activated"
    assert decisions["wind_onshore"]["status"] == "retained"
    assert decisions["wind_offshore"]["status"] == "retained"

    active = active_composite(repository)
    assert active.targets["solar"].scale > 0.58
    assert active.targets["wind_onshore"] == previous.targets["wind_onshore"]
    assert active.targets["wind_offshore"] == previous.targets["wind_offshore"]
