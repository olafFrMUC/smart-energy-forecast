"""Fail-first unit tests for BKL-043 offline price & CO2 proxy ablation."""
from datetime import datetime, timedelta, timezone
import sqlite3
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.co2 import DEFAULT_FACTORS, MixCO2Model  # type: ignore[import-not-found]
from app.domain import WeatherSample  # type: ignore[import-not-found]
import offline_price_co2_ablation as ablation  # type: ignore[import-not-found]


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


def _make_synthetic_rows(hours: int = 120) -> list[dict]:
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
        lignite = max(2000.0, min(11000.0, 6000.0 + 0.1 * res))
        coal = max(500.0, min(6000.0, 1500.0 + 0.08 * max(0.0, res - 15000.0)))
        gas = max(800.0, 1000.0 + 0.25 * max(0.0, res - 20000.0))
        price = 40.0 + 0.002 * res - 0.5 * (wind_n - wind_s)
        rows.append({
            "ts": ts,
            "load": load,
            "wind_onshore": wind_on,
            "wind_offshore": wind_off,
            "solar": solar,
            "biomass": biomass,
            "hydro": hydro,
            "lignite": lignite,
            "coal": coal,
            "gas": gas,
            "import": 2000.0,
            "export": 1000.0,
            "day_ahead_price": price,
            "weather": _make_weather(ts, wind_n, wind_s),
        })
    return rows


def test_chronological_split_non_overlap():
    rows = _make_synthetic_rows(100)
    train, holdout = ablation.chronological_split(rows, train_fraction=0.7)
    assert len(train) == 70
    assert len(holdout) == 30
    assert train[-1]["ts"] < holdout[0]["ts"]
    with pytest.raises(ValueError):
        ablation.chronological_split(rows[:1], train_fraction=0.7)


def test_no_future_leakage_in_price_features():
    rows = _make_synthetic_rows(72)
    probe_idx = 40
    probe_ts = rows[probe_idx]["ts"]

    base_features = ablation.build_causal_price_features(rows)

    mutated = [dict(r) for r in rows]
    for idx in range(probe_idx + 1, len(mutated)):
        mutated[idx]["load"] = 99999.0
        mutated[idx]["day_ahead_price"] = 999.0
        mutated[idx]["wind_onshore"] = 0.0
        mutated[idx]["solar"] = 0.0
        mutated[idx]["weather"] = _make_weather(mutated[idx]["ts"], wind_north=25.0, wind_south=1.0)

    mutated_features = ablation.build_causal_price_features(mutated)
    for idx in range(probe_idx + 1):
        assert mutated[idx]["ts"] <= probe_ts
        assert mutated_features[idx] == base_features[idx], f"Future leakage detected at index {idx}"


def test_lignite_inclusion_vs_baseline_omission():
    row = {
        "load": 50000.0,
        "wind_onshore": 10000.0,
        "wind_offshore": 2000.0,
        "solar": 5000.0,
        "biomass": 4000.0,
        "hydro": 2000.0,
        "nuclear": 0.0,
        "coal": 2000.0,
        "gas": 3000.0,
        "lignite": 10000.0,
        "import": 0.0,
        "export": 0.0,
    }
    baseline_obs = MixCO2Model().intensity(row)["value"]
    without_lignite = ablation.observed_proxy_co2(row, include_lignite=False)
    with_lignite = ablation.observed_proxy_co2(row, include_lignite=True)

    assert without_lignite == pytest.approx(baseline_obs, abs=1e-9)
    expected_delta = 10000.0 * DEFAULT_FACTORS["lignite"] / 50000.0
    assert with_lignite - without_lignite == pytest.approx(expected_delta, abs=1e-9)


def test_residual_tier_mix_calibration_and_reproducibility():
    rows = _make_synthetic_rows(120)
    train, holdout = ablation.chronological_split(rows, train_fraction=0.7)

    res1 = ablation.evaluate_co2_ablation(train, holdout)
    res2 = ablation.evaluate_co2_ablation(train, holdout)
    assert res1 == res2
    assert res1["tier_mix"]["tiers"]
    for tier in res1["tier_mix"]["tiers"]:
        share_sum = tier["lignite_share"] + tier["coal_share"] + tier["gas_share"]
        assert share_sum == pytest.approx(1.0, abs=1e-9)


def test_price_ablation_deterministic_reproducibility():
    rows = _make_synthetic_rows(120)
    train, holdout = ablation.chronological_split(rows, train_fraction=0.7)
    r1 = ablation.evaluate_price_ablation(train, holdout, measure_runtime=False)
    r2 = ablation.evaluate_price_ablation(train, holdout, measure_runtime=False)
    assert r1 == r2


def test_readonly_db_hash_preservation(tmp_path):
    db_file = tmp_path / "mini.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE raw_observations (provider TEXT, location TEXT, carrier TEXT, ts TEXT, value REAL, unit TEXT, origin TEXT, run_id TEXT, quality_status TEXT)")
    conn.execute("INSERT INTO raw_observations VALUES ('energy-charts', 'DE', 'load', '2025-01-01T00:00:00+00:00', 50000.0, 'MW', 'obs', 'r1', 'ok')")
    conn.commit()
    conn.close()

    before = ablation.file_sha256(db_file)
    ro_conn = ablation.open_readonly_db(db_file)
    try:
        q_only = ro_conn.execute("PRAGMA query_only").fetchone()[0]
        assert q_only == 1
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("CREATE TABLE should_fail (x INT)")
    finally:
        ro_conn.close()
    after = ablation.file_sha256(db_file)
    assert before == after
