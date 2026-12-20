"""Explainable calendar load, residual-load and price learning on shared evidence."""
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timedelta
import json
import math
from zoneinfo import ZoneInfo

from .domain import utc
from .merit_order import DEFAULT_STACK, dispatch, fit_ridge_standardized, linear_regression

TARGETS = ("wind_onshore", "wind_offshore", "solar", "biomass", "hydro")
BERLIN = ZoneInfo("Europe/Berlin")
NORTH_REGIONS = ("de_coast", "de_inland_north", "offshore")
SOUTH_REGIONS = ("de_south",)


def german_holiday(day) -> bool:
    if (day.month, day.day) in {(1, 1), (5, 1), (10, 3), (12, 25), (12, 26)}:
        return True
    year = day.year
    a, b, c = year % 19, year // 100, year % 100
    d, e, f = b // 4, b % 4, (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, date = (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1
    from datetime import date as date_type, timedelta
    easter = date_type(year, month, date)
    return day in {easter + timedelta(days=offset) for offset in (-2, 1, 39, 50, 60)}


def residual_load(row: dict) -> float:
    return float(row["load"]) - sum(float(row.get(target, 0.0)) for target in TARGETS)


def quantile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    return values[min(len(values) - 1, max(0, round((len(values) - 1) * fraction)))]


@dataclass(frozen=True)
class LoadPriceModel:
    version: str = "load-price-configured-v1"
    load_profiles: dict[str, float] = field(default_factory=dict)
    recent_load: float = 50000.0
    price_intercept: float = 8.0
    residual_coefficient: float = 0.0
    price_hour_offsets: dict[str, float] = field(default_factory=dict)
    price_month_offsets: dict[str, float] = field(default_factory=dict)
    residual_p10: float = -4.0
    residual_p90: float = 4.0
    mean_biomass: float = 0.0
    mean_hydro: float = 0.0
    status: str = "configured_unverified"
    model_type: str = "linear_residual_calendar"
    merit_stack: list[dict] = field(default_factory=list)
    merit_spread: float = 1.0
    surplus_price_ct_kwh: float = -5.0
    scarcity_price_ct_kwh: float = 30.0
    low_q: float = 0.15
    high_q: float = 0.85
    low_cutoff: float | None = None
    high_cutoff: float | None = None
    alpha_normal: float = 1000.0
    alpha_extreme: float = 500.0
    weights_low: tuple[float, ...] = ()
    weights_normal: tuple[float, ...] = ()
    weights_high: tuple[float, ...] = ()
    weekday_hour_offsets: dict[str, float] = field(default_factory=dict)
    anchor_weight: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "load_profiles", {str(k): float(v) for k, v in (self.load_profiles or {}).items()})
        object.__setattr__(self, "price_hour_offsets", {str(k): float(v) for k, v in (self.price_hour_offsets or {}).items()})
        object.__setattr__(self, "price_month_offsets", {str(k): float(v) for k, v in (self.price_month_offsets or {}).items()})
        object.__setattr__(self, "merit_stack", [dict(unit) for unit in (self.merit_stack or [])])
        object.__setattr__(self, "weights_low", tuple(float(x) for x in (self.weights_low or ())))
        object.__setattr__(self, "weights_normal", tuple(float(x) for x in (self.weights_normal or ())))
        object.__setattr__(self, "weights_high", tuple(float(x) for x in (self.weights_high or ())))
        object.__setattr__(self, "weekday_hour_offsets", {str(k): float(v) for k, v in (self.weekday_hour_offsets or {}).items()})

    def predict_load(self, ts: datetime) -> float:
        local = utc(ts).astimezone(BERLIN)
        holiday = german_holiday(local.date())
        keys = [f"month:{local.month}:weekday:{local.weekday()}:hour:{local.hour}:holiday:{holiday}", f"weekday:{local.weekday()}:hour:{local.hour}:holiday:{holiday}", f"hour:{local.hour}"]
        for key in keys:
            if key in self.load_profiles:
                return max(0.0, self.load_profiles[key])
        return self.recent_load

    def predict_price_with_context(
        self,
        ts: datetime,
        wind: float,
        solar: float,
        history=(),
        residual_override: float | None = None,
        context: dict | None = None,
    ) -> dict:
        del history
        local = utc(ts).astimezone(BERLIN)
        load = self.predict_load(ts)
        residual = residual_override if residual_override is not None else load - wind - solar - self.mean_biomass - self.mean_hydro
        if (
            self.model_type == "three_regime_zero_anchor"
            and self.low_cutoff is not None
            and self.high_cutoff is not None
            and self.weights_normal
        ):
            stack = self.merit_stack or DEFAULT_STACK
            dispatch_result = dispatch(residual, stack, self.surplus_price_ct_kwh, self.scarcity_price_ct_kwh)
            merit_cost = dispatch_result["merit_cost_ct_kwh"]
            ctx = context or {}
            if residual <= self.low_cutoff and self.weights_low:
                feats = (1.0, merit_cost, residual / 10000.0)
                raw = sum(w * x for w, x in zip(self.weights_low, feats))
            elif residual > self.high_cutoff and self.weights_high:
                feats = (1.0, merit_cost, residual / 10000.0)
                raw = sum(w * x for w, x in zip(self.weights_high, feats))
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
                raw = sum(w * x for w, x in zip(self.weights_normal, feats))
            day_type = "weekend" if local.weekday() >= 5 else "weekday"
            wh_offset = self.weekday_hour_offsets.get(
                f"{day_type}:{local.hour}",
                self.price_hour_offsets.get(str(local.hour), 0.0),
            )
            value = raw + wh_offset + self.price_month_offsets.get(str(local.month), 0.0)
            return {
                "value": value,
                "p10": value + self.residual_p10,
                "p90": value + self.residual_p90,
                "load": load,
                "residual_load": residual,
                "model_type": self.model_type,
                **dispatch_result,
            }

        dispatch_result = dispatch(residual, self.merit_stack, self.surplus_price_ct_kwh, self.scarcity_price_ct_kwh) if self.merit_stack else None
        merit_cost = dispatch_result["merit_cost_ct_kwh"] if dispatch_result is not None else 0.0
        spread = self.merit_spread if dispatch_result is not None else 1.0
        value = self.price_intercept + spread * merit_cost + self.residual_coefficient * residual / 10000 + self.price_hour_offsets.get(str(local.hour), 0.0) + self.price_month_offsets.get(str(local.month), 0.0)
        return {"value": value, "p10": value + self.residual_p10, "p90": value + self.residual_p90, "load": load, "residual_load": residual, "model_type": self.model_type, **(dispatch_result or {})}

    def predict_price(self, ts: datetime, wind: float, solar: float, history=(), residual_override: float | None = None) -> dict:
        return self.predict_price_with_context(ts, wind, solar, history=history, residual_override=residual_override, context=None)


