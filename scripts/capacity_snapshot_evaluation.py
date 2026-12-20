"""BKL-037 immutable latest-revised capacity sensitivity; offline and read-only."""
import json
import math
import sqlite3
import sys
from argparse import ArgumentParser
from bisect import bisect_right
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.calibration import (  # type: ignore[import-not-found]
    CalibrationModel,
    DEFAULT_CAPACITY_MW,
    REGION_COORDINATES,
    TargetCalibration,
    fit_candidate,
    model_from_dict,
)
from app.domain import WeatherSample, utc  # type: ignore[import-not-found]

TARGETS = ("wind_onshore", "wind_offshore", "solar")
SOLAR_SOURCES = ("solar_dc", "solar_ac")
SOURCE_TARGETS = ("wind_onshore", "wind_offshore", *SOLAR_SOURCES)
EXPECTED_SNAPSHOT_SHA256 = "aa77859b68e93b5957ab9158364fe4d784dbcd1d18aa5bf936680f9c67db9f3a"
EXPECTED_RAW_RESPONSE_SHA256 = "85f68087035078832ac4929b83425ebe301bb7884e8c7e471eb8b1fb80a46c6e"
BERLIN = ZoneInfo("Europe/Berlin")
WEATHER_FIELDS = {
    "weather": ("wind_100m_ms", "m/s"),
    "radiation": ("radiation_wm2", "W/m2"),
    "temperature_2m": ("temperature_2m_c", "Celsius"),
    "cloud_cover": ("cloud_cover_pct", "percent"),
}


def file_sha256(path):
    digest = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def finite(value, label, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"Non-numeric {label}")
    result = float(value)
    if not math.isfinite(result) or (nonnegative and result < 0):
        raise ValueError(f"Invalid {label}: {value!r}")
    return result


def next_period_end(start):
    local = start.astimezone(BERLIN)
    if (local.day, local.hour, local.minute, local.second, local.microsecond) != (1, 0, 0, 0, 0):
        raise ValueError(f"Monthly timestamp is not local month start: {start.isoformat()}")
    year, month = (local.year + 1, 1) if local.month == 12 else (local.year, local.month + 1)
    return local.replace(year=year, month=month).astimezone(timezone.utc)


