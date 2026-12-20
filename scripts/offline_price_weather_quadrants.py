"""BKL-051 offline latest-revised 4-quadrant weather evaluation of productive A1_zero_anchor.

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof.
Evaluates the actual productive `fit_three_regime_price` + `compute_causal_regime_contexts`
+ `predict_price_with_context` against `fit_merit_order` (`unchanged_baseline`) on the
exact BKL-048/BKL-049 split (10,252 train rows, 39 daily 00:00Z 168h origins / 26,208
pairs in the 4,395-row holdout), partitioned into 4 mutually exclusive, collectively
exhaustive weather quadrants using training-only P50 thresholds.
"""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timedelta
import json
from pathlib import Path
import statistics
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import utc  # type: ignore[import-not-found]
from app.load_price import (  # type: ignore[import-not-found]
    LoadPriceModel,
    compute_causal_regime_contexts,
    fit_merit_order,
    fit_three_regime_price,
    quantile,
)
from offline_price_168h_horizon import build_daily_168h_origins  # type: ignore[import-not-found]
from offline_price_co2_ablation import (  # type: ignore[import-not-found]
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    chronological_split,
    file_sha256,
    load_joined_data,
)
from offline_price_horizon_decay import STEP_HOURS, compute_integral_metrics  # type: ignore[import-not-found]

QUADRANT_NAMES: tuple[str, ...] = (
    "low_wind_low_solar",
    "high_wind_low_solar",
    "low_wind_high_solar",
    "high_wind_high_solar",
)
HORIZON_BUCKETS: tuple[str, ...] = ("0-24h", "24-72h", "72-168h")


def compute_training_weather_thresholds(train_rows: list[dict]) -> dict[str, float]:
    """Compute training-only P50 thresholds for wind_total and positive solar (zero holdout snooping)."""
    if not train_rows:
        raise ValueError("train_rows must not be empty")
    wind_totals = [
        float(r.get("wind_onshore", 0.0)) + float(r.get("wind_offshore", 0.0))
        for r in train_rows
    ]
    solar_pos = [float(r.get("solar", 0.0)) for r in train_rows if float(r.get("solar", 0.0)) > 0.0]
    if not solar_pos:
        raise ValueError("train_rows must contain at least one row with solar > 0")
    return {
        "wind_total_p50": float(quantile(wind_totals, 0.5)),
        "solar_pos_p50": float(quantile(solar_pos, 0.5)),
        "n_train": len(train_rows),
        "n_solar_pos": len(solar_pos),
    }


def classify_weather_quadrant(row: dict, wind_thresh: float, solar_thresh: float) -> str:
    """Assign a row to one of the 4 mutually exclusive, collectively exhaustive weather quadrants."""
    wind_total = float(row.get("wind_onshore", 0.0)) + float(row.get("wind_offshore", 0.0))
    solar = float(row.get("solar", 0.0))
    high_wind = wind_total > wind_thresh
    high_solar = solar > solar_thresh
    if not high_wind and not high_solar:
        return "low_wind_low_solar"
    if high_wind and not high_solar:
        return "high_wind_low_solar"
    if not high_wind and high_solar:
        return "low_wind_high_solar"
    return "high_wind_high_solar"


def _horizon_bucket(h_hours: float) -> str:
    if 0.0 < h_hours <= 24.0:
        return "0-24h"
    if 24.0 < h_hours <= 72.0:
        return "24-72h"
    if 72.0 < h_hours <= 168.0:
        return "72-168h"
    raise ValueError(f"Horizon hours out of (0, 168] range: {h_hours}")


def predict_origin_168h_productive(
    model: LoadPriceModel,
    forecast_rows: list[dict],
    history_up_to_origin: list[dict] | None = None,
    origin_ts: datetime | None = None,
) -> list[float]:
    """Predict a single-origin 168h horizon using productive LoadPriceModel with strictly causal context."""
    if model.model_type == "three_regime_zero_anchor":
        if origin_ts is not None and history_up_to_origin is not None:
            origin_utc = utc(origin_ts)
            win_start = origin_utc - timedelta(hours=24)
            causal_hist = sorted(
                (r for r in history_up_to_origin if win_start <= utc(r["ts"]) <= origin_utc),
                key=lambda r: utc(r["ts"]),
            )
        else:
            causal_hist = []
        context_input = causal_hist + forecast_rows
        all_contexts = compute_causal_regime_contexts(
            context_input,
            load_predictor=model.predict_load,
            mean_biomass=model.mean_biomass,
            mean_hydro=model.mean_hydro,
        )
        forecast_contexts = all_contexts[len(causal_hist) :]
        out: list[float] = []
        for r, ctx in zip(forecast_rows, forecast_contexts):
            wind = float(r.get("wind_onshore", 0.0)) + float(r.get("wind_offshore", 0.0))
            solar = float(r.get("solar", 0.0))
            res = model.predict_price_with_context(
                utc(r["ts"]),
                wind=wind,
                solar=solar,
                context=ctx,
            )
            out.append(float(res["value"]))
        return out

    out_base: list[float] = []
    for r in forecast_rows:
        wind = float(r.get("wind_onshore", 0.0)) + float(r.get("wind_offshore", 0.0))
        solar = float(r.get("solar", 0.0))
        res = model.predict_price_with_context(
            utc(r["ts"]),
            wind=wind,
            solar=solar,
        )
        out_base.append(float(res["value"]))
    return out_base


