"""BKL-047 offline latest-revised ablation for 3-regime price model (A1) and causal 7d/14d anchor + weekday/weekend profile (A2).

Read-only evaluation on src/backend/var/history-2024-2026.db.
NOT a point-in-time operational skill proof.
All variants and hyperparameters are selected strictly on an inner chronological
7,176 / 3,076 split inside the 10,252-row training window; the 4,395-row holdout
is evaluated once.
"""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import dataclass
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
from app.merit_order import DEFAULT_STACK, dispatch  # type: ignore[import-not-found]
from offline_price_co2_ablation import (  # type: ignore[import-not-found]
    BERLIN,
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    _north_south_wind,
    chronological_split,
    file_sha256,
    load_joined_data,
    open_readonly_db,
)
from offline_price_iteration2 import (  # type: ignore[import-not-found]
    _evaluate_predictions,
    fit_ridge_standardized,
)

REGIME_QUANTILE_GRID: tuple[tuple[float, float], ...] = ((0.15, 0.85), (0.10, 0.90))
ALPHA_NORMAL_GRID: tuple[float, ...] = (100.0, 500.0, 1000.0)
ALPHA_EXTREME_GRID: tuple[float, ...] = (100.0, 500.0)
ANCHOR_WINDOW_GRID: tuple[int, ...] = (7, 14)
ANCHOR_WEIGHT_GRID: tuple[float, ...] = (0.5, 0.75, 1.0)
ANCHOR_LAG_HOURS = 24


def predict_baseline_batch(base_model, rows: list[dict]) -> list[float]:
    preds: list[float] = []
    for r in rows:
        ren = float(r["wind_onshore"]) + float(r["wind_offshore"]) + float(r["solar"])
        preds.append(float(base_model.predict_price(r["ts"], ren, 0.0)["value"]))
    return preds


