"""Configurable, seasonal, non-negative national renewable calibration."""
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
import json
import math
from bisect import bisect_left

from .domain import WeatherSample, utc

# Planning weights/caps, not plant-level coverage or exact installed-capacity claims.
DEFAULT_CAPACITY_MW = {"wind_onshore": 70000.0, "wind_offshore": 15000.0, "solar": 130000.0}

REGION_COORDINATES = {
    "de_coast": (54.0, 9.0, 0.20),
    "de_inland_north": (52.5, 10.0, 0.15),
    "de_east": (51.5, 12.5, 0.15),
    "de_west": (51.5, 7.0, 0.20),
    "de_south": (48.1, 11.6, 0.30),
    "offshore": (54.5, 6.5, 1.0),
}


@dataclass(frozen=True)
class TargetCalibration:
    scale: float
    bias: float = 0.0
    monthly_weights: tuple[float, ...] = (1.0,) * 12
    capacity_mw: float | None = None
    solar_mode: str = "legacy"
    wind_mode: str = "legacy"
    wind_rated_ms: float | None = None


@dataclass(frozen=True)
class CalibrationModel:
    version: str
    targets: dict[str, TargetCalibration]
    trained_until: str | None = None
    status: str = "configured_unverified"
    solar_form: str = "physical_capacity_v2"

    @classmethod
    def default(cls):
        # Initial configurable shapes; real holdout activation replaces these only when better.
        return cls("national-seasonal-v1", {
            "wind_onshore": TargetCalibration(35.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"]),
            "wind_offshore": TargetCalibration(55.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"]),
            # Unit performance at 1,000 W/m² reference irradiance; fitting learns it from observations.
            "solar": TargetCalibration(1.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"]),
        })

    def capacity_mw(self, target: str) -> float:
        configured = self.targets[target].capacity_mw
        return DEFAULT_CAPACITY_MW[target] if configured is None else configured

    def predict(self, weather: list[WeatherSample], ts: datetime) -> dict[str, float]:
        cache = getattr(self, "_weather_groups", None)
        if cache is None or cache["id"] != id(weather):
            grouped = {name: [] for name in REGION_COORDINATES}
            for row in weather:
                if row.location_id in grouped:
                    grouped[row.location_id].append(row)
            sorted_rows = {name: sorted(rows, key=lambda row: row.ts) for name, rows in grouped.items()}
            timestamps = {name: [row.ts for row in rows] for name, rows in sorted_rows.items()}
            cache = {"id": id(weather), "rows": sorted_rows, "timestamps": timestamps}
            object.__setattr__(self, "_weather_groups", cache)
        grouped = cache["rows"]
        timestamps_by_region = cache["timestamps"]
        missing = [name for name, rows in grouped.items() if not rows]
        if missing:
            raise ValueError(f"Missing representative regions: {sorted(missing)}")
        nearest = {}
        for name, rows in grouped.items():
            timestamps = timestamps_by_region[name]
            position = bisect_left(timestamps, ts)
            candidates = [rows[index] for index in (position - 1, position) if 0 <= index < len(rows)]
            nearest[name] = min(candidates, key=lambda row: abs((row.ts - ts).total_seconds()))
        month = ts.month - 1
        solar_mode = self.targets["solar"].solar_mode if "solar" in self.targets else "legacy"
        onshore_cal = self.targets.get("wind_onshore")
        onshore_mode = onshore_cal.wind_mode if onshore_cal else "legacy"
        onshore_rated = onshore_cal.wind_rated_ms if onshore_cal else None
        offshore_cal = self.targets.get("wind_offshore")
        offshore_mode = offshore_cal.wind_mode if offshore_cal else "legacy"
        offshore_rated = offshore_cal.wind_rated_ms if offshore_cal else None
        hour_of_year = (ts.timetuple().tm_yday - 1) * 24 + ts.hour
        seasonal_daylight = 0.75 + 0.25 * math.sin(2 * math.pi * (hour_of_year - 800) / 8760)
        shift_ts = ts + timedelta(minutes=30)
        raw = {"wind_onshore": 0.0, "wind_offshore": 0.0, "solar": 0.0}
        for name, (_, _, weight) in REGION_COORDINATES.items():
            sample = nearest[name]
            if name == "offshore":
                v_eff = _wind_effective_speed(sample.wind_100m_ms, offshore_mode, offshore_rated, 10.0)
                raw["wind_offshore"] += v_eff ** 3
            else:
                v_eff = _wind_effective_speed(sample.wind_100m_ms, onshore_mode, onshore_rated, 11.0)
                raw["wind_onshore"] += weight * (v_eff ** 3)
                if solar_mode == "allsky_shifted_v2":
                    raw["solar"] += weight * _interpolated_radiation(grouped[name], timestamps_by_region[name], shift_ts)
                else:
                    raw["solar"] += weight * max(0.0, sample.radiation_wm2) * (1 - sample.cloud_cover_pct / 150) * seasonal_daylight
        predictions = {}
        for target, raw_value in raw.items():
            calibration = self.targets[target]
            fitted_shape = calibration.scale * calibration.monthly_weights[month] * raw_value
            if target == "solar" and self.solar_form == "physical_capacity_v2":
                # W/m² is instantaneous power density: MW, not an energy integral.
                value = calibration.bias + self.capacity_mw(target) / 1000.0 * fitted_shape
            else:
                value = calibration.bias + fitted_shape
            predictions[target] = min(self.capacity_mw(target), max(0.0, value))
        return predictions


def _wind_effective_speed(wind_100m_ms: float, wind_mode: str, wind_rated_ms: float | None, default_rated: float) -> float:
    v = max(0.0, wind_100m_ms)
    if wind_mode == "tanh_sat_v1":
        rated = wind_rated_ms if (wind_rated_ms is not None and wind_rated_ms > 0.0) else default_rated
        return rated * math.tanh(v / rated)
    return v


def _interpolated_radiation(rows: list[WeatherSample], timestamps: list[datetime], eval_ts: datetime) -> float:
    pos = bisect_left(timestamps, eval_ts)
    if pos <= 0:
        return max(0.0, float(rows[0].radiation_wm2))
    if pos >= len(rows):
        return max(0.0, float(rows[-1].radiation_wm2))
    left = rows[pos - 1]
    right = rows[pos]
    span = (right.ts - left.ts).total_seconds()
    if span <= 0:
        return max(0.0, float(left.radiation_wm2))
    alpha = (eval_ts - left.ts).total_seconds() / span
    left_rad = max(0.0, float(left.radiation_wm2))
    right_rad = max(0.0, float(right.radiation_wm2))
    return left_rad + alpha * (right_rad - left_rad)


def seasonal_baseline(rows: list[dict], target: str) -> float:
    values = [float(row[target]) for row in rows]
    return sum(values) / len(values) if values else 0.0


def fit_candidate(rows: list[dict], version: str) -> CalibrationModel:
    """Chronological rows contain ts, weather and wind_onshore/offshore/solar observations."""
    base_targets = {
        "wind_onshore": TargetCalibration(35.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"], wind_mode="tanh_sat_v1", wind_rated_ms=11.0),
        "wind_offshore": TargetCalibration(55.0, capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"], wind_mode="tanh_sat_v1", wind_rated_ms=10.0),
        "solar": TargetCalibration(1.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"], solar_mode="allsky_shifted_v2"),
    }
    base = CalibrationModel("candidate-base", base_targets)
    targets = {}
    for target in ("wind_onshore", "wind_offshore", "solar"):
        base_scale = base.targets[target].scale
        scale = base_scale
        if target == "solar":
            # Energy-weighted ratio avoids low-irradiance shoulder hours pulling solar scale downward.
            obs_sum = 0.0
            raw_sum = 0.0
            for row in rows:
                raw = base.predict(row["weather"], utc(row["ts"]))[target] / base_scale
                observed = max(0.0, float(row[target]))
                if math.isfinite(raw) and math.isfinite(observed) and raw > 1e-9:
                    obs_sum += observed
                    raw_sum += raw
            if raw_sum > 1e-9:
                scale = max(0.0, obs_sum / raw_sum)
            monthly = []
            for month in range(1, 13):
                month_obs_sum = 0.0
                month_pred_sum = 0.0
                for row in rows:
                    if utc(row["ts"]).month != month:
                        continue
                    raw = base.predict(row["weather"], utc(row["ts"]))[target] / base_scale
                    observed = max(0.0, float(row[target]))
                    if math.isfinite(raw) and math.isfinite(observed) and raw > 1e-9:
                        month_obs_sum += observed
                        month_pred_sum += raw * scale
                monthly.append(max(0.0, min(3.0, month_obs_sum / month_pred_sum)) if month_pred_sum > 1e-9 else 1.0)
        else:
            # Non-negative bounded ratio fit; robust enough for the lean first package.
            ratios = []
            for row in rows:
                raw = base.predict(row["weather"], utc(row["ts"]))[target] / base_scale
                observed = max(0.0, float(row[target]))
                if raw > 1e-9:
                    ratios.append(observed / raw)
            if ratios:
                ratios.sort()
                scale = ratios[len(ratios) // 2]
            monthly = []
            for month in range(1, 13):
                month_ratios = []
                for row in rows:
                    if utc(row["ts"]).month != month:
                        continue
                    raw = base.predict(row["weather"], utc(row["ts"]))[target] / base_scale
                    if raw > 1e-9:
                        month_ratios.append(max(0.0, float(row[target])) / (raw * scale) if raw * scale > 0 else 1.0)
                monthly.append(max(0.0, min(3.0, sorted(month_ratios)[len(month_ratios) // 2])) if month_ratios else 1.0)
        solar_mode = "allsky_shifted_v2" if target == "solar" else "legacy"
        wind_mode = "tanh_sat_v1" if target in ("wind_onshore", "wind_offshore") else "legacy"
        wind_rated_ms = 11.0 if target == "wind_onshore" else (10.0 if target == "wind_offshore" else None)
        targets[target] = TargetCalibration(
            max(0.0, scale),
            0.0,
            tuple(monthly),
            DEFAULT_CAPACITY_MW[target],
            solar_mode=solar_mode,
            wind_mode=wind_mode,
            wind_rated_ms=wind_rated_ms,
        )
    return CalibrationModel(version, targets, utc(rows[-1]["ts"]).isoformat(), "candidate")


def mae(model: CalibrationModel, rows: list[dict], target: str) -> float:
    return sum(abs(model.predict(row["weather"], utc(row["ts"]))[target] - float(row[target])) for row in rows) / len(rows)


def guarded_recalibrate(repository, rows: list[dict], now: datetime, minimum: int = 48) -> dict:
    """Daily caller supplies chronological observations; later 30% is holdout only."""
    if len(rows) < minimum:
        return {"status": "insufficient_data", "observations": len(rows), "required": minimum}
    rows = sorted(rows, key=lambda row: utc(row["ts"]))
    split = max(1, int(len(rows) * 0.7))
    train, holdout = rows[:split], rows[split:]
    if not holdout or utc(train[-1]["ts"]) >= utc(holdout[0]["ts"]):
        raise ValueError("Chronological holdout must be later than training")
    previous_row = repository.get_active_model()
    previous = CalibrationModel.default()
    if previous_row and previous_row["version"].startswith("national-"):
        evidence = json.loads(previous_row["evidence"])
        if "model" in evidence:
            previous = model_from_dict(evidence["model"])
    if previous_row is None:
        repository.set_active_model(previous.version, {"model": model_to_dict(previous), "status": "configured_unverified"})
    version = "national-" + utc(now).strftime("%Y%m%dT%H%M%SZ")
    candidate = fit_candidate(train, version)
    baseline = CalibrationModel("seasonal-baseline", {target: TargetCalibration(0, seasonal_baseline(train, target)) for target in candidate.targets})
    evidence = {
        "model": model_to_dict(candidate),
        "train_rows": len(train),
        "holdout_rows": len(holdout),
        "metrics": {},
        "target_decisions": {},
        "previous_version": previous.version,
        "candidate_version": version,
        "activated_at": utc(now).isoformat(),
    }
    passed = {}
    for target in candidate.targets:
        scores = {"candidate": mae(candidate, holdout, target), "previous": mae(previous, holdout, target), "seasonal_baseline": mae(baseline, holdout, target)}
        evidence["metrics"][target] = scores
        prev_target = previous.targets.get(target)
        cand_target = candidate.targets[target]
        beats_baseline = scores["candidate"] <= scores["seasonal_baseline"]
        legacy_wind_migration = (
            target in {"wind_onshore", "wind_offshore"}
            and prev_target is not None
            and prev_target.wind_mode == "legacy"
            and cand_target.wind_mode == "tanh_sat_v1"
            and scores["candidate"] < scores["previous"]
        )
        passed[target] = scores["candidate"] <= scores["previous"] and (beats_baseline or legacy_wind_migration)
        decision = {
            "status": "activated" if passed[target] else "retained",
            "selected_version": version if passed[target] else previous.version,
        }
        if legacy_wind_migration and not beats_baseline:
            decision["migration_reason"] = "legacy_to_tanh_sat_v1"
        evidence["target_decisions"][target] = decision
    if any(passed.values()):
        composite = CalibrationModel(
            version,
            {target: candidate.targets[target] if passed[target] else previous.targets[target] for target in candidate.targets},
            candidate.trained_until,
            "active",
            candidate.solar_form if passed["solar"] else previous.solar_form,
        )
        evidence["model"] = model_to_dict(composite)
        repository.save_candidate_model(version, evidence)
        repository.set_active_model(version, evidence)
        return {"status": "activated", "version": version, "evidence": evidence}
    repository.save_candidate_model(version, evidence)
    return {"status": "retained", "version": previous.version, "candidate": version, "evidence": evidence}


def model_to_dict(model: CalibrationModel) -> dict:
    return {"version": model.version, "trained_until": model.trained_until, "status": model.status, "solar_form": model.solar_form, "targets": {name: asdict(value) for name, value in model.targets.items()}}


def model_from_dict(data: dict) -> CalibrationModel:
    return CalibrationModel(data["version"], {name: TargetCalibration(**{"capacity_mw": DEFAULT_CAPACITY_MW.get(name), **values, "monthly_weights": tuple(values["monthly_weights"])}) for name, values in data["targets"].items()}, data.get("trained_until"), data.get("status", "active"), data.get("solar_form", "legacy_scale_v1"))
