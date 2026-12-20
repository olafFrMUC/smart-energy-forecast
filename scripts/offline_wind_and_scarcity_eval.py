"""BKL-067 offline latest-revised evaluation of wind saturation curve and scarcity price ramp.

Read-only evaluation on src/backend/var/history-2024-2026.db (`mode=ro`,
`PRAGMA query_only=ON`, SHA256 verified before and after).
NOT a point-in-time operational skill proof.
"""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.calibration import (  # type: ignore[import-not-found]
    DEFAULT_CAPACITY_MW,
    REGION_COORDINATES,
    CalibrationModel,
    TargetCalibration,
)
from app.domain import WeatherSample, utc  # type: ignore[import-not-found]
from app.load_price import (  # type: ignore[import-not-found]
    BERLIN,
    LoadPriceModel,
    compute_causal_regime_contexts,
    fit_load_price,
    quantile,
)
from app.merit_order import DEFAULT_STACK, dispatch, fit_ridge_standardized  # type: ignore[import-not-found]
from offline_price_168h_horizon import build_daily_168h_origins  # type: ignore[import-not-found]
from offline_price_co2_ablation import (  # type: ignore[import-not-found]
    DEFAULT_DB_PATH,
    EXPECTED_DB_SHA256,
    chronological_split,
    file_sha256,
    load_joined_data,
    open_readonly_db,
)
from offline_price_horizon_decay import STEP_HOURS, compute_integral_metrics  # type: ignore[import-not-found]

V_RATED_GRID: tuple[float, ...] = (10.0, 11.0, 12.0, 13.0, 14.0)
OFFSHORE_OFFSET_GRID: tuple[float, ...] = (0.0, 2.0)
STACK_CAPACITY_MW: float = sum(float(u["capacity_mw"]) for u in DEFAULT_STACK)


def load_wind_dataset_ro(db_path: Path) -> list[dict]:
    """Load 15-min energy-charts wind_onshore/wind_offshore joined with hourly 6-region open-meteo wind."""
    conn = open_readonly_db(db_path)
    try:
        om_by_ts: dict[datetime, dict[str, float]] = {}
        for loc, ts_str, value in conn.execute(
            """
            SELECT location, ts, value
            FROM raw_observations
            WHERE provider='open-meteo' AND carrier='weather'
            ORDER BY ts
            """
        ):
            if loc in REGION_COORDINATES:
                ts = utc(datetime.fromisoformat(ts_str))
                om_by_ts.setdefault(ts, {})[loc] = float(value)

        weather_by_hour: dict[datetime, list[WeatherSample]] = {}
        for ts, by_loc in om_by_ts.items():
            if all(loc in by_loc for loc in REGION_COORDINATES):
                weather_by_hour[ts] = [
                    WeatherSample(
                        ts=ts,
                        location_id=loc,
                        wind_100m_ms=by_loc[loc],
                        radiation_wm2=0.0,
                        temperature_2m_c=0.0,
                        cloud_cover_pct=0.0,
                    )
                    for loc in REGION_COORDINATES
                ]

        ec_by_ts: dict[datetime, dict[str, float]] = {}
        for carrier, ts_str, value in conn.execute(
            """
            SELECT carrier, ts, value
            FROM raw_observations
            WHERE provider='energy-charts'
              AND location='DE'
              AND carrier IN ('wind_onshore', 'wind_offshore')
            ORDER BY ts
            """
        ):
            ts = utc(datetime.fromisoformat(ts_str))
            ec_by_ts.setdefault(ts, {})[carrier] = float(value)
    finally:
        conn.close()

    rows: list[dict] = []
    for ts in sorted(ec_by_ts):
        d = ec_by_ts[ts]
        if "wind_onshore" not in d or "wind_offshore" not in d:
            continue
        hour_ts = ts.replace(minute=0, second=0, microsecond=0)
        weather = weather_by_hour.get(hour_ts)
        if weather is None:
            continue
        rows.append(
            {
                "ts": ts,
                "weather": weather,
                "wind_onshore": max(0.0, d["wind_onshore"]),
                "wind_offshore": max(0.0, d["wind_offshore"]),
            }
        )
    return rows