class CapacityHistory:
    """Period-end effective values; nulls remain unavailable, never zero or backfilled."""

    def __init__(self, snapshot_path):
        self.snapshot_path = Path(snapshot_path)
        actual_hash = file_sha256(self.snapshot_path)
        if actual_hash != EXPECTED_SNAPSHOT_SHA256:
            raise ValueError(f"Immutable snapshot hash mismatch: {actual_hash}")
        envelope = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
        self.metadata = envelope["snapshot"]
        if self.metadata["response_sha256"] != EXPECTED_RAW_RESPONSE_SHA256:
            raise ValueError("Raw-response SHA256 metadata mismatch")
        response = envelope["response"]
        if response.get("schema_version") != "2.0" or response.get("endpoint") != "installed_power":
            raise ValueError("Unexpected installed-power schema or endpoint")
        if response.get("country") != "de" or response.get("resolution") != "P1M":
            raise ValueError("Snapshot is not the bounded German monthly series")
        attributes = response.get("attributes", {})
        if attributes.get("time_step") != "monthly" or attributes.get("timestamp_reference") != "period_end":
            raise ValueError("Unexpected time step or timestamp reference")
        if str(attributes.get("installation_decommission")).lower() != "false":
            raise ValueError("Snapshot must contain cumulative installed power")
        units = {row["id"]: row.get("unit") for row in response.get("series", [])}
        for target in SOURCE_TARGETS:
            if units.get(target) != "GW":
                raise ValueError(f"Unit mismatch for {target}: expected GW")
        self.retrieved_at = datetime.fromisoformat(self.metadata["retrieved_at"]).astimezone(timezone.utc)
        current_period = self.retrieved_at.astimezone(BERLIN).strftime("%Y-%m")
        self.excluded_unfinalized = []
        self.null_rows = {target: 0 for target in SOURCE_TARGETS}
        entries = {target: [] for target in SOURCE_TARGETS}
        previous_start = None
        for row in response.get("data", []):
            start = datetime.fromisoformat(row["timestamp"])
            if start.utcoffset() is None or (previous_start and start <= previous_start):
                raise ValueError("Naive, duplicate or non-chronological source timestamp")
            previous_start = start
            end = next_period_end(start)
            values = row.get("values", {})
            for target in SOURCE_TARGETS:
                if target not in values:
                    raise ValueError(f"Missing {target} at {row['timestamp']}")
                value = values[target]
                if value is None:
                    self.null_rows[target] += 1
                    converted = None
                else:
                    converted = finite(value, f"{target} at {row['timestamp']}", nonnegative=True) * 1000.0
                if start.astimezone(BERLIN).strftime("%Y-%m") >= current_period or end > self.retrieved_at:
                    if row["timestamp"] not in self.excluded_unfinalized:
                        self.excluded_unfinalized.append(row["timestamp"])
                    continue
                entries[target].append((end, start.astimezone(timezone.utc), converted))
        self.entries = entries
        self.ends = {target: [entry[0] for entry in rows] for target, rows in entries.items()}
        self.response_metadata = {
            key: response.get(key)
            for key in ("schema_version", "generated_at", "available_from", "available_until", "license", "deprecated")
        }
        self.response_metadata["attributes"] = attributes
        update = attributes.get("last_update_unix_seconds")
        if update is not None:
            self.response_metadata["last_update_utc"] = datetime.fromtimestamp(finite(float(update), "last_update"), timezone.utc).isoformat()
        self.excluded_unfinalized.sort()

    def at(self, target, observation_ts):
        ts = utc(observation_ts)
        position = bisect_right(self.ends[target], ts) - 1
        if position < 0:
            raise ValueError(f"No effective {target} row at {ts.isoformat()}")
        end, start, value = self.entries[target][position]
        if end > ts:
            raise AssertionError("Future capacity row selected")
        if value is None:
            raise ValueError(f"Latest effective {target} is unavailable at {start.isoformat()}")
        return value, end, start

    def summary(self, targets=SOURCE_TARGETS):
        result = {}
        for target in targets:
            valid = [row for row in self.entries[target] if row[2] is not None]
            result[target] = {
                "finalized_rows": len(self.entries[target]),
                "null_rows_in_complete_source": self.null_rows[target],
                "first_valid_period_start": valid[0][1].isoformat(),
                "first_valid_period_end_utc": valid[0][0].isoformat(),
                "last_valid_period_start": valid[-1][1].isoformat(),
                "last_valid_period_end_utc": valid[-1][0].isoformat(),
                "last_valid_capacity_mw": valid[-1][2],
            }
        return result