def _compute_residuals_and_features(
    rows: list[dict],
    load_predictor=None,
    mean_biomass: float = 0.0,
    mean_hydro: float = 0.0,
) -> tuple[list[float], list[list[float]], list[list[float]]]:
    """Compute strictly causal residuals, extreme-regime (3-col) and normal-regime (9-col) features."""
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

    extreme_feats: list[list[float]] = []
    normal_feats: list[list[float]] = []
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
        wind_log_ratio = 0.0 if (wind_n < 0.0 or wind_s < 0.0) else __import__("math").log((wind_n + 1.0) / (wind_s + 1.0))
        merit = dispatch(res_i, DEFAULT_STACK, -5.0, 30.0)["merit_cost_ct_kwh"]

        ext_row = [1.0, merit, res_i / 10000.0]
        norm_row = [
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
        extreme_feats.append(ext_row)
        normal_feats.append(norm_row)

    return residuals, extreme_feats, normal_feats


def compute_causal_rolling_anchors(
    rows: list[dict],
    raw_preds: list[float],
    window_days: int,
    lag_hours: int = ANCHOR_LAG_HOURS,
    origin_ts: datetime | None = None,
) -> list[float]:
    """Compute strictly causal rolling mean residual-error anchor over [t - window_days, t - lag_hours].

    Prices at > t - lag_hours (including target t itself and all future timestamps) are NEVER accessed.
    If origin_ts is provided, prices > origin_ts are also excluded.
    """
    if len(rows) != len(raw_preds):
        raise ValueError("rows and raw_preds must have equal length")
    if not rows:
        return []

    indexed = sorted(enumerate(zip(rows, raw_preds)), key=lambda item: utc(item[1][0]["ts"]))
    timestamps = [utc(r["ts"]) for _, (r, _) in indexed]
    errors = [float(r["day_ahead_price"]) * 0.1 - float(pred) for _, (r, pred) in indexed]

    win_delta = timedelta(days=window_days)
    lag_delta = timedelta(hours=lag_hours)
    origin_utc = utc(origin_ts) if origin_ts is not None else None

    anchors_sorted = [0.0] * len(indexed)
    left = 0
    right = 0
    win_sum = 0.0

    for i, ts in enumerate(timestamps):
        upper = ts - lag_delta
        if origin_utc is not None and origin_utc < upper:
            upper = origin_utc
        lower = ts - win_delta

        while right < len(timestamps) and timestamps[right] <= upper:
            win_sum += errors[right]
            right += 1
        while left < right and timestamps[left] < lower:
            win_sum -= errors[left]
            left += 1

        count = right - left
        anchors_sorted[i] = (win_sum / count) if count > 0 else 0.0

    anchors_out = [0.0] * len(indexed)
    for sorted_pos, (orig_idx, _) in enumerate(indexed):
        anchors_out[orig_idx] = anchors_sorted[sorted_pos]
    return anchors_out


def _day_type(ts: datetime) -> str:
    local = utc(ts).astimezone(BERLIN)
    return "weekend" if local.weekday() >= 5 else "weekday"


@dataclass(frozen=True)
class ThreeRegimeModel:
    variant: str
    base_model: object
    low_q: float
    high_q: float
    low_cutoff: float
    high_cutoff: float
    alpha_normal: float
    alpha_extreme: float
    weights_low: tuple[float, ...]
    weights_normal: tuple[float, ...]
    weights_high: tuple[float, ...]
    hour_offsets: dict[str, float]
    month_offsets: dict[str, float]

    def predict_batch(self, rows: list[dict], history_rows: list[dict] | None = None) -> list[float]:
        del history_rows
        residuals, extreme_feats, normal_feats = _compute_residuals_and_features(
            rows,
            load_predictor=self.base_model.predict_load,
            mean_biomass=self.base_model.mean_biomass,
            mean_hydro=self.base_model.mean_hydro,
        )
        preds: list[float] = []
        for r, res_i, ext_f, norm_f in zip(rows, residuals, extreme_feats, normal_feats):
            local = utc(r["ts"]).astimezone(BERLIN)
            if res_i <= self.low_cutoff:
                raw = sum(w * x for w, x in zip(self.weights_low, ext_f))
            elif res_i > self.high_cutoff:
                raw = sum(w * x for w, x in zip(self.weights_high, ext_f))
            else:
                raw = sum(w * x for w, x in zip(self.weights_normal, norm_f))
            val = raw + self.hour_offsets.get(str(local.hour), 0.0) + self.month_offsets.get(str(local.month), 0.0)
            preds.append(val)
        return preds


@dataclass(frozen=True)
class CausalAnchorCalendarModel:
    variant: str
    base_model: object
    window_days: int
    anchor_weight: float
    weekday_hour_offsets: dict[tuple[str, int], float]

    def predict_without_anchor(self, rows: list[dict]) -> list[float]:
        base_preds = predict_baseline_batch(self.base_model, rows)
        out: list[float] = []
        for r, bp in zip(rows, base_preds):
            local = utc(r["ts"]).astimezone(BERLIN)
            dt = "weekend" if local.weekday() >= 5 else "weekday"
            out.append(bp + self.weekday_hour_offsets.get((dt, local.hour), 0.0))
        return out

    def predict_batch(
        self,
        rows: list[dict],
        history_rows: list[dict] | None = None,
        origin_ts: datetime | None = None,
    ) -> list[float]:
        eval_raw = self.predict_without_anchor(rows)
        if history_rows is None:
            anchors = compute_causal_rolling_anchors(
                rows, eval_raw, window_days=self.window_days, lag_hours=ANCHOR_LAG_HOURS, origin_ts=origin_ts
            )
            return [p + self.anchor_weight * a for p, a in zip(eval_raw, anchors)]

        hist_raw = self.predict_without_anchor(history_rows)
        hist_anchors = compute_causal_rolling_anchors(
            history_rows, hist_raw, window_days=self.window_days, lag_hours=ANCHOR_LAG_HOURS, origin_ts=origin_ts
        )
        anchor_by_ts = {utc(r["ts"]): a for r, a in zip(history_rows, hist_anchors)}
        return [p + self.anchor_weight * anchor_by_ts.get(utc(r["ts"]), 0.0) for r, p in zip(rows, eval_raw)]


@dataclass(frozen=True)
class ThreeRegimeAnchoredModel:
    variant: str
    base_model: object
    low_q: float
    high_q: float
    low_cutoff: float
    high_cutoff: float
    alpha_normal: float
    alpha_extreme: float
    window_days: int
    anchor_weight: float
    weights_low: tuple[float, ...]
    weights_normal: tuple[float, ...]
    weights_high: tuple[float, ...]
    weekday_hour_offsets: dict[tuple[str, int], float]
    month_offsets: dict[str, float]

    def predict_without_anchor(self, rows: list[dict]) -> list[float]:
        residuals, extreme_feats, normal_feats = _compute_residuals_and_features(
            rows,
            load_predictor=self.base_model.predict_load,
            mean_biomass=self.base_model.mean_biomass,
            mean_hydro=self.base_model.mean_hydro,
        )
        out: list[float] = []
        for r, res_i, ext_f, norm_f in zip(rows, residuals, extreme_feats, normal_feats):
            local = utc(r["ts"]).astimezone(BERLIN)
            dt = "weekend" if local.weekday() >= 5 else "weekday"
            if res_i <= self.low_cutoff:
                raw = sum(w * x for w, x in zip(self.weights_low, ext_f))
            elif res_i > self.high_cutoff:
                raw = sum(w * x for w, x in zip(self.weights_high, ext_f))
            else:
                raw = sum(w * x for w, x in zip(self.weights_normal, norm_f))
            val = (
                raw
                + self.weekday_hour_offsets.get((dt, local.hour), 0.0)
                + self.month_offsets.get(str(local.month), 0.0)
            )
            out.append(val)
        return out

    def predict_batch(
        self,
        rows: list[dict],
        history_rows: list[dict] | None = None,
        origin_ts: datetime | None = None,
    ) -> list[float]:
        eval_raw = self.predict_without_anchor(rows)
        if history_rows is None:
            anchors = compute_causal_rolling_anchors(
                rows, eval_raw, window_days=self.window_days, lag_hours=ANCHOR_LAG_HOURS, origin_ts=origin_ts
            )
            return [p + self.anchor_weight * a for p, a in zip(eval_raw, anchors)]

        hist_raw = self.predict_without_anchor(history_rows)
        hist_anchors = compute_causal_rolling_anchors(
            history_rows, hist_raw, window_days=self.window_days, lag_hours=ANCHOR_LAG_HOURS, origin_ts=origin_ts
        )
        anchor_by_ts = {utc(r["ts"]): a for r, a in zip(history_rows, hist_anchors)}
        return [p + self.anchor_weight * anchor_by_ts.get(utc(r["ts"]), 0.0) for r, p in zip(rows, eval_raw)]


def _fit_three_regime_weights(
    ordered: list[dict],
    low_q: float,
    high_q: float,
    alpha_normal: float,
    alpha_extreme: float,
) -> tuple[float, float, tuple[float, ...], tuple[float, ...], tuple[float, ...], list[float]]:
    residuals, extreme_feats, normal_feats = _compute_residuals_and_features(ordered)
    targets = [float(r["day_ahead_price"]) * 0.1 for r in ordered]
    low_cutoff = float(quantile(residuals, low_q))
    high_cutoff = float(quantile(residuals, high_q))

    low_x, low_y = [], []
    norm_x, norm_y = [], []
    high_x, high_y = [], []
    regime_tags: list[str] = []

    for res_i, ext_f, norm_f, y in zip(residuals, extreme_feats, normal_feats, targets):
        if res_i <= low_cutoff:
            low_x.append(ext_f)
            low_y.append(y)
            regime_tags.append("low")
        elif res_i > high_cutoff:
            high_x.append(ext_f)
            high_y.append(y)
            regime_tags.append("high")
        else:
            norm_x.append(norm_f)
            norm_y.append(y)
            regime_tags.append("normal")

    w_norm = tuple(fit_ridge_standardized(norm_x, norm_y, alpha_normal))
    w_low = tuple(fit_ridge_standardized(low_x, low_y, alpha_extreme)) if len(low_x) >= 3 else w_norm[:3]
    w_high = tuple(fit_ridge_standardized(high_x, high_y, alpha_extreme)) if len(high_x) >= 3 else w_norm[:3]

    raw_preds: list[float] = []
    for tag, ext_f, norm_f in zip(regime_tags, extreme_feats, normal_feats):
        if tag == "low":
            raw_preds.append(sum(w * x for w, x in zip(w_low, ext_f)))
        elif tag == "high":
            raw_preds.append(sum(w * x for w, x in zip(w_high, ext_f)))
        else:
            raw_preds.append(sum(w * x for w, x in zip(w_norm, norm_f)))

    return low_cutoff, high_cutoff, w_low, w_norm, w_high, raw_preds


def fit_a1_candidate(
    train_rows: list[dict],
    base_model,
    low_q: float = 0.15,
    high_q: float = 0.85,
    alpha_normal: float = 500.0,
    alpha_extreme: float = 500.0,
) -> ThreeRegimeModel:
    ordered = sorted(train_rows, key=lambda r: utc(r["ts"]))
    low_cutoff, high_cutoff, w_low, w_norm, w_high, raw_preds = _fit_three_regime_weights(
        ordered, low_q=low_q, high_q=high_q, alpha_normal=alpha_normal, alpha_extreme=alpha_extreme
    )
    targets = [float(r["day_ahead_price"]) * 0.1 for r in ordered]

    hour_groups: dict[int, list[float]] = {}
    month_groups: dict[int, list[float]] = {}
    for r, raw, target in zip(ordered, raw_preds, targets):
        local = utc(r["ts"]).astimezone(BERLIN)
        err = target - raw
        hour_groups.setdefault(local.hour, []).append(err)
        month_groups.setdefault(local.month, []).append(err)

    hour_offsets = {str(k): sum(v) / len(v) for k, v in hour_groups.items()}
    month_offsets = {str(k): sum(v) / len(v) for k, v in month_groups.items()}

    return ThreeRegimeModel(
        variant="three_regime_structure_v1",
        base_model=base_model,
        low_q=low_q,
        high_q=high_q,
        low_cutoff=low_cutoff,
        high_cutoff=high_cutoff,
        alpha_normal=alpha_normal,
        alpha_extreme=alpha_extreme,
        weights_low=w_low,
        weights_normal=w_norm,
        weights_high=w_high,
        hour_offsets=hour_offsets,
        month_offsets=month_offsets,
    )


def fit_a2_candidate(
    train_rows: list[dict],
    base_model,
    window_days: int = 7,
    anchor_weight: float = 1.0,
) -> CausalAnchorCalendarModel:
    ordered = sorted(train_rows, key=lambda r: utc(r["ts"]))
    base_preds = predict_baseline_batch(base_model, ordered)
    targets = [float(r["day_ahead_price"]) * 0.1 for r in ordered]

    wk_groups: dict[tuple[str, int], list[float]] = {}
    for r, bp, target in zip(ordered, base_preds, targets):
        local = utc(r["ts"]).astimezone(BERLIN)
        dt = "weekend" if local.weekday() >= 5 else "weekday"
        wk_groups.setdefault((dt, local.hour), []).append(target - bp)

    weekday_hour_offsets = {k: sum(v) / len(v) for k, v in wk_groups.items()}
    return CausalAnchorCalendarModel(
        variant="causal_anchor_calendar_v1",
        base_model=base_model,
        window_days=window_days,
        anchor_weight=anchor_weight,
        weekday_hour_offsets=weekday_hour_offsets,
    )


def fit_a1_a2_candidate(
    train_rows: list[dict],
    base_model,
    low_q: float = 0.15,
    high_q: float = 0.85,
    alpha_normal: float = 500.0,
    alpha_extreme: float = 500.0,
    window_days: int = 7,
    anchor_weight: float = 1.0,
) -> ThreeRegimeAnchoredModel:
    ordered = sorted(train_rows, key=lambda r: utc(r["ts"]))
    low_cutoff, high_cutoff, w_low, w_norm, w_high, raw_preds = _fit_three_regime_weights(
        ordered, low_q=low_q, high_q=high_q, alpha_normal=alpha_normal, alpha_extreme=alpha_extreme
    )
    targets = [float(r["day_ahead_price"]) * 0.1 for r in ordered]

    wk_groups: dict[tuple[str, int], list[float]] = {}
    month_groups: dict[int, list[float]] = {}
    for r, raw, target in zip(ordered, raw_preds, targets):
        local = utc(r["ts"]).astimezone(BERLIN)
        dt = "weekend" if local.weekday() >= 5 else "weekday"
        err = target - raw
        wk_groups.setdefault((dt, local.hour), []).append(err)
        month_groups.setdefault(local.month, []).append(err)

    weekday_hour_offsets = {k: sum(v) / len(v) for k, v in wk_groups.items()}
    month_offsets = {str(k): sum(v) / len(v) for k, v in month_groups.items()}

    return ThreeRegimeAnchoredModel(
        variant="three_regime_anchored_v1",
        base_model=base_model,
        low_q=low_q,
        high_q=high_q,
        low_cutoff=low_cutoff,
        high_cutoff=high_cutoff,
        alpha_normal=alpha_normal,
        alpha_extreme=alpha_extreme,
        window_days=window_days,
        anchor_weight=anchor_weight,
        weights_low=w_low,
        weights_normal=w_norm,
        weights_high=w_high,
        weekday_hour_offsets=weekday_hour_offsets,
        month_offsets=month_offsets,
    )


def _pick_best_entry(entries: list[dict], base_neg_mae: float | None, base_high_mae: float | None) -> tuple[dict, bool]:
    qualifying = []
    for entry in entries:
        m = entry["metrics"]
        neg_ok = base_neg_mae is None or m["negative_price"]["mae"] is None or m["negative_price"]["mae"] <= base_neg_mae
        high_ok = base_high_mae is None or m["high_price"]["mae"] is None or m["high_price"]["mae"] <= base_high_mae
        if neg_ok and high_ok:
            qualifying.append(entry)

    pool = qualifying if qualifying else entries
    winner = min(
        pool,
        key=lambda e: (
            e["metrics"]["overall"]["mae"],
            e["metrics"]["high_price"]["mae"] if e["metrics"]["high_price"]["mae"] is not None else float("inf"),
            e["metrics"]["negative_price"]["mae"] if e["metrics"]["negative_price"]["mae"] is not None else float("inf"),
            0 if e["family"] != "unchanged_baseline" else 1,
            e["family"],
            json.dumps(e["params"], sort_keys=True),
        ),
    )
    return winner, bool(qualifying)


def select_candidate_on_inner_split(train_rows: list[dict], inner_train_fraction: float = 0.7) -> dict:
    """Select best hyperparameters per family and overall winner strictly on inner_val."""
    inner_train, inner_val = chronological_split(train_rows, train_fraction=inner_train_fraction)
    inner_train_ord = sorted(inner_train, key=lambda r: utc(r["ts"]))
    inner_val_ord = sorted(inner_val, key=lambda r: utc(r["ts"]))
    inner_history_ord = inner_train_ord + inner_val_ord

    inner_base = fit_merit_order(inner_train_ord, "inner-baseline-merit-order")
    inner_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in inner_train_ord], 0.9)
    val_actuals = [float(r["day_ahead_price"]) * 0.1 for r in inner_val_ord]

    base_val_preds = predict_baseline_batch(inner_base, inner_val_ord)
    base_metrics = _evaluate_predictions(base_val_preds, val_actuals, inner_val_ord, inner_p90)
    base_neg_mae = base_metrics["negative_price"]["mae"]
    base_high_mae = base_metrics["high_price"]["mae"]

    all_entries: list[dict] = [
        {
            "family": "unchanged_baseline",
            "variant": "unchanged_baseline",
            "params": {},
            "metrics": base_metrics,
        }
    ]

    # A1 grid
    a1_entries: list[dict] = []
    for lq, hq in REGIME_QUANTILE_GRID:
        for a_norm in ALPHA_NORMAL_GRID:
            for a_ext in ALPHA_EXTREME_GRID:
                m = fit_a1_candidate(
                    inner_train_ord,
                    inner_base,
                    low_q=lq,
                    high_q=hq,
                    alpha_normal=a_norm,
                    alpha_extreme=a_ext,
                )
                preds = m.predict_batch(inner_val_ord)
                metrics = _evaluate_predictions(preds, val_actuals, inner_val_ord, inner_p90)
                entry = {
                    "family": "A1",
                    "variant": m.variant,
                    "params": {
                        "low_q": lq,
                        "high_q": hq,
                        "alpha_normal": a_norm,
                        "alpha_extreme": a_ext,
                    },
                    "metrics": metrics,
                }
                a1_entries.append(entry)
                all_entries.append(entry)

    # A2 grid
    a2_entries: list[dict] = []
    for w_days in ANCHOR_WINDOW_GRID:
        for a_weight in ANCHOR_WEIGHT_GRID:
            m = fit_a2_candidate(inner_train_ord, inner_base, window_days=w_days, anchor_weight=a_weight)
            preds = m.predict_batch(inner_val_ord, history_rows=inner_history_ord)
            metrics = _evaluate_predictions(preds, val_actuals, inner_val_ord, inner_p90)
            entry = {
                "family": "A2",
                "variant": m.variant,
                "params": {"window_days": w_days, "anchor_weight": a_weight},
                "metrics": metrics,
            }
            a2_entries.append(entry)
            all_entries.append(entry)

    # A1+A2 grid
    a1_a2_entries: list[dict] = []
    for lq, hq in REGIME_QUANTILE_GRID:
        for a_norm in ALPHA_NORMAL_GRID:
            for w_days in ANCHOR_WINDOW_GRID:
                for a_weight in ANCHOR_WEIGHT_GRID:
                    m = fit_a1_a2_candidate(
                        inner_train_ord,
                        inner_base,
                        low_q=lq,
                        high_q=hq,
                        alpha_normal=a_norm,
                        alpha_extreme=500.0,
                        window_days=w_days,
                        anchor_weight=a_weight,
                    )
                    preds = m.predict_batch(inner_val_ord, history_rows=inner_history_ord)
                    metrics = _evaluate_predictions(preds, val_actuals, inner_val_ord, inner_p90)
                    entry = {
                        "family": "A1+A2",
                        "variant": m.variant,
                        "params": {
                            "low_q": lq,
                            "high_q": hq,
                            "alpha_normal": a_norm,
                            "alpha_extreme": 500.0,
                            "window_days": w_days,
                            "anchor_weight": a_weight,
                        },
                        "metrics": metrics,
                    }
                    a1_a2_entries.append(entry)
                    all_entries.append(entry)

    best_a1, a1_qual = _pick_best_entry(a1_entries, base_neg_mae, base_high_mae)
    best_a2, a2_qual = _pick_best_entry(a2_entries, base_neg_mae, base_high_mae)
    best_a1_a2, a1_a2_qual = _pick_best_entry(a1_a2_entries, base_neg_mae, base_high_mae)
    overall_winner, overall_qual = _pick_best_entry(all_entries, base_neg_mae, base_high_mae)

    qualifying_non_baseline_count = sum(
        1
        for e in all_entries
        if e["family"] != "unchanged_baseline"
        and (base_neg_mae is None or e["metrics"]["negative_price"]["mae"] is None or e["metrics"]["negative_price"]["mae"] <= base_neg_mae)
        and (base_high_mae is None or e["metrics"]["high_price"]["mae"] is None or e["metrics"]["high_price"]["mae"] <= base_high_mae)
    )

    return {
        "inner_train_rows": len(inner_train_ord),
        "inner_val_rows": len(inner_val_ord),
        "inner_train_start": utc(inner_train_ord[0]["ts"]).isoformat(),
        "inner_train_end": utc(inner_train_ord[-1]["ts"]).isoformat(),
        "inner_val_start": utc(inner_val_ord[0]["ts"]).isoformat(),
        "inner_val_end": utc(inner_val_ord[-1]["ts"]).isoformat(),
        "inner_high_price_threshold_ct_kwh": round(inner_p90, 6),
        "total_non_baseline_candidates": len(all_entries) - 1,
        "qualified_non_baseline_count": qualifying_non_baseline_count,
        "baseline_inner_val": base_metrics,
        "best_by_family": {
            "A1": {**best_a1, "qualified_both_extremes": a1_qual},
            "A2": {**best_a2, "qualified_both_extremes": a2_qual},
            "A1+A2": {**best_a1_a2, "qualified_both_extremes": a1_a2_qual},
        },
        "selected": {
            **overall_winner,
            "qualified_both_extremes": overall_qual,
        },
    }