def _pct_delta(prod_val: float | None, base_val: float | None) -> float | None:
    if prod_val is None or base_val is None or base_val == 0.0:
        return None
    return (prod_val - base_val) / abs(base_val) * 100.0


def _compare_pair_metrics(
    base_preds: list[float],
    prod_preds: list[float],
    actuals: list[float],
) -> dict:
    base_m = compute_integral_metrics(base_preds, actuals, step_hours=STEP_HOURS)
    prod_m = compute_integral_metrics(prod_preds, actuals, step_hours=STEP_HOURS)
    return {
        "baseline": base_m,
        "productive": prod_m,
        "delta_pct": {
            "mae_pct": _pct_delta(prod_m["mae_exact"], base_m["mae_exact"]),
            "rmse_pct": _pct_delta(prod_m["rmse_exact"], base_m["rmse_exact"]),
            "integrated_abs_error_pct": _pct_delta(
                prod_m["integrated_abs_error_ct_h"], base_m["integrated_abs_error_ct_h"]
            ),
            "integrated_sq_error_pct": _pct_delta(
                prod_m["integrated_sq_error_ct2_h"], base_m["integrated_sq_error_ct2_h"]
            ),
        },
    }


def evaluate_quadrants(
    train_rows: list[dict],
    holdout_rows: list[dict],
    measure_runtime: bool = False,
) -> dict:
    """Fit productive models on train_rows and evaluate 4 weather quadrants on 168h holdout origins."""
    train_ord = sorted(train_rows, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout_rows, key=lambda r: utc(r["ts"]))
    full_history_ord = train_ord + holdout_ord

    origins = build_daily_168h_origins(holdout_ord)
    if not origins:
        raise ValueError("No complete 168h origins found in holdout_rows")

    thresholds = compute_training_weather_thresholds(train_ord)
    w_thresh = thresholds["wind_total_p50"]
    s_thresh = thresholds["solar_pos_p50"]

    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    productive_model = fit_three_regime_price(train_ord, "productive-three-regime")

    all_base_preds: list[float] = []
    all_prod_preds: list[float] = []
    all_actuals: list[float] = []
    all_quadrants: list[str] = []
    all_buckets: list[str] = []

    base_times_ms: list[float] = []
    prod_times_ms: list[float] = []

    for origin_ts, targets in origins:
        win_start = origin_ts - timedelta(hours=24)
        causal_hist = [r for r in full_history_ord if win_start <= utc(r["ts"]) <= origin_ts]

        t0 = time.perf_counter()
        base_p = predict_origin_168h_productive(
            baseline_model,
            targets,
            history_up_to_origin=causal_hist,
            origin_ts=origin_ts,
        )
        t1 = time.perf_counter()
        prod_p = predict_origin_168h_productive(
            productive_model,
            targets,
            history_up_to_origin=causal_hist,
            origin_ts=origin_ts,
        )
        t2 = time.perf_counter()

        if measure_runtime:
            base_times_ms.append((t1 - t0) * 1000.0)
            prod_times_ms.append((t2 - t1) * 1000.0)

        all_base_preds.extend(base_p)
        all_prod_preds.extend(prod_p)
        for r in targets:
            all_actuals.append(float(r["day_ahead_price"]) * 0.1)
            all_quadrants.append(classify_weather_quadrant(r, w_thresh, s_thresh))
            h = (utc(r["ts"]) - origin_ts).total_seconds() / 3600.0
            all_buckets.append(_horizon_bucket(h))

    overall = _compare_pair_metrics(all_base_preds, all_prod_preds, all_actuals)

    quadrants_out: dict[str, dict] = {}
    for q_name in QUADRANT_NAMES:
        q_idxs = [i for i, q in enumerate(all_quadrants) if q == q_name]
        q_base = [all_base_preds[i] for i in q_idxs]
        q_prod = [all_prod_preds[i] for i in q_idxs]
        q_act = [all_actuals[i] for i in q_idxs]

        bucket_dict: dict[str, dict] = {}
        for b_name in HORIZON_BUCKETS:
            b_idxs = [i for i in q_idxs if all_buckets[i] == b_name]
            bucket_dict[b_name] = _compare_pair_metrics(
                [all_base_preds[i] for i in b_idxs],
                [all_prod_preds[i] for i in b_idxs],
                [all_actuals[i] for i in b_idxs],
            )

        quadrants_out[q_name] = {
            "overall": _compare_pair_metrics(q_base, q_prod, q_act),
            "horizon_buckets": bucket_dict,
        }

    runtime_summary = None
    if measure_runtime and base_times_ms and prod_times_ms:
        runtime_summary = {
            "baseline_median_ms": round(statistics.median(base_times_ms), 3),
            "baseline_mean_ms": round(statistics.mean(base_times_ms), 3),
            "productive_median_ms": round(statistics.median(prod_times_ms), 3),
            "productive_mean_ms": round(statistics.mean(prod_times_ms), 3),
        }

    return {
        "disclaimer": "LATEST-REVISED offline historical ablation only (NOT point-in-time operational skill).",
        "n_train": len(train_ord),
        "n_holdout": len(holdout_ord),
        "n_origins": len(origins),
        "n_pairs": len(all_actuals),
        "origin_range": {
            "first": utc(origins[0][0]).isoformat(),
            "last": utc(origins[-1][0]).isoformat(),
        },
        "thresholds": thresholds,
        "models": {
            "baseline_type": baseline_model.model_type,
            "productive_type": productive_model.model_type,
            "productive_anchor_weight": productive_model.anchor_weight,
            "productive_low_cutoff": productive_model.low_cutoff,
            "productive_high_cutoff": productive_model.high_cutoff,
        },
        "overall": overall,
        "quadrants": quadrants_out,
        "runtime_672pt_ms": runtime_summary,
    }


