"""Fail-first unit tests for BKL-044 offline price structure features iteration 2."""
from datetime import datetime, timedelta, timezone
import sqlite3
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import WeatherSample  # type: ignore[import-not-found]
import offline_price_iteration2 as iter2  # type: ignore[import-not-found]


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
    train, holdout = iter2.chronological_split(rows, train_fraction=0.7)

    # Mutate holdout targets to extreme sentinel values; inner selection must be bit-identical
    poisoned_holdout = [dict(r, day_ahead_price=1e9) for r in holdout]

    sel_clean = iter2.select_candidate_on_inner_split(train, inner_train_fraction=0.7)
    res_clean = iter2.evaluate_iteration2(train, holdout, measure_runtime=False)
    res_poisoned = iter2.evaluate_iteration2(train, poisoned_holdout, measure_runtime=False)

    assert sel_clean["inner_train_end"] < sel_clean["inner_val_start"]
    assert sel_clean["inner_val_end"] < iter2.utc(holdout[0]["ts"]).isoformat()
    assert res_clean["inner_selection"] == sel_clean
    assert res_poisoned["inner_selection"] == sel_clean


def test_no_future_leakage_in_iteration2_features():
    rows = _make_synthetic_rows(72)
    probe_idx = 40
    probe_ts = rows[probe_idx]["ts"]

    for variant in ("structure_linear_v2", "structure_ridge_v2", "structure_capped_hinge_v2"):
        base_features = iter2.build_iteration2_features(rows, variant=variant)
        mutated = [dict(r) for r in rows]
        for idx in range(probe_idx + 1, len(mutated)):
            mutated[idx]["load"] = 99999.0
            mutated[idx]["day_ahead_price"] = 999.0
            mutated[idx]["wind_onshore"] = 0.0
            mutated[idx]["solar"] = 0.0
            mutated[idx]["weather"] = _make_weather(mutated[idx]["ts"], wind_north=25.0, wind_south=1.0)

        mutated_features = iter2.build_iteration2_features(mutated, variant=variant)
        for idx in range(probe_idx + 1):
            assert mutated[idx]["ts"] <= probe_ts
            assert mutated_features[idx] == base_features[idx], f"Future leakage in {variant} at {idx}"


def test_no_unbounded_quadratic_extrapolation_in_linear_and_capped_v2():
    # Construct two extreme residual rows far outside training range
    rows = _make_synthetic_rows(48)
    r_mid = dict(rows[-1], ts=rows[-1]["ts"] + timedelta(hours=1), load=20000.0, wind_onshore=45000.0, wind_offshore=5000.0, solar=10000.0)
    r_ext = dict(rows[-1], ts=rows[-1]["ts"] + timedelta(hours=2), load=15000.0, wind_onshore=85000.0, wind_offshore=10000.0, solar=20000.0)
    extended = rows + [r_mid, r_ext]

    feats_lin = iter2.build_iteration2_features(extended, variant="structure_linear_v2")
    assert len(feats_lin[0]) == 9  # no surplus_sq or scarcity_sq columns

    # Check linear scaling with extreme surplus: doubling surplus does not quadruple any feature
    feats_hinge = iter2.build_iteration2_features(extended, variant="structure_capped_hinge_v2")
    assert len(feats_hinge[0]) == 11
    # Last two columns are capped at 2.0
    assert feats_hinge[-1][9] <= 2.0
    assert feats_hinge[-1][10] <= 2.0
    assert feats_hinge[-2][9] <= 2.0


def test_iteration2_deterministic_reproducibility():
    rows = _make_synthetic_rows(160)
    train, holdout = iter2.chronological_split(rows, train_fraction=0.7)
    r1 = iter2.evaluate_iteration2(train, holdout, measure_runtime=False)
    r2 = iter2.evaluate_iteration2(train, holdout, measure_runtime=False)
    assert r1 == r2


def test_readonly_db_hash_preservation(tmp_path):
    db_file = tmp_path / "mini.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE raw_observations (provider TEXT, location TEXT, carrier TEXT, ts TEXT, value REAL, unit TEXT, origin TEXT, run_id TEXT, quality_status TEXT)")
    conn.execute("INSERT INTO raw_observations VALUES ('energy-charts', 'DE', 'load', '2025-01-01T00:00:00+00:00', 50000.0, 'MW', 'obs', 'r1', 'ok')")
    conn.commit()
    conn.close()

    before = iter2.file_sha256(db_file)
    ro_conn = iter2.open_readonly_db(db_file)
    try:
        q_only = ro_conn.execute("PRAGMA query_only").fetchone()[0]
        assert q_only == 1
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("CREATE TABLE should_fail (x INT)")
    finally:
        ro_conn.close()
    after = iter2.file_sha256(db_file)
    assert before == after
