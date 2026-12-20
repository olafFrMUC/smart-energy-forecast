"""BKL-057 offline root-cause diagnosis of November solar underestimation/phase bias.

Read-only diagnostic script on src/backend/var/history-2024-2026.db (`mode=ro`,
`PRAGMA query_only=ON`, SHA256 verified before and after).
Evaluates H1 (double seasonal damping + monthly_weights), H2 (Open-Meteo
preceding-hour timestamp alignment), and H3 (cloud_cover / 150 double damping
and regional weights) on chronological train/holdout splits and November subsets.
"""
from __future__ import annotations

from argparse import ArgumentParser
from bisect import bisect_left
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.calibration import DEFAULT_CAPACITY_MW, REGION_COORDINATES  # type: ignore[import-not-found]
from app.domain import WeatherSample, utc  # type: ignore[import-not-found]

DEFAULT_DB_PATH = PROJECT_ROOT / "src" / "backend" / "var" / "history-2024-2026.db"
EXPECTED_DB_SHA256 = "a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96"

UNIFORM_REGION_WEIGHTS: dict[str, float] = {
    loc: 0.2 for loc in REGION_COORDINATES if loc != "offshore"
}
PROD_REGION_WEIGHTS: dict[str, float] = {
    loc: weight for loc, (_, _, weight) in REGION_COORDINATES.items() if loc != "offshore"
}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def seasonal_daylight_factor(ts: datetime) -> float:
    hour_of_year = (ts.timetuple().tm_yday - 1) * 24 + ts.hour
    return 0.75 + 0.25 * math.sin(2 * math.pi * (hour_of_year - 800) / 8760)


def _group_weather(weather: list[WeatherSample]) -> dict[str, tuple[list[datetime], list[WeatherSample]]]:
    grouped: dict[str, list[WeatherSample]] = {loc: [] for loc in PROD_REGION_WEIGHTS}
    for row in weather:
        if row.location_id in grouped:
            grouped[row.location_id].append(row)
    result: dict[str, tuple[list[datetime], list[WeatherSample]]] = {}
    for loc, rows in grouped.items():
        if not rows:
            raise ValueError(f"Missing weather rows for region {loc}")
        rows.sort(key=lambda r: r.ts)
        result[loc] = ([r.ts for r in rows], rows)
    return result


def _sample_at(
    timestamps: list[datetime],
    rows: list[WeatherSample],
    target_ts: datetime,
    align_mode: str,
) -> tuple[float, float]:
    """Return (radiation_wm2, cloud_cover_pct) at target_ts under the requested alignment."""
    if align_mode == "nearest":
        pos = bisect_left(timestamps, target_ts)
        candidates = [rows[idx] for idx in (pos - 1, pos) if 0 <= idx < len(rows)]
        chosen = min(candidates, key=lambda r: abs((r.ts - target_ts).total_seconds()))
        return float(chosen.radiation_wm2), float(chosen.cloud_cover_pct)

    if align_mode == "linear_unshifted":
        eval_ts = target_ts
    elif align_mode == "shift_plus_30m":
        # Open-Meteo radiation at t_om is preceding-hour mean [t_om - 1h, t_om],
        # whose midpoint is t_om - 30m. Evaluating at target_ts + 30m aligns midpoints.
        eval_ts = target_ts + timedelta(minutes=30)
    elif align_mode == "shift_plus_60m":
        eval_ts = target_ts + timedelta(minutes=60)
    else:
        raise ValueError(f"Unknown align_mode: {align_mode}")

    pos = bisect_left(timestamps, eval_ts)
    if pos <= 0:
        r0 = rows[0]
        return float(r0.radiation_wm2), float(r0.cloud_cover_pct)
    if pos >= len(rows):
        rl = rows[-1]
        return float(rl.radiation_wm2), float(rl.cloud_cover_pct)
    left = rows[pos - 1]
    right = rows[pos]
    span = (right.ts - left.ts).total_seconds()
    if span <= 0:
        return float(left.radiation_wm2), float(left.cloud_cover_pct)
    alpha = (eval_ts - left.ts).total_seconds() / span
    rad = float(left.radiation_wm2) + alpha * (float(right.radiation_wm2) - float(left.radiation_wm2))
    cloud = float(left.cloud_cover_pct) + alpha * (float(right.cloud_cover_pct) - float(left.cloud_cover_pct))
    return rad, cloud


