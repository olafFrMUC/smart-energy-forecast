"""BKL-043 offline latest-revised ablation for price structure features and CO2 residual mix.

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof and NOT a measured-CO2 proof.
"""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
import sqlite3
import statistics
import sys
import time
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.co2 import DEFAULT_FACTORS, REQUIRED as CO2_REQUIRED  # type: ignore[import-not-found]
from app.domain import WeatherSample, utc  # type: ignore[import-not-found]
from app.load_price import fit_merit_order, quantile  # type: ignore[import-not-found]
from app.merit_order import DEFAULT_STACK, dispatch, linear_regression  # type: ignore[import-not-found]

EXPECTED_DB_SHA256 = "a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96"
DEFAULT_DB_PATH = PROJECT_ROOT / "src" / "backend" / "var" / "history-2024-2026.db"
BERLIN = ZoneInfo("Europe/Berlin")

NORTH_REGIONS = ("de_coast", "de_inland_north", "offshore")
SOUTH_REGIONS = ("de_south",)
ALL_REGIONS = ("de_coast", "de_inland_north", "de_east", "de_west", "de_south", "offshore")


def file_sha256(path: Path) -> str:
    digest = sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_readonly_db(db_path: Path) -> sqlite3.Connection:
    resolved = Path(db_path).resolve()
    conn = sqlite3.connect(f"file:{resolved}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only=ON")
    return conn


def chronological_split(rows: list[dict], train_fraction: float = 0.7) -> tuple[list[dict], list[dict]]:
    if len(rows) < 2:
        raise ValueError("Need at least 2 rows for chronological split")
    ordered = sorted(rows, key=lambda r: utc(r["ts"]))
    split = max(1, min(len(ordered) - 1, int(len(ordered) * train_fraction)))
    train, holdout = ordered[:split], ordered[split:]
    if not train or not holdout or utc(train[-1]["ts"]) >= utc(holdout[0]["ts"]):
        raise ValueError("Chronological split violation: holdout must strictly follow train")
    return train, holdout


def load_joined_data(db_path: Path) -> tuple[list[dict], list[dict]]:
    """Load joined price rows and joined public_power CO2 rows from read-only DB."""
    conn = open_readonly_db(db_path)
    try:
        # 1. Load open-meteo hourly weather by (ts_iso, location)
        weather_by_ts: dict[datetime, dict[str, dict[str, float]]] = {}
        for loc, carrier, ts_str, value in conn.execute(
            "SELECT location, carrier, ts, value FROM raw_observations WHERE provider='open-meteo'"
        ):
            ts = utc(datetime.fromisoformat(ts_str))
            by_loc = weather_by_ts.setdefault(ts, {})
            fields = by_loc.setdefault(loc, {})
            fields[carrier] = float(value)

        weather_samples_by_ts: dict[datetime, list[WeatherSample]] = {}
        for ts, by_loc in weather_by_ts.items():
            if not all(loc in by_loc for loc in ALL_REGIONS):
                continue
            samples = []
            for loc in ALL_REGIONS:
                f = by_loc[loc]
                samples.append(
                    WeatherSample(
                        ts=ts,
                        location_id=loc,
                        wind_100m_ms=f.get("weather", 0.0),
                        radiation_wm2=f.get("radiation", 0.0),
                        temperature_2m_c=f.get("temperature_2m", 0.0),
                        cloud_cover_pct=f.get("cloud_cover", 0.0),
                    )
                )
            weather_samples_by_ts[ts] = samples

        # 2. Load energy-charts DE series pivoted by ts
        ec_by_ts: dict[datetime, dict[str, float]] = {}
        for carrier, ts_str, value in conn.execute(
            "SELECT carrier, ts, value FROM raw_observations WHERE provider='energy-charts' AND location='DE'"
        ):
            ts = utc(datetime.fromisoformat(ts_str))
            ec_by_ts.setdefault(ts, {})[carrier] = float(value)

        required_power = ("load", "wind_onshore", "wind_offshore", "solar", "biomass", "hydro")
        required_fossil = ("lignite", "coal", "gas", "import", "export")

        power_rows: list[dict] = []
        price_rows: list[dict] = []

        for ts in sorted(ec_by_ts):
            d = ec_by_ts[ts]
            if not all(k in d for k in required_power):
                continue
            row = {
                "ts": ts,
                "load": d["load"],
                "wind_onshore": d["wind_onshore"],
                "wind_offshore": d["wind_offshore"],
                "solar": d["solar"],
                "biomass": d["biomass"],
                "hydro": d["hydro"],
                "nuclear": d.get("nuclear", 0.0),
            }
            if all(k in d for k in required_fossil):
                for k in required_fossil:
                    row[k] = d[k]
                power_rows.append(row)

            if "day_ahead_price" in d:
                hour_ts = ts.replace(minute=0, second=0, microsecond=0)
                weather = weather_samples_by_ts.get(hour_ts)
                if weather is not None:
                    p_row = dict(row)
                    p_row["day_ahead_price"] = d["day_ahead_price"]
                    p_row["weather"] = weather
                    price_rows.append(p_row)

        return price_rows, power_rows
    finally:
        conn.close()