def evaluate_regime_anchor(
    train_rows: list[dict],
    holdout_rows: list[dict],
    inner_train_fraction: float = 0.7,
    measure_runtime: bool = True,
) -> dict:
    train_ord = sorted(train_rows, key=lambda r: utc(r["ts"]))
    holdout_ord = sorted(holdout_rows, key=lambda r: utc(r["ts"]))
    full_history_ord = train_ord + holdout_ord

    # Step 1: Select strictly on inner split of train_ord (holdout_ord never accessed)
    inner_selection = select_candidate_on_inner_split(train_ord, inner_train_fraction=inner_train_fraction)
    best_a1_params = inner_selection["best_by_family"]["A1"]["params"]
    best_a2_params = inner_selection["best_by_family"]["A2"]["params"]
    best_a1_a2_params = inner_selection["best_by_family"]["A1+A2"]["params"]

    # Step 2: Refit baseline + best A1 + best A2 + best A1+A2 on all train_ord
    baseline_model = fit_merit_order(train_ord, "baseline-merit-order")
    a1_model = fit_a1_candidate(train_ord, baseline_model, **best_a1_params)
    a2_model = fit_a2_candidate(train_ord, baseline_model, **best_a2_params)
    a1_a2_model = fit_a1_a2_candidate(train_ord, baseline_model, **best_a1_a2_params)

    # Step 3: Evaluate once on untouched holdout_ord
    actuals = [float(r["day_ahead_price"]) * 0.1 for r in holdout_ord]
    train_p90 = quantile([float(r["day_ahead_price"]) * 0.1 for r in train_ord], 0.9)

    base_preds = predict_baseline_batch(baseline_model, holdout_ord)
    a1_preds = a1_model.predict_batch(holdout_ord)
    a2_preds = a2_model.predict_batch(holdout_ord, history_rows=full_history_ord)
    a1_a2_preds = a1_a2_model.predict_batch(holdout_ord, history_rows=full_history_ord)

    runtime_info = None
    if measure_runtime and len(holdout_ord) >= 672:
        sample_672 = holdout_ord[:672]
        hist_slice = train_ord[-336:] + sample_672
        timings: dict[str, list[float]] = {"unchanged_baseline": [], "A1": [], "A2": [], "A1+A2": []}
        for _ in range(50):
            t0 = time.perf_counter()
            predict_baseline_batch(baseline_model, sample_672)
            timings["unchanged_baseline"].append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            a1_model.predict_batch(sample_672)
            timings["A1"].append((time.perf_counter() - t1) * 1000.0)

            t2 = time.perf_counter()
            a2_model.predict_batch(sample_672, history_rows=hist_slice)
            timings["A2"].append((time.perf_counter() - t2) * 1000.0)

            t3 = time.perf_counter()
            a1_a2_model.predict_batch(sample_672, history_rows=hist_slice)
            timings["A1+A2"].append((time.perf_counter() - t3) * 1000.0)

        runtime_info = {
            "points": 672,
            "runs": 50,
            **{
                f"{k}_median_ms": round(statistics.median(v), 3)
                for k, v in timings.items()
            },
            **{
                f"{k}_mean_ms": round(statistics.mean(v), 3)
                for k, v in timings.items()
            },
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
        "holdout_metrics": {
            "unchanged_baseline": _evaluate_predictions(base_preds, actuals, holdout_ord, train_p90),
            "A1": _evaluate_predictions(a1_preds, actuals, holdout_ord, train_p90),
            "A2": _evaluate_predictions(a2_preds, actuals, holdout_ord, train_p90),
            "A1+A2": _evaluate_predictions(a1_a2_preds, actuals, holdout_ord, train_p90),
        },
        "runtime_672": runtime_info,
    }


def main(argv: list[str] | None = None) -> int:
    parser = ArgumentParser(description="BKL-047 offline 3-regime + causal anchor ablation")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--expected-sha256", type=str, default=EXPECTED_DB_SHA256)
    args = parser.parse_args(argv)

    sha_before = file_sha256(args.db)
    if args.expected_sha256 and sha_before != args.expected_sha256:
        raise RuntimeError(f"DB SHA256 mismatch before run: {sha_before} != {args.expected_sha256}")

    price_rows, _ = load_joined_data(args.db)
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    result = evaluate_regime_anchor(train_rows, holdout_rows, inner_train_fraction=0.7, measure_runtime=True)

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