def profile_key(row: dict, with_month: bool) -> str:
    local = utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin"))
    prefix = f"month:{local.month}:" if with_month else ""
    return f"{prefix}weekday:{local.weekday()}:hour:{local.hour}:holiday:{german_holiday(local.date())}"


def fit_load_price(rows: list[dict], version: str) -> LoadPriceModel:
    max_ts = max(utc(row["ts"]) for row in rows)
    profile_base: dict[str, float] = {}
    profile_delta_sums: dict[str, float] = {}
    profile_weights: dict[str, float] = {}
    hourly_base: dict[int, float] = {}
    hourly_delta_sums: dict[int, float] = {}
    hourly_weights: dict[int, float] = {}
    total_load_weighted = 0.0
    total_weight = 0.0
    for row in rows:
        ts = utc(row["ts"])
        age_days = max(0.0, (max_ts - ts).total_seconds() / 86400.0)
        weight = math.exp(-age_days / 90.0)
        load_val = float(row["load"])
        local = ts.astimezone(BERLIN)
        for key in (profile_key(row, True), profile_key(row, False)):
            if key not in profile_base:
                profile_base[key] = load_val
                profile_delta_sums[key] = 0.0
                profile_weights[key] = 0.0
            profile_delta_sums[key] += weight * (load_val - profile_base[key])
            profile_weights[key] += weight
        if local.hour not in hourly_base:
            hourly_base[local.hour] = load_val
            hourly_delta_sums[local.hour] = 0.0
            hourly_weights[local.hour] = 0.0
        hourly_delta_sums[local.hour] += weight * (load_val - hourly_base[local.hour])
        hourly_weights[local.hour] += weight
        total_load_weighted += weight * load_val
        total_weight += weight
    load_profiles = {key: profile_base[key] + profile_delta_sums[key] / profile_weights[key] for key in profile_base}
    load_profiles.update({f"hour:{hour}": hourly_base[hour] + hourly_delta_sums[hour] / hourly_weights[hour] for hour in hourly_base})
    recent_load = total_load_weighted / total_weight if total_weight > 0.0 else sum(float(row["load"]) for row in rows) / len(rows)
    x = [residual_load(row) / 10000 for row in rows]
    y = [float(row["day_ahead_price"]) * 0.1 for row in rows]
    mean_x, mean_y = sum(x) / len(x), sum(y) / len(y)
    denominator = sum((value - mean_x) ** 2 for value in x)
    coefficient = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y)) / denominator if denominator > 1e-9 else 0.0
    intercept = mean_y - coefficient * mean_x
    hour_offsets, month_offsets = {}, {}
    for selector, output in ((lambda row: utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin")).hour, hour_offsets), (lambda row: utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin")).month, month_offsets)):
        groups = {}
        for row, feature, price in zip(rows, x, y):
            groups.setdefault(selector(row), []).append(price - intercept - coefficient * feature)
        for key, values in groups.items():
            output[str(key)] = sum(values) / len(values)
    errors = [price - (intercept + coefficient * feature) for feature, price in zip(x, y)]
    return LoadPriceModel(version, load_profiles, recent_load, intercept, coefficient, hour_offsets, month_offsets, quantile(errors, 0.1), quantile(errors, 0.9), sum(float(row.get("biomass", 0)) for row in rows) / len(rows), sum(float(row.get("hydro", 0)) for row in rows) / len(rows), "candidate")