def _north_south_wind(weather: list[WeatherSample]) -> tuple[float, float]:
    by_loc = {w.location_id: max(0.0, float(w.wind_100m_ms)) ** 3 for w in weather}
    north = sum(by_loc.get(loc, 0.0) for loc in NORTH_REGIONS) / len(NORTH_REGIONS)
    south = sum(by_loc.get(loc, 0.0) for loc in SOUTH_REGIONS) / len(SOUTH_REGIONS)
    return north, south


def build_causal_price_features(
    rows: list[dict],
    load_predictor=None,
    mean_biomass: float = 0.0,
    mean_hydro: float = 0.0,
) -> list[list[float]]:
    """Build strictly causal price features using ONLY indices <= i (no future target leakage)."""
    ordered = sorted(rows, key=lambda r: utc(r["ts"]))
    timestamps = [utc(r["ts"]) for r in ordered]

    residuals: list[float] = []
    for r, ts in zip(ordered, timestamps):
        if load_predictor is not None:
            load_val = float(load_predictor(ts))
            bio = mean_biomass
            hyd = mean_hydro
        else:
            load_val = float(r["load"])
            bio = float(r.get("biomass", 0.0))
            hyd = float(r.get("hydro", 0.0))
        res = load_val - float(r["wind_onshore"]) - float(r["wind_offshore"]) - float(r["solar"]) - bio - hyd
        residuals.append(res)

    features: list[list[float]] = []
    window_start = 0
    ptr_1h = 0
    ptr_3h = 0

    for i, (r, ts, res_i) in enumerate(zip(ordered, timestamps, residuals)):
        cutoff_24h = ts - timedelta(hours=24)
        while window_start < i and timestamps[window_start] < cutoff_24h:
            window_start += 1
        win_vals = residuals[window_start : i + 1]
        spread_24h = (max(win_vals) - min(win_vals)) / 10000.0
        mean_24h = sum(win_vals) / len(win_vals)
        dev_24h = (res_i - mean_24h) / 10000.0

        target_1h = ts - timedelta(hours=1)
        while ptr_1h + 1 <= i and timestamps[ptr_1h + 1] <= target_1h:
            ptr_1h += 1
        ramp_1h = (res_i - residuals[ptr_1h]) / 10000.0 if timestamps[ptr_1h] <= target_1h else 0.0

        target_3h = ts - timedelta(hours=3)
        while ptr_3h + 1 <= i and timestamps[ptr_3h + 1] <= target_3h:
            ptr_3h += 1
        ramp_3h = (res_i - residuals[ptr_3h]) / 10000.0 if timestamps[ptr_3h] <= target_3h else 0.0

        wind_n, wind_s = _north_south_wind(r["weather"])
        wind_diff = (wind_n - wind_s) / 1000.0
        wind_log_ratio = math.log((wind_n + 1.0) / (wind_s + 1.0))

        merit = dispatch(res_i, DEFAULT_STACK, -5.0, 30.0)["merit_cost_ct_kwh"]
        surplus_sq = (max(0.0, -res_i) / 10000.0) ** 2
        scarcity_sq = (max(0.0, res_i - 45000.0) / 10000.0) ** 2

        features.append([
            1.0,
            merit,
            res_i / 10000.0,
            spread_24h,
            dev_24h,
            ramp_1h,
            ramp_3h,
            wind_diff,
            wind_log_ratio,
            surplus_sq,
            scarcity_sq,
        ])

    return features


