"""BKL-049 offline latest-revised 168h evaluation of A1+A2 with horizon-decaying anchor.

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof.
Predeclares and selects the horizon-decay schedule strictly on 168h single-origin
horizons inside the 10,252-row training window (inner_train / inner_val) using the
Owner-directed overall-integral metric rule (lowest inner_val overall MAE among
candidates with inner_val overall RMSE <= unchanged_baseline overall RMSE), then
refits on all 10,252 training rows and evaluates once on the 39 holdout origins.
"""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
import statistics
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.domain import utc  # type: ignore[import-not-found]
from app.load_price import fit_merit_order, quantile  # type: ignore[import-not-found]
from offline_price_168h_horizon import (  # type: ignore[import-not-found]
    HORIZON_STEPS_168H,
    PREDECLARED_A1_A2_PARAMS,
    _evaluate_horizon_predictions,
    build_daily_168h_origins,
    compute_origin_7d_anchor,
)
from offline_price_co2_ablation import (  # type: ignore[import-not-found]
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    chronological_split,
    file_sha256,
    load_joined_data,
)
from offline_price_regime_anchor import (  # type: ignore[import-not-found]
    CausalAnchorCalendarModel,
    ThreeRegimeAnchoredModel,
    fit_a1_a2_candidate,
    predict_baseline_batch,
)

W0_GRID: tuple[float, ...] = (0.5, 0.75, 1.0)
H_DECAY_GRID: tuple[float, ...] = (24.0, 48.0, 72.0, 96.0)
STEP_HOURS = 0.25


def compute_decay_weight(h: float, w0: float, h_decay: float | None) -> float:
    """Linear horizon-decay schedule w(h) = w0 * max(0.0, 1.0 - h / H_decay)."""
    if w0 == 0.0:
        return 0.0
    if h_decay is None:
        return float(w0)
    if h >= h_decay:
        return 0.0
    return float(w0) * max(0.0, 1.0 - float(h) / float(h_decay))


def compute_integral_metrics(preds: list[float], actuals: list[float], step_hours: float = STEP_HOURS) -> dict:
    """Compute overall MAE/RMSE and exact time-integrated error metrics (|e|*dt and e^2*dt)."""
    n = len(actuals)
    if n == 0:
        return {
            "n": 0,
            "mae": None,
            "rmse": None,
            "bias": None,
            "mae_exact": None,
            "rmse_exact": None,
            "integrated_abs_error_ct_h": 0.0,
            "integrated_sq_error_ct2_h": 0.0,
        }
    diffs = [p - a for p, a in zip(preds, actuals)]
    abs_sum = sum(abs(d) for d in diffs)
    sq_sum = sum(d * d for d in diffs)
    mae_exact = abs_sum / n
    rmse_exact = math.sqrt(sq_sum / n)
    bias_exact = sum(diffs) / n
    return {
        "n": n,
        "mae": round(mae_exact, 6),
        "rmse": round(rmse_exact, 6),
        "bias": round(bias_exact, 6),
        "mae_exact": mae_exact,
        "rmse_exact": rmse_exact,
        "integrated_abs_error_ct_h": abs_sum * step_hours,
        "integrated_sq_error_ct2_h": sq_sum * step_hours,
    }


def predict_origin_168h_decay(
    model: object,
    forecast_rows: list[dict],
    history_rows: list[dict] | None = None,
    origin_ts: datetime | None = None,
    w0: float = 0.75,
    h_decay: float | None = None,
) -> list[float]:
    """Predict a single-origin 168h horizon with strictly <= origin_ts anchor and horizon-decaying weight."""
    if isinstance(model, (CausalAnchorCalendarModel, ThreeRegimeAnchoredModel)):
        if origin_ts is None:
            raise ValueError("origin_ts is required for anchored models")
        origin_utc = utc(origin_ts)
        raw_preds = model.predict_without_anchor(forecast_rows)
        if w0 == 0.0:
            return raw_preds
        hist = history_rows if history_rows is not None else []
        anchor = compute_origin_7d_anchor(model, hist, origin_ts=origin_utc, window_days=model.window_days)
        out: list[float] = []
        for r, p in zip(forecast_rows, raw_preds):
            h = (utc(r["ts"]) - origin_utc).total_seconds() / 3600.0
            w = compute_decay_weight(h, w0=w0, h_decay=h_decay)
            out.append(p if w == 0.0 else p + w * anchor)
        return out
    return predict_baseline_batch(model, forecast_rows)


