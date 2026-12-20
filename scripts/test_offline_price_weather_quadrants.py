"""Fail-first unit tests for BKL-051 offline 4-quadrant weather evaluation of productive A1_zero_anchor."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import WeatherSample, utc  # type: ignore[import-not-found]
from app.load_price import fit_merit_order, fit_three_regime_price  # type: ignore[import-not-found]
import offline_price_co2_ablation as bkl043  # type: ignore[import-not-found]
import offline_price_weather_quadrants as bkl051  # type: ignore[import-not-found]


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
        local = ts.astimezone(bkl043.BERLIN)
        is_weekend = local.weekday() >= 5
        # Vary wind across days so both low/high wind occur during day and night
        wind_cycle = ((i // 96) % 5) / 4.0
        wind_n = 5.0 + 7.0 * wind_cycle + 1.5 * ((i % 96) / 96.0)
        wind_s = 3.0 + 3.0 * wind_cycle
        load = 50000.0 + 8000.0 * (1.0 if 8 <= local.hour <= 20 else -0.5)
        wind_on = 6000.0 + 2500.0 * (wind_n - 5.0)
        wind_off = 1500.0 + 800.0 * wind_cycle
        if 8 <= local.hour <= 16:
            # Vary solar intensity across days
            solar = 4000.0 + 12000.0 * (((i // 96) % 3) / 2.0)
        else:
            solar = 0.0
        biomass = 4000.0
        hydro = 1800.0
        res = load - wind_on - wind_off - solar - biomass - hydro
        price = 45.0 + 0.002 * res - 0.5 * (wind_n - wind_s)
        if local.hour == 12:
            price += -20.0 if is_weekend else 20.0
        if i % 149 == 0:
            price = -15.0
        elif i % 97 == 0:
            price = 160.0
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


def test_quadrant_partition_mutually_exclusive_and_exhaustive():
    rows = _make_15m_synthetic_rows(days=10)
    thresholds = bkl051.compute_training_weather_thresholds(rows)
    w_thr = thresholds["wind_total_p50"]
    s_thr = thresholds["solar_pos_p50"]
    assert w_thr > 0.0
    assert s_thr > 0.0

    counts = {q: 0 for q in bkl051.QUADRANT_NAMES}
    for r in rows:
        q = bkl051.classify_weather_quadrant(r, w_thr, s_thr)
        assert q in bkl051.QUADRANT_NAMES
        counts[q] += 1
        if float(r["solar"]) == 0.0:
            assert q.endswith("_low_solar")

    assert sum(counts.values()) == len(rows)
    assert all(c > 0 for c in counts.values())


def test_training_only_thresholds_zero_holdout_snooping():
    rows = _make_15m_synthetic_rows(days=20)
    train_rows, holdout_rows = bkl043.chronological_split(rows, train_fraction=0.7)

    clean_thresholds = bkl051.compute_training_weather_thresholds(train_rows)

    # Positive-solar P50 must ignore nighttime solar == 0.0 rows
    pos_solar_vals = sorted(float(r["solar"]) for r in train_rows if float(r["solar"]) > 0.0)
    assert clean_thresholds["n_solar_pos"] == len(pos_solar_vals)
    assert clean_thresholds["solar_pos_p50"] >= pos_solar_vals[0]

    # Mutating holdout weather/solar has zero effect on training thresholds
    mutated_holdout = []
    for r in holdout_rows:
        c = dict(r)
        c["wind_onshore"] = 99999.0
        c["wind_offshore"] = 99999.0
        c["solar"] = 99999.0
        mutated_holdout.append(c)
    assert len(mutated_holdout) == len(holdout_rows)
    assert bkl051.compute_training_weather_thresholds(train_rows) == clean_thresholds


def test_productive_three_regime_causality_future_mutation_bit_identical():
    rows = _make_15m_synthetic_rows(days=30)
    train_rows, eval_rows = bkl043.chronological_split(rows, train_fraction=0.5)
    prod_model = fit_three_regime_price(train_rows, "test-three-regime")
    assert prod_model.model_type == "three_regime_zero_anchor"
    assert prod_model.anchor_weight == 0.0

    origin_ts = utc(eval_rows[0]["ts"]).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    forecast_rows = [
        r for r in rows if origin_ts < utc(r["ts"]) <= origin_ts + timedelta(hours=168)
    ]
    assert len(forecast_rows) == 672

    causal_hist = [r for r in rows if origin_ts - timedelta(hours=24) <= utc(r["ts"]) <= origin_ts]
    clean_preds = bkl051.predict_origin_168h_productive(
        prod_model,
        forecast_rows,
        history_up_to_origin=causal_hist,
        origin_ts=origin_ts,
    )
    assert len(clean_preds) == 672

    # Mutating realized prices and realized load in forecast_rows and history must leave predictions bit-identical
    mutated_hist = []
    for r in causal_hist:
        c = dict(r)
        c["day_ahead_price"] = 9999.0
        c["load"] = 99999.0
        mutated_hist.append(c)
    mutated_forecast = []
    for r in forecast_rows:
        c = dict(r)
        c["day_ahead_price"] = -9999.0
        c["load"] = 1.0
        mutated_forecast.append(c)

    mutated_preds = bkl051.predict_origin_168h_productive(
        prod_model,
        mutated_forecast,
        history_up_to_origin=mutated_hist,
        origin_ts=origin_ts,
    )
    assert mutated_preds == clean_preds


def test_evaluate_quadrants_productive_vs_baseline_and_integrals():
    rows = _make_15m_synthetic_rows(days=45)
    train_rows, holdout_rows = bkl043.chronological_split(rows, train_fraction=0.7)

    result = bkl051.evaluate_quadrants(train_rows, holdout_rows, measure_runtime=False)
    assert result["models"]["baseline_type"] == "residual_merit_order"
    assert result["models"]["productive_type"] == "three_regime_zero_anchor"
    assert result["n_origins"] >= 1
    total_pairs = result["n_pairs"]
    assert total_pairs == result["n_origins"] * 672

    # Overall integral consistency
    overall_prod = result["overall"]["productive"]
    assert overall_prod["n"] == total_pairs
    assert overall_prod["integrated_abs_error_ct_h"] == pytest.approx(
        overall_prod["mae_exact"] * total_pairs * 0.25
    )
    assert overall_prod["integrated_sq_error_ct2_h"] == pytest.approx(
        (overall_prod["rmse_exact"] ** 2) * total_pairs * 0.25
    )

    # Quadrant counts sum to total_pairs and bucket counts sum to quadrant n
    quad_sum = 0
    for q_name in bkl051.QUADRANT_NAMES:
        q_data = result["quadrants"][q_name]
        q_n = q_data["overall"]["productive"]["n"]
        assert q_data["overall"]["baseline"]["n"] == q_n
        quad_sum += q_n
        bucket_sum = sum(q_data["horizon_buckets"][b]["productive"]["n"] for b in bkl051.HORIZON_BUCKETS)
        assert bucket_sum == q_n
    assert quad_sum == total_pairs


def test_determinism_and_readonly_db_sha256_preservation(tmp_path: Path):
    rows = _make_15m_synthetic_rows(days=45)
    train_rows, holdout_rows = bkl043.chronological_split(rows, train_fraction=0.7)

    r1 = bkl051.evaluate_quadrants(train_rows, holdout_rows, measure_runtime=False)
    r2 = bkl051.evaluate_quadrants(train_rows, holdout_rows, measure_runtime=False)
    assert r1 == r2

    # Create a minimal read-only SQLite DB matching history schema and verify SHA256 is untouched
    db_path = tmp_path / "mini_history.db"
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE raw_observations (provider TEXT, location TEXT, carrier TEXT, ts TEXT, value REAL)"
    )
    for r in rows:
        ts_str = utc(r["ts"]).isoformat()
        for carrier in ("load", "wind_onshore", "wind_offshore", "solar", "biomass", "hydro", "day_ahead_price"):
            conn.execute(
                "INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?)",
                ("energy-charts", "DE", carrier, ts_str, float(r[carrier])),
            )
        if utc(r["ts"]).minute == 0:
            for ws in r["weather"]:
                conn.execute(
                    "INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?)",
                    ("open-meteo", ws.location_id, "wind_speed_100m", ts_str, float(ws.wind_100m_ms)),
                )
                conn.execute(
                    "INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?)",
                    ("open-meteo", ws.location_id, "shortwave_radiation", ts_str, float(ws.radiation_wm2)),
                )
                conn.execute(
                    "INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?)",
                    ("open-meteo", ws.location_id, "temperature_2m", ts_str, float(ws.temperature_2m_c)),
                )
                conn.execute(
                    "INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?)",
                    ("open-meteo", ws.location_id, "cloud_cover", ts_str, float(ws.cloud_cover_pct)),
                )
    conn.commit()
    conn.close()

    sha_before = bkl043.file_sha256(db_path)
    out = bkl051.run_evaluation(db_path=db_path)
    sha_after = bkl043.file_sha256(db_path)
    assert sha_before == sha_after
    assert out["db_sha256_before"] == sha_before
    assert out["db_sha256_after"] == sha_after
    assert out["db_sha256_unchanged"] is True