def fit_merit_order(rows: list[dict], version: str, stack: list[dict] | None = None) -> LoadPriceModel:
    """Calibrate marginal spread plus residual/calendar corrections on past rows only."""
    model = fit_load_price(rows, version)
    units = [dict(unit) for unit in (stack or DEFAULT_STACK)]
    surplus, scarcity = -5.0, 30.0
    features, targets = [], []
    for row in rows:
        residual = residual_load(row)
        merit = dispatch(residual, units, surplus, scarcity)["merit_cost_ct_kwh"]
        features.append([1.0, merit, residual / 10000])
        targets.append(float(row["day_ahead_price"]) * 0.1)
    intercept, spread, coefficient = linear_regression(features, targets)
    hour_offsets, month_offsets = {}, {}
    for selector, output in ((lambda row: utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin")).hour, hour_offsets), (lambda row: utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin")).month, month_offsets)):
        groups = {}
        for row, feature, price in zip(rows, features, targets):
            groups.setdefault(selector(row), []).append(price - sum(value * part for value, part in zip((intercept, spread, coefficient), feature)))
        for key, values in groups.items():
            output[str(key)] = sum(values) / len(values)
    errors = []
    for row, feature, price in zip(rows, features, targets):
        local = utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin"))
        predicted = sum(value * part for value, part in zip((intercept, spread, coefficient), feature)) + hour_offsets[str(local.hour)] + month_offsets[str(local.month)]
        errors.append(price - predicted)
    return LoadPriceModel(**{**asdict(model), "price_intercept": intercept, "residual_coefficient": coefficient, "price_hour_offsets": hour_offsets, "price_month_offsets": month_offsets, "residual_p10": quantile(errors, 0.1), "residual_p90": quantile(errors, 0.9), "model_type": "residual_merit_order", "merit_stack": units, "merit_spread": spread, "surplus_price_ct_kwh": surplus, "scarcity_price_ct_kwh": scarcity})


def wind_spatial_features(weather) -> tuple[float, float]:
    """Compute north/south 100m cubic wind spatial contrast features; returns (0.0, 0.0) when absent."""
    if not weather:
        return 0.0, 0.0
    by_loc = {w.location_id: max(0.0, float(w.wind_100m_ms)) ** 3 for w in weather}
    wind_n = sum(by_loc.get(loc, 0.0) for loc in NORTH_REGIONS) / len(NORTH_REGIONS)
    wind_s = sum(by_loc.get(loc, 0.0) for loc in SOUTH_REGIONS) / len(SOUTH_REGIONS)
    wind_diff = (wind_n - wind_s) / 1000.0
    wind_log_ratio = 0.0 if (wind_n < 0.0 or wind_s < 0.0) else math.log((wind_n + 1.0) / (wind_s + 1.0))
    return wind_diff, wind_log_ratio


