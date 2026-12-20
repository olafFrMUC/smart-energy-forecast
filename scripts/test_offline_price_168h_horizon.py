"""Fail-first unit tests for BKL-048 offline 168h single-origin price evaluation."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import WeatherSample  # type: ignore[import-not-found]
import offline_price_168h_horizon as bkl048  # type: ignore[import-not-found]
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


def _make_15m_synthetic_rows(days: int = 26) -> list[dict]:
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


def test_strict_origin_anchor_causality_168h_bit_identical():
    rows = _make_15m_synthetic_rows(days=26)
    train_rows, eval_rows = bkl047.chronological_split(rows, train_fraction=0.5)
    base_model = bkl047.fit_merit_order(train_rows, "test-base")
    a2_model = bkl047.fit_a2_candidate(train_rows, base_model, window_days=7, anchor_weight=0.75)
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

    # Pick an origin at 00:00Z with >=7d prior history and >=168h future horizon
    origin_ts = bkl047.utc(eval_rows[0]["ts"]).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    forecast_rows = [
        r for r in rows if origin_ts < bkl047.utc(r["ts"]) <= origin_ts + timedelta(hours=168)
    ]
    assert len(forecast_rows) == 672

    clean_a2 = bkl048.predict_origin_168h(a2_model, forecast_rows, history_rows=rows, origin_ts=origin_ts)
    clean_a1_a2 = bkl048.predict_origin_168h(a1_a2_model, forecast_rows, history_rows=rows, origin_ts=origin_ts)
    assert len(clean_a2) == 672
    assert len(clean_a1_a2) == 672

    # Mutate ALL realized prices strictly after origin_ts
    mutated_future = []
    for r in rows:
        copy_r = dict(r)
        if bkl047.utc(copy_r["ts"]) > origin_ts:
            copy_r["day_ahead_price"] = 9999.0
        mutated_future.append(copy_r)
    mutated_forecast = [
        r for r in mutated_future if origin_ts < bkl047.utc(r["ts"]) <= origin_ts + timedelta(hours=168)
    ]

    mut_a2 = bkl048.predict_origin_168h(a2_model, mutated_forecast, history_rows=mutated_future, origin_ts=origin_ts)
    mut_a1_a2 = bkl048.predict_origin_168h(
        a1_a2_model, mutated_forecast, history_rows=mutated_future, origin_ts=origin_ts
    )
    assert mut_a2 == clean_a2
    assert mut_a1_a2 == clean_a1_a2

    # Boundary 1: mutating strictly BEFORE the 7d window (< origin_ts - 7d) must leave predictions bit-identical
    mutated_before_win = []
    win_start = origin_ts - timedelta(days=7)
    for r in rows:
        copy_r = dict(r)
        if bkl047.utc(copy_r["ts"]) < win_start:
            copy_r["day_ahead_price"] = -8888.0
        mutated_before_win.append(copy_r)
    assert (
        bkl048.predict_origin_168h(a1_a2_model, forecast_rows, history_rows=mutated_before_win, origin_ts=origin_ts)
        == clean_a1_a2
    )

    # Boundary 2: mutating AT origin_ts (inside [origin_ts - 7d, origin_ts]) MUST change predictions
    mutated_at_origin = []
    for r in rows:
        copy_r = dict(r)
        if bkl047.utc(copy_r["ts"]) == origin_ts:
            copy_r["day_ahead_price"] = 9999.0
        mutated_at_origin.append(copy_r)
    assert (
        bkl048.predict_origin_168h(a1_a2_model, forecast_rows, history_rows=mutated_at_origin, origin_ts=origin_ts)
        != clean_a1_a2
    )


def test_horizon_bucket_partitioning_exact_672():
    rows = _make_15m_synthetic_rows(days=26)
    train_rows, holdout_rows = bkl047.chronological_split(rows, train_fraction=0.6)
    result = bkl048.evaluate_168h_horizons(train_rows, holdout_rows, measure_runtime=False)

    n_origins = result["origins_count"]
    assert n_origins >= 2
    assert result["total_pairs"] == n_origins * 672

    for model_name in ("unchanged_baseline", "A1", "A2", "A1+A2"):
        m = result["models"][model_name]
        assert m["overall"]["n"] == result["total_pairs"]
        b0 = m["horizon_buckets"]["0-24h"]["overall"]["n"]
        b1 = m["horizon_buckets"]["24-72h"]["overall"]["n"]
        b2 = m["horizon_buckets"]["72-168h"]["overall"]["n"]
        assert b0 == n_origins * 96
        assert b1 == n_origins * 192
        assert b2 == n_origins * 384
        assert b0 + b1 + b2 == m["overall"]["n"]


def test_identical_joined_pairs_across_models():
    rows = _make_15m_synthetic_rows(days=26)
    train_rows, holdout_rows = bkl047.chronological_split(rows, train_fraction=0.6)
    result = bkl048.evaluate_168h_horizons(train_rows, holdout_rows, measure_runtime=False)

    counts = {
        name: (
            result["models"][name]["overall"]["n"],
            result["models"][name]["regimes"]["negative_price"]["n"],
            result["models"][name]["regimes"]["high_price"]["n"],
            result["models"][name]["regimes"]["evening_peak"]["n"],
        )
        for name in ("unchanged_baseline", "A1", "A2", "A1+A2")
    }
    assert len(set(counts.values())) == 1


def test_determinism_168h_evaluation():
    rows = _make_15m_synthetic_rows(days=26)
    train_rows, holdout_rows = bkl047.chronological_split(rows, train_fraction=0.6)
    r1 = bkl048.evaluate_168h_horizons(train_rows, holdout_rows, measure_runtime=False)
    r2 = bkl048.evaluate_168h_horizons(train_rows, holdout_rows, measure_runtime=False)
    assert r1 == r2


def test_readonly_db_sha256_preserved(tmp_path: Path):
    db_path = tmp_path / "ro_test.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.execute("INSERT INTO t VALUES (1)")
    conn.commit()
    conn.close()

    sha_before = bkl047.file_sha256(db_path)
    ro_conn = bkl047.open_readonly_db(db_path)
    try:
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("INSERT INTO t VALUES (2)")
    finally:
        ro_conn.close()
    sha_after = bkl047.file_sha256(db_path)
    assert sha_before == sha_after