@dataclass(frozen=True)
class PriceStructureCandidate:
    base_model: object
    weights: tuple[float, ...]
    hour_offsets: dict[str, float]
    month_offsets: dict[str, float]

    def predict_batch(self, rows: list[dict]) -> list[float]:
        feats = build_causal_price_features(
            rows,
            load_predictor=self.base_model.predict_load,
            mean_biomass=self.base_model.mean_biomass,
            mean_hydro=self.base_model.mean_hydro,
        )
        preds: list[float] = []
        for r, feat in zip(rows, feats):
            local = utc(r["ts"]).astimezone(BERLIN)
            val = (
                sum(w * x for w, x in zip(self.weights, feat))
                + self.hour_offsets.get(str(local.hour), 0.0)
                + self.month_offsets.get(str(local.month), 0.0)
            )
            preds.append(val)
        return preds


def fit_price_structure_candidate(train: list[dict], base_model) -> PriceStructureCandidate:
    ordered = sorted(train, key=lambda r: utc(r["ts"]))
    feats = build_causal_price_features(ordered)
    targets = [float(r["day_ahead_price"]) * 0.1 for r in ordered]
    weights = tuple(linear_regression(feats, targets))

    hour_groups: dict[int, list[float]] = {}
    month_groups: dict[int, list[float]] = {}
    for r, feat, target in zip(ordered, feats, targets):
        local = utc(r["ts"]).astimezone(BERLIN)
        raw_pred = sum(w * x for w, x in zip(weights, feat))
        err = target - raw_pred
        hour_groups.setdefault(local.hour, []).append(err)
        month_groups.setdefault(local.month, []).append(err)

    hour_offsets = {str(k): sum(v) / len(v) for k, v in hour_groups.items()}
    month_offsets = {str(k): sum(v) / len(v) for k, v in month_groups.items()}
    return PriceStructureCandidate(base_model, weights, hour_offsets, month_offsets)


def _compute_metrics(preds: list[float], actuals: list[float]) -> dict:
    n = len(actuals)
    if n == 0:
        return {"n": 0, "mae": None, "rmse": None, "bias": None}
    diffs = [p - a for p, a in zip(preds, actuals)]
    mae = sum(abs(d) for d in diffs) / n
    rmse = math.sqrt(sum(d * d for d in diffs) / n)
    bias = sum(diffs) / n
    return {"n": n, "mae": round(mae, 6), "rmse": round(rmse, 6), "bias": round(bias, 6)}


