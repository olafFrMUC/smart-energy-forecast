"""Fail-first unit tests for BKL-049 offline 168h horizon-decaying A1+A2 evaluation."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import WeatherSample  # type: ignore[import-not-found]
import offline_price_horizon_decay as bkl049  # type: ignore[import-not-found]
import offline_price_regime_anchor as bkl047  # type: ignore[import-not-found]


def _make_weather(ts: datetime, wind_north: float = 8.0, wind_south: float = 5.0) -> list[WeatherSample]:
    regions = {
        "de_coast": wind_north,
        "de_inland_north": wind_north * 0.9,
        "offshore": wind_north * 1.2,
        "de_west": 6.5,
        "de_east": 6.0,
        "de_south": wind_south,
    }
    return [
        WeatherSample(
            ts=ts,
            location_id=loc,
            wind_100m_ms=w,
            radiation_wm2=150.0 if 7 <= ts.hour <= 17 else 0.0,
            temperature_2m_c=10.0,
            cloud_cover_pct=40.0,
        )
        for loc, w in regions.items()
    ]


def _make_15m_synthetic_rows(days: int = 45) -> list[dict]:
    start = datetime(2025, 1, 1, 0, 0, tzinfo=timezone.utc)
    total_steps = days * 96
    rows = []
    for i in range(total_steps):
        ts = start + timedelta(minutes=15 * i)
        local = ts.astimezone(bkl047.BERLIN)
        is_weekend = local.weekday() >= 5
        wind_n = 7.0 + 4.0 * ((i % 96) / 96.0)
        wind_s = 4.0 + 2.0 * (((i + 24) % 96) / 96.0)
        load = 50000.0 + 8000.0 * (1.0 if 8 <= local.hour <= 20 else -0.5)
        wind_on = 10000.0 + 2500.0 * (wind_n - 7.0)
        wind_off = 2500.0
        solar = 12000.0 if 10 <= local.hour <= 14 else 0.0
        biomass = 4000.0
        hydro = 1800.0
        res = load - wind_on - wind_off - solar - biomass - hydro
        price = 45.0 + 0.002 * res - 0.5 * (wind_n - wind_s)
        if local.hour == 12:
            price += -30.0 if is_weekend else 30.0
        if i % 149 == 0:
            price = -20.0
        elif i % 97 == 0:
            price = 180.0
        rows.append(
            {
                "ts": ts,
                "load": load,
                "wind_onshore": wind_on,
                "wind_offshore": wind_off,
                "solar": solar,
                "biomass": biomass,
                "hydro": hydro,
                "day_ahead_price": price,
                "weather": _make_weather(ts, wind_n, wind_s),
            }
        )
    return rows


def test_strict_origin_anchor_causality_horizon_decay_bit_identical():
    rows = _make_15m_synthetic_rows(days=30)
    train_rows, eval_rows = bkl047.chronological_split(rows, train_fraction=0.5)
    base_model = bkl047.fit_merit_order(train_rows, "test-base")
    a1_a2_model = bkl047.fit_a1_a2_candidate(
        train_rows,
        base_model,
        low_q=0.15,
        high_q=0.85,
        alpha_normal=1000.0,
        alpha_extreme=500.0,
        window_days=7,
        anchor_weight=0.75,
    )

    origin_ts = bkl047.utc(eval_rows[0]["ts"]).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    forecast_rows = [
        r for r in rows if origin_ts < bkl047.utc(r["ts"]) <= origin_ts + timedelta(hours=168)
    ]
    assert len(forecast_rows) == 672

    clean_decay = bkl049.predict_origin_168h_decay(
        a1_a2_model,
        forecast_rows,
        history_rows=rows,
        origin_ts=origin_ts,
        w0=0.75,
        h_decay=48.0,
    )
    assert len(clean_decay) == 672

    # Mutating ALL realized prices > origin_ts leaves all 672 predictions bit-identical
    mutated_future = []
    for r in rows:
        copy_r = dict(r)
        if bkl047.utc(copy_r["ts"]) > origin_ts:
            copy_r["day_ahead_price"] = 9999.0
        mutated_future.append(copy_r)
    mutated_forecast = [
        r for r in mutated_future if origin_ts < bkl047.utc(r["ts"]) <= origin_ts + timedelta(hours=168)
    ]
    assert (
        bkl049.predict_origin_168h_decay(
            a1_a2_model,
            mutated_forecast,
            history_rows=mutated_future,
            origin_ts=origin_ts,
            w0=0.75,
            h_decay=48.0,
        )
        == clean_decay
    )

    # Mutating strictly BEFORE 7d window (< origin_ts - 7d) leaves all 672 predictions bit-identical
    win_start = origin_ts - timedelta(days=7)
    mutated_before_win = []
    for r in rows:
        copy_r = dict(r)
        if bkl047.utc(copy_r["ts"]) < win_start:
            copy_r["day_ahead_price"] = -8888.0
        mutated_before_win.append(copy_r)
    assert (
        bkl049.predict_origin_168h_decay(
            a1_a2_model,
            forecast_rows,
            history_rows=mutated_before_win,
            origin_ts=origin_ts,
            w0=0.75,
            h_decay=48.0,
        )
        == clean_decay
    )

    # Mutating AT origin_ts changes predictions for h < 48h, while h >= 48h remain bit-identical
    mutated_at_origin = []
    for r in rows:
        copy_r = dict(r)
        if bkl047.utc(copy_r["ts"]) == origin_ts:
            copy_r["day_ahead_price"] = 9999.0
        mutated_at_origin.append(copy_r)
    changed_decay = bkl049.predict_origin_168h_decay(
        a1_a2_model,
        forecast_rows,
        history_rows=mutated_at_origin,
        origin_ts=origin_ts,
        w0=0.75,
        h_decay=48.0,
    )
    cutoff_idx = 48 * 4  # 192 steps = 48h
    assert changed_decay[: cutoff_idx - 1] != clean_decay[: cutoff_idx - 1]
    assert changed_decay[cutoff_idx - 1 :] == clean_decay[cutoff_idx - 1 :]


def test_horizon_decay_schedule_exact_behavior():
    assert bkl049.compute_decay_weight(0.0, w0=0.75, h_decay=48.0) == 0.75
    assert bkl049.compute_decay_weight(24.0, w0=0.75, h_decay=48.0) == pytest.approx(0.375)
    assert bkl049.compute_decay_weight(48.0, w0=0.75, h_decay=48.0) == 0.0
    assert bkl049.compute_decay_weight(168.0, w0=0.75, h_decay=48.0) == 0.0
    assert bkl049.compute_decay_weight(12.0, w0=0.75, h_decay=None) == 0.75
    assert bkl049.compute_decay_weight(12.0, w0=0.0, h_decay=48.0) == 0.0

    rows = _make_15m_synthetic_rows(days=30)
    train_rows, eval_rows = bkl047.chronological_split(rows, train_fraction=0.5)
    base_model = bkl047.fit_merit_order(train_rows, "test-base")
    a1_a2_model = bkl047.fit_a1_a2_candidate(
        train_rows,
        base_model,
        low_q=0.15,
        high_q=0.85,
        alpha_normal=1000.0,
        alpha_extreme=500.0,
        window_days=7,
        anchor_weight=0.75,
    )
    origin_ts = bkl047.utc(eval_rows[0]["ts"]).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    forecast_rows = [
        r for r in rows if origin_ts < bkl047.utc(r["ts"]) <= origin_ts + timedelta(hours=168)
    ]

    pure_a1_zero_anchor = bkl049.predict_origin_168h_decay(
        a1_a2_model,
        forecast_rows,
        history_rows=rows,
        origin_ts=origin_ts,
        w0=0.0,
        h_decay=None,
    )
    decayed_48 = bkl049.predict_origin_168h_decay(
        a1_a2_model,
        forecast_rows,
        history_rows=rows,
        origin_ts=origin_ts,
        w0=0.75,
        h_decay=48.0,
    )
    # From step 192 (h = 48.0h) onward, w(h) == 0.0 -> bit-identical to pure A1 (0-anchor)
    assert decayed_48[191:] == pure_a1_zero_anchor[191:]


def test_anti_snooping_inner_val_selection():
    rows = _make_15m_synthetic_rows(days=48)
    train_rows, holdout_rows = bkl047.chronological_split(rows, train_fraction=0.7)

    sel1 = bkl049.select_horizon_decay_on_inner_split(train_rows)

    # Mutate holdout_rows completely (though never passed, ensure train_rows is strictly separate)
    holdout_max_ts = max(bkl047.utc(r["ts"]) for r in train_rows)
    assert sel1["inner_val_origins_count"] >= 1
    assert sel1["inner_val_last_target_ts"] <= holdout_max_ts.isoformat()

    # Re-running with only train_rows gives exact same winner
    sel2 = bkl049.select_horizon_decay_on_inner_split(train_rows)
    assert sel1["winner"] == sel2["winner"]
    assert sel1["candidates"] == sel2["candidates"]
    assert len(holdout_rows) > 0


def test_exact_integral_consistency():
    preds = [1.0, 4.0, 2.5, -1.5]
    actuals = [2.0, 2.0, 2.5, 0.5]
    m = bkl049.compute_integral_metrics(preds, actuals, step_hours=0.25)

    n = len(preds)
    expected_abs_int = (1.0 + 2.0 + 0.0 + 2.0) * 0.25
    expected_sq_int = (1.0 + 4.0 + 0.0 + 4.0) * 0.25
    assert m["n"] == n
    assert m["integrated_abs_error_ct_h"] == pytest.approx(expected_abs_int, abs=1e-12)
    assert m["integrated_sq_error_ct2_h"] == pytest.approx(expected_sq_int, abs=1e-12)
    assert m["mae_exact"] * n * 0.25 == pytest.approx(m["integrated_abs_error_ct_h"], abs=1e-12)
    assert (m["rmse_exact"] ** 2) * n * 0.25 == pytest.approx(m["integrated_sq_error_ct2_h"], abs=1e-12)


def test_determinism_and_readonly_db_sha256_preserved(tmp_path: Path):
    db_path = tmp_path / "ro_test.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE raw_observations (provider TEXT, location TEXT, carrier TEXT, ts TEXT, value REAL)"
        )
        conn.commit()
    finally:
        conn.close()

    before = bkl049.file_sha256(db_path)
    price_rows, power_rows = bkl049.load_joined_data(db_path)
    after = bkl049.file_sha256(db_path)
    assert price_rows == []
    assert power_rows == []
    assert before == after

    rows = _make_15m_synthetic_rows(days=48)
    train_rows, holdout_rows = bkl047.chronological_split(rows, train_fraction=0.7)
    r1 = bkl049.run_horizon_decay_evaluation(train_rows, holdout_rows, measure_runtime=False)
    r2 = bkl049.run_horizon_decay_evaluation(train_rows, holdout_rows, measure_runtime=False)
    assert r1 == r2
