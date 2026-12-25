"""Explainable generation-mix CO2 plus explicit battery/trade sensitivities."""
from dataclasses import asdict, dataclass, field
import json
import math

from .domain import ContractError, utc

DEFAULT_FACTORS = {
    "coal": 820.0, "lignite": 900.0, "gas": 490.0, "biomass": 230.0,
    "hydro": 24.0, "nuclear": 12.0, "wind_onshore": 11.0,
    "wind_offshore": 11.0, "solar": 48.0,
}
REQUIRED = ("coal", "gas", "biomass", "hydro", "wind_onshore", "wind_offshore", "solar")
ACCOUNTED_CARRIERS = REQUIRED + ("lignite", "nuclear")


@dataclass(frozen=True)
class StorageScenario:
    capacity_mwh: float = 0.0
    power_mw: float = 0.0
    round_trip_efficiency: float = 1.0
    initial_soc_mwh: float = 0.0
    name: str = "none"

    def __post_init__(self):
        for name in ("capacity_mwh", "power_mw", "initial_soc_mwh"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if not math.isfinite(self.round_trip_efficiency) or not 0 < self.round_trip_efficiency <= 1:
            raise ValueError("round_trip_efficiency must be finite and in (0, 1]")
        if self.initial_soc_mwh > self.capacity_mwh:
            raise ValueError("initial_soc_mwh must not exceed capacity_mwh")

    def apply(self, residual_mw: float, soc_mwh: float, dt_hours: float) -> dict:
        if not math.isfinite(residual_mw):
            raise ValueError("residual_mw must be finite")
        if not math.isfinite(soc_mwh) or soc_mwh < 0:
            raise ValueError("soc_mwh must be finite and nonnegative")
        if soc_mwh > self.capacity_mwh:
            raise ValueError("soc_mwh must not exceed capacity_mwh")
        if not math.isfinite(dt_hours) or dt_hours <= 0:
            raise ValueError("dt_hours must be finite and positive")
        if self.capacity_mwh == 0 or self.power_mw == 0:
            return {"adjusted_residual_mw": residual_mw, "charge_mw": 0.0, "discharge_mw": 0.0, "soc_mwh": soc_mwh}

        eta_c = eta_d = math.sqrt(self.round_trip_efficiency)
        if residual_mw < 0:
            charge_headroom = (self.capacity_mwh - soc_mwh) / (eta_c * dt_hours)
            charge = min(-residual_mw, self.power_mw, charge_headroom)
            new_soc = self.capacity_mwh if charge == charge_headroom else soc_mwh + charge * eta_c * dt_hours
            return {"adjusted_residual_mw": residual_mw + charge, "charge_mw": charge, "discharge_mw": 0.0, "soc_mwh": new_soc}

        available_discharge = eta_d * soc_mwh / dt_hours
        discharge = min(residual_mw, self.power_mw, available_discharge)
        new_soc = 0.0 if discharge == available_discharge else soc_mwh - discharge * dt_hours / eta_d
        return {"adjusted_residual_mw": residual_mw - discharge, "charge_mw": 0.0, "discharge_mw": discharge, "soc_mwh": new_soc}


@dataclass(frozen=True)
class TradeScenario:
    net_import_delta_mw: float = 0.0
    name: str = "none"

    def __post_init__(self):
        if not math.isfinite(self.net_import_delta_mw):
            raise ValueError("net_import_delta_mw must be finite")


@dataclass(frozen=True)
class MixCO2Model:
    version: str = "mix-factors-v1"
    factors: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_FACTORS))
    gas_share: float = 0.8
    coal_share: float = 0.2
    import_factor: float = 400.0
    status: str = "configured_estimated"
    lignite_share: float = 0.0
    residual_tiers: tuple[dict[str, float | int | None], ...] = ()
    residual_intercept_mw_g_kwh: float | None = None
    residual_slope_g_kwh: float | None = None
    residual_curve: tuple[dict[str, float], ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "factors", dict(self.factors))
        object.__setattr__(self, "residual_tiers", tuple(dict(tier) for tier in self.residual_tiers))
        object.__setattr__(self, "residual_curve", tuple(dict(knot) for knot in self.residual_curve))

    def to_dict(self) -> dict:
        data = asdict(self)
        data["residual_tiers"] = [dict(tier) for tier in self.residual_tiers]
        data["residual_curve"] = [dict(knot) for knot in self.residual_curve]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "MixCO2Model":
        factors = dict(DEFAULT_FACTORS)
        if isinstance(data.get("factors"), dict):
            factors.update({str(k): float(v) for k, v in data["factors"].items()})
        tiers_raw = data.get("residual_tiers") or ()
        tiers = tuple(dict(tier) for tier in tiers_raw)
        curve_raw = data.get("residual_curve") or ()
        curve = tuple(
            {
                "residual_mw": float(knot["residual_mw"]),
                "fossil_emissions_mw_g_kwh": float(knot["fossil_emissions_mw_g_kwh"]),
            }
            for knot in curve_raw
        )
        intercept_raw = data.get("residual_intercept_mw_g_kwh")
        slope_raw = data.get("residual_slope_g_kwh")
        return cls(
            version=str(data.get("version", "mix-factors-v1")),
            factors=factors,
            gas_share=float(data.get("gas_share", 0.8)),
            coal_share=float(data.get("coal_share", 0.2)),
            import_factor=float(data.get("import_factor", 400.0)),
            status=str(data.get("status", "configured_estimated")),
            lignite_share=float(data.get("lignite_share", 0.0)),
            residual_tiers=tiers,
            residual_intercept_mw_g_kwh=float(intercept_raw) if intercept_raw is not None else None,
            residual_slope_g_kwh=float(slope_raw) if slope_raw is not None else None,
            residual_curve=curve,
        )

    def _has_residual_affine(self) -> bool:
        return (
            self.residual_intercept_mw_g_kwh is not None
            and self.residual_slope_g_kwh is not None
        )

    def _tier_effective_intensity(self, residual_mw: float) -> float:
        for tier in self.residual_tiers:
            upper = tier.get("upper_mw")
            if upper is None or residual_mw <= float(upper):
                return float(tier["effective_intensity_g_kwh"])
        return float(self.residual_tiers[-1]["effective_intensity_g_kwh"])

    def intensity(self, row: dict, adjusted_residual_mw: float | None = None, trade_delta_mw: float = 0.0) -> dict:
        missing = [name for name in REQUIRED if name not in row]
        if missing and not row.get("forecast_residual"):
            raise ContractError("insufficient_input", "Missing CO2 carriers", {"carriers": missing})
        load = float(row.get("load", 0.0))
        if load <= 0:
            raise ContractError("zero_load", "CO2 intensity requires positive load", {"load": load})
        residual = adjusted_residual_mw if adjusted_residual_mw is not None else _residual_mw(row)
        emissions = sum(float(row.get(name, 0.0)) * self.factors.get(name, 0.0) for name in ACCOUNTED_CARRIERS)
        if row.get("forecast_residual") and self.residual_curve:
            emissions += _eval_monotone_pwl(self.residual_curve, residual)
            emissions += trade_delta_mw * self.import_factor
        elif row.get("forecast_residual") and self._has_residual_affine():
            emissions += max(
                0.0,
                float(self.residual_intercept_mw_g_kwh)
                + float(self.residual_slope_g_kwh) * residual,
            )
            emissions += trade_delta_mw * self.import_factor
        elif row.get("forecast_residual") and self.residual_tiers:
            if residual > 0:
                emissions += residual * self._tier_effective_intensity(residual)
            emissions += trade_delta_mw * self.import_factor
        else:
            emissions += float(row.get("import", 0.0)) * self.import_factor
            emissions -= float(row.get("export", 0.0)) * self.import_factor
            emissions += trade_delta_mw * self.import_factor
            if residual > 0 and row.get("forecast_residual"):
                emissions += residual * (
                    self.gas_share * self.factors["gas"]
                    + self.coal_share * self.factors["coal"]
                    + self.lignite_share * self.factors.get("lignite", 0.0)
                )
        return {"value": emissions / load, "origin": "estimated", "limitations": ["Operational planning factors, not measured country-specific intensity", "Import factor is estimated and configurable", "Residual fossil shares and negative surplus remain explicit"]}