def _predeclared_candidates() -> list[dict]:
    candidates: list[dict] = [
        {"name": "unchanged_baseline", "kind": "baseline", "w0": None, "h_decay": None},
        {"name": "A1_zero_anchor", "kind": "a1_a2_decay", "w0": 0.0, "h_decay": None},
        {"name": "A1_A2_constant_0.75", "kind": "a1_a2_decay", "w0": 0.75, "h_decay": None},
    ]
    for w0 in W0_GRID:
        for h_decay in H_DECAY_GRID:
            candidates.append(
                {
                    "name": f"A1_A2_decay_w{w0}_H{int(h_decay)}",
                    "kind": "a1_a2_decay",
                    "w0": w0,
                    "h_decay": h_decay,
                }
            )
    return candidates


def _evaluate_origins_for_candidates(
    origins: list[tuple[datetime, list[dict]]],
    history_ord: list[dict],
    baseline_model: object,
    a1_a2_model: ThreeRegimeAnchoredModel,
    candidates: list[dict],
    high_thresh: float,
) -> dict[str, dict]:
    all_rows: list[dict] = []
    all_actuals: list[float] = []
    all_horizons: list[float] = []

    base_preds_all: list[float] = []
    raw_preds_all: list[float] = []
    anchors_all: list[float] = []

    win_days = PREDECLARED_A1_A2_PARAMS["window_days"]
    for origin_ts, targets in origins:
        win_start = origin_ts - timedelta(days=win_days)
        causal_hist = [r for r in history_ord if win_start <= utc(r["ts"]) <= origin_ts]

        base_p = predict_baseline_batch(baseline_model, targets)
        raw_p = a1_a2_model.predict_without_anchor(targets)
        anchor = compute_origin_7d_anchor(a1_a2_model, causal_hist, origin_ts=origin_ts, window_days=win_days)

        base_preds_all.extend(base_p)
        raw_preds_all.extend(raw_p)
        anchors_all.extend([anchor] * len(targets))

        for r in targets:
            all_rows.append(r)
            all_actuals.append(float(r["day_ahead_price"]) * 0.1)
            all_horizons.append((utc(r["ts"]) - origin_ts).total_seconds() / 3600.0)

    results: dict[str, dict] = {}
    for cand in candidates:
        name = cand["name"]
        if cand["kind"] == "baseline":
            preds = base_preds_all
        else:
            w0 = float(cand["w0"])
            h_decay = cand["h_decay"]
            if w0 == 0.0:
                preds = raw_preds_all
            else:
                preds = []
                for p, anc, h in zip(raw_preds_all, anchors_all, all_horizons):
                    w = compute_decay_weight(h, w0=w0, h_decay=h_decay)
                    preds.append(p if w == 0.0 else p + w * anc)

        eval_dict = _evaluate_horizon_predictions(preds, all_actuals, all_rows, all_horizons, high_thresh)
        eval_dict["integrals"] = compute_integral_metrics(preds, all_actuals, step_hours=STEP_HOURS)
        results[name] = eval_dict

    return results