def run_evaluation(db_path: Path = DEFAULT_DB_PATH, out_json: Path | None = None) -> dict:
    """Run read-only evaluation on SQLite DB and verify SHA256 before/after."""
    sha_before = file_sha256(db_path)
    price_rows, _ = load_joined_data(db_path)
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    result = evaluate_quadrants(train_rows, holdout_rows, measure_runtime=True)
    sha_after = file_sha256(db_path)
    if sha_before != sha_after:
        raise RuntimeError(f"DB SHA256 changed during read-only evaluation: {sha_before} -> {sha_after}")
    result["db_path"] = str(db_path)
    result["db_size_bytes"] = Path(db_path).stat().st_size
    result["db_sha256_before"] = sha_before
    result["db_sha256_after"] = sha_after
    result["db_sha256_unchanged"] = True
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> int:
    parser = ArgumentParser(description="BKL-051 offline 4-quadrant weather evaluation of productive A1_zero_anchor.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    result = run_evaluation(db_path=args.db_path, out_json=args.out_json)
    print(f"DB SHA256 before/after: {result['db_sha256_before']} (unchanged={result['db_sha256_unchanged']})")
    if args.db_path.resolve() == DEFAULT_DB_PATH.resolve():
        assert result["db_sha256_before"] == EXPECTED_DB_SHA256
    print(
        f"Split: train={result['n_train']}, holdout={result['n_holdout']}, "
        f"origins={result['n_origins']}, pairs={result['n_pairs']}"
    )
    print(
        f"Training-only P50 thresholds: wind_total={result['thresholds']['wind_total_p50']:.2f} MW, "
        f"solar_pos={result['thresholds']['solar_pos_p50']:.2f} MW "
        f"(n_solar_pos={result['thresholds']['n_solar_pos']}/{result['thresholds']['n_train']})"
    )
    ov = result["overall"]
    print(
        f"OVERALL (n={ov['productive']['n']}): "
        f"base MAE={ov['baseline']['mae']:.6f} -> prod MAE={ov['productive']['mae']:.6f} "
        f"({ov['delta_pct']['mae_pct']:+.2f}%), "
        f"base RMSE={ov['baseline']['rmse']:.6f} -> prod RMSE={ov['productive']['rmse']:.6f} "
        f"({ov['delta_pct']['rmse_pct']:+.2f}%)"
    )
    for q_name in QUADRANT_NAMES:
        qm = result["quadrants"][q_name]["overall"]
        print(
            f"  {q_name:22s} (n={qm['productive']['n']:5d}): "
            f"MAE {qm['baseline']['mae']:.6f} -> {qm['productive']['mae']:.6f} ({qm['delta_pct']['mae_pct']:+.2f}%), "
            f"RMSE {qm['baseline']['rmse']:.6f} -> {qm['productive']['rmse']:.6f} ({qm['delta_pct']['rmse_pct']:+.2f}%), "
            f"Bias {qm['baseline']['bias']:+.6f} -> {qm['productive']['bias']:+.6f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
