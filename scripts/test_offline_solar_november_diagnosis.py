"""Fail-first unit tests for BKL-057 offline November solar underestimation diagnosis."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import math
from pathlib import Path
import sqlite3
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.calibration import REGION_COORDINATES  # type: ignore[import-not-found]
from app.domain import WeatherSample  # type: ignore[import-not-found]
import offline_solar_november_diagnosis as bkl057  # type: ignore[import-not-found]


def _make_hourly_weather(
    ts: datetime,
    radiation_by_loc: dict[str, float] | float,
    cloud_pct: float = 75.0,
) -> list[WeatherSample]:
    samples = []
    for loc in REGION_COORDINATES:
        rad = radiation_by_loc[loc] if isinstance(radiation_by_loc, dict) else float(radiation_by_loc)
        samples.append(
            WeatherSample(
                location_id=loc,
                ts=ts,
                radiation_wm2=rad,
                wind_100m_ms=5.0,
                temperature_2m_c=6.0,
                cloud_cover_pct=cloud_pct,
            )
        )
    return samples


def _true_nov_solar_mw(ts: datetime) -> float:
    """Synthetic clear-bell daytime curve in UTC (sunrise ~06:30, peak ~11:30, sunset ~15:30)."""
    hour = ts.hour + ts.minute / 60.0
    if hour <= 6.5 or hour >= 15.5:
        return 0.0
    phase = math.pi * (hour - 6.5) / 9.0
    return 18000.0 * math.sin(phase)


def _preceding_hour_mean_wm2(ts: datetime, scale_mw_per_wm2: float = 45.0) -> float:
    """Open-Meteo shortwave_radiation at `ts` is mean over [ts - 1h, ts]."""
    sub = [0.125, 0.375, 0.625, 0.875]
    vals = [_true_nov_solar_mw(ts - timedelta(hours=1 - f)) / scale_mw_per_wm2 for f in sub]
    return sum(vals) / len(vals)


def test_h1_seasonal_daylight_damping_and_monthly_weights():
    ts = datetime(2025, 11, 18, 12, 0, tzinfo=timezone.utc)
    weather = _make_hourly_weather(ts, 200.0, cloud_pct=0.0)
    raw_prod = bkl057.compute_solar_raw(
        weather,
        ts,
        use_seasonal_daylight=True,
        cloud_mode="150",
        align_mode="nearest",
    )
    raw_no_seasonal = bkl057.compute_solar_raw(
        weather,
        ts,
        use_seasonal_daylight=False,
        cloud_mode="150",
        align_mode="nearest",
    )
    # In mid-November, seasonal_daylight is ~0.508, so removing it nearly doubles raw solar.
    assert raw_no_seasonal > raw_prod * 1.8
    assert pytest.approx(raw_prod / raw_no_seasonal, rel=0.02) == bkl057.seasonal_daylight_factor(ts)


def test_h2_hourly_timestamp_alignment_preceding_hour_shift():
    # Build hourly Open-Meteo samples on 2025-11-18 where radiation_wm2 is preceding-hour mean [t-1h, t].
    day = datetime(2025, 11, 18, 0, 0, tzinfo=timezone.utc)
    hourly_weather: list[WeatherSample] = []
    for h in range(24):
        ts_h = day + timedelta(hours=h)
        rad = _preceding_hour_mean_wm2(ts_h)
        hourly_weather.extend(_make_hourly_weather(ts_h, rad, cloud_pct=0.0))

    # At 09:00 UTC (rising sun), preceding-hour mean [08:00..09:00] < instantaneous 09:00.
    # At 15:00 UTC (setting sun), preceding-hour mean [14:00..15:00] > instantaneous 15:00 (~3,121 MW vs ~1,564 MW).
    ts_09 = day + timedelta(hours=9)
    ts_15 = day + timedelta(hours=15)

    nearest_09 = bkl057.compute_solar_raw(
        hourly_weather, ts_09, use_seasonal_daylight=False, cloud_mode="none", align_mode="nearest"
    )
    shifted_09 = bkl057.compute_solar_raw(
        hourly_weather, ts_09, use_seasonal_daylight=False, cloud_mode="none", align_mode="shift_plus_30m"
    )
    nearest_15 = bkl057.compute_solar_raw(
        hourly_weather, ts_15, use_seasonal_daylight=False, cloud_mode="none", align_mode="nearest"
    )
    shifted_15 = bkl057.compute_solar_raw(
        hourly_weather, ts_15, use_seasonal_daylight=False, cloud_mode="none", align_mode="shift_plus_30m"
    )

    # Shifting backward-mean timestamps by -30m (i.e. sample at t represents t-30m, so evaluate at t+30m)
    # increases 09:00 UTC and decreases 15:00 UTC, matching the observed morning under- and 15:00 over-prediction.
    assert shifted_09 > nearest_09
    assert shifted_15 < nearest_15


def test_h3_cloud_cover_double_damping_and_regional_weights():
    ts = datetime(2025, 11, 18, 12, 0, tzinfo=timezone.utc)
    weather = _make_hourly_weather(ts, 180.0, cloud_pct=75.0)

    raw_cloud_150 = bkl057.compute_solar_raw(
        weather, ts, use_seasonal_daylight=False, cloud_mode="150", align_mode="nearest"
    )
    raw_cloud_none = bkl057.compute_solar_raw(
        weather, ts, use_seasonal_daylight=False, cloud_mode="none", align_mode="nearest"
    )
    assert pytest.approx(raw_cloud_150, rel=1e-6) == raw_cloud_none * (1.0 - 75.0 / 150.0)
    assert raw_cloud_none == pytest.approx(180.0, rel=1e-6)


def test_chronological_split_and_november_holdout_isolation():
    base = datetime(2024, 11, 1, 0, 0, tzinfo=timezone.utc)
    rows = [
        {"ts": base + timedelta(hours=i), "solar": 1000.0 + i, "weather": []}
        for i in range(100)
    ]
    train, holdout = bkl057.chronological_split(rows, train_fraction=0.7)
    assert len(train) == 70
    assert len(holdout) == 30
    assert train[-1]["ts"] < holdout[0]["ts"]

    with pytest.raises(ValueError):
        bkl057.chronological_split(rows, train_fraction=1.0)


def test_ro_db_sha256_preserved_and_deterministic(tmp_path: Path):
    db_path = tmp_path / "synthetic_history.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE raw_observations (
            provider TEXT, location TEXT, carrier TEXT, ts TEXT, value REAL,
            unit TEXT, origin TEXT, run_id TEXT, quality_status TEXT
        )
        """
    )
    start = datetime(2024, 11, 1, 0, 0, tzinfo=timezone.utc)
    inserts = []
    # 60 days so both train and holdout have rows, including November.
    for h in range(60 * 24):
        ts = start + timedelta(hours=h)
        ts_str = ts.isoformat()
        solar_val = _true_nov_solar_mw(ts)
        inserts.append(("energy-charts", "DE", "solar", ts_str, solar_val, "MW", "source_copy", "r1", "ok"))
        rad = _preceding_hour_mean_wm2(ts)
        for loc in REGION_COORDINATES:
            inserts.append(("open-meteo", loc, "radiation", ts_str, rad, "W/m2", "source_copy", "r2", "ok"))
            inserts.append(("open-meteo", loc, "cloud_cover", ts_str, 70.0, "percent", "source_copy", "r2", "ok"))
            inserts.append(("open-meteo", loc, "weather", ts_str, 5.0, "m/s", "source_copy", "r2", "ok"))
            inserts.append(("open-meteo", loc, "temperature_2m", ts_str, 6.0, "Celsius", "source_copy", "r2", "ok"))
    conn.executemany("INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", inserts)
    conn.commit()
    conn.close()

    sha_before = hashlib.sha256(db_path.read_bytes()).hexdigest()
    res1 = bkl057.run_diagnosis(db_path=db_path, expected_sha256=sha_before)
    res2 = bkl057.run_diagnosis(db_path=db_path, expected_sha256=sha_before)
    sha_after = hashlib.sha256(db_path.read_bytes()).hexdigest()

    assert sha_before == sha_after
    assert res1 == res2
    assert res1["db_sha256_before"] == sha_before
    assert res1["db_sha256_after"] == sha_after
    assert "variants" in res1
    assert "baseline_default" in res1["variants"]
    assert "no_seasonal_no_cloud_shift" in res1["variants"]