def evaluate_price_ablation(train: list[dict], holdout: list[dict], measure_runtime: bool = True) -> dict:
    train_ord = sorted(train, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout, key=lambda r: utc(r["ts"]))

    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    candidate_model = fit_price_structure_candidate(train_ord, baseline_model)

    actuals = [float(r["day_ahead_price"]) * 0.1 for r in holdout_ord]
    train_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in train_ord], 0.9)

    base_preds = []
    for r in holdout_ord:
        ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
        base_preds.append(baseline_model.predict_price(r["ts"], ren, 0.0)["value"])

    cand_preds = candidate_model.predict_batch(holdout_ord)

    neg_idx = [i for i, a in enumerate(actuals) if a < 0.0]
    high_idx = [i for i, a in enumerate(actuals) if a >= train_p90]
    eve_idx = [i for i, r in enumerate(holdout_ord) if 17 <= utc(r["ts"]).astimezone(BERLIN).hour <= 20]

    def _subset(preds, idxs):
        return _compute_metrics([preds[i] for i in idxs], [actuals[i] for i in idxs])

    runtime_info = None
    if measure_runtime and len(holdout_ord) >= 672:
        sample_672 = holdout_ord[:672]
        base_times = []
        cand_times = []
        for _ in range(50):
            t0 = time.perf_counter()
            for r in sample_672:
                ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
                baseline_model.predict_price(r["ts"], ren, 0.0)
            base_times.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            candidate_model.predict_batch(sample_672)
            cand_times.append((time.perf_counter() - t1) * 1000.0)

        runtime_info = {
            "points": 672,
            "runs": 50,
            "baseline_median_ms": round(statistics.median(base_times), 3),
            "baseline_mean_ms": round(statistics.mean(base_times), 3),
            "candidate_median_ms": round(statistics.median(cand_times), 3),
            "candidate_mean_ms": round(statistics.mean(cand_times), 3),
        }

    return {
        "train_rows": len(train_ord),
        "holdout_rows": len(holdout_ord),
        "train_start": utc(train_ord[0]["ts"]).isoformat(),
        "train_end": utc(train_ord[-1]["ts"]).isoformat(),
        "holdout_start": utc(holdout_ord[0]["ts"]).isoformat(),
        "holdout_end": utc(holdout_ord[-1]["ts"]).isoformat(),
        "high_price_threshold_ct_kwh": round(train_p90, 6),
        "baseline": {
            "overall": _compute_metrics(base_preds, actuals),
            "negative_price": _subset(base_preds, neg_idx),
            "high_price": _subset(base_preds, high_idx),
            "evening_peak": _subset(base_preds, eve_idx),
        },
        "candidate": {
            "overall": _compute_metrics(cand_preds, actuals),
            "negative_price": _subset(cand_preds, neg_idx),
            "high_price": _subset(cand_preds, high_idx),
            "evening_peak": _subset(cand_preds, eve_idx),
        },
        "runtime_672": runtime_info,
    }


def observed_proxy_co2(row: dict, include_lignite: bool = True, import_factor: float = 400.0) -> float:
    load = float(row["load"])
    emissions = sum(float(row.get(c, 0.0)) * DEFAULT_FACTORS.get(c, 0.0) for c in CO2_REQUIRED)
    if include_lignite:
        emissions += float(row.get("lignite", 0.0)) * DEFAULT_FACTORS["lignite"]
    emissions += float(row.get("import", 0.0)) * import_factor
    emissions -= float(row.get("export", 0.0)) * import_factor
    return emissions / load


def _residual_mw(row: dict) -> float:
    return float(row["load"]) - (
        float(row["wind_onshore"])
        + float(row["wind_offshore"])
        + float(row["solar"])
        + float(row["biomass"])
        + float(row["hydro"])
    )


def fit_residual_tier_mix(train: list[dict], num_tiers: int = 8) -> dict:
    """Calibrate fossil mix (lignite, coal, gas) per residual-load quantile tier on train only."""
    ordered = sorted(train, key=lambda r: _residual_mw(r))
    n = len(ordered)
    tiers = []
    for k in range(num_tiers):
        lo_idx = (k * n) // num_tiers
        hi_idx = ((k + 1) * n) // num_tiers
        bucket = ordered[lo_idx:hi_idx]
        if not bucket:
            continue
        lig = sum(max(0.0, float(r["lignite"])) for r in bucket)
        coal = sum(max(0.0, float(r["coal"])) for r in bucket)
        gas = sum(max(0.0, float(r["gas"])) for r in bucket)
        tot = lig + coal + gas
        pos_res = sum(max(0.0, _residual_mw(r)) for r in bucket)
        if tot > 0:
            ls, cs, gs = lig / tot, coal / tot, gas / tot
        else:
            ls, cs, gs = 0.0, 0.2, 0.8
        intensity = ls * DEFAULT_FACTORS["lignite"] + cs * DEFAULT_FACTORS["coal"] + gs * DEFAULT_FACTORS["gas"]
        fossil_em = lig * DEFAULT_FACTORS["lignite"] + coal * DEFAULT_FACTORS["coal"] + gas * DEFAULT_FACTORS["gas"]
        effective_intensity = fossil_em / pos_res if pos_res > 0 else intensity
        tiers.append({
            "upper_mw": float("inf") if k == num_tiers - 1 else _residual_mw(bucket[-1]),
            "lignite_share": ls,
            "coal_share": cs,
            "gas_share": gs,
            "fossil_intensity_g_kwh": intensity,
            "effective_intensity_per_residual_g_kwh": effective_intensity,
            "fossil_coverage_ratio": (tot / pos_res) if pos_res > 0 else 1.0,
            "train_count": len(bucket),
        })
    return {"tiers": tiers}


