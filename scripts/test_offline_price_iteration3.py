"""Fail-first unit tests for BKL-046 offline price structure features iteration 3."""
from datetime import datetime, timedelta, timezone
import sqlite3
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import WeatherSample  # type: ignore[import-not-found]
import offline_price_iteration3 as iter3  # type: ignore[import-not-found]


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


def _make_synthetic_rows(hours: int = 160) -> list[dict]:
    start = datetime(2025, 1, 1, 0, 0, tzinfo=timezone.utc)
    rows = []
    for i in range(hours):
        ts = start + timedelta(hours=i)
        wind_n = 7.0 + 4.0 * ((i % 24) / 24.0)
        wind_s = 4.0 + 2.0 * (((i + 6) % 24) / 24.0)
        load = 50000.0 + 8000.0 * (1.0 if 8 <= ts.hour <= 20 else -0.5)
        wind_on = 10000.0 + 1500.0 * (wind_n - 7.0)
        wind_off = 2500.0
        solar = 6000.0 if 9 <= ts.hour <= 15 else 0.0
        biomass = 4000.0
        hydro = 1800.0
        res = load - wind_on - wind_off - solar - biomass - hydro
        price = 40.0 + 0.002 * res - 0.5 * (wind_n - wind_s)
        if i % 37 == 0:
            price = -15.0
        elif i % 19 == 0:
            price = 180.0
        rows.append({
            "ts": ts,
            "load": load,
            "wind_onshore": wind_on,
            "wind_offshore": wind_off,
            "solar": solar,
            "biomass": biomass,
            "hydro": hydro,
            "day_ahead_price": price,
            "weather": _make_weather(ts, wind_n, wind_s),
        })
    return rows


def test_inner_split_chronological_and_zero_holdout_access():
    rows = _make_synthetic_rows(160)
    train, holdout = iter3.chronological_split(rows, train_fraction=0.7)
    poisoned_holdout = [dict(r, day_ahead_price=1e9) for r in holdout]

    sel_clean = iter3.select_candidate_on_inner_split(train, inner_train_fraction=0.7)
    res_clean = iter3.evaluate_iteration3(train, holdout, measure_runtime=False)
    res_poisoned = iter3.evaluate_iteration3(train, poisoned_holdout, measure_runtime=False)

    assert sel_clean["inner_train_end"] < sel_clean["inner_val_start"]
    assert sel_clean["inner_val_end"] < iter3.utc(holdout[0]["ts"]).isoformat()
    assert res_clean["inner_selection"] == sel_clean
    assert res_poisoned["inner_selection"] == sel_clean


def test_extreme_tail_baseline_fallback_invariance():
    rows = _make_synthetic_rows(120)
    train, test_rows = iter3.chronological_split(rows, train_fraction=0.7)
    base_model = iter3.fit_merit_order(train, "test-base")

    # Regime-gated model must return exact baseline prediction outside [low_cutoff, high_cutoff)
    gated_model = iter3.fit_iteration3_candidate(
        train,
        base_model,
        variant="regime_gated_structure_v3",
        low_q=0.10,
        high_q=0.90,
    )
    base_preds = iter3.predict_baseline_batch(base_model, test_rows)
    gated_preds = gated_model.predict_batch(test_rows)

    for b_pred, g_pred in zip(base_preds, gated_preds):
        if b_pred < gated_model.low_cutoff or b_pred >= gated_model.high_cutoff:
            assert g_pred == b_pred

    # Bounded-delta model must never deviate from baseline by more than delta_max
    bounded_model = iter3.fit_iteration3_candidate(
        train,
        base_model,
        variant="bounded_delta_structure_v3",
        delta_max=1.0,
        low_q=0.10,
        high_q=0.90,
    )
    bounded_preds = bounded_model.predict_batch(test_rows)
    for b_pred, d_pred in zip(base_preds, bounded_preds):
        assert abs(d_pred - b_pred) <= 1.0 + 1e-9
        if b_pred < bounded_model.low_cutoff or b_pred >= bounded_model.high_cutoff:
            assert d_pred == b_pred


def test_no_future_leakage_in_iteration3_features():
    rows = _make_synthetic_rows(72)
    probe_idx = 40
    probe_ts = rows[probe_idx]["ts"]

    base_features = iter3.build_iteration2_features(rows, variant="structure_capped_hinge_v2")
    mutated = [dict(r) for r in rows]
    for idx in range(probe_idx + 1, len(mutated)):
        mutated[idx]["load"] = 99999.0
        mutated[idx]["day_ahead_price"] = 999.0
        mutated[idx]["wind_onshore"] = 0.0
        mutated[idx]["solar"] = 0.0
        mutated[idx]["weather"] = _make_weather(mutated[idx]["ts"], wind_north=25.0, wind_south=1.0)

    mutated_features = iter3.build_iteration2_features(mutated, variant="structure_capped_hinge_v2")
    for idx in range(probe_idx + 1):
        assert mutated[idx]["ts"] <= probe_ts
        assert mutated_features[idx] == base_features[idx]


def test_deterministic_selection_and_predictions():
    rows = _make_synthetic_rows(160)
    train, holdout = iter3.chronological_split(rows, train_fraction=0.7)

    res1 = iter3.evaluate_iteration3(train, holdout, measure_runtime=False)
    res2 = iter3.evaluate_iteration3(train, holdout, measure_runtime=False)
    assert res1 == res2


def test_readonly_db_enforced_and_sha256_preserved(tmp_path):
    db_path = tmp_path / "ro_test.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.execute("INSERT INTO t VALUES (1)")
    conn.commit()
    conn.close()

    sha_before = iter3.file_sha256(db_path)
    ro_conn = iter3.open_readonly_db(db_path)
    try:
        assert ro_conn.execute("PRAGMA query_only").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("INSERT INTO t VALUES (2)")
    finally:
        ro_conn.close()

    assert iter3.file_sha256(db_path) == sha_before