def load_examples(connection):
    rows = connection.execute(
        "SELECT provider,location,carrier,ts,value,unit,origin FROM raw_observations "
        "WHERE (provider='open-meteo' AND carrier IN ('weather','radiation','temperature_2m','cloud_cover')) "
        "OR (provider='energy-charts' AND location='DE' AND carrier IN ('wind_onshore','wind_offshore','solar')) "
        "ORDER BY ts,provider,location,carrier"
    ).fetchall()
    weather, observed = {}, {}
    for row in rows:
        value = finite(row["value"], f"{row['provider']}/{row['carrier']} at {row['ts']}")
        if row["provider"] == "open-meteo":
            if row["carrier"] not in WEATHER_FIELDS or row["unit"] != WEATHER_FIELDS[row["carrier"]][1]:
                raise ValueError(f"Weather unit/carrier mismatch at {row['ts']}")
            if row["carrier"] != "temperature_2m":
                finite(value, f"{row['carrier']} at {row['ts']}", nonnegative=True)
            weather.setdefault((row["ts"], row["location"]), {})[row["carrier"]] = value
        else:
            if row["carrier"] not in TARGETS or row["unit"] != "MW":
                raise ValueError(f"Actual unit/carrier mismatch at {row['ts']}")
            finite(value, f"{row['carrier']} at {row['ts']}", nonnegative=True)
            observed.setdefault(row["ts"], {})[row["carrier"]] = value
    weather_by_ts = {}
    for (ts, location), values in weather.items():
        weather_by_ts.setdefault(ts, []).append((location, values))
    examples = []
    for ts, targets in observed.items():
        samples = []
        for location, values in weather_by_ts.get(ts, []):
            if len(values) != len(WEATHER_FIELDS):
                continue
            samples.append(WeatherSample(
                location,
                utc(ts),
                values["radiation"],
                values["weather"],
                values["temperature_2m"],
                values["cloud_cover"],
                "source_copy",
            ))
        if samples and all(target in targets for target in TARGETS):
            missing = set(REGION_COORDINATES) - {sample.location_id for sample in samples}
            if missing:
                raise ValueError(f"Incomplete regions at {ts}: {sorted(missing)}")
            examples.append({"ts": ts, "weather": samples, **targets})
    examples.sort(key=lambda row: utc(row["ts"]))
    if len({row["ts"] for row in examples}) != len(examples):
        raise ValueError("Duplicate evaluation timestamps")
    return examples


def examples_sha256(rows):
    canonical = [
        {
            "ts": row["ts"],
            "weather": [
                [sample.location_id, sample.ts.isoformat(), sample.radiation_wm2, sample.wind_100m_ms, sample.temperature_2m_c, sample.cloud_cover_pct]
                for sample in sorted(row["weather"], key=lambda sample: sample.location_id)
            ],
            **{target: row[target] for target in TARGETS},
        }
        for row in rows
    ]
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return sha256(payload).hexdigest()


def raw_shapes(rows):
    shape = CalibrationModel(
        "uncalibrated-offline-shape",
        {target: TargetCalibration(1.0, capacity_mw=1e30) for target in TARGETS},
        solar_form="legacy_scale_v1",
    )
    output = []
    for row in rows:
        values = shape.predict(row["weather"], utc(row["ts"]))
        output.append({target: finite(values[target], "raw shape", nonnegative=True) for target in TARGETS})
    return output


