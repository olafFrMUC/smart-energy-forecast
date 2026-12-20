"""BKL-046 offline latest-revised ablation (Iteration 3) for regime-gated / bounded-delta price structure.

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof.
Candidates are selected strictly on an inner chronological train/val split
inside the 10,252-row training window; the 4,395-row holdout is evaluated once.
"""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import dataclass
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
    BERLIN,
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    chronological_split,
    file_sha256,
    load_joined_data,
    open_readonly_db,
)
from offline_price_iteration2 import (  # type: ignore[import-not-found]
    _evaluate_predictions,
    build_iteration2_features,
    fit_iteration2_candidate,
)

BASE_STRUCTURE_VARIANT = "structure_capped_hinge_v2"
BASE_STRUCTURE_ALPHA = 1000.0

GATE_QUANTILE_GRID: tuple[tuple[float, float], ...] = (
    (0.05, 0.90),
    (0.10, 0.90),
    (0.10, 0.85),
    (0.15, 0.85),
)
DELTA_MAX_GRID: tuple[float, ...] = (0.5, 1.0, 2.0, 3.0)
BOUNDED_TAIL_GATE_OPTIONS: tuple[tuple[float, float] | None, ...] = (
    None,
    (0.10, 0.90),
)


def predict_baseline_batch(base_model, rows: list[dict]) -> list[float]:
    preds: list[float] = []
    for r in rows:
        ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
        preds.append(float(base_model.predict_price(r["ts"], ren, 0.0)["value"]))
    return preds


@dataclass(frozen=True)
class PriceIteration3Model:
    variant: str
    base_model: object
    struct_model: object | None
    low_q: float | None = None
    high_q: float | None = None
    low_cutoff: float | None = None
    high_cutoff: float | None = None
    delta_max: float | None = None

    def predict_batch(self, rows: list[dict]) -> list[float]:
        base_preds = predict_baseline_batch(self.base_model, rows)
        if self.variant == "unchanged_baseline" or self.struct_model is None:
            return base_preds

        struct_preds = self.struct_model.predict_batch(rows)
        out: list[float] = []

        if self.variant == "regime_gated_structure_v3":
            assert self.low_cutoff is not None and self.high_cutoff is not None
            for b_pred, s_pred in zip(base_preds, struct_preds):
                if b_pred < self.low_cutoff or b_pred >= self.high_cutoff:
                    out.append(b_pred)
                else:
                    out.append(s_pred)
            return out

        if self.variant == "bounded_delta_structure_v3":
            assert self.delta_max is not None
            for b_pred, s_pred in zip(base_preds, struct_preds):
                if (
                    self.low_cutoff is not None
                    and self.high_cutoff is not None
                    and (b_pred < self.low_cutoff or b_pred >= self.high_cutoff)
                ):
                    out.append(b_pred)
                    continue
                delta = s_pred - b_pred
                if delta > self.delta_max:
                    delta = self.delta_max
                elif delta < -self.delta_max:
                    delta = -self.delta_max
                out.append(b_pred + delta)
            return out

        raise ValueError(f"Unknown iteration3 variant: {self.variant}")