def select_horizon_decay_on_inner_split(
    train_rows: list[dict],
    inner_train_fraction: float = 0.7,
) -> dict:
    """Select horizon-decay schedule strictly on 168h origins inside inner_val (zero holdout access)."""
    inner_train, inner_val = chronological_split(train_rows, train_fraction=inner_train_fraction)
    inner_train_ord = sorted(inner_train, key=lambda r: utc(r["ts"]))
    inner_val_ord = sorted(inner_val, key=lambda r: utc(r["ts"]))
    inner_history_ord = inner_train_ord + inner_val_ord

    inner_origins = build_daily_168h_origins(inner_val_ord)
    if not inner_origins:
        raise ValueError("No complete 168h origins found in inner_val")

    inner_base = fit_merit_order(inner_train_ord, "inner-baseline-merit-order")
    inner_a1_a2 = fit_a1_a2_candidate(
        inner_train_ord,
        inner_base,
        low_q=PREDECLARED_A1_A2_PARAMS["low_q"],
        high_q=PREDECLARED_A1_A2_PARAMS["high_q"],
        alpha_normal=PREDECLARED_A1_A2_PARAMS["alpha_normal"],
        alpha_extreme=PREDECLARED_A1_A2_PARAMS["alpha_extreme"],
        window_days=PREDECLARED_A1_A2_PARAMS["window_days"],
        anchor_weight=PREDECLARED_A1_A2_PARAMS["anchor_weight"],
    )
    inner_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in inner_train_ord], 0.9)

    candidates = _predeclared_candidates()
    eval_by_name = _evaluate_origins_for_candidates(
        inner_origins,
        inner_history_ord,
        inner_base,
        inner_a1_a2,
        candidates,
        high_thresh=inner_p90,
    )

    base_rmse_exact = eval_by_name["unchanged_baseline"]["integrals"]["rmse_exact"]
    candidate_records: list[dict] = []
    qualifying: list[dict] = []
    for cand in candidates:
        m = eval_by_name[cand["name"]]
        rmse_ok = m["integrals"]["rmse_exact"] <= base_rmse_exact
        rec = {
            "name": cand["name"],
            "kind": cand["kind"],
            "w0": cand["w0"],
            "h_decay": cand["h_decay"],
            "rmse_le_baseline": rmse_ok,
            "metrics": m,
        }
        candidate_records.append(rec)
        if rmse_ok:
            qualifying.append(rec)

    pool = qualifying if qualifying else candidate_records
    winner = min(
        pool,
        key=lambda r: (
            r["metrics"]["integrals"]["mae_exact"],
            r["metrics"]["integrals"]["rmse_exact"],
            0 if r["name"] != "unchanged_baseline" else 1,
            r["name"],
        ),
    )

    last_target_ts = max(utc(t["ts"]) for _, targets in inner_origins for t in targets)
    return {
        "inner_train_rows": len(inner_train_ord),
        "inner_val_rows": len(inner_val_ord),
        "inner_val_origins_count": len(inner_origins),
        "inner_val_total_pairs": len(inner_origins) * HORIZON_STEPS_168H,
        "inner_val_first_origin": inner_origins[0][0].isoformat(),
        "inner_val_last_origin": inner_origins[-1][0].isoformat(),
        "inner_val_last_target_ts": last_target_ts.isoformat(),
        "inner_train_p90_ct_kwh": round(inner_p90, 6),
        "winner": {
            "name": winner["name"],
            "kind": winner["kind"],
            "w0": winner["w0"],
            "h_decay": winner["h_decay"],
            "metrics": winner["metrics"],
        },
        "candidates": candidate_records,
    }


