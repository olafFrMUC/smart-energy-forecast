"""BKL-048 offline latest-revised 168h single-origin horizon evaluation for A1+A2.

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof.
Evaluates the predeclared BKL-047 configuration (Q=(0.15, 0.85), alpha_normal=1000.0,
alpha_extreme=500.0, window_days=7, anchor_weight=0.75) without tuning on holdout.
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
from app.load_price import fit_merit_order, quantile  # type: ignore[import-not-found]
from offline_price_co2_ablation import (  # type: ignore[import-not-found]
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    _compute_metrics,
    chronological_split,
    file_sha256,
    load_joined_data,
)
from offline_price_iteration2 import _evaluate_predictions  # type: ignore[import-not-found]
from offline_price_regime_anchor import (  # type: ignore[import-not-found]
    CausalAnchorCalendarModel,
    ThreeRegimeAnchoredModel,
    ThreeRegimeModel,
    fit_a1_a2_candidate,
    fit_a1_candidate,
    fit_a2_candidate,
    predict_baseline_batch,
)

PREDECLARED_A1_A2_PARAMS = {
    "low_q": 0.15,
    "high_q": 0.85,
    "alpha_normal": 1000.0,
    "alpha_extreme": 500.0,
    "window_days": 7,
    "anchor_weight": 0.75,
}
HORIZON_STEPS_168H = 672  # 168h * 4 intervals/hour
STEP_MINUTES = 15


def compute_origin_7d_anchor(
    model: CausalAnchorCalendarModel | ThreeRegimeAnchoredModel,
    history_rows: list[dict],
    origin_ts: datetime,
    window_days: int = 7,
) -> float:
    """Compute scalar 7d residual-error anchor strictly from prices in [origin_ts - window_days, origin_ts].

    Realized prices at > origin_ts or < origin_ts - window_days are NEVER accessed.
    """
    origin_utc = utc(origin_ts)
    win_start = origin_utc - timedelta(days=window_days)
    window_rows = sorted(
        (r for r in history_rows if win_start <= utc(r["ts"]) <= origin_utc),
        key=lambda r: utc(r["ts"]),
    )
    if not window_rows:
        return 0.0
    raw_preds = model.predict_without_anchor(window_rows)
    errors = [float(r["day_ahead_price"]) * 0.1 - float(p) for r, p in zip(window_rows, raw_preds)]
    return sum(errors) / len(errors)


def predict_origin_168h(
    model: object,
    forecast_rows: list[dict],
    history_rows: list[dict] | None = None,
    origin_ts: datetime | None = None,
) -> list[float]:
    """Predict a single-origin 168h (672-point) horizon with anchor strictly clamped to <= origin_ts."""
    if isinstance(model, (CausalAnchorCalendarModel, ThreeRegimeAnchoredModel)):
        if origin_ts is None:
            raise ValueError("origin_ts is required for anchored models")
        hist = history_rows if history_rows is not None else []
        anchor = compute_origin_7d_anchor(model, hist, origin_ts=origin_ts, window_days=model.window_days)
        raw_preds = model.predict_without_anchor(forecast_rows)
        return [p + model.anchor_weight * anchor for p in raw_preds]
    if isinstance(model, ThreeRegimeModel):
        return model.predict_batch(forecast_rows)
    return predict_baseline_batch(model, forecast_rows)


def build_daily_168h_origins(holdout_rows: list[dict]) -> list[tuple[datetime, list[dict]]]:
    """Build daily 00:00Z origins in holdout_rows where all 672 15-minute targets exist."""
    holdout_by_ts = {utc(r["ts"]): r for r in holdout_rows}
    if not holdout_by_ts:
        return []

    ordered_ts = sorted(holdout_by_ts.keys())
    first_ts = ordered_ts[0]
    last_ts = ordered_ts[-1]

    candidate_origin = first_ts.replace(hour=0, minute=0, second=0, microsecond=0)
    if candidate_origin < first_ts:
        candidate_origin += timedelta(days=1)

    origins: list[tuple[datetime, list[dict]]] = []
    while candidate_origin + timedelta(hours=168) <= last_ts:
        targets: list[dict] = []
        complete = True
        for step in range(1, HORIZON_STEPS_168H + 1):
            t_ts = candidate_origin + timedelta(minutes=STEP_MINUTES * step)
            row = holdout_by_ts.get(t_ts)
            if row is None:
                complete = False
                break
            targets.append(row)
        if complete and len(targets) == HORIZON_STEPS_168H:
            origins.append((candidate_origin, targets))
        candidate_origin += timedelta(days=1)

    return origins


def _evaluate_horizon_predictions(
    preds: list[float],
    actuals: list[float],
    rows: list[dict],
    horizon_hours: list[float],
    high_thresh: float,
) -> dict:
    overall_eval = _evaluate_predictions(preds, actuals, rows, high_thresh)

    buckets: dict[str, list[int]] = {
        "0-24h": [],
        "24-72h": [],
        "72-168h": [],
    }
    for idx, h in enumerate(horizon_hours):
        if 0.0 < h <= 24.0:
            buckets["0-24h"].append(idx)
        elif 24.0 < h <= 72.0:
            buckets["24-72h"].append(idx)
        elif 72.0 < h <= 168.0:
            buckets["72-168h"].append(idx)

    bucket_metrics = {}
    for b_name, idxs in buckets.items():
        b_preds = [preds[i] for i in idxs]
        b_actuals = [actuals[i] for i in idxs]
        b_rows = [rows[i] for i in idxs]
        bucket_metrics[b_name] = _evaluate_predictions(b_preds, b_actuals, b_rows, high_thresh)

    return {
        "overall": overall_eval["overall"],
        "regimes": {
            "negative_price": overall_eval["negative_price"],
            "high_price": overall_eval["high_price"],
            "evening_peak": overall_eval["evening_peak"],
        },
        "horizon_buckets": bucket_metrics,
    }


def evaluate_168h_horizons(
    train_rows: list[dict],
    holdout_rows: list[dict],
    measure_runtime: bool = True,
) -> dict:
    train_ord = sorted(train_rows, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout_rows, key=lambda r: utc(r["ts"]))
    full_history_ord = train_ord + holdout_ord

    origins = build_daily_168h_origins(holdout_ord)
    if not origins:
        raise ValueError("No complete 168h origins found in holdout_rows")

    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    a1_model = fit_a1_candidate(
        train_ord,
        baseline_model,
        low_q=PREDECLARED_A1_A2_PARAMS["low_q"],
        high_q=PREDECLARED_A1_A2_PARAMS["high_q"],
        alpha_normal=PREDECLARED_A1_A2_PARAMS["alpha_normal"],
        alpha_extreme=PREDECLARED_A1_A2_PARAMS["alpha_extreme"],
    )
    a2_model = fit_a2_candidate(
        train_ord,
        baseline_model,
        window_days=PREDECLARED_A1_A2_PARAMS["window_days"],
        anchor_weight=PREDECLARED_A1_A2_PARAMS["anchor_weight"],
    )
    a1_a2_model = fit_a1_a2_candidate(
        train_ord,
        baseline_model,
        **PREDECLARED_A1_A2_PARAMS,
    )

    models = {
        "unchanged_baseline": baseline_model,
        "A1": a1_model,
        "A2": a2_model,
        "A1+A2": a1_a2_model,
    }

    train_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in train_ord], 0.9)

    all_rows: list[dict] = []
    all_actuals: list[float] = []
    all_horizons: list[float] = []
    preds_by_model: dict[str, list[float]] = {name: [] for name in models}

    for origin_ts, targets in origins:
        win_start = origin_ts - timedelta(days=PREDECLARED_A1_A2_PARAMS["window_days"])
        causal_hist = [r for r in full_history_ord if win_start <= utc(r["ts"]) <= origin_ts]

        for r in targets:
            all_rows.append(r)
            all_actuals.append(float(r["day_ahead_price"]) * 0.1)
            all_horizons.append((utc(r["ts"]) - origin_ts).total_seconds() / 3600.0)

        for name, model in models.items():
            preds_by_model[name].extend(
                predict_origin_168h(model, targets, history_rows=causal_hist, origin_ts=origin_ts)
            )

    model_results = {
        name: _evaluate_horizon_predictions(preds_by_model[name], all_actuals, all_rows, all_horizons, train_p90)
        for name in models
    }

    runtime_info = None
    if measure_runtime:
        sample_origin, sample_targets = origins[0]
        win_start = sample_origin - timedelta(days=PREDECLARED_A1_A2_PARAMS["window_days"])
        sample_hist = [r for r in full_history_ord if win_start <= utc(r["ts"]) <= sample_origin]
        timings: dict[str, list[float]] = {name: [] for name in models}
        for _ in range(50):
            for name, model in models.items():
                t0 = time.perf_counter()
                predict_origin_168h(model, sample_targets, history_rows=sample_hist, origin_ts=sample_origin)
                timings[name].append((time.perf_counter() - t0) * 1000.0)

        runtime_info = {
            "points": HORIZON_STEPS_168H,
            "runs": 50,
            "sample_origin": sample_origin.isoformat(),
            **{f"{k}_median_ms": round(statistics.median(v), 3) for k, v in timings.items()},
            **{f"{k}_mean_ms": round(statistics.mean(v), 3) for k, v in timings.items()},
        }

    return {
        "predeclared_params": PREDECLARED_A1_A2_PARAMS,
        "train_rows": len(train_ord),
        "holdout_rows": len(holdout_ord),
        "origins_count": len(origins),
        "first_origin": origins[0][0].isoformat(),
        "last_origin": origins[-1][0].isoformat(),
        "total_pairs": len(all_rows),
        "high_price_threshold_ct_kwh": round(train_p90, 6),
        "models": model_results,
        "runtime_672_single_origin": runtime_info,
    }


def main(argv: list[str] | None = None) -> int:
    parser = ArgumentParser(description="BKL-048 offline 168h single-origin horizon evaluation")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--expected-sha256", type=str, default=EXPECTED_DB_SHA256)
    args = parser.parse_args(argv)

    sha_before = file_sha256(args.db)
    if args.expected_sha256 and sha_before != args.expected_sha256:
        raise RuntimeError(f"DB SHA256 mismatch before run: {sha_before} != {args.expected_sha256}")

    price_rows, _ = load_joined_data(args.db)
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    result = evaluate_168h_horizons(train_rows, holdout_rows, measure_runtime=True)

    sha_after = file_sha256(args.db)
    if sha_after != sha_before:
        raise RuntimeError(f"DB SHA256 changed during run: {sha_before} -> {sha_after}")

    payload = {
        "disclaimer": "LATEST-REVISED offline historical ablation on immutable local DB; NOT a point-in-time operational skill proof.",
        "db_path": str(args.db),
        "db_size_bytes": args.db.stat().st_size,
        "db_sha256_before": sha_before,
        "db_sha256_after": sha_after,
        "result": result,
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