def fit_iteration3_candidate(
    train_rows: list[dict],
    base_model,
    variant: str,
    low_q: float | None = None,
    high_q: float | None = None,
    delta_max: float | None = None,
    struct_model=None,
    base_train_preds: list[float] | None = None,
) -> PriceIteration3Model:
    if variant == "unchanged_baseline":
        return PriceIteration3Model(variant="unchanged_baseline", base_model=base_model, struct_model=None)

    ordered = sorted(train_rows, key=lambda r: utc(r["ts"]))
    if struct_model is None:
        struct_model = fit_iteration2_candidate(
            ordered,
            base_model,
            variant=BASE_STRUCTURE_VARIANT,
            alpha=BASE_STRUCTURE_ALPHA,
        )

    low_cutoff: float | None = None
    high_cutoff: float | None = None
    if low_q is not None and high_q is not None:
        if base_train_preds is None:
            base_train_preds = predict_baseline_batch(base_model, ordered)
        low_cutoff = float(quantile(base_train_preds, low_q))
        high_cutoff = float(quantile(base_train_preds, high_q))

    if variant == "regime_gated_structure_v3":
        if low_cutoff is None or high_cutoff is None:
            raise ValueError("regime_gated_structure_v3 requires low_q and high_q")
        return PriceIteration3Model(
            variant=variant,
            base_model=base_model,
            struct_model=struct_model,
            low_q=low_q,
            high_q=high_q,
            low_cutoff=low_cutoff,
            high_cutoff=high_cutoff,
        )

    if variant == "bounded_delta_structure_v3":
        if delta_max is None or delta_max < 0.0:
            raise ValueError("bounded_delta_structure_v3 requires non-negative delta_max")
        return PriceIteration3Model(
            variant=variant,
            base_model=base_model,
            struct_model=struct_model,
            low_q=low_q,
            high_q=high_q,
            low_cutoff=low_cutoff,
            high_cutoff=high_cutoff,
            delta_max=float(delta_max),
        )

    raise ValueError(f"Unknown iteration3 variant: {variant}")


def select_candidate_on_inner_split(train_rows: list[dict], inner_train_fraction: float = 0.7) -> dict:
    """Select candidate strictly inside train_rows using a chronological inner split."""
    inner_train, inner_val = chronological_split(train_rows, train_fraction=inner_train_fraction)
    inner_train_ord = sorted(inner_train, key=lambda r: utc(r["ts"]))
    inner_val_ord = sorted(inner_val, key=lambda r: utc(r["ts"]))

    inner_base = fit_merit_order(inner_train_ord, "inner-baseline-merit-order")
    inner_struct = fit_iteration2_candidate(
        inner_train_ord,
        inner_base,
        variant=BASE_STRUCTURE_VARIANT,
        alpha=BASE_STRUCTURE_ALPHA,
    )
    inner_base_train_preds = predict_baseline_batch(inner_base, inner_train_ord)
    inner_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in inner_train_ord], 0.9)
    val_actuals = [float(r["day_ahead_price"]) * 0.1 for r in inner_val_ord]

    base_val_preds = predict_baseline_batch(inner_base, inner_val_ord)
    base_metrics = _evaluate_predictions(base_val_preds, val_actuals, inner_val_ord, inner_p90)

    specs: list[dict] = [{"variant": "unchanged_baseline", "low_q": None, "high_q": None, "delta_max": None}]
    for lq, hq in GATE_QUANTILE_GRID:
        specs.append({"variant": "regime_gated_structure_v3", "low_q": lq, "high_q": hq, "delta_max": None})
    for dmax in DELTA_MAX_GRID:
        for tg in BOUNDED_TAIL_GATE_OPTIONS:
            lq, hq = (None, None) if tg is None else tg
            specs.append({"variant": "bounded_delta_structure_v3", "low_q": lq, "high_q": hq, "delta_max": dmax})

    candidates_inner: list[dict] = []
    for spec in specs:
        model = fit_iteration3_candidate(
            inner_train_ord,
            inner_base,
            variant=spec["variant"],
            low_q=spec["low_q"],
            high_q=spec["high_q"],
            delta_max=spec["delta_max"],
            struct_model=inner_struct,
            base_train_preds=inner_base_train_preds,
        )
        preds = model.predict_batch(inner_val_ord)
        metrics = _evaluate_predictions(preds, val_actuals, inner_val_ord, inner_p90)
        candidates_inner.append({
            "variant": spec["variant"],
            "low_q": spec["low_q"],
            "high_q": spec["high_q"],
            "delta_max": spec["delta_max"],
            "low_cutoff": None if model.low_cutoff is None else round(model.low_cutoff, 6),
            "high_cutoff": None if model.high_cutoff is None else round(model.high_cutoff, 6),
            "metrics": metrics,
        })

    base_neg_mae = base_metrics["negative_price"]["mae"]
    base_high_mae = base_metrics["high_price"]["mae"]

    qualifying: list[dict] = []
    qualifying_non_baseline: list[dict] = []
    for entry in candidates_inner:
        m = entry["metrics"]
        neg_ok = base_neg_mae is None or m["negative_price"]["mae"] is None or m["negative_price"]["mae"] <= base_neg_mae
        high_ok = base_high_mae is None or m["high_price"]["mae"] is None or m["high_price"]["mae"] <= base_high_mae
        if neg_ok and high_ok:
            qualifying.append(entry)
            if entry["variant"] != "unchanged_baseline":
                qualifying_non_baseline.append(entry)

    def _sort_key(e: dict) -> tuple:
        return (
            e["metrics"]["overall"]["mae"],
            e["metrics"]["high_price"]["mae"] if e["metrics"]["high_price"]["mae"] is not None else float("inf"),
            e["metrics"]["negative_price"]["mae"] if e["metrics"]["negative_price"]["mae"] is not None else float("inf"),
            0 if e["variant"] != "unchanged_baseline" else 1,
            e["variant"],
            str(e["low_q"]),
            str(e["high_q"]),
            str(e["delta_max"]),
        )

    pool = qualifying if qualifying else candidates_inner
    winner = min(pool, key=_sort_key)

    non_baseline = [e for e in candidates_inner if e["variant"] != "unchanged_baseline"]
    best_non_baseline = min(non_baseline, key=_sort_key)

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
        "qualified_non_baseline_count": len(qualifying_non_baseline),
        "best_non_baseline_overall": best_non_baseline,
        "selected": {
            "variant": winner["variant"],
            "low_q": winner["low_q"],
            "high_q": winner["high_q"],
            "delta_max": winner["delta_max"],
            "low_cutoff": winner["low_cutoff"],
            "high_cutoff": winner["high_cutoff"],
            "qualified_both_extremes": bool(qualifying),
            "inner_val_metrics": winner["metrics"],
        },
    }