def fit_solar(rows, shapes, capacities=None):
    """Existing upper-median/monthly-ratio fit with optional per-row physical capacity."""
    ratios = []
    bases = []
    for index, row in enumerate(rows):
        capacity_mw = DEFAULT_CAPACITY_MW["solar"] if capacities is None else capacities[index][0]
        base = capacity_mw / 1000.0 * shapes[index]["solar"]
        bases.append(base)
        if base > 1e-9:
            ratios.append(max(0.0, float(row["solar"])) / base)
    scale = sorted(ratios)[len(ratios) // 2] if ratios else 1.0
    monthly = []
    for month in range(1, 13):
        month_ratios = []
        for index, row in enumerate(rows):
            if utc(row["ts"]).month == month and bases[index] * scale > 0:
                month_ratios.append(max(0.0, float(row["solar"])) / (bases[index] * scale))
        monthly.append(max(0.0, min(3.0, sorted(month_ratios)[len(month_ratios) // 2])) if month_ratios else 1.0)
    return TargetCalibration(max(0.0, scale), 0.0, tuple(monthly), DEFAULT_CAPACITY_MW["solar"])


def predict(calibration, target, shape, month, capacity_mw, solar_form):
    fitted_shape = calibration.scale * calibration.monthly_weights[month - 1] * shape
    if target == "solar" and solar_form == "physical_capacity_v2":
        value = calibration.bias + capacity_mw / 1000.0 * fitted_shape
    else:
        value = calibration.bias + fitted_shape
    result = min(capacity_mw, max(0.0, value))
    if not math.isfinite(result):
        raise ValueError("Non-finite prediction")
    return result, max(0.0, value)


def mae(predictions, rows, target):
    return sum(abs(prediction - float(row[target])) for prediction, row in zip(predictions, rows)) / len(rows)


def prediction_metrics(predictions, rows, target, references):
    result = {"mae_mw": mae(predictions, rows, target)}
    for name, reference in references.items():
        result[f"delta_mae_vs_{name}_mw"] = result["mae_mw"] - mae(reference, rows, target)
    return result


def capacity_summary(values):
    capacities = [value[0] for value in values]
    return {
        "rows": len(values),
        "min_mw": min(capacities),
        "max_mw": max(capacities),
        "first_period_end_utc": values[0][1].isoformat(),
        "last_period_end_utc": values[-1][1].isoformat(),
        "all_period_ends_not_after_observations": True,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=PROJECT_ROOT / "src" / "backend" / "var" / "history-2024-2026.db")
    parser.add_argument("--snapshot", type=Path, default=PROJECT_ROOT / "research" / "data" / "2026-11-08-energy-charts-installed-power-de-monthly.json")
    args = parser.parse_args()
    if not args.database.is_file():
        raise FileNotFoundError(args.database)
    history = CapacityHistory(args.snapshot)
    uri = f"file:{args.database.resolve().as_posix()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        rows = load_examples(connection)
        active_row = connection.execute("SELECT version,evidence FROM models WHERE id=1").fetchone()
        coverage = connection.execute("SELECT COUNT(*),MIN(ts),MAX(ts) FROM raw_observations").fetchone()
    finally:
        connection.close()
    if active_row is None or len(rows) < 2:
        raise ValueError("Persisted active model and complete chronological examples are required")
    active_local = model_from_dict(json.loads(active_row["evidence"])["model"])
    rows = sorted(rows, key=lambda row: utc(row["ts"]))
    split = max(1, int(len(rows) * 0.7))
    train, holdout = rows[:split], rows[split:]
    if not holdout or utc(train[-1]["ts"]) >= utc(holdout[0]["ts"]):
        raise ValueError("Chronological holdout must be later than training")
    shapes = raw_shapes(rows)
    train_shapes, holdout_shapes = shapes[:split], shapes[split:]
    capacities = {
        target: [history.at(target, utc(row["ts"])) for row in rows]
        for target in SOURCE_TARGETS
    }
    fixed_candidate = fit_candidate(train, "offline-fixed-capacity-candidate")
    fitted_fixed_solar = fit_solar(train, train_shapes)
    if fitted_fixed_solar != fixed_candidate.targets["solar"]:
        raise AssertionError("Offline solar fit does not reproduce existing fixed-capacity fit")
    previous = CalibrationModel(
        "national-legacy-250-bkl027-control",
        {
            "wind_onshore": replace(active_local.targets["wind_onshore"], capacity_mw=DEFAULT_CAPACITY_MW["wind_onshore"]),
            "wind_offshore": replace(active_local.targets["wind_offshore"], capacity_mw=DEFAULT_CAPACITY_MW["wind_offshore"]),
            "solar": replace(active_local.targets["solar"], scale=250.0, capacity_mw=DEFAULT_CAPACITY_MW["solar"]),
        },
        solar_form="legacy_scale_v1",
    )
    previous_predictions = {
        target: [previous.predict(row["weather"], utc(row["ts"]))[target] for row in holdout]
        for target in TARGETS
    }
    active_predictions = {
        target: [active_local.predict(row["weather"], utc(row["ts"]))[target] for row in holdout]
        for target in TARGETS
    }
    fixed_predictions = {
        target: [fixed_candidate.predict(row["weather"], utc(row["ts"]))[target] for row in holdout]
        for target in TARGETS
    }
    baseline_values = {target: sum(float(row[target]) for row in train) / len(train) for target in TARGETS}
    baseline_predictions = {target: [baseline_values[target]] * len(holdout) for target in TARGETS}
    controls = {}
    for target in TARGETS:
        references = {
            "previous_legacy_250": previous_predictions[target],
            "persisted_local_active": active_predictions[target],
            "fixed_physical_candidate": fixed_predictions[target],
            "seasonal_baseline": baseline_predictions[target],
        }
        controls[target] = {
            "previous_legacy_250": prediction_metrics(previous_predictions[target], holdout, target, {k: v for k, v in references.items() if k != "previous_legacy_250"}),
            "persisted_local_active": prediction_metrics(active_predictions[target], holdout, target, {k: v for k, v in references.items() if k != "persisted_local_active"}),
            "fixed_physical_candidate": prediction_metrics(fixed_predictions[target], holdout, target, {k: v for k, v in references.items() if k != "fixed_physical_candidate"}),
            "seasonal_baseline": prediction_metrics(baseline_predictions[target], holdout, target, {k: v for k, v in references.items() if k != "seasonal_baseline"}),
        }

    scenarios = {}
    for solar_source in SOLAR_SOURCES:
        solar_fit = fit_solar(train, train_shapes, capacities[solar_source][:split])
        calibrations = {
            "wind_onshore": fixed_candidate.targets["wind_onshore"],
            "wind_offshore": fixed_candidate.targets["wind_offshore"],
            "solar": solar_fit,
        }
        dynamic, uncapped, fixed_same_fit = {}, {}, {}
        for target in TARGETS:
            source = solar_source if target == "solar" else target
            dynamic[target], uncapped[target], fixed_same_fit[target] = [], [], []
            for index, row in enumerate(holdout):
                ts = utc(row["ts"])
                shape = holdout_shapes[index][target]
                capacity_mw = capacities[source][split + index][0]
                solar_form = "physical_capacity_v2" if target == "solar" else fixed_candidate.solar_form
                prediction, unclipped = predict(calibrations[target], target, shape, ts.month, capacity_mw, solar_form)
                fixed_prediction, _ = predict(calibrations[target], target, shape, ts.month, DEFAULT_CAPACITY_MW[target], solar_form)
                dynamic[target].append(prediction)
                uncapped[target].append(unclipped)
                fixed_same_fit[target].append(fixed_prediction)
        target_results = {}
        for target in TARGETS:
            source = solar_source if target == "solar" else target
            references = {
                "previous_legacy_250": previous_predictions[target],
                "persisted_local_active": active_predictions[target],
                "fixed_physical_candidate": fixed_predictions[target],
                "seasonal_baseline": baseline_predictions[target],
                "same_fit_fixed_capacity": fixed_same_fit[target],
            }
            metrics: dict = prediction_metrics(dynamic[target], holdout, target, references)
            dynamic_caps = capacities[source][split:]
            cap_series = [value[0] for value in dynamic_caps]
            dynamic_clipped = [unclipped > cap for unclipped, cap in zip(uncapped[target], cap_series)]
            fixed_clipped = [unclipped > DEFAULT_CAPACITY_MW[target] for unclipped in uncapped[target]]
            changed = [abs(candidate - control) > 1e-9 for candidate, control in zip(dynamic[target], fixed_same_fit[target])]
            non_clipping_changes = sum(
                changed_row and not (dynamic_clip or fixed_clip)
                for changed_row, dynamic_clip, fixed_clip in zip(changed, dynamic_clipped, fixed_clipped)
            )
            metrics.update({
                "source_series": source,
                "capacity": capacity_summary(dynamic_caps),
                "dynamic_cap_rows": sum(dynamic_clipped),
                "fixed_cap_rows_at_same_uncapped_values": sum(fixed_clipped),
                "changed_rows_vs_same_fit_fixed_capacity": sum(changed),
                "non_clipping_changed_rows": non_clipping_changes,
                "mean_delta_vs_same_fit_fixed_capacity_mw": sum(candidate - control for candidate, control in zip(dynamic[target], fixed_same_fit[target])) / len(holdout),
                "max_abs_delta_vs_same_fit_fixed_capacity_mw": max(abs(candidate - control) for candidate, control in zip(dynamic[target], fixed_same_fit[target])),
                "same_fit_fixed_capacity_mae_mw": mae(fixed_same_fit[target], holdout, target),
                "passes_descriptive_mae_comparisons": {
                    "previous_legacy_250": metrics["mae_mw"] <= controls[target]["previous_legacy_250"]["mae_mw"],
                    "fixed_physical_candidate": metrics["mae_mw"] <= controls[target]["fixed_physical_candidate"]["mae_mw"],
                    "seasonal_baseline": metrics["mae_mw"] <= controls[target]["seasonal_baseline"]["mae_mw"],
                },
            })
            if target.startswith("wind_") and non_clipping_changes != 0:
                raise AssertionError("Wind capacity changed a non-clipping prediction")
            target_results[target] = metrics
        scenarios[solar_source] = {
            "solar_fit": {
                "unit_performance": solar_fit.scale,
                "monthly_weights": list(solar_fit.monthly_weights),
                "bias_mw": solar_fit.bias,
                "physical_multiplier_and_cap": True,
            },
            "wind_fit": "Identical to fixed-capacity candidate; capacity changes only the final cap",
            "holdout": target_results,
        }
    if scenarios["solar_dc"]["solar_fit"] == scenarios["solar_ac"]["solar_fit"]:
        raise AssertionError("Solar alternatives unexpectedly collapsed to one fit")
    output = {
        "study": "LATEST-REVISED offline sensitivity; not point-in-time operational skill",
        "network": "No network access in this script",
        "activation": "No repository writes, candidate activation, production mapping or source decision",
        "snapshot": {
            "path": str(args.snapshot),
            "snapshot_sha256": file_sha256(args.snapshot),
            **history.metadata,
            "source": history.response_metadata,
            "excluded_unfinalized_or_future_rows": history.excluded_unfinalized,
            "effective_dating": "Latest finalized monthly row whose next-local-month period_end is <= each UTC observation",
            "series": history.summary(),
        },
        "data": {
            "database": str(args.database),
            "database_sha256": file_sha256(args.database),
            "raw_observations": {"rows": coverage[0], "first": coverage[1], "last": coverage[2]},
            "joined_rows_sha256": examples_sha256(rows),
            "rows": len(rows),
            "train_rows": len(train),
            "holdout_rows": len(holdout),
            "first_observation": rows[0]["ts"],
            "train_start": train[0]["ts"],
            "train_end": train[-1]["ts"],
            "holdout_start": holdout[0]["ts"],
            "holdout_end": holdout[-1]["ts"],
            "last_observation": rows[-1]["ts"],
            "split": "Existing chronological floor(70%) train / later 30% holdout; fitting uses train only",
            "persisted_local_active_version": active_local.version,
            "persisted_local_active_solar_form": active_local.solar_form,
            "persisted_local_active_solar_scale": active_local.targets["solar"].scale,
            "previous_control": "BKL-027 immediate-predecessor legacy scale 250; fixed 130000 MW cap; same fixed wind controls",
            "fixed_candidate": {
                "version": fixed_candidate.version,
                "solar_form": fixed_candidate.solar_form,
                "solar_unit_performance": fixed_candidate.targets["solar"].scale,
                "capacities_mw": DEFAULT_CAPACITY_MW,
            },
            "seasonal_baseline_train_mean_mw": baseline_values,
        },
        "controls": controls,
        "scenarios": scenarios,
        "limits": [
            "One current response supplies latest-revised history, not archived as-published values; revision leakage remains possible.",
            "Period-end filtering prevents future source rows by timestamp but cannot reconstruct historical publication availability.",
            "Solar DC and AC are separate hypotheses, never summed; neither semantic mapping is selected.",
            "Wind capacity is only a final cap; zero non-clipping changes are required and reported.",
            "National capacity is not distributed across weather regions; weather weights remain unchanged.",
            "MAE comparisons are descriptive only and do not activate a model or choose a production source.",
        ],
    }
    print(json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
