"""Fail-first unit tests for BKL-047 offline 3-regime price model and causal rolling anchor."""
from datetime import datetime, timedelta, timezone
import sqlite3
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import WeatherSample  # type: ignore[import-not-found]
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


def _make_synthetic_rows(hours: int = 480) -> list[dict]:
    start = datetime(2025, 1, 6, 0, 0, tzinfo=timezone.utc)  # Monday
    rows = []
    for i in range(hours):
        ts = start + timedelta(hours=i)
        local = ts.astimezone(bkl047.BERLIN)
        is_weekend = local.weekday() >= 5
        wind_n = 7.0 + 4.0 * ((i % 24) / 24.0)
        wind_s = 4.0 + 2.0 * (((i + 6) % 24) / 24.0)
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
        if i % 37 == 0:
            price = -20.0
        elif i % 23 == 0:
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
    rows = _make_synthetic_rows(480)
    train, holdout = bkl047.chronological_split(rows, train_fraction=0.7)
    poisoned_holdout = [dict(r, day_ahead_price=1e9) for r in holdout]

    sel_clean = bkl047.select_candidate_on_inner_split(train, inner_train_fraction=0.7)
    res_clean = bkl047.evaluate_regime_anchor(train, holdout, measure_runtime=False)
    res_poisoned = bkl047.evaluate_regime_anchor(train, poisoned_holdout, measure_runtime=False)

    assert sel_clean["inner_train_end"] < sel_clean["inner_val_start"]
    assert sel_clean["inner_val_end"] < bkl047.utc(holdout[0]["ts"]).isoformat()
    assert res_clean["inner_selection"] == sel_clean
    assert res_poisoned["inner_selection"] == sel_clean


def test_strict_causality_of_rolling_anchor_no_future_or_self_leakage():
    rows = _make_synthetic_rows(480)
    train, eval_rows = bkl047.chronological_split(rows, train_fraction=0.6)
    base_model = bkl047.fit_merit_order(train, "test-base")
    a2_model = bkl047.fit_a2_candidate(train, base_model, window_days=7, anchor_weight=1.0)

    probe_idx = len(train) + 100
    probe_ts = bkl047.utc(rows[probe_idx]["ts"])

    base_anchors = bkl047.compute_causal_rolling_anchors(
        rows,
        raw_preds=a2_model.predict_without_anchor(rows),
        window_days=7,
        lag_hours=24,
    )
    base_preds = a2_model.predict_batch(rows, history_rows=rows)

    # Mutate all realized prices strictly after (probe_ts - 24h), including probe_ts itself and future rows
    mutated = [dict(r) for r in rows]
    cutoff_lag = probe_ts - timedelta(hours=24)
    for idx, r in enumerate(mutated):
        if bkl047.utc(r["ts"]) > cutoff_lag:
            mutated[idx]["day_ahead_price"] = 9999.0

    mutated_anchors = bkl047.compute_causal_rolling_anchors(
        mutated,
        raw_preds=a2_model.predict_without_anchor(mutated),
        window_days=7,
        lag_hours=24,
    )
    mutated_preds = a2_model.predict_batch(mutated, history_rows=mutated)

    for idx in range(probe_idx + 1):
        assert mutated_anchors[idx] == base_anchors[idx]
        assert mutated_preds[idx] == base_preds[idx]

    # Boundary check: mutating at (probe_ts - 24h) IS within [t-7d, t-24h] and MUST affect probe_idx
    boundary_mutated = [dict(r) for r in rows]
    for r in boundary_mutated:
        if bkl047.utc(r["ts"]) == cutoff_lag:
            r["day_ahead_price"] = 9999.0
    boundary_anchors = bkl047.compute_causal_rolling_anchors(
        boundary_mutated,
        raw_preds=a2_model.predict_without_anchor(boundary_mutated),
        window_days=7,
        lag_hours=24,
    )
    assert boundary_anchors[probe_idx] != base_anchors[probe_idx]


def test_weekday_vs_weekend_hour_offset_separation():
    rows = _make_synthetic_rows(480)
    train, _ = bkl047.chronological_split(rows, train_fraction=0.7)
    base_model = bkl047.fit_merit_order(train, "test-base")
    a2_model = bkl047.fit_a2_candidate(train, base_model, window_days=7, anchor_weight=0.75)

    # Synthetic data adds +3.0 ct/kWh on weekday hour 12 and -3.0 ct/kWh on weekend hour 12
    wkday_off = a2_model.weekday_hour_offsets[("weekday", 12)]
    wkend_off = a2_model.weekday_hour_offsets[("weekend", 12)]
    assert wkday_off > 0.5
    assert wkend_off < -1.0
    assert (wkday_off - wkend_off) > 2.5


def test_three_regime_disjoint_isolation_and_conservative_extremes():
    rows = _make_synthetic_rows(480)
    train, test_rows = bkl047.chronological_split(rows, train_fraction=0.7)
    base_model = bkl047.fit_merit_order(train, "test-base")
    a1_model = bkl047.fit_a1_candidate(
        train,
        base_model,
        low_q=0.15,
        high_q=0.85,
        alpha_normal=100.0,
        alpha_extreme=100.0,
    )

    assert a1_model.low_cutoff < a1_model.high_cutoff

    # Build a 24h window where the last row is forced into low_surplus vs normal,
    # and perturb prior-hour wind/spread without changing the last row's residual load.
    extreme_row = dict(test_rows[-1], solar=40000.0, wind_onshore=25000.0)
    normal_row = dict(test_rows[-1], solar=0.0, wind_onshore=5000.0)

    hist_a = [dict(r) for r in test_rows[-24:-1]]
    hist_b = [dict(r, wind_onshore=0.0, weather=_make_weather(r["ts"], 20.0, 1.0)) for r in test_rows[-24:-1]]

    # In extreme regime, changing prior 23h history must NOT affect prediction at last row
    pred_ext_a = a1_model.predict_batch(hist_a + [extreme_row])[-1]
    pred_ext_b = a1_model.predict_batch(hist_b + [extreme_row])[-1]
    assert pred_ext_a == pred_ext_b

    # In normal regime, changing prior 23h residual history changes spread/ramp features -> different prediction
    pred_norm_a = a1_model.predict_batch(hist_a + [normal_row])[-1]
    pred_norm_b = a1_model.predict_batch(hist_b + [normal_row])[-1]
    assert pred_norm_a != pred_norm_b


def test_deterministic_evaluation_and_readonly_db_sha256_preserved(tmp_path):
    rows = _make_synthetic_rows(480)
    train, holdout = bkl047.chronological_split(rows, train_fraction=0.7)

    res1 = bkl047.evaluate_regime_anchor(train, holdout, measure_runtime=False)
    res2 = bkl047.evaluate_regime_anchor(train, holdout, measure_runtime=False)
    assert res1 == res2

    db_file = tmp_path / "readonly.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.execute("INSERT INTO t VALUES (1)")
    conn.commit()
    conn.close()

    before = bkl047.file_sha256(db_file)
    ro_conn = bkl047.open_readonly_db(db_file)
    try:
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("INSERT INTO t VALUES (2)")
    finally:
        ro_conn.close()
    after = bkl047.file_sha256(db_file)
    assert before == after
