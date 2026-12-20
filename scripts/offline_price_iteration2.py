"""BKL-044 offline latest-revised ablation (Iteration 2) for price structure features.

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof.
Candidates are selected strictly on an inner chronological train/val split
inside the 10,252-row training window; the 4,395-row holdout is evaluated once.
"""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import dataclass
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
from app.merit_order import DEFAULT_STACK, dispatch, linear_regression  # type: ignore[import-not-found]
from offline_price_co2_ablation import (  # type: ignore[import-not-found]
    BERLIN,
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    _compute_metrics,
    _north_south_wind,
    chronological_split,
    file_sha256,
    fit_price_structure_candidate,
    load_joined_data,
    open_readonly_db,
)

ALPHA_GRID = (0.1, 1.0, 10.0, 50.0, 100.0, 500.0, 1000.0)
HINGE_ALPHA_GRID = (0.0, 0.1, 1.0, 10.0, 50.0, 100.0, 500.0, 1000.0)
VALID_VARIANTS = ("structure_linear_v2", "structure_ridge_v2", "structure_capped_hinge_v2")


def build_iteration2_features(
    rows: list[dict],
    variant: str = "structure_linear_v2",
    load_predictor=None,
    mean_biomass: float = 0.0,
    mean_hydro: float = 0.0,
) -> list[list[float]]:
    """Build strictly causal price features using ONLY indices <= i (no future target leakage)."""
    if variant not in VALID_VARIANTS:
        raise ValueError(f"Unknown variant: {variant}")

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

        row_feats = [
            1.0,
            merit,
            res_i / 10000.0,
            spread_24h,
            dev_24h,
            ramp_1h,
            ramp_3h,
            wind_diff,
            wind_log_ratio,
        ]
        if variant == "structure_capped_hinge_v2":
            surplus_hinge = min(2.0, max(0.0, -res_i) / 10000.0)
            scarcity_hinge = min(2.0, max(0.0, res_i - 45000.0) / 10000.0)
            row_feats.extend([surplus_hinge, scarcity_hinge])

        features.append(row_feats)

    return features


def fit_ridge_standardized(features: list[list[float]], targets: list[float], alpha: float) -> list[float]:
    """Fit L2-regularized linear regression on standardized non-intercept features, returning original-scale weights."""
    n = len(features)
    cols = len(features[0])
    means = [0.0] * cols
    stds = [1.0] * cols

    for j in range(1, cols):
        col_vals = [row[j] for row in features]
        m = sum(col_vals) / n
        var = sum((v - m) ** 2 for v in col_vals) / n
        s = math.sqrt(var)
        means[j] = m
        stds[j] = s if s > 1e-9 else 1.0

    # Build normal equations X_std^T X_std + diag(1e-9, alpha, ..., alpha)
    xtx = [[0.0] * cols for _ in range(cols)]
    xty = [0.0] * cols
    for row, y in zip(features, targets):
        x_std = [1.0] + [(row[j] - means[j]) / stds[j] for j in range(1, cols)]
        for i in range(cols):
            xi = x_std[i]
            xty[i] += xi * y
            for j in range(i, cols):
                xtx[i][j] += xi * x_std[j]

    for i in range(cols):
        for j in range(i):
            xtx[i][j] = xtx[j][i]
        xtx[i][i] += 1e-9 if i == 0 else (alpha + 1e-9)

    matrix = [xtx[i] + [xty[i]] for i in range(cols)]
    for col in range(cols):
        pivot = max(range(col, cols), key=lambda r: abs(matrix[r][col]))
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        divisor = matrix[col][col]
        if abs(divisor) < 1e-12:
            raise ValueError("Singular ridge system")
        matrix[col] = [v / divisor for v in matrix[col]]
        for r in range(cols):
            if r == col:
                continue
            factor = matrix[r][col]
            matrix[r] = [v - factor * pv for v, pv in zip(matrix[r], matrix[col])]

    w_std = [matrix[i][-1] for i in range(cols)]
    weights = [0.0] * cols
    weights[0] = w_std[0] - sum(w_std[j] * means[j] / stds[j] for j in range(1, cols))
    for j in range(1, cols):
        weights[j] = w_std[j] / stds[j]
    return weights