def saturate_wind_speed(v_ms: float, v_rated: float | None, mode: str) -> float:
    """Apply monotonic wind-speed saturation curve."""
    v = max(0.0, float(v_ms))
    if mode == "cubic" or v_rated is None:
        return v
    if v_rated <= 0.0:
        raise ValueError(f"v_rated must be positive, got {v_rated}")
    if mode == "hard_cap":
        return min(v, v_rated)
    if mode == "tanh_sat":
        return v_rated * math.tanh(v / v_rated)
    raise ValueError(f"Unknown wind saturation mode: {mode}")


def _predeclared_wind_candidates(target: str) -> list[dict]:
    candidates: list[dict] = [{"name": "unchanged_cubic_baseline", "mode": "cubic", "v_rated": None}]
    if target == "wind_onshore":
        v_values = V_RATED_GRID
    elif target == "wind_offshore":
        v_values = tuple(sorted({v + off for v in V_RATED_GRID for off in OFFSHORE_OFFSET_GRID}))
    else:
        raise ValueError(f"Unknown wind target: {target}")
    for mode in ("hard_cap", "tanh_sat"):
        for v_rated in v_values:
            candidates.append(
                {
                    "name": f"{mode}_v{int(v_rated)}",
                    "mode": mode,
                    "v_rated": float(v_rated),
                }
            )
    return candidates


def _wind_raw_for_row(row: dict, target: str, mode: str, v_rated: float | None) -> float:
    weather_by_loc = {s.location_id: s for s in row["weather"]}
    if target == "wind_offshore":
        v = saturate_wind_speed(weather_by_loc["offshore"].wind_100m_ms, v_rated, mode)
        return v ** 3
    if target == "wind_onshore":
        total = 0.0
        for loc, (_, _, weight) in REGION_COORDINATES.items():
            if loc == "offshore":
                continue
            v = saturate_wind_speed(weather_by_loc[loc].wind_100m_ms, v_rated, mode)
            total += weight * (v ** 3)
        return total
    raise ValueError(f"Unknown wind target: {target}")