def compute_causal_regime_contexts(
    rows: list[dict],
    load_predictor=None,
    mean_biomass: float = 0.0,
    mean_hydro: float = 0.0,
) -> list[dict]:
    """Build strictly causal series context (24h spread/dev, 1h/3h ramps, N/S wind) aligned to `rows`."""
    if not rows:
        return []
    indexed = sorted(enumerate(rows), key=lambda item: utc(item[1]["ts"]))
    timestamps = [utc(r["ts"]) for _, r in indexed]

    residuals: list[float] = []
    for (_, r), ts in zip(indexed, timestamps):
        if load_predictor is not None:
            load_val = float(load_predictor(ts))
            bio = mean_biomass
            hyd = mean_hydro
        else:
            load_val = float(r["load"])
            bio = float(r.get("biomass", 0.0))
            hyd = float(r.get("hydro", 0.0))
        res = load_val - float(r.get("wind_onshore", 0.0)) - float(r.get("wind_offshore", 0.0)) - float(r.get("solar", 0.0)) - bio - hyd
        residuals.append(res)

    contexts_sorted: list[dict] = []
    window_start = 0
    ptr_1h = 0
    ptr_3h = 0

    for i, ((_, r), ts, res_i) in enumerate(zip(indexed, timestamps, residuals)):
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

        wind_diff, wind_log_ratio = wind_spatial_features(r.get("weather"))
        contexts_sorted.append(
            {
                "residual": res_i,
                "spread_24h": spread_24h,
                "dev_24h": dev_24h,
                "ramp_1h": ramp_1h,
                "ramp_3h": ramp_3h,
                "wind_diff": wind_diff,
                "wind_log_ratio": wind_log_ratio,
            }
        )

    contexts_out = [{}] * len(indexed)
    for sorted_pos, (orig_idx, _) in enumerate(indexed):
        contexts_out[orig_idx] = contexts_sorted[sorted_pos]
    return contexts_out


def fit_three_regime_price(
    rows: list[dict],
    version: str,
    stack: list[dict] | None = None,
    low_q: float = 0.15,
    high_q: float = 0.85,
    alpha_normal: float = 1000.0,
    alpha_extreme: float = 500.0,
) -> LoadPriceModel:
    """Calibrate A1_zero_anchor: 3-regime ridge price model + Europe/Berlin weekday/weekend profile (w=0.0)."""
    ordered = sorted(rows, key=lambda row: utc(row["ts"]))
    model = fit_load_price(ordered, version)
    units = [dict(unit) for unit in (stack or DEFAULT_STACK)]
    surplus, scarcity = -5.0, 30.0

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
        merit = dispatch(res_i, units, surplus, scarcity)["merit_cost_ct_kwh"]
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

    return LoadPriceModel(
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
            "scarcity_price_ct_kwh": scarcity,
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
            "anchor_weight": 0.0,
        }
    )


_BASELINE_CACHE = {}


def baseline_load(row: dict, train: list[dict]) -> float:
    key = ("load", id(train))
    if key not in _BASELINE_CACHE:
        groups = {}
        for candidate in train:
            groups.setdefault(profile_key(candidate, False), []).append(float(candidate["load"]))
        _BASELINE_CACHE[key] = ({name: sum(values) / len(values) for name, values in groups.items()}, sum(float(candidate["load"]) for candidate in train) / len(train))
    profiles, fallback = _BASELINE_CACHE[key]
    return profiles.get(profile_key(row, False), fallback)


def baseline_price(row: dict, train: list[dict]) -> float:
    key = ("price", id(train))
    if key not in _BASELINE_CACHE:
        groups = {}
        for candidate in train:
            local = utc(candidate["ts"]).astimezone(ZoneInfo("Europe/Berlin"))
            groups.setdefault(local.hour, []).append(float(candidate["day_ahead_price"]) * 0.1)
        _BASELINE_CACHE[key] = ({name: sum(values) / len(values) for name, values in groups.items()}, sum(float(candidate["day_ahead_price"]) * 0.1 for candidate in train) / len(train))
    profiles, fallback = _BASELINE_CACHE[key]
    local = utc(row["ts"]).astimezone(ZoneInfo("Europe/Berlin"))
    return profiles.get(local.hour, fallback)