def evaluate_iteration3(
    train_rows: list[dict],
    holdout_rows: list[dict],
    inner_train_fraction: float = 0.7,
    measure_runtime: bool = True,
) -> dict:
    train_ord = sorted(train_rows, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout_rows, key=lambda r: utc(r["ts"]))

    inner_selection = select_candidate_on_inner_split(train_ord, inner_train_fraction=inner_train_fraction)
    sel = inner_selection["selected"]

    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    winner_model = fit_iteration3_candidate(
        train_ord,
        baseline_model,
        variant=sel["variant"],
        low_q=sel["low_q"],
        high_q=sel["high_q"],
        delta_max=sel["delta_max"],
    )

    actuals = [float(r["day_ahead_price"]) * 0.1 for r in holdout_ord]
    train_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in train_ord], 0.9)

    base_preds = predict_baseline_batch(baseline_model, holdout_ord)
    winner_preds = winner_model.predict_batch(holdout_ord)

    runtime_info = None
    if measure_runtime and len(holdout_ord) >= 672:
        sample_672 = holdout_ord[:672]
        base_times = []
        win_times = []
        for _ in range(50):
            t0 = time.perf_counter()
            predict_baseline_batch(baseline_model, sample_672)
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
        "runtime_672": runtime_info,
    }


def main(argv: list[str] | None = None) -> int:
    parser = ArgumentParser(description="BKL-046 offline latest-revised price structure iteration 3")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--expected-sha256", type=str, default=EXPECTED_DB_SHA256)
    args = parser.parse_args(argv)

    sha_before = file_sha256(args.db)
    if sha_before != args.expected_sha256:
        raise SystemExit(f"DB SHA256 mismatch before run: {sha_before} != {args.expected_sha256}")

    price_rows, _ = load_joined_data(args.db)
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    result = evaluate_iteration3(
        train_rows,
        holdout_rows,
        inner_train_fraction=0.7,
        measure_runtime=True,
    )

    sha_after = file_sha256(args.db)
    if sha_after != args.expected_sha256:
        raise SystemExit(f"DB SHA256 mismatch after run: {sha_after} != {args.expected_sha256}")

    payload = {
        "disclaimer": "LATEST-REVISED offline historical ablation only (not point-in-time operational skill).",
        "db_path": str(args.db),
        "db_bytes": args.db.stat().st_size,
        "db_sha256_before": sha_before,
        "db_sha256_after": sha_after,
        "result": result,
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