@dataclass(frozen=True)
class PriceIteration2Model:
    variant: str
    alpha: float | None
    base_model: object
    weights: tuple[float, ...]
    hour_offsets: dict[str, float]
    month_offsets: dict[str, float]

    def predict_batch(self, rows: list[dict]) -> list[float]:
        feats = build_iteration2_features(
            rows,
            variant=self.variant,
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


def fit_iteration2_candidate(
    train_rows: list[dict],
    base_model,
    variant: str,
    alpha: float | None = None,
) -> PriceIteration2Model:
    ordered = sorted(train_rows, key=lambda r: utc(r["ts"]))
    feats = build_iteration2_features(ordered, variant=variant)
    targets = [float(r["day_ahead_price"]) * 0.1 for r in ordered]

    if variant == "structure_linear_v2":
        weights = tuple(linear_regression(feats, targets))
    else:
        reg_alpha = 0.0 if alpha is None else float(alpha)
        weights = tuple(fit_ridge_standardized(feats, targets, reg_alpha))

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
    return PriceIteration2Model(variant, alpha, base_model, weights, hour_offsets, month_offsets)


def _evaluate_predictions(preds: list[float], actuals: list[float], ordered_rows: list[dict], high_thresh: float) -> dict:
    neg_idx = [i for i, a in enumerate(actuals) if a < 0.0]
    high_idx = [i for i, a in enumerate(actuals) if a >= high_thresh]
    eve_idx = [i for i, r in enumerate(ordered_rows) if 17 <= utc(r["ts"]).astimezone(BERLIN).hour <= 20]

    def _subset(idxs: list[int]) -> dict:
        return _compute_metrics([preds[i] for i in idxs], [actuals[i] for i in idxs])

    return {
        "overall": _compute_metrics(preds, actuals),
        "negative_price": _subset(neg_idx),
        "high_price": _subset(high_idx),
        "evening_peak": _subset(eve_idx),
    }


def select_candidate_on_inner_split(train_rows: list[dict], inner_train_fraction: float = 0.7) -> dict:
    """Select (variant, alpha) strictly inside train_rows using a chronological inner split."""
    inner_train, inner_val = chronological_split(train_rows, train_fraction=inner_train_fraction)
    inner_train_ord = sorted(inner_train, key=lambda r: utc(r["ts"]))
    inner_val_ord = sorted(inner_val, key=lambda r: utc(r["ts"]))

    inner_base = fit_merit_order(inner_train_ord, "inner-baseline-merit-order")
    inner_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in inner_train_ord], 0.9)
    val_actuals = [float(r["day_ahead_price"]) * 0.1 for r in inner_val_ord]

    base_val_preds = []
    for r in inner_val_ord:
        ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
        base_val_preds.append(inner_base.predict_price(r["ts"], ren, 0.0)["value"])
    base_metrics = _evaluate_predictions(base_val_preds, val_actuals, inner_val_ord, inner_p90)

    specs: list[tuple[str, float | None]] = [("structure_linear_v2", None)]
    for a in ALPHA_GRID:
        specs.append(("structure_ridge_v2", a))
    for a in HINGE_ALPHA_GRID:
        specs.append(("structure_capped_hinge_v2", a))

    candidates_inner: list[dict] = []
    for variant, alpha in specs:
        model = fit_iteration2_candidate(inner_train_ord, inner_base, variant=variant, alpha=alpha)
        preds = model.predict_batch(inner_val_ord)
        metrics = _evaluate_predictions(preds, val_actuals, inner_val_ord, inner_p90)
        candidates_inner.append({
            "variant": variant,
            "alpha": alpha,
            "metrics": metrics,
        })

    # Predeclared selection rule:
    # 1. Prefer candidates that do not worsen either extreme regime (negative_price, high_price) vs inner baseline.
    # 2. Among qualifying candidates (or all if none qualify on both), pick lowest inner_val overall MAE.
    base_neg_mae = base_metrics["negative_price"]["mae"]
    base_high_mae = base_metrics["high_price"]["mae"]

    qualifying = []
    for entry in candidates_inner:
        m = entry["metrics"]
        neg_ok = base_neg_mae is None or m["negative_price"]["mae"] is None or m["negative_price"]["mae"] <= base_neg_mae
        high_ok = base_high_mae is None or m["high_price"]["mae"] is None or m["high_price"]["mae"] <= base_high_mae
        if neg_ok and high_ok:
            qualifying.append(entry)

    pool = qualifying if qualifying else candidates_inner
    winner = min(
        pool,
        key=lambda e: (
            e["metrics"]["overall"]["mae"],
            e["metrics"]["high_price"]["mae"] if e["metrics"]["high_price"]["mae"] is not None else float("inf"),
            e["metrics"]["negative_price"]["mae"] if e["metrics"]["negative_price"]["mae"] is not None else float("inf"),
            e["variant"],
        ),
    )

    return {
        "inner_train_rows": len(inner_train_ord),
        "inner_val_rows": len(inner_val_ord),
        "inner_train_start": utc(inner_train_ord[0]["ts"]).isoformat(),
        "inner_train_end": utc(inner_train_ord[-1]["ts"]).isoformat(),
        "inner_val_start": utc(inner_val_ord[0]["ts"]).isoformat(),
        "inner_val_end": utc(inner_val_ord[-1]["ts"]).isoformat(),
        "inner_high_price_threshold_ct_kwh": round(inner_p90, 6),
        "baseline_inner_val": base_metrics,
        "candidates_inner_val": candidates_inner,
        "selected": {
            "variant": winner["variant"],
            "alpha": winner["alpha"],
            "qualified_both_extremes": bool(qualifying),
            "inner_val_metrics": winner["metrics"],
        },
    }