def fit_wind_target_calibration(
    train_rows: list[dict],
    target: str,
    mode: str,
    v_rated: float | None,
) -> TargetCalibration:
    """Mirror calibration.fit_candidate median-ratio + monthly-weight fit for a single wind target."""
    base_scale = CalibrationModel.default().targets[target].scale
    cap = DEFAULT_CAPACITY_MW[target]
    raw_cache: list[tuple[datetime, float, float]] = []
    ratios: list[float] = []
    for row in train_rows:
        ts = utc(row["ts"])
        raw_val = _wind_raw_for_row(row, target, mode, v_rated)
        # Match CalibrationModel.predict clamping at base_scale before dividing by base_scale
        base_raw = min(cap, max(0.0, base_scale * raw_val)) / base_scale
        obs = max(0.0, float(row[target]))
        raw_cache.append((ts, base_raw, obs))
        if base_raw > 1e-9:
            ratios.append(obs / base_raw)

    scale = base_scale
    if ratios:
        ratios.sort()
        scale = ratios[len(ratios) // 2]
    scale = max(0.0, scale)

    monthly: list[float] = []
    for month in range(1, 13):
        month_ratios = [
            obs / (base_raw * scale)
            for ts, base_raw, obs in raw_cache
            if ts.month == month and base_raw > 1e-9 and scale > 0.0
        ]
        if month_ratios:
            month_ratios.sort()
            monthly.append(max(0.0, min(3.0, month_ratios[len(month_ratios) // 2])))
        else:
            monthly.append(1.0)

    return TargetCalibration(
        scale=scale,
        bias=0.0,
        monthly_weights=tuple(monthly),
        capacity_mw=cap,
        solar_mode="legacy",
    )


def predict_wind_target(
    rows: list[dict],
    target: str,
    cal: TargetCalibration,
    mode: str,
    v_rated: float | None,
) -> list[float]:
    cap = DEFAULT_CAPACITY_MW[target] if cal.capacity_mw is None else cal.capacity_mw
    preds: list[float] = []
    for row in rows:
        ts = utc(row["ts"])
        raw_val = _wind_raw_for_row(row, target, mode, v_rated)
        val = cal.bias + cal.scale * cal.monthly_weights[ts.month - 1] * raw_val
        preds.append(min(cap, max(0.0, val)))
    return preds


def _compute_regression_metrics(preds: list[float], actuals: list[float]) -> dict:
    n = len(actuals)
    if n == 0:
        return {"n": 0, "mae": None, "rmse": None, "bias": None, "mae_exact": None, "rmse_exact": None}
    diffs = [p - a for p, a in zip(preds, actuals)]
    mae_exact = sum(abs(d) for d in diffs) / n
    rmse_exact = math.sqrt(sum(d * d for d in diffs) / n)
    bias_exact = sum(diffs) / n
    return {
        "n": n,
        "mae": round(mae_exact, 6),
        "rmse": round(rmse_exact, 6),
        "bias": round(bias_exact, 6),
        "mae_exact": mae_exact,
        "rmse_exact": rmse_exact,
    }


def select_wind_saturation_on_inner_val(train_rows: list[dict]) -> dict:
    """Strictly chronological inner_train / inner_val selection for wind_onshore & wind_offshore."""
    inner_train, inner_val = chronological_split(train_rows, train_fraction=0.7)
    selection: dict[str, dict] = {}
    for target in ("wind_onshore", "wind_offshore"):
        candidates = _predeclared_wind_candidates(target)
        actuals_val = [max(0.0, float(r[target])) for r in inner_val]
        results: dict[str, dict] = {}
        for cand in candidates:
            cal = fit_wind_target_calibration(inner_train, target, cand["mode"], cand["v_rated"])
            preds_val = predict_wind_target(inner_val, target, cal, cand["mode"], cand["v_rated"])
            metrics = _compute_regression_metrics(preds_val, actuals_val)
            results[cand["name"]] = {
                "candidate": cand,
                "inner_val": metrics,
            }
        base_rmse = results["unchanged_cubic_baseline"]["inner_val"]["rmse_exact"]
        eligible = [
            name
            for name, rec in results.items()
            if rec["inner_val"]["rmse_exact"] <= base_rmse + 1e-12
        ]
        winner_name = min(eligible, key=lambda n: results[n]["inner_val"]["mae_exact"])
        selection[target] = {
            "selected": winner_name,
            "selected_candidate": results[winner_name]["candidate"],
            "candidates": results,
        }

    return {
        "inner_train_rows": len(inner_train),
        "inner_val_rows": len(inner_val),
        "inner_train_end_ts": utc(inner_train[-1]["ts"]).isoformat(),
        "inner_val_start_ts": utc(inner_val[0]["ts"]).isoformat(),
        "selected_onshore": selection["wind_onshore"]["selected"],
        "selected_offshore": selection["wind_offshore"]["selected"],
        "targets": selection,
    }


def evaluate_part_a_wind(power_rows: list[dict]) -> dict:
    """Run Part A wind saturation evaluation on 70/30 chronological split."""
    train_rows, holdout_rows = chronological_split(power_rows, train_fraction=0.7)
    inner = select_wind_saturation_on_inner_val(train_rows)

    holdout_summary: dict[str, dict] = {}
    for target in ("wind_onshore", "wind_offshore"):
        winner_cand = inner["targets"][target]["selected_candidate"]
        train_obs = [max(0.0, float(r[target])) for r in train_rows]
        train_p75 = float(quantile(train_obs, 0.75))
        holdout_obs = [max(0.0, float(r[target])) for r in holdout_rows]
        high_mask = [obs >= train_p75 for obs in holdout_obs]

        eval_pairs = [("unchanged_cubic_baseline", {"name": "unchanged_cubic_baseline", "mode": "cubic", "v_rated": None})]
        if winner_cand["name"] != "unchanged_cubic_baseline":
            eval_pairs.append((winner_cand["name"], winner_cand))

        target_results: dict[str, dict] = {}
        for label, cand in eval_pairs:
            cal = fit_wind_target_calibration(train_rows, target, cand["mode"], cand["v_rated"])
            preds = predict_wind_target(holdout_rows, target, cal, cand["mode"], cand["v_rated"])
            overall = _compute_regression_metrics(preds, holdout_obs)
            high_preds = [p for p, m in zip(preds, high_mask) if m]
            high_actuals = [a for a, m in zip(holdout_obs, high_mask) if m]
            high_wind = _compute_regression_metrics(high_preds, high_actuals)
            target_results[label] = {
                "scale": round(cal.scale, 6),
                "overall": overall,
                "high_wind_ge_train_p75": high_wind,
            }

        holdout_summary[target] = {
            "train_p75_mw": round(train_p75, 4),
            "selected": winner_cand["name"],
            "models": target_results,
        }

    return {
        "train_rows": len(train_rows),
        "holdout_rows": len(holdout_rows),
        "train_end_ts": utc(train_rows[-1]["ts"]).isoformat(),
        "holdout_start_ts": utc(holdout_rows[0]["ts"]).isoformat(),
        "inner_selection": inner,
        "holdout": holdout_summary,
    }


# ---------------------------------------------------------------------------
# Part B: Scarcity price curve (> 30 ct/kWh)
# ---------------------------------------------------------------------------


def dispatch_with_scarcity(
    residual_mw: float,
    units: list[dict],
    surplus_ct_kwh: float,
    *,
    mode: str = "step",
    scarcity_ct_kwh: float = 30.0,
    ramp_slope_ct_per_gw: float = 0.0,
) -> dict:
    """Merit-order dispatch with configurable step cap or piecewise linear scarcity ramp above stack capacity."""
    if mode == "step":
        return dispatch(residual_mw, units, surplus_ct_kwh, scarcity_ct_kwh)
    if mode != "linear_ramp":
        raise ValueError(f"Unknown scarcity mode: {mode}")

    stack_cap = sum(max(0.0, float(u["capacity_mw"])) for u in units)
    if residual_mw <= stack_cap:
        return dispatch(residual_mw, units, surplus_ct_kwh, scarcity_ct_kwh)

    base_scarcity = max(float(u["marginal_eur_mwh"]) for u in units) / 10.0  # 12.0 ct/kWh for DEFAULT_STACK
    excess_gw = (residual_mw - stack_cap) / 1000.0
    ramped = base_scarcity + ramp_slope_ct_per_gw * excess_gw
    if scarcity_ct_kwh is not None:
        ramped = min(float(scarcity_ct_kwh), ramped)
    return {
        "marginal_unit": "scarcity_beyond_imports",
        "merit_cost_ct_kwh": ramped,
        "surplus_mw": 0.0,
        "import_export": "imports_exhausted_scarcity_assumption",
    }


@dataclass(frozen=True)
class ScarcityThreeRegimeModel:
    base_model: LoadPriceModel
    scarcity_mode: str
    scarcity_ct_kwh: float
    ramp_slope_ct_per_gw: float


def fit_three_regime_scarcity(
    rows: list[dict],
    version: str,
    *,
    mode: str = "step",
    scarcity_ct_kwh: float = 30.0,
    ramp_slope_ct_per_gw: float = 0.0,
    low_q: float = 0.15,
    high_q: float = 0.85,
    alpha_normal: float = 1000.0,
    alpha_extreme: float = 500.0,
) -> ScarcityThreeRegimeModel:
    """Fit three_regime_zero_anchor with configurable scarcity dispatch curve."""
    ordered = sorted(rows, key=lambda row: utc(row["ts"]))
    model = fit_load_price(ordered, version)
    units = [dict(unit) for unit in DEFAULT_STACK]
    surplus = -5.0

    contexts = compute_causal_regime_contexts(ordered)
    residuals = [ctx["residual"] for ctx in contexts]
    targets = [float(row["day_ahead_price"]) * 0.1 for row in ordered]
    low_cutoff = float(quantile(residuals, low_q))
    high_cutoff = float(quantile(residuals, high_q))

    extreme_feats: list[list[float]] = []
    normal_feats: list[list[float]] = []
    low_x, low_y = [], []
    norm_x, norm_y = [], []
    high_x, high_y = [], []
    regime_tags: list[str] = []

    for ctx, res_i, target in zip(contexts, residuals, targets):
        merit = dispatch_with_scarcity(
            res_i,
            units,
            surplus,
            mode=mode,
            scarcity_ct_kwh=scarcity_ct_kwh,
            ramp_slope_ct_per_gw=ramp_slope_ct_per_gw,
        )["merit_cost_ct_kwh"]
        ext_f = [1.0, merit, res_i / 10000.0]
        norm_f = [
            1.0,
            merit,
            res_i / 10000.0,
            ctx["spread_24h"],
            ctx["dev_24h"],
            ctx["ramp_1h"],
            ctx["ramp_3h"],
            ctx["wind_diff"],
            ctx["wind_log_ratio"],
        ]
        extreme_feats.append(ext_f)
        normal_feats.append(norm_f)
        if res_i <= low_cutoff:
            low_x.append(ext_f)
            low_y.append(target)
            regime_tags.append("low")
        elif res_i > high_cutoff:
            high_x.append(ext_f)
            high_y.append(target)
            regime_tags.append("high")
        else:
            norm_x.append(norm_f)
            norm_y.append(target)
            regime_tags.append("normal")

    if norm_x:
        w_norm = tuple(fit_ridge_standardized(norm_x, norm_y, alpha_normal))
    else:
        w_norm_ext = tuple(fit_ridge_standardized(extreme_feats, targets, alpha_normal))
        w_norm = w_norm_ext + (0.0,) * 6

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

    wk_groups: dict[str, list[float]] = {}
    hour_groups: dict[int, list[float]] = {}
    month_groups: dict[int, list[float]] = {}
    for row, raw, target in zip(ordered, raw_preds, targets):
        local = utc(row["ts"]).astimezone(BERLIN)
        day_type = "weekend" if local.weekday() >= 5 else "weekday"
        err = target - raw
        wk_groups.setdefault(f"{day_type}:{local.hour}", []).append(err)
        hour_groups.setdefault(local.hour, []).append(err)
        month_groups.setdefault(local.month, []).append(err)

    weekday_hour_offsets = {k: sum(v) / len(v) for k, v in wk_groups.items()}
    hour_offsets = {str(k): sum(v) / len(v) for k, v in hour_groups.items()}
    month_offsets = {str(k): sum(v) / len(v) for k, v in month_groups.items()}

    errors = []
    for row, raw, target in zip(ordered, raw_preds, targets):
        local = utc(row["ts"]).astimezone(BERLIN)
        day_type = "weekend" if local.weekday() >= 5 else "weekday"
        predicted = raw + weekday_hour_offsets.get(f"{day_type}:{local.hour}", 0.0) + month_offsets.get(str(local.month), 0.0)
        errors.append(target - predicted)

    lp_model = LoadPriceModel(
        **{
            **asdict(model),
            "price_intercept": w_norm[0],
            "residual_coefficient": w_norm[2],
            "price_hour_offsets": hour_offsets,
            "price_month_offsets": month_offsets,
            "residual_p10": quantile(errors, 0.1),
            "residual_p90": quantile(errors, 0.9),
            "model_type": "three_regime_zero_anchor",
            "merit_stack": units,
            "merit_spread": w_norm[1],
            "surplus_price_ct_kwh": surplus,
            "scarcity_price_ct_kwh": scarcity_ct_kwh,
            "low_q": low_q,
            "high_q": high_q,
            "low_cutoff": low_cutoff,
            "high_cutoff": high_cutoff,
            "alpha_normal": alpha_normal,
            "alpha_extreme": alpha_extreme,
            "weights_low": w_low,
            "weights_normal": w_norm,
            "weights_high": w_high,
            "weekday_hour_offsets": weekday_hour_offsets,
        }
    )
    return ScarcityThreeRegimeModel(
        base_model=lp_model,
        scarcity_mode=mode,
        scarcity_ct_kwh=scarcity_ct_kwh,
        ramp_slope_ct_per_gw=ramp_slope_ct_per_gw,
    )


def predict_price_168h_scarcity(
    model: ScarcityThreeRegimeModel,
    forecast_rows: list[dict],
    history_up_to_origin: list[dict] | None = None,
    origin_ts: datetime | None = None,
) -> list[float]:
    """Predict 168h horizon with strictly causal <= origin_ts context."""
    lp = model.base_model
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
        load_predictor=lp.predict_load,
        mean_biomass=lp.mean_biomass,
        mean_hydro=lp.mean_hydro,
    )
    forecast_contexts = all_contexts[len(causal_hist) :]
    units = lp.merit_stack or DEFAULT_STACK

    out: list[float] = []
    for r, ctx in zip(forecast_rows, forecast_contexts):
        ts = utc(r["ts"])
        local = ts.astimezone(BERLIN)
        wind = float(r.get("wind_onshore", 0.0)) + float(r.get("wind_offshore", 0.0))
        solar = float(r.get("solar", 0.0))
        load = lp.predict_load(ts)
        residual = load - wind - solar - lp.mean_biomass - lp.mean_hydro
        merit_cost = dispatch_with_scarcity(
            residual,
            units,
            lp.surplus_price_ct_kwh,
            mode=model.scarcity_mode,
            scarcity_ct_kwh=model.scarcity_ct_kwh,
            ramp_slope_ct_per_gw=model.ramp_slope_ct_per_gw,
        )["merit_cost_ct_kwh"]

        if residual <= (lp.low_cutoff or 0.0) and lp.weights_low:
            feats = (1.0, merit_cost, residual / 10000.0)
            raw = sum(w * x for w, x in zip(lp.weights_low, feats))
        elif residual > (lp.high_cutoff or 0.0) and lp.weights_high:
            feats = (1.0, merit_cost, residual / 10000.0)
            raw = sum(w * x for w, x in zip(lp.weights_high, feats))
        else:
            feats = (
                1.0,
                merit_cost,
                residual / 10000.0,
                float(ctx.get("spread_24h", 0.0)),
                float(ctx.get("dev_24h", 0.0)),
                float(ctx.get("ramp_1h", 0.0)),
                float(ctx.get("ramp_3h", 0.0)),
                float(ctx.get("wind_diff", 0.0)),
                float(ctx.get("wind_log_ratio", 0.0)),
            )
            raw = sum(w * x for w, x in zip(lp.weights_normal or (), feats))

        day_type = "weekend" if local.weekday() >= 5 else "weekday"
        wh_offset = lp.weekday_hour_offsets.get(
            f"{day_type}:{local.hour}",
            lp.price_hour_offsets.get(str(local.hour), 0.0),
        )
        val = raw + wh_offset + lp.price_month_offsets.get(str(local.month), 0.0)
        out.append(float(val))
    return out


def _predeclared_scarcity_candidates() -> list[dict]:
    return [
        {"name": "A1_zero_anchor_cap30", "mode": "step", "scarcity_ct_kwh": 30.0, "ramp_slope_ct_per_gw": 0.0},
        {"name": "step_cap_45", "mode": "step", "scarcity_ct_kwh": 45.0, "ramp_slope_ct_per_gw": 0.0},
        {"name": "step_cap_60", "mode": "step", "scarcity_ct_kwh": 60.0, "ramp_slope_ct_per_gw": 0.0},
        {"name": "step_cap_80", "mode": "step", "scarcity_ct_kwh": 80.0, "ramp_slope_ct_per_gw": 0.0},
        {"name": "step_cap_100", "mode": "step", "scarcity_ct_kwh": 100.0, "ramp_slope_ct_per_gw": 0.0},
        {"name": "ramp_slope2_cap100", "mode": "linear_ramp", "scarcity_ct_kwh": 100.0, "ramp_slope_ct_per_gw": 2.0},
        {"name": "ramp_slope5_cap100", "mode": "linear_ramp", "scarcity_ct_kwh": 100.0, "ramp_slope_ct_per_gw": 5.0},
        {"name": "ramp_slope10_cap150", "mode": "linear_ramp", "scarcity_ct_kwh": 150.0, "ramp_slope_ct_per_gw": 10.0},
    ]


def select_scarcity_candidate_rule(
    candidate_metrics: dict[str, dict],
    baseline_name: str = "A1_zero_anchor_cap30",
) -> str:
    """Owner overall-integral criterion: lowest inner_val overall MAE with overall RMSE <= baseline."""
    base_rmse = float(candidate_metrics[baseline_name]["rmse_exact"])
    eligible = [
        name
        for name, m in candidate_metrics.items()
        if float(m["rmse_exact"]) <= base_rmse + 1e-12
    ]
    if not eligible:
        return baseline_name
    return min(eligible, key=lambda n: float(candidate_metrics[n]["mae_exact"]))


def _evaluate_scarcity_origins(
    origins: list[tuple[datetime, list[dict]]],
    history_ord: list[dict],
    model: ScarcityThreeRegimeModel,
    high_p90_thresh: float,
) -> dict:
    all_preds: list[float] = []
    all_actuals: list[float] = []
    for origin_ts, targets in origins:
        history_up_to = [r for r in history_ord if utc(r["ts"]) <= origin_ts]
        preds = predict_price_168h_scarcity(
            model,
            targets,
            history_up_to_origin=history_up_to,
            origin_ts=origin_ts,
        )
        all_preds.extend(preds)
        all_actuals.extend(float(r["day_ahead_price"]) * 0.1 for r in targets)

    overall = compute_integral_metrics(all_preds, all_actuals, step_hours=STEP_HOURS)
    high_preds = [p for p, a in zip(all_preds, all_actuals) if a >= high_p90_thresh]
    high_actuals = [a for a in all_actuals if a >= high_p90_thresh]
    spike_preds = [p for p, a in zip(all_preds, all_actuals) if a >= 30.0]
    spike_actuals = [a for a in all_actuals if a >= 30.0]
    return {
        "overall": overall,
        "high_price_ge_train_p90": compute_integral_metrics(high_preds, high_actuals, step_hours=STEP_HOURS),
        "extreme_spike_ge_30ct": compute_integral_metrics(spike_preds, spike_actuals, step_hours=STEP_HOURS),
    }


def _residual_exceedance_stats(rows: list[dict]) -> dict:
    residuals = [
        float(r["load"])
        - float(r["wind_onshore"])
        - float(r["wind_offshore"])
        - float(r["solar"])
        - float(r["biomass"])
        - float(r["hydro"])
        for r in rows
    ]
    prices_ct = [float(r["day_ahead_price"]) * 0.1 for r in rows]
    return {
        "n": len(rows),
        "max_residual_mw": round(max(residuals), 2) if residuals else None,
        "count_residual_gt_stack_cap": sum(1 for res in residuals if res > STACK_CAPACITY_MW),
        "max_price_ct_kwh": round(max(prices_ct), 4) if prices_ct else None,
        "count_price_ge_30ct": sum(1 for p in prices_ct if p >= 30.0),
    }


def evaluate_part_b_scarcity(price_rows: list[dict]) -> dict:
    """Run Part B scarcity price evaluation on 70/30 chronological split."""
    train_rows, holdout_rows = chronological_split(price_rows, train_fraction=0.7)
    inner_train, inner_val = chronological_split(train_rows, train_fraction=0.7)
    inner_origins = build_daily_168h_origins(inner_val)
    holdout_origins = build_daily_168h_origins(holdout_rows)

    inner_p90 = float(quantile([float(r["day_ahead_price"]) * 0.1 for r in inner_train], 0.90))
    train_p90 = float(quantile([float(r["day_ahead_price"]) * 0.1 for r in train_rows], 0.90))

    candidates = _predeclared_scarcity_candidates()
    inner_results: dict[str, dict] = {}
    inner_overall_map: dict[str, dict] = {}

    history_inner = sorted(train_rows, key=lambda r: utc(r["ts"]))
    for cand in candidates:
        model = fit_three_regime_scarcity(
            inner_train,
            f"inner-{cand['name']}",
            mode=cand["mode"],
            scarcity_ct_kwh=cand["scarcity_ct_kwh"],
            ramp_slope_ct_per_gw=cand["ramp_slope_ct_per_gw"],
        )
        ev = _evaluate_scarcity_origins(inner_origins, history_inner, model, inner_p90)
        inner_results[cand["name"]] = {"candidate": cand, **ev}
        inner_overall_map[cand["name"]] = ev["overall"]

    winner_name = select_scarcity_candidate_rule(inner_overall_map, baseline_name="A1_zero_anchor_cap30")
    winner_cand = next(c for c in candidates if c["name"] == winner_name)

    history_all = sorted(train_rows + holdout_rows, key=lambda r: utc(r["ts"]))
    eval_cands = [candidates[0]]
    if winner_name != candidates[0]["name"]:
        eval_cands.append(winner_cand)

    holdout_results: dict[str, dict] = {}
    for cand in eval_cands:
        model = fit_three_regime_scarcity(
            train_rows,
            f"full-{cand['name']}",
            mode=cand["mode"],
            scarcity_ct_kwh=cand["scarcity_ct_kwh"],
            ramp_slope_ct_per_gw=cand["ramp_slope_ct_per_gw"],
        )
        ev = _evaluate_scarcity_origins(holdout_origins, history_all, model, train_p90)
        holdout_results[cand["name"]] = {"candidate": cand, **ev}

    return {
        "train_rows": len(train_rows),
        "holdout_rows": len(holdout_rows),
        "inner_train_rows": len(inner_train),
        "inner_val_rows": len(inner_val),
        "inner_val_origins": len(inner_origins),
        "holdout_origins": len(holdout_origins),
        "holdout_pairs": len(holdout_origins) * 672,
        "stack_capacity_mw": STACK_CAPACITY_MW,
        "train_p90_ct_kwh": round(train_p90, 4),
        "exceedance_stats": {
            "train": _residual_exceedance_stats(train_rows),
            "inner_val": _residual_exceedance_stats(inner_val),
            "holdout": _residual_exceedance_stats(holdout_rows),
        },
        "selected": winner_name,
        "inner_val_candidates": inner_results,
        "holdout": holdout_results,
    }


def run_evaluation(db_path: Path = DEFAULT_DB_PATH) -> dict:
    t0 = time.perf_counter()
    sha_before = file_sha256(db_path)
    if sha_before != EXPECTED_DB_SHA256:
        raise RuntimeError(f"DB SHA256 mismatch before run: {sha_before} != {EXPECTED_DB_SHA256}")

    wind_rows = load_wind_dataset_ro(db_path)
    price_rows, _ = load_joined_data(db_path)
    part_a = evaluate_part_a_wind(wind_rows)
    part_b = evaluate_part_b_scarcity(price_rows)

    sha_after = file_sha256(db_path)
    if sha_after != sha_before:
        raise RuntimeError(f"DB SHA256 changed during read-only run: {sha_before} -> {sha_after}")

    return {
        "disclaimer": "LATEST-REVISED offline ablation on immutable history-2024-2026.db; NOT a point-in-time operational skill proof.",
        "db_path": str(db_path),
        "db_sha256_before": sha_before,
        "db_sha256_after": sha_after,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "part_a_wind": part_a,
        "part_b_scarcity": part_b,
    }


def main() -> None:
    parser = ArgumentParser(description="BKL-067 offline evaluation of wind saturation and scarcity price ramp")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Path to read-only history SQLite DB")
    args = parser.parse_args()
    result = run_evaluation(args.db)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