def model_from_evidence(data: dict) -> LoadPriceModel:
    allowed = {f.name for f in fields(LoadPriceModel)}
    values = {k: v for k, v in dict(data["model"]).items() if k in allowed}
    version = values.pop("version")
    values["status"] = "active"
    return LoadPriceModel(version=version, **values)


def price_horizons(train: list[dict], holdout: list[dict], models: dict[str, LoadPriceModel]) -> dict:
    results = {}
    combined = train + holdout
    model_contexts: dict[str, list[dict] | None] = {}
    for name, model in models.items():
        if model.model_type == "three_regime_zero_anchor":
            model_contexts[name] = compute_causal_regime_contexts(
                combined,
                load_predictor=model.predict_load,
                mean_biomass=model.mean_biomass,
                mean_hydro=model.mean_hydro,
            )[len(train) :]
        else:
            model_contexts[name] = None
    for hours in (24, 48, 72, 168):
        selected = holdout[-hours:]
        offset = len(holdout) - len(selected)
        scores = {name: 0.0 for name in (*models, "hour_baseline")}
        for idx, row in enumerate(selected):
            renewable = sum(float(row.get(target, 0.0)) for target in ("wind_onshore", "wind_offshore", "solar"))
            actual = float(row["day_ahead_price"]) * 0.1
            for name, model in models.items():
                ctxs = model_contexts[name]
                if ctxs is not None:
                    val = model.predict_price_with_context(row["ts"], renewable, 0, context=ctxs[offset + idx])["value"]
                else:
                    val = model.predict_price(row["ts"], renewable, 0)["value"]
                scores[name] += abs(val - actual)
            scores["hour_baseline"] += abs(baseline_price(row, train) - actual)
        results[str(hours)] = {"rows": len(selected), "price_mae_ct_kwh": {name: value / len(selected) for name, value in scores.items()}}
    return results