def evaluate_iteration2(
    train_rows: list[dict],
    holdout_rows: list[dict],
    inner_train_fraction: float = 0.7,
    measure_runtime: bool = True,
    include_bkl043_v1_reference: bool = False,
) -> dict:
    train_ord = sorted(train_rows, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout_rows, key=lambda r: utc(r["ts"]))

    # Step 1: Select strictly on inner split of train_ord (holdout_ord never passed)
    inner_selection = select_candidate_on_inner_split(train_ord, inner_train_fraction=inner_train_fraction)
    chosen_variant = inner_selection["selected"]["variant"]
    chosen_alpha = inner_selection["selected"]["alpha"]

    # Step 2: Refit baseline and chosen winner on full train_ord
    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    winner_model = fit_iteration2_candidate(train_ord, baseline_model, variant=chosen_variant, alpha=chosen_alpha)

    # Step 3: Evaluate once on untouched holdout_ord
    actuals = [float(r["day_ahead_price"]) * 0.1 for r in holdout_ord]
    train_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in train_ord], 0.9)

    base_preds = []
    for r in holdout_ord:
        ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
        base_preds.append(baseline_model.predict_price(r["ts"], ren, 0.0)["value"])
    winner_preds = winner_model.predict_batch(holdout_ord)

    v1_ref_metrics = None
    if include_bkl043_v1_reference:
        v1_model = fit_price_structure_candidate(train_ord, baseline_model)
        v1_preds = v1_model.predict_batch(holdout_ord)
        v1_ref_metrics = _evaluate_predictions(v1_preds, actuals, holdout_ord, train_p90)

    runtime_info = None
    if measure_runtime and len(holdout_ord) >= 672:
        sample_672 = holdout_ord[:672]
        base_times = []
        win_times = []
        for _ in range(50):
            t0 = time.perf_counter()
            for r in sample_672:
                ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
                baseline_model.predict_price(r["ts"], ren, 0.0)
            base_times.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            winner_model.predict_batch(sample_672)
            win_times.append((time.perf_counter() - t1) * 1000.0)

        runtime_info = {
            "points": 672,
            "runs": 50,
            "baseline_median_ms": round(statistics.median(base_times), 3),
            "baseline_mean_ms": round(statistics.mean(base_times), 3),
            "winner_median_ms": round(statistics.median(win_times), 3),
            "winner_mean_ms": round(statistics.mean(win_times), 3),
        }

    return {
        "train_rows": len(train_ord),
        "holdout_rows": len(holdout_ord),
        "train_start": utc(train_ord[0]["ts"]).isoformat(),
        "train_end": utc(train_ord[-1]["ts"]).isoformat(),
        "holdout_start": utc(holdout_ord[0]["ts"]).isoformat(),
        "holdout_end": utc(holdout_ord[-1]["ts"]).isoformat(),
        "high_price_threshold_ct_kwh": round(train_p90, 6),
        "inner_selection": inner_selection,
        "holdout_baseline": _evaluate_predictions(base_preds, actuals, holdout_ord, train_p90),
        "holdout_winner": _evaluate_predictions(winner_preds, actuals, holdout_ord, train_p90),
        "holdout_bkl043_v1_reference": v1_ref_metrics,
        "runtime_672": runtime_info,
    }


def main(argv: list[str] | None = None) -> int:
    parser = ArgumentParser(description="BKL-044 offline latest-revised price structure iteration 2")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--expected-sha256", type=str, default=EXPECTED_DB_SHA256)
    args = parser.parse_args(argv)

    sha_before = file_sha256(args.db)
    if sha_before != args.expected_sha256:
        raise SystemExit(f"DB SHA256 mismatch before run: {sha_before} != {args.expected_sha256}")

    price_rows, _ = load_joined_data(args.db)
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    result = evaluate_iteration2(
        train_rows,
        holdout_rows,
        inner_train_fraction=0.7,
        measure_runtime=True,
        include_bkl043_v1_reference=True,
    )

    sha_after = file_sha256(args.db)
    if sha_after != sha_before:
        raise SystemExit(f"DB SHA256 changed during run: {sha_after} != {sha_before}")

    output = {
        "disclaimer": "LATEST-REVISED offline historical ablation; NOT point-in-time operational skill proof.",
        "db_path": str(args.db),
        "db_size_bytes": args.db.stat().st_size,
        "db_sha256_before": sha_before,
        "db_sha256_after": sha_after,
        "result": result,
    }
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
