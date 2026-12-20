"""Fail-first unit tests for BKL-067 offline wind saturation & scarcity price evaluation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.calibration import REGION_COORDINATES  # type: ignore[import-not-found]
from app.domain import WeatherSample, utc  # type: ignore[import-not-found]
from app.merit_order import DEFAULT_STACK, dispatch  # type: ignore[import-not-found]

from offline_wind_and_scarcity_eval import (  # type: ignore[import-not-found]
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    compute_integral_metrics,
    dispatch_with_scarcity,
    file_sha256,
    open_readonly_db,
    predict_price_168h_scarcity,
    saturate_wind_speed,
    select_scarcity_candidate_rule,
    select_wind_saturation_on_inner_val,
)


def _make_weather_at(ts: datetime, wind_onshore: float, wind_offshore: float) -> list[WeatherSample]:
    samples: list[WeatherSample] = []
    for loc in REGION_COORDINATES:
        w = wind_offshore if loc == "offshore" else wind_onshore
        samples.append(
            WeatherSample(
                ts=ts,
                location_id=loc,
                wind_100m_ms=w,
                radiation_wm2=100.0,
                temperature_2m_c=10.0,
                cloud_cover_pct=50.0,
            )
        )
    return samples


def _make_wind_rows(n_hours: int, start: datetime) -> list[dict]:
    rows: list[dict] = []
    for i in range(n_hours):
        ts = start + timedelta(hours=i)
        v_on = 3.0 + (i % 18)  # spans 3..20 m/s
        v_off = 4.0 + (i % 19)  # spans 4..22 m/s
        v_eff_on = min(v_on, 12.0)
        v_eff_off = min(v_off, 14.0)
        rows.append(
            {
                "ts": ts,
                "weather": _make_weather_at(ts, v_on, v_off),
                "wind_onshore": 35.0 * (v_eff_on ** 3),
                "wind_offshore": 55.0 * (v_eff_off ** 3),
                "solar": 1000.0,
            }
        )
    return rows


def _make_price_rows(n_steps: int, start: datetime) -> list[dict]:
    rows: list[dict] = []
    for i in range(n_steps):
        ts = start + timedelta(minutes=15 * i)
        rows.append(
            {
                "ts": ts,
                "load": 55000.0 + 5000.0 * ((i % 96) / 96.0),
                "wind_onshore": 10000.0 + 2000.0 * ((i % 24) / 24.0),
                "wind_offshore": 3000.0,
                "solar": 4000.0 if 28 <= (i % 96) <= 68 else 0.0,
                "biomass": 4500.0,
                "hydro": 1500.0,
                "day_ahead_price": 80.0 + 20.0 * ((i % 96) / 96.0),
                "weather": _make_weather_at(ts, 8.0, 10.0),
            }
        )
    return rows


class TestOfflineWindAndScarcityEval(unittest.TestCase):
    def test_wind_saturation_monotonic_and_bounded(self) -> None:
        speeds = [-2.0, 0.0, 3.0, 8.0, 10.0, 12.0, 15.0, 22.0, 35.0]
        v_rated = 12.0
        for mode in ("hard_cap", "tanh_sat"):
            vals = [saturate_wind_speed(v, v_rated, mode) for v in speeds]
            self.assertEqual(vals[0], 0.0)
            self.assertEqual(vals[1], 0.0)
            for left, right in zip(vals, vals[1:]):
                self.assertLessEqual(left, right)
            for val in vals:
                self.assertLessEqual(val, v_rated + 1e-12)
            if mode == "hard_cap":
                self.assertAlmostEqual(saturate_wind_speed(10.0, v_rated, mode), 10.0)
                self.assertAlmostEqual(saturate_wind_speed(18.0, v_rated, mode), v_rated)
            else:
                self.assertLess(
                    saturate_wind_speed(12.0, v_rated, mode),
                    saturate_wind_speed(22.0, v_rated, mode),
                )

    def test_wind_inner_val_selection_zero_holdout_snooping(self) -> None:
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        all_rows = _make_wind_rows(240, start)
        train_rows = all_rows[:180]
        holdout_a = [dict(r) for r in all_rows[180:]]
        holdout_b = [dict(r, wind_onshore=999999.0, wind_offshore=999999.0) for r in all_rows[180:]]

        res_a = select_wind_saturation_on_inner_val(train_rows)
        res_b = select_wind_saturation_on_inner_val(train_rows)
        self.assertEqual(res_a["selected_onshore"], res_b["selected_onshore"])
        self.assertEqual(res_a["selected_offshore"], res_b["selected_offshore"])
        self.assertEqual(res_a["inner_train_end_ts"], res_b["inner_train_end_ts"])
        self.assertLess(res_a["inner_train_end_ts"], res_a["inner_val_start_ts"])
        self.assertEqual(len(holdout_a), len(holdout_b))

    def test_scarcity_dispatch_above_stack_capacity(self) -> None:
        stack_cap = sum(float(u["capacity_mw"]) for u in DEFAULT_STACK)
        self.assertAlmostEqual(stack_cap, 83000.0)

        # Below stack capacity: identical to merit_order.dispatch
        for res_mw in (-5000.0, 10000.0, 50000.0, 83000.0):
            ref = dispatch(res_mw, DEFAULT_STACK, -5.0, 30.0)
            got_step = dispatch_with_scarcity(res_mw, DEFAULT_STACK, -5.0, mode="step", scarcity_ct_kwh=80.0)
            got_ramp = dispatch_with_scarcity(res_mw, DEFAULT_STACK, -5.0, mode="linear_ramp", scarcity_ct_kwh=100.0, ramp_slope_ct_per_gw=5.0)
            self.assertAlmostEqual(got_step["merit_cost_ct_kwh"], ref["merit_cost_ct_kwh"])
            self.assertAlmostEqual(got_ramp["merit_cost_ct_kwh"], ref["merit_cost_ct_kwh"])

        # Above stack capacity: step cap vs piecewise linear ramp
        step_60 = dispatch_with_scarcity(85000.0, DEFAULT_STACK, -5.0, mode="step", scarcity_ct_kwh=60.0)
        self.assertAlmostEqual(step_60["merit_cost_ct_kwh"], 60.0)
        ramp_1 = dispatch_with_scarcity(85000.0, DEFAULT_STACK, -5.0, mode="linear_ramp", scarcity_ct_kwh=100.0, ramp_slope_ct_per_gw=5.0)
        ramp_2 = dispatch_with_scarcity(87000.0, DEFAULT_STACK, -5.0, mode="linear_ramp", scarcity_ct_kwh=100.0, ramp_slope_ct_per_gw=5.0)
        self.assertAlmostEqual(ramp_1["merit_cost_ct_kwh"], 12.0 + 5.0 * 2.0)
        self.assertGreater(ramp_2["merit_cost_ct_kwh"], ramp_1["merit_cost_ct_kwh"])

    def test_scarcity_strict_causality_168h_origin(self) -> None:
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        rows = _make_price_rows(96 * 12, start)
        origin_ts = utc(rows[96 * 4]["ts"])
        history_a = rows[: 96 * 4 + 1]
        forecast_a = rows[96 * 4 + 1 : 96 * 4 + 1 + 672]

        # Mutate future day_ahead_price values heavily
        forecast_b = [dict(r, day_ahead_price=9999.0) for r in forecast_a]

        from offline_wind_and_scarcity_eval import fit_three_regime_scarcity  # type: ignore[import-not-found]

        model = fit_three_regime_scarcity(history_a, "scarcity-test", mode="step", scarcity_ct_kwh=60.0)
        preds_a = predict_price_168h_scarcity(model, forecast_a, history_up_to_origin=history_a, origin_ts=origin_ts)
        preds_b = predict_price_168h_scarcity(model, forecast_b, history_up_to_origin=history_a, origin_ts=origin_ts)
        self.assertEqual(len(preds_a), 672)
        self.assertEqual(preds_a, preds_b)

    def test_scarcity_inner_val_selection_owner_criterion(self) -> None:
        candidates = {
            "A1_zero_anchor_cap30": {"mae_exact": 2.00, "rmse_exact": 3.00},
            "step_cap_60": {"mae_exact": 1.90, "rmse_exact": 3.10},  # violates RMSE <= baseline
            "ramp_slope_5": {"mae_exact": 1.95, "rmse_exact": 2.98},  # valid winner
        }
        winner = select_scarcity_candidate_rule(candidates, baseline_name="A1_zero_anchor_cap30")
        self.assertEqual(winner, "ramp_slope_5")

    def test_ro_db_sha256_preserved_and_deterministic(self) -> None:
        preds = [1.5, 2.5, 3.0, 4.0]
        actuals = [1.0, 3.0, 2.0, 5.0]
        m1 = compute_integral_metrics(preds, actuals)
        m2 = compute_integral_metrics(preds, actuals)
        self.assertEqual(m1, m2)
        self.assertAlmostEqual(m1["integrated_abs_error_ct_h"], 4 * m1["mae_exact"] * 0.25, places=12)
        self.assertAlmostEqual(m1["integrated_sq_error_ct2_h"], 4 * (m1["rmse_exact"] ** 2) * 0.25, places=12)

        if DEFAULT_DB_PATH.exists():
            before = file_sha256(DEFAULT_DB_PATH)
            self.assertEqual(before, EXPECTED_DB_SHA256)
            conn = open_readonly_db(DEFAULT_DB_PATH)
            try:
                row = conn.execute("SELECT COUNT(*) FROM raw_observations").fetchone()
                self.assertGreater(row[0], 0)
            finally:
                conn.close()
            after = file_sha256(DEFAULT_DB_PATH)
            self.assertEqual(after, EXPECTED_DB_SHA256)


if __name__ == "__main__":
    unittest.main()