def compute_solar_raw(
    weather: list[WeatherSample] | dict[str, tuple[list[datetime], list[WeatherSample]]],
    ts: datetime,
    *,
    use_seasonal_daylight: bool = True,
    cloud_mode: str = "150",
    align_mode: str = "nearest",
    region_weights: dict[str, float] | None = None,
) -> float:
    grouped = _group_weather(weather) if isinstance(weather, list) else weather
    weights = PROD_REGION_WEIGHTS if region_weights is None else region_weights
    s_factor = seasonal_daylight_factor(ts) if use_seasonal_daylight else 1.0
    total = 0.0
    for loc, weight in weights.items():
        timestamps, rows = grouped[loc]
        rad, cloud = _sample_at(timestamps, rows, ts, align_mode)
        rad = max(0.0, rad)
        if cloud_mode == "150":
            c_factor = max(0.0, 1.0 - cloud / 150.0)
        elif cloud_mode == "300":
            c_factor = max(0.0, 1.0 - cloud / 300.0)
        elif cloud_mode == "none":
            c_factor = 1.0
        else:
            raise ValueError(f"Unknown cloud_mode: {cloud_mode}")
        total += weight * rad * c_factor * s_factor
    return total


def chronological_split(rows: list[dict], train_fraction: float = 0.7) -> tuple[list[dict], list[dict]]:
    if not rows:
        raise ValueError("rows must not be empty")
    if not (0.0 < train_fraction < 1.0):
        raise ValueError("train_fraction must be strictly between 0 and 1")
    ordered = sorted(rows, key=lambda r: r["ts"])
    split = max(1, int(len(ordered) * train_fraction))
    if split >= len(ordered):
        raise ValueError("Holdout would be empty")
    train, holdout = ordered[:split], ordered[split:]
    if train[-1]["ts"] >= holdout[0]["ts"]:
        raise ValueError("Chronological holdout must be strictly later than training")
    return train, holdout


def load_solar_dataset_ro(db_path: Path) -> tuple[list[dict], dict[str, tuple[list[datetime], list[WeatherSample]]]]:
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        conn.execute("PRAGMA query_only=ON")
        raw_om = conn.execute(
            """
            SELECT location, carrier, ts, value
            FROM raw_observations
            WHERE provider='open-meteo'
              AND carrier IN ('radiation', 'cloud_cover')
            ORDER BY ts
            """
        ).fetchall()
        raw_solar = conn.execute(
            """
            SELECT ts, value
            FROM raw_observations
            WHERE provider='energy-charts'
              AND carrier='solar'
            ORDER BY ts
            """
        ).fetchall()
    finally:
        conn.close()

    om_grid: dict[tuple[str, str], dict[str, float]] = {}
    for loc, carrier, ts_str, value in raw_om:
        if loc in PROD_REGION_WEIGHTS:
            om_grid.setdefault((loc, ts_str), {})[carrier] = float(value)

    grouped_list: dict[str, list[WeatherSample]] = {loc: [] for loc in PROD_REGION_WEIGHTS}
    for (loc, ts_str), vals in om_grid.items():
        if "radiation" in vals and "cloud_cover" in vals:
            grouped_list[loc].append(
                WeatherSample(
                    location_id=loc,
                    ts=utc(ts_str),
                    radiation_wm2=vals["radiation"],
                    wind_100m_ms=0.0,
                    temperature_2m_c=0.0,
                    cloud_cover_pct=vals["cloud_cover"],
                )
            )

    grouped_weather: dict[str, tuple[list[datetime], list[WeatherSample]]] = {}
    for loc, rows in grouped_list.items():
        rows.sort(key=lambda r: r.ts)
        grouped_weather[loc] = ([r.ts for r in rows], rows)

    all_ts = [ts for ts_list, _ in grouped_weather.values() for ts in ts_list]
    min_om_ts = min(all_ts)
    max_om_ts = max(all_ts)

    solar_rows: list[dict] = []
    for ts_str, val in raw_solar:
        ts_dt = utc(ts_str)
        if min_om_ts <= ts_dt <= max_om_ts:
            solar_rows.append({"ts": ts_dt, "solar": max(0.0, float(val))})
    solar_rows.sort(key=lambda r: r["ts"])
    return solar_rows, grouped_weather