def guarded_load_price_recalibrate(repository, rows: list[dict], now: datetime, minimum: int = 48) -> dict:
    if len(rows) < minimum:
        return {"status": "insufficient_data", "observations": len(rows), "required": minimum}
    rows = sorted(rows, key=lambda row: utc(row["ts"]))
    split = int(len(rows) * 0.7)
    train, holdout = rows[:split], rows[split:]
    if not holdout or utc(train[-1]["ts"]) >= utc(holdout[0]["ts"]):
        raise ValueError("Future leakage guard: holdout must follow training")
    version = "merit-order-" + utc(now).strftime("%Y%m%dT%H%M%SZ")
    three_regime = fit_three_regime_price(train, version)
    merit = fit_merit_order(train, version)
    linear = fit_load_price(train, version + "-linear")
    previous_row = repository.get_config("active_load_price_model")
    previous = model_from_evidence(json.loads(previous_row)) if previous_row else fit_load_price(train, "initial-baseline")

    combined = train + holdout
    three_regime_ctxs = compute_causal_regime_contexts(
        combined,
        load_predictor=three_regime.predict_load,
        mean_biomass=three_regime.mean_biomass,
        mean_hydro=three_regime.mean_hydro,
    )[len(train) :]
    prev_ctxs = (
        compute_causal_regime_contexts(
            combined,
            load_predictor=previous.predict_load,
            mean_biomass=previous.mean_biomass,
            mean_hydro=previous.mean_hydro,
        )[len(train) :]
        if previous.model_type == "three_regime_zero_anchor"
        else None
    )

    load_metrics = {"candidate": 0.0, "previous": 0.0, "same_weekday_hour_baseline": 0.0}
    price_totals = {"three_regime": 0.0, "merit_order": 0.0, "previous": 0.0, "linear_candidate": 0.0, "hour_baseline": 0.0}
    three_regime_preds: list[float] = []
    merit_preds: list[float] = []

    for idx, row in enumerate(holdout):
        renewable = sum(float(row.get(target, 0.0)) for target in ("wind_onshore", "wind_offshore", "solar"))
        actual_load = float(row["load"])
        actual_price = float(row["day_ahead_price"]) * 0.1

        load_metrics["candidate"] += abs(three_regime.predict_load(row["ts"]) - actual_load)
        load_metrics["previous"] += abs(previous.predict_load(row["ts"]) - actual_load)
        load_metrics["same_weekday_hour_baseline"] += abs(baseline_load(row, train) - actual_load)

        p_three = three_regime.predict_price_with_context(row["ts"], renewable, 0, context=three_regime_ctxs[idx])["value"]
        p_merit = merit.predict_price(row["ts"], renewable, 0)["value"]
        p_prev = (
            previous.predict_price_with_context(row["ts"], renewable, 0, context=prev_ctxs[idx])["value"]
            if prev_ctxs is not None
            else previous.predict_price(row["ts"], renewable, 0)["value"]
        )
        p_lin = linear.predict_price(row["ts"], renewable, 0)["value"]

        three_regime_preds.append(p_three)
        merit_preds.append(p_merit)
        price_totals["three_regime"] += abs(p_three - actual_price)
        price_totals["merit_order"] += abs(p_merit - actual_price)
        price_totals["previous"] += abs(p_prev - actual_price)
        price_totals["linear_candidate"] += abs(p_lin - actual_price)
        price_totals["hour_baseline"] += abs(baseline_price(row, train) - actual_price)

    n_holdout = len(holdout)
    for name in load_metrics:
        load_metrics[name] /= n_holdout
    price_metrics = {name: total / n_holdout for name, total in price_totals.items()}

    use_three_regime = price_metrics["three_regime"] <= price_metrics["merit_order"]
    candidate = three_regime if use_three_regime else merit
    predictions = three_regime_preds if use_three_regime else merit_preds
    price_metrics["candidate"] = price_metrics["three_regime"] if use_three_regime else price_metrics["merit_order"]
    metrics = {"load": load_metrics, "price": price_metrics}

    models = {"candidate": candidate, "previous": previous, "linear_candidate": linear}
    plausible = len({round(value, 9) for value in predictions}) > 1 and any(abs(value) > 1e-9 for value in predictions)
    load_passed = metrics["load"]["candidate"] <= metrics["load"]["previous"] and metrics["load"]["candidate"] <= metrics["load"]["same_weekday_hour_baseline"]
    price_passed = plausible and all(metrics["price"]["candidate"] <= metrics["price"][name] for name in ("previous", "linear_candidate", "hour_baseline"))
    any_passed = load_passed or price_passed

    load_src = candidate if load_passed else previous
    price_src = candidate if price_passed else previous
    selected_version = version if any_passed else previous.version
    selected = LoadPriceModel(
        **{
            **asdict(price_src),
            "version": selected_version,
            "load_profiles": load_src.load_profiles,
            "recent_load": load_src.recent_load,
            "status": "active" if any_passed else previous.status,
        }
    )

    target_decisions = {
        "load": {
            "status": "activated" if load_passed else "retained",
            "selected_version": version if load_passed else previous.version,
        },
        "price": {
            "status": "activated" if price_passed else "retained",
            "selected_version": version if price_passed else previous.version,
        },
    }
    target_versions = {
        "load": version if load_passed else previous.version,
        "price": version if price_passed else previous.version,
    }

    evidence = {
        "model": {**asdict(selected if any_passed else candidate)},
        "metrics": metrics,
        "price_horizons": price_horizons(train, holdout, models),
        "target_decisions": target_decisions,
        "target_versions": target_versions,
        "previous_version": previous.version,
        "candidate_version": version,
        "plausible_nonconstant": plausible,
        "prediction_min_ct_kwh": min(predictions),
        "prediction_max_ct_kwh": max(predictions),
        "train_rows": len(train),
        "holdout_rows": len(holdout),
        "evaluated_at": utc(now).isoformat(),
        "first_ts": utc(rows[0]["ts"]).isoformat(),
        "last_ts": utc(rows[-1]["ts"]).isoformat(),
    }
    repository.save_candidate_model(version, evidence)
    if any_passed:
        repository.set_config("active_load_price_model", json.dumps(evidence))
        return {"status": "activated", "version": version, "evidence": evidence}
    return {"status": "retained", "version": previous.version, "candidate": version, "evidence": evidence}