def run_horizon_decay_evaluation(
    train_rows: list[dict],
    holdout_rows: list[dict],
    measure_runtime: bool = True,
) -> dict:
    """Run anti-snooping inner_val selection, refit on all train_rows, and evaluate once on holdout."""
    train_ord = sorted(train_rows, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout_rows, key=lambda r: utc(r["ts"]))
    full_history_ord = train_ord + holdout_ord

    selection = select_horizon_decay_on_inner_split(train_ord, inner_train_fraction=0.7)
    winner_spec = selection["winner"]

    holdout_origins = build_daily_168h_origins(holdout_ord)
    if not holdout_origins:
        raise ValueError("No complete 168h origins found in holdout_rows")

    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    a1_a2_model = fit_a1_a2_candidate(
        train_ord,
        baseline_model,
        low_q=PREDECLARED_A1_A2_PARAMS["low_q"],
        high_q=PREDECLARED_A1_A2_PARAMS["high_q"],
        alpha_normal=PREDECLARED_A1_A2_PARAMS["alpha_normal"],
        alpha_extreme=PREDECLARED_A1_A2_PARAMS["alpha_extreme"],
        window_days=PREDECLARED_A1_A2_PARAMS["window_days"],
        anchor_weight=PREDECLARED_A1_A2_PARAMS["anchor_weight"],
    )
    train_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in train_ord], 0.9)

    report_specs = [
        {"name": "unchanged_baseline", "kind": "baseline", "w0": None, "h_decay": None},
        {"name": "A1_zero_anchor", "kind": "a1_a2_decay", "w0": 0.0, "h_decay": None},
        {"name": "A1_A2_constant_0.75", "kind": "a1_a2_decay", "w0": 0.75, "h_decay": None},
    ]
    if winner_spec["name"] not in {s["name"] for s in report_specs}:
        report_specs.append(
            {
                "name": winner_spec["name"],
                "kind": winner_spec["kind"],
                "w0": winner_spec["w0"],
                "h_decay": winner_spec["h_decay"],
            }
        )

    holdout_models = _evaluate_origins_for_candidates(
        holdout_origins,
        full_history_ord,
        baseline_model,
        a1_a2_model,
        report_specs,
        high_thresh=train_p90,
    )

    runtime_info = None
    if measure_runtime:
        sample_origin, sample_targets = holdout_origins[0]
        win_start = sample_origin - timedelta(days=PREDECLARED_A1_A2_PARAMS["window_days"])
        sample_hist = [r for r in full_history_ord if win_start <= utc(r["ts"]) <= sample_origin]
        timings: dict[str, list[float]] = {s["name"]: [] for s in report_specs}
        for _ in range(50):
            for spec in report_specs:
                model_obj = baseline_model if spec["kind"] == "baseline" else a1_a2_model
                t0 = time.perf_counter()
                predict_origin_168h_decay(
                    model_obj,
                    sample_targets,
                    history_rows=sample_hist,
                    origin_ts=sample_origin,
                    w0=0.0 if spec["w0"] is None else float(spec["w0"]),
                    h_decay=spec["h_decay"],
                )
                timings[spec["name"]].append((time.perf_counter() - t0) * 1000.0)

        runtime_info = {
            "points": HORIZON_STEPS_168H,
            "runs": 50,
            "median_ms": {name: round(statistics.median(vals), 3) for name, vals in timings.items()},
            "mean_ms": {name: round(statistics.mean(vals), 3) for name, vals in timings.items()},
        }

    return {
        "disclaimer": "LATEST-REVISED offline historical ablation only (NOT point-in-time operational skill proof).",
        "base_config": dict(PREDECLARED_A1_A2_PARAMS),
        "train_rows": len(train_ord),
        "holdout_rows": len(holdout_ord),
        "train_p90_ct_kwh": round(train_p90, 6),
        "inner_val_selection": selection,
        "holdout_origins_count": len(holdout_origins),
        "holdout_total_pairs": len(holdout_origins) * HORIZON_STEPS_168H,
        "holdout_first_origin": holdout_origins[0][0].isoformat(),
        "holdout_last_origin": holdout_origins[-1][0].isoformat(),
        "winner_name": winner_spec["name"],
        "holdout_models": holdout_models,
        "runtime_672_points_ms": runtime_info,
    }


def main() -> int:
    parser = ArgumentParser(description="BKL-049 offline 168h horizon-decay evaluation")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()

    sha_before = file_sha256(args.db)
    if args.db == DEFAULT_DB_PATH and sha_before != EXPECTED_DB_SHA256:
        raise RuntimeError(f"DB SHA256 mismatch before read: {sha_before}")

    price_rows, _ = load_joined_data(args.db)
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    result = run_horizon_decay_evaluation(train_rows, holdout_rows, measure_runtime=True)

    sha_after = file_sha256(args.db)
    if sha_after != sha_before:
        raise RuntimeError(f"DB SHA256 changed during read-only evaluation: {sha_before} -> {sha_after}")

    result["db_sha256_before"] = sha_before
    result["db_sha256_after"] = sha_after
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