def _forecast_residual_proxy(row: dict, fossil_intensity: float, import_factor: float = 400.0) -> float:
    load = float(row["load"])
    non_fossil = (
        float(row["wind_onshore"]) * DEFAULT_FACTORS["wind_onshore"]
        + float(row["wind_offshore"]) * DEFAULT_FACTORS["wind_offshore"]
        + float(row["solar"]) * DEFAULT_FACTORS["solar"]
        + float(row["biomass"]) * DEFAULT_FACTORS["biomass"]
        + float(row["hydro"]) * DEFAULT_FACTORS["hydro"]
    )
    res = _residual_mw(row)
    fossil_em = max(0.0, res) * fossil_intensity
    trade_em = (float(row.get("import", 0.0)) - float(row.get("export", 0.0))) * import_factor
    return (non_fossil + fossil_em + trade_em) / load


def evaluate_co2_ablation(train: list[dict], holdout: list[dict]) -> dict:
    train_ord = sorted(train, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout, key=lambda r: utc(r["ts"]))

    # (a) Accounting check: lignite inclusion vs omission on observed public_power
    obs_no_lig = [observed_proxy_co2(r, include_lignite=False) for r in holdout_ord]
    obs_with_lig = [observed_proxy_co2(r, include_lignite=True) for r in holdout_ord]
    deltas = [w - wo for w, wo in zip(obs_with_lig, obs_no_lig)]
    accounting_check = {
        "holdout_rows": len(holdout_ord),
        "mean_without_lignite_g_kwh": round(sum(obs_no_lig) / len(obs_no_lig), 6),
        "mean_with_lignite_g_kwh": round(sum(obs_with_lig) / len(obs_with_lig), 6),
        "mean_lignite_omission_bias_g_kwh": round(sum(deltas) / len(deltas), 6),
        "max_lignite_omission_g_kwh": round(max(deltas), 6),
        "rmse_omission_g_kwh": round(math.sqrt(sum(d * d for d in deltas) / len(deltas)), 6),
    }

    # (b) Flat train fossil mix (with lignite) vs baseline 80/20 vs residual-tier mix
    tot_lig = sum(max(0.0, float(r["lignite"])) for r in train_ord)
    tot_coal = sum(max(0.0, float(r["coal"])) for r in train_ord)
    tot_gas = sum(max(0.0, float(r["gas"])) for r in train_ord)
    tot_fos = tot_lig + tot_coal + tot_gas
    flat_ls, flat_cs, flat_gs = tot_lig / tot_fos, tot_coal / tot_fos, tot_gas / tot_fos
    flat_intensity = (
        flat_ls * DEFAULT_FACTORS["lignite"]
        + flat_cs * DEFAULT_FACTORS["coal"]
        + flat_gs * DEFAULT_FACTORS["gas"]
    )
    baseline_intensity = 0.8 * DEFAULT_FACTORS["gas"] + 0.2 * DEFAULT_FACTORS["coal"]  # 556.0

    tier_model = fit_residual_tier_mix(train_ord, num_tiers=8)
    tiers = tier_model["tiers"]

    def _tier_intensity(res_mw: float, key: str = "fossil_intensity_g_kwh") -> float:
        for t in tiers:
            if res_mw <= t["upper_mw"]:
                return t[key]
        return tiers[-1][key]

    base_preds = [_forecast_residual_proxy(r, baseline_intensity) for r in holdout_ord]
    flat_preds = [_forecast_residual_proxy(r, flat_intensity) for r in holdout_ord]
    tier_preds = [_forecast_residual_proxy(r, _tier_intensity(_residual_mw(r), "fossil_intensity_g_kwh")) for r in holdout_ord]
    tier_covered_preds = [
        _forecast_residual_proxy(r, _tier_intensity(_residual_mw(r), "effective_intensity_per_residual_g_kwh"), import_factor=0.0)
        for r in holdout_ord
    ]

    train_res = [_residual_mw(r) for r in train_ord]
    q25 = quantile(train_res, 0.25)
    q75 = quantile(train_res, 0.75)

    holdout_res = [_residual_mw(r) for r in holdout_ord]
    low_idx = [i for i, v in enumerate(holdout_res) if v <= q25]
    mid_idx = [i for i, v in enumerate(holdout_res) if q25 < v < q75]
    high_idx = [i for i, v in enumerate(holdout_res) if v >= q75]

    def _eval_regimes(preds):
        return {
            "overall": _compute_metrics(preds, obs_with_lig),
            "low_residual": _compute_metrics([preds[i] for i in low_idx], [obs_with_lig[i] for i in low_idx]),
            "mid_residual": _compute_metrics([preds[i] for i in mid_idx], [obs_with_lig[i] for i in mid_idx]),
            "high_residual": _compute_metrics([preds[i] for i in high_idx], [obs_with_lig[i] for i in high_idx]),
        }

    return {
        "train_rows": len(train_ord),
        "holdout_rows": len(holdout_ord),
        "train_start": utc(train_ord[0]["ts"]).isoformat(),
        "train_end": utc(train_ord[-1]["ts"]).isoformat(),
        "holdout_start": utc(holdout_ord[0]["ts"]).isoformat(),
        "holdout_end": utc(holdout_ord[-1]["ts"]).isoformat(),
        "residual_q25_mw": round(q25, 2),
        "residual_q75_mw": round(q75, 2),
        "accounting_check": accounting_check,
        "flat_train_mix": {
            "lignite_share": round(flat_ls, 6),
            "coal_share": round(flat_cs, 6),
            "gas_share": round(flat_gs, 6),
            "fossil_intensity_g_kwh": round(flat_intensity, 6),
        },
        "tier_mix": tier_model,
        "baseline_80_20": _eval_regimes(base_preds),
        "flat_train_candidate": _eval_regimes(flat_preds),
        "residual_tier_candidate": _eval_regimes(tier_preds),
        "residual_tier_covered_candidate": _eval_regimes(tier_covered_preds),
    }