def _residual_mw(row: dict) -> float:
    return float(row.get("load", 0.0)) - sum(
        float(row.get(name, 0.0)) for name in ("wind_onshore", "wind_offshore", "solar", "biomass", "hydro")
    )


def _quantile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        return 0.0
    pos = (len(sorted_values) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] * (1 - (pos - lo)) + sorted_values[hi] * (pos - lo)


def _fit_nonnegative_affine(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Exact 2-variable NNLS fit for y ~ a + b*x subject to a >= 0, b >= 0."""
    n = len(xs)
    if n == 0:
        return 0.0, 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx > 0.0:
        b = sxy / sxx
        a = my - b * mx
    else:
        b = 0.0
        a = my
    if a >= 0.0 and b >= 0.0:
        return a, b
    denom_x2 = sum(x * x for x in xs)
    b1 = max(0.0, sum(x * y for x, y in zip(xs, ys)) / denom_x2) if denom_x2 > 0.0 else 0.0
    sse1 = sum((b1 * x - y) ** 2 for x, y in zip(xs, ys))
    a2 = max(0.0, my)
    sse2 = sum((a2 - y) ** 2 for y in ys)
    sse0 = sum(y * y for y in ys)
    return min(((sse1, (0.0, b1)), (sse2, (a2, 0.0)), (sse0, (0.0, 0.0))), key=lambda item: item[0])[1]


def _median(values: list[float]) -> float:
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    mid = n // 2
    if n % 2 == 1:
        return sorted_vals[mid]
    return 0.5 * (sorted_vals[mid - 1] + sorted_vals[mid])


def _pava_nondecreasing(values: list[float], weights: list[float]) -> list[float]:
    """Pool Adjacent Violators Algorithm enforcing monotone non-decreasing order."""
    blocks: list[list[float]] = []  # [weighted_sum, total_weight, count]
    for value, weight in zip(values, weights):
        blocks.append([value * weight, weight, 1.0])
        while len(blocks) >= 2:
            left, right = blocks[-2], blocks[-1]
            if left[0] / left[1] > right[0] / right[1]:
                left[0] += right[0]
                left[1] += right[1]
                left[2] += right[2]
                blocks.pop()
            else:
                break
    result: list[float] = []
    for weighted_sum, total_weight, count in blocks:
        level = weighted_sum / total_weight
        result.extend([level] * int(count))
    return result


def _fit_monotone_pwl_curve(
    xs: list[float],
    ys: list[float],
    num_bins: int = 5,
) -> tuple[dict[str, float], ...]:
    """Fit a continuous, monotone non-decreasing piecewise-linear curve via quantile medians + PAVA."""
    if not xs or not ys or len(xs) != len(ys):
        return ()
    pairs = sorted(zip(xs, ys), key=lambda item: item[0])
    n = len(pairs)
    k = max(1, min(num_bins, n))
    knot_xs: list[float] = []
    knot_ys: list[float] = []
    knot_ws: list[float] = []
    for i in range(k):
        lo = (i * n) // k
        hi = ((i + 1) * n) // k
        if hi <= lo:
            continue
        bucket = pairs[lo:hi]
        knot_xs.append(_median([p[0] for p in bucket]))
        knot_ys.append(_median([p[1] for p in bucket]))
        knot_ws.append(float(len(bucket)))
    mono_ys = _pava_nondecreasing(knot_ys, knot_ws)
    knots: list[dict[str, float]] = []
    for x, y in zip(knot_xs, mono_ys):
        y_clamped = max(0.0, float(y))
        if knots and x <= knots[-1]["residual_mw"]:
            knots[-1]["fossil_emissions_mw_g_kwh"] = max(
                knots[-1]["fossil_emissions_mw_g_kwh"], y_clamped
            )
        else:
            knots.append({
                "residual_mw": float(x),
                "fossil_emissions_mw_g_kwh": y_clamped,
            })
    return tuple(knots)


def _eval_monotone_pwl(curve: tuple[dict[str, float], ...], residual_mw: float) -> float:
    """Evaluate monotone PWL curve with linear non-negative extrapolation at both tails."""
    if not curve:
        return 0.0
    if len(curve) == 1:
        return max(0.0, float(curve[0]["fossil_emissions_mw_g_kwh"]))
    x_first = float(curve[0]["residual_mw"])
    y_first = float(curve[0]["fossil_emissions_mw_g_kwh"])
    if residual_mw <= x_first:
        x_next = float(curve[1]["residual_mw"])
        y_next = float(curve[1]["fossil_emissions_mw_g_kwh"])
        slope = (y_next - y_first) / (x_next - x_first) if x_next > x_first else 0.0
        return max(0.0, y_first + slope * (residual_mw - x_first))
    x_last = float(curve[-1]["residual_mw"])
    y_last = float(curve[-1]["fossil_emissions_mw_g_kwh"])
    if residual_mw >= x_last:
        x_prev = float(curve[-2]["residual_mw"])
        y_prev = float(curve[-2]["fossil_emissions_mw_g_kwh"])
        slope = (y_last - y_prev) / (x_last - x_prev) if x_last > x_prev else 0.0
        return max(0.0, y_last + slope * (residual_mw - x_last))
    for i in range(len(curve) - 1):
        x0 = float(curve[i]["residual_mw"])
        y0 = float(curve[i]["fossil_emissions_mw_g_kwh"])
        x1 = float(curve[i + 1]["residual_mw"])
        y1 = float(curve[i + 1]["fossil_emissions_mw_g_kwh"])
        if x0 <= residual_mw <= x1:
            t = (residual_mw - x0) / (x1 - x0) if x1 > x0 else 0.0
            return max(0.0, y0 + t * (y1 - y0))
    return max(0.0, y_last)


def fit_rolling_mix(rows: list[dict], version: str) -> MixCO2Model:
    gas = sum(max(0.0, float(row.get("gas", 0.0))) for row in rows)
    coal = sum(max(0.0, float(row.get("coal", 0.0))) for row in rows)
    lignite = sum(max(0.0, float(row.get("lignite", 0.0))) for row in rows)
    total = gas + coal + lignite
    if total > 0:
        gas_share = gas / total
        coal_share = coal / total
        lignite_share = lignite / total
        fossil_intensity = (
            gas * DEFAULT_FACTORS["gas"]
            + coal * DEFAULT_FACTORS["coal"]
            + lignite * DEFAULT_FACTORS["lignite"]
        ) / total
    else:
        gas_share, coal_share, lignite_share, fossil_intensity = 0.8, 0.2, 0.0, 400.0

    tiers: list[dict[str, float | int | None]] = []
    if rows:
        residuals = sorted(_residual_mw(row) for row in rows)
        q25 = _quantile(residuals, 0.25)
        q75 = _quantile(residuals, 0.75)
        if q25 < q75:
            raw_buckets = [
                [row for row in rows if _residual_mw(row) <= q25],
                [row for row in rows if q25 < _residual_mw(row) < q75],
                [row for row in rows if _residual_mw(row) >= q75],
            ]
        elif residuals[0] < residuals[-1]:
            raw_buckets = [
                [row for row in rows if _residual_mw(row) < q75],
                [row for row in rows if _residual_mw(row) >= q75],
            ]
        else:
            raw_buckets = [list(rows)]

        non_empty = [bucket for bucket in raw_buckets if bucket]
        for idx, bucket in enumerate(non_empty):
            b_lig = sum(max(0.0, float(row.get("lignite", 0.0))) for row in bucket)
            b_coal = sum(max(0.0, float(row.get("coal", 0.0))) for row in bucket)
            b_gas = sum(max(0.0, float(row.get("gas", 0.0))) for row in bucket)
            b_tot = b_lig + b_coal + b_gas
            pos_res = sum(max(0.0, _residual_mw(row)) for row in bucket)
            if b_tot > 0:
                ls, cs, gs = b_lig / b_tot, b_coal / b_tot, b_gas / b_tot
            else:
                ls, cs, gs = 0.0, 0.2, 0.8
            t_intensity = (
                ls * DEFAULT_FACTORS["lignite"]
                + cs * DEFAULT_FACTORS["coal"]
                + gs * DEFAULT_FACTORS["gas"]
            )
            fossil_em = (
                b_lig * DEFAULT_FACTORS["lignite"]
                + b_coal * DEFAULT_FACTORS["coal"]
                + b_gas * DEFAULT_FACTORS["gas"]
            )
            coverage_ratio = (b_tot / pos_res) if pos_res > 0 else 1.0
            effective_intensity = (fossil_em / pos_res) if pos_res > 0 else t_intensity
            tiers.append({
                "upper_mw": None if idx == len(non_empty) - 1 else float(max(_residual_mw(row) for row in bucket)),
                "lignite_share": ls,
                "coal_share": cs,
                "gas_share": gs,
                "fossil_intensity_g_kwh": t_intensity,
                "fossil_coverage_ratio": coverage_ratio,
                "effective_intensity_g_kwh": effective_intensity,
                "train_count": len(bucket),
            })

    intercept: float | None = None
    slope: float | None = None
    curve: tuple[dict[str, float], ...] = ()
    if rows:
        xs = [_residual_mw(row) for row in rows]
        ys = [
            max(0.0, float(row.get("lignite", 0.0))) * DEFAULT_FACTORS["lignite"]
            + max(0.0, float(row.get("coal", 0.0))) * DEFAULT_FACTORS["coal"]
            + max(0.0, float(row.get("gas", 0.0))) * DEFAULT_FACTORS["gas"]
            for row in rows
        ]
        intercept, slope = _fit_nonnegative_affine(xs, ys)
        curve = _fit_monotone_pwl_curve(xs, ys, num_bins=5)

    return MixCO2Model(
        version,
        gas_share=gas_share,
        coal_share=coal_share,
        lignite_share=lignite_share,
        import_factor=fossil_intensity,
        residual_tiers=tuple(tiers),
        residual_intercept_mw_g_kwh=intercept,
        residual_slope_g_kwh=slope,
        residual_curve=curve,
        status="candidate",
    )


def model_from_evidence(data: dict) -> MixCO2Model:
    values = dict(data["model"])
    values["status"] = "active"
    return MixCO2Model.from_dict(values)


def guarded_mix_recalibrate(repository, rows: list[dict], now, minimum: int = 48) -> dict:
    skipped = sum(1 for row in rows if any(name not in row or row[name] is None for name in REQUIRED))
    rows = [row for row in rows if all(name in row and row[name] is not None for name in REQUIRED)]
    if len(rows) < minimum:
        return {"status": "insufficient_data", "observations": len(rows), "required": minimum, "skipped": skipped}
    rows = sorted(rows, key=lambda row: utc(row["ts"]))
    split = int(len(rows) * 0.7)
    train, holdout = rows[:split], rows[split:]
    if not holdout or utc(train[-1]["ts"]) >= utc(holdout[0]["ts"]):
        raise ValueError("Future leakage guard")
    version = "mix-" + utc(now).strftime("%Y%m%dT%H%M%SZ")
    candidate = fit_rolling_mix(train, version)
    baseline = MixCO2Model()
    previous_raw = repository.get_config("active_mix_model")
    previous = model_from_evidence(json.loads(previous_raw)) if previous_raw else baseline
    candidate_mae = previous_mae = baseline_mae = 0.0
    for row in holdout:
        # Proxy is computed from actual carrier mix, not claimed measured CO2.
        actual = baseline.intensity(row)["value"]
        forecast_row = {**row, "coal": 0.0, "gas": 0.0, "lignite": 0.0, "forecast_residual": True}
        candidate_mae += abs(candidate.intensity(forecast_row)["value"] - actual)
        previous_mae += abs(previous.intensity(forecast_row)["value"] - actual)
        baseline_mae += abs(baseline.intensity(forecast_row)["value"] - actual)
    candidate_mae /= len(holdout)
    previous_mae /= len(holdout)
    baseline_mae /= len(holdout)
    evidence = {
        "model": candidate.to_dict(),
        "proxy_mae": candidate_mae,
        "previous_proxy_mae": previous_mae,
        "baseline_proxy_mae": baseline_mae,
        "train_rows": len(train),
        "holdout_rows": len(holdout),
        "evaluated_at": utc(now).isoformat(),
        "note": "Carrier-mix proxy, not measured CO2 validation",
    }
    repository.save_candidate_model(version, evidence)
    if candidate_mae <= previous_mae and candidate_mae <= baseline_mae:
        repository.set_config("active_mix_model", json.dumps(evidence))
        return {"status": "activated", "version": version, "evidence": evidence}
    return {"status": "retained", "version": previous.version, "candidate": version, "evidence": evidence}