def fit_solar_calibration(
    train_rows: list[dict],
    grouped_weather: dict[str, tuple[list[datetime], list[WeatherSample]]],
    *,
    use_seasonal_daylight: bool,
    cloud_mode: str,
    align_mode: str,
    region_weights: dict[str, float] | None = None,
    fit_monthly: bool = True,
) -> tuple[float, tuple[float, ...]]:
    """Mirror `fit_candidate` in calibration.py for solar only, with configurable factors."""
    cap_factor = DEFAULT_CAPACITY_MW["solar"] / 1000.0
    ratios: list[float] = []
    raw_cache: list[tuple[datetime, float, float]] = []
    for row in train_rows:
        ts = row["ts"]
        obs = float(row["solar"])
        raw_val = compute_solar_raw(
            grouped_weather,
            ts,
            use_seasonal_daylight=use_seasonal_daylight,
            cloud_mode=cloud_mode,
            align_mode=align_mode,
            region_weights=region_weights,
        )
        base_pred_unit = cap_factor * raw_val
        raw_cache.append((ts, base_pred_unit, obs))
        if base_pred_unit > 1e-9:
            ratios.append(obs / base_pred_unit)

    scale = 1.0
    if ratios:
        ratios.sort()
        scale = max(0.0, ratios[len(ratios) // 2])

    monthly = []
    for month in range(1, 13):
        if not fit_monthly:
            monthly.append(1.0)
            continue
        m_ratios = [
            obs / (base_unit * scale)
            for ts, base_unit, obs in raw_cache
            if ts.month == month and base_unit > 1e-9 and scale > 0.0
        ]
        if m_ratios:
            m_ratios.sort()
            monthly.append(max(0.0, min(3.0, m_ratios[len(m_ratios) // 2])))
        else:
            monthly.append(1.0)
    return scale, tuple(monthly)


def evaluate_variant(
    rows: list[dict],
    grouped_weather: dict[str, tuple[list[datetime], list[WeatherSample]]],
    *,
    scale: float,
    monthly_weights: tuple[float, ...],
    use_seasonal_daylight: bool,
    cloud_mode: str,
    align_mode: str,
    region_weights: dict[str, float] | None = None,
) -> dict:
    cap = DEFAULT_CAPACITY_MW["solar"]
    cap_factor = cap / 1000.0
    errors_all: list[float] = []
    abs_all: list[float] = []
    errors_day: list[float] = []
    abs_day: list[float] = []
    by_hour: dict[int, list[float]] = {9: [], 12: [], 15: []}

    for row in rows:
        ts = row["ts"]
        obs = float(row["solar"])
        raw_val = compute_solar_raw(
            grouped_weather,
            ts,
            use_seasonal_daylight=use_seasonal_daylight,
            cloud_mode=cloud_mode,
            align_mode=align_mode,
            region_weights=region_weights,
        )
        pred = min(cap, max(0.0, cap_factor * scale * monthly_weights[ts.month - 1] * raw_val))
        err = pred - obs
        errors_all.append(err)
        abs_all.append(abs(err))
        if 7 <= ts.hour <= 16:
            errors_day.append(err)
            abs_day.append(abs(err))
        if ts.minute == 0 and ts.hour in by_hour:
            by_hour[ts.hour].append(err)

    def _stats(errs: list[float], abss: list[float]) -> dict:
        n = len(errs)
        return {
            "n": n,
            "mae_mw": round(sum(abss) / n, 2) if n else 0.0,
            "bias_mw": round(sum(errs) / n, 2) if n else 0.0,
        }

    hour_stats = {}
    for h, errs in by_hour.items():
        n = len(errs)
        hour_stats[f"{h:02d}:00Z"] = {
            "n": n,
            "mae_mw": round(sum(abs(e) for e in errs) / n, 2) if n else 0.0,
            "bias_mw": round(sum(errs) / n, 2) if n else 0.0,
        }

    return {
        "all": _stats(errors_all, abs_all),
        "daytime_07_16z": _stats(errors_day, abs_day),
        "hours": hour_stats,
    }


def run_diagnosis(db_path: Path = DEFAULT_DB_PATH, expected_sha256: str | None = EXPECTED_DB_SHA256) -> dict:
    sha_before = file_sha256(db_path)
    if expected_sha256 is not None and sha_before != expected_sha256:
        raise ValueError(f"DB SHA256 mismatch before run: {sha_before} != {expected_sha256}")

    rows, grouped_weather = load_solar_dataset_ro(db_path)
    train, holdout = chronological_split(rows, train_fraction=0.7)
    nov_holdout = [r for r in holdout if r["ts"].month == 11]
    nov_train = [r for r in train if r["ts"].month == 11]

    configs = [
        ("baseline_default", False, True, "150", "nearest", PROD_REGION_WEIGHTS),
        ("baseline_fitted_prod", True, True, "150", "nearest", PROD_REGION_WEIGHTS),
        ("h1_no_seasonal_default", False, False, "150", "nearest", PROD_REGION_WEIGHTS),
        ("h1_no_seasonal_fitted", True, False, "150", "nearest", PROD_REGION_WEIGHTS),
        ("h2_linear_unshifted_default", False, True, "150", "linear_unshifted", PROD_REGION_WEIGHTS),
        ("h2_shift30m_default", False, True, "150", "shift_plus_30m", PROD_REGION_WEIGHTS),
        ("h2_shift30m_fitted", True, True, "150", "shift_plus_30m", PROD_REGION_WEIGHTS),
        ("h3_no_cloud_default", False, True, "none", "nearest", PROD_REGION_WEIGHTS),
        ("h3_no_cloud_fitted", True, True, "none", "nearest", PROD_REGION_WEIGHTS),
        ("h3_uniform_weights_fitted", True, True, "150", "nearest", UNIFORM_REGION_WEIGHTS),
        ("no_seasonal_no_cloud_default", False, False, "none", "nearest", PROD_REGION_WEIGHTS),
        ("no_seasonal_no_cloud_fitted", True, False, "none", "nearest", PROD_REGION_WEIGHTS),
        ("no_seasonal_no_cloud_shift", False, False, "none", "shift_plus_30m", PROD_REGION_WEIGHTS),
        ("no_seasonal_no_cloud_shift_fitted", True, False, "none", "shift_plus_30m", PROD_REGION_WEIGHTS),
    ]

    variants: dict[str, dict] = {}
    for name, do_fit, use_seas, cloud_mode, align_mode, weights in configs:
        if do_fit:
            scale, monthly = fit_solar_calibration(
                train,
                grouped_weather,
                use_seasonal_daylight=use_seas,
                cloud_mode=cloud_mode,
                align_mode=align_mode,
                region_weights=weights,
            )
        else:
            scale, monthly = 1.0, (1.0,) * 12

        variants[name] = {
            "fitted": do_fit,
            "scale": round(scale, 6),
            "nov_monthly_weight": round(monthly[10], 6),
            "nov_holdout": evaluate_variant(
                nov_holdout,
                grouped_weather,
                scale=scale,
                monthly_weights=monthly,
                use_seasonal_daylight=use_seas,
                cloud_mode=cloud_mode,
                align_mode=align_mode,
                region_weights=weights,
            )
            if nov_holdout
            else None,
            "full_holdout": evaluate_variant(
                holdout,
                grouped_weather,
                scale=scale,
                monthly_weights=monthly,
                use_seasonal_daylight=use_seas,
                cloud_mode=cloud_mode,
                align_mode=align_mode,
                region_weights=weights,
            ),
        }

    sha_after = file_sha256(db_path)
    if sha_after != sha_before:
        raise RuntimeError(f"DB SHA256 changed during read-only run: {sha_before} -> {sha_after}")

    return {
        "db_path": str(db_path),
        "db_sha256_before": sha_before,
        "db_sha256_after": sha_after,
        "total_rows": len(rows),
        "train_rows": len(train),
        "holdout_rows": len(holdout),
        "train_range": [train[0]["ts"].isoformat(), train[-1]["ts"].isoformat()],
        "holdout_range": [holdout[0]["ts"].isoformat(), holdout[-1]["ts"].isoformat()],
        "nov_train_rows": len(nov_train),
        "nov_holdout_rows": len(nov_holdout),
        "variants": variants,
    }


def main() -> None:
    parser = ArgumentParser(description="BKL-057 offline November solar diagnosis (read-only)")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()
    expected = EXPECTED_DB_SHA256 if args.db.resolve() == DEFAULT_DB_PATH.resolve() else None
    result = run_diagnosis(db_path=args.db, expected_sha256=expected)
    text = json.dumps(result, indent=2)
    if args.json_out is not None:
        args.json_out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