def run_ablation(db_path: Path = DEFAULT_DB_PATH, verify_expected_hash: bool = True) -> dict:
    sha_before = file_sha256(db_path)
    if verify_expected_hash and sha_before != EXPECTED_DB_SHA256:
        raise ValueError(f"DB SHA256 mismatch before run: {sha_before}")

    price_rows, power_rows = load_joined_data(db_path)
    p_train, p_holdout = chronological_split(price_rows, 0.7)
    c_train, c_holdout = chronological_split(power_rows, 0.7)

    price_result = evaluate_price_ablation(p_train, p_holdout, measure_runtime=True)
    co2_result = evaluate_co2_ablation(c_train, c_holdout)

    sha_after = file_sha256(db_path)
    if sha_after != sha_before:
        raise ValueError(f"DB SHA256 changed during read-only run: {sha_before} -> {sha_after}")

    return {
        "honesty_class": "LATEST-REVISED offline historical ablation (NOT point-in-time operational skill; CO2 is carrier-mix proxy against public_power + IPCC factors, NOT measured grid CO2)",
        "db_path": str(db_path.relative_to(PROJECT_ROOT)) if db_path.is_relative_to(PROJECT_ROOT) else str(db_path),
        "db_sha256_before": sha_before,
        "db_sha256_after": sha_after,
        "price_ablation": price_result,
        "co2_ablation": co2_result,
    }


def main():
    parser = ArgumentParser(description="Run BKL-043 offline price & CO2 proxy ablation.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--no-hash-check", action="store_true")
    args = parser.parse_args()
    result = run_ablation(args.db, verify_expected_hash=not args.no_hash_check)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
