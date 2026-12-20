"""BKL-040 offline realized-feed-in experiment; standard library only, no I/O providers."""

import json
import math
import re
import sys
from argparse import ArgumentParser
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

TARGETS = {"wind_onshore", "wind_offshore", "solar"}
PARTITIONS = ("training", "validation", "holdout")
MODELS = ("baseline", "training_error_mean", "affine_residual")
REGIMES = (
    "overall",
    "high_predicted_renewable",
    "not_high_predicted_renewable",
    "negative_price",
    "nonnegative_price",
)


class ContractViolation(ValueError):
    def __init__(self, errors):
        self.errors = sorted(set(errors))
        super().__init__("; ".join(self.errors))


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(value):
    return sha256(canonical_json(value).encode("utf-8")).hexdigest()


def parse_time(value):
    if not isinstance(value, str):
        raise TypeError("timestamp must be an ISO string")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed.astimezone(UTC)


def iso(value):
    return value.isoformat()


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("numeric value required")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("finite numeric value required")
    return result


def row_key(row):
    return [
        row["target"],
        row["family"],
        iso(parse_time(row["issue_time"])),
        iso(parse_time(row["delivery_start"])),
        iso(parse_time(row["delivery_end"])),
        number(row["horizon_hours"]),
    ]


def delivery_id(row):
    return [row["target"], iso(parse_time(row["delivery_start"])), iso(parse_time(row["delivery_end"]))]


def key_manifest(rows):
    return [row_key(row) for row in rows]


def rows_sha256(rows):
    return sha256_json(rows)


def keys_sha256(manifest):
    return sha256_json(manifest)


def fit_affine(rows, capacity):
    """Fit residual = intercept + slope * baseline/capacity on training rows only."""
    capacity = number(capacity)
    xs = [row["baseline_mw"] / capacity for row in rows]
    ys = [row["realized_mw"] - row["baseline_mw"] for row in rows]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denominator = sum((value - mean_x) ** 2 for value in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denominator if denominator else 0.0
    return {"intercept": mean_y - slope * mean_x, "slope": slope}


def fit_error_mean(rows):
    return {"residual": sum(row["realized_mw"] - row["baseline_mw"] for row in rows) / len(rows)}


def training_threshold(rows, quantile):
    ordered = sorted(row["baseline_mw"] for row in rows)
    rank = max(0, math.ceil(quantile * len(ordered)) - 1)
    return ordered[rank]


def predict(model_name, model, row, capacity):
    baseline = row["baseline_mw"]
    if model_name == "baseline":
        return baseline, False
    correction = model["residual"] if model_name == "training_error_mean" else model["intercept"] + model["slope"] * baseline / capacity
    raw = baseline + correction
    clipped = max(0.0, min(capacity, raw))
    return clipped, clipped != raw


def predictions(model_name, model, rows, capacity, threshold):
    result = []
    for row in rows:
        value, clipped = predict(model_name, model, row, capacity)
        result.append({
            "row": row,
            "prediction": value,
            "clipped": clipped,
            "high": row["baseline_mw"] >= threshold,
        })
    return result


def regime_rows(items, regime):
    if regime == "overall":
        return items
    if regime == "high_predicted_renewable":
        return [item for item in items if item["high"]]
    if regime == "not_high_predicted_renewable":
        return [item for item in items if not item["high"]]
    if regime == "negative_price":
        return [item for item in items if item["row"]["negative_price"]]
    return [item for item in items if not item["row"]["negative_price"]]


def check_regime_counts(rows, threshold, minimum):
    high_count = sum(row["baseline_mw"] >= threshold for row in rows)
    negative_count = sum(row["negative_price"] for row in rows)
    counts = {
        "overall": len(rows),
        "high_predicted_renewable": high_count,
        "not_high_predicted_renewable": len(rows) - high_count,
        "negative_price": negative_count,
        "nonnegative_price": len(rows) - negative_count,
    }
    errors = [f"sparse_regime:{regime}" for regime in REGIMES if counts[regime] < minimum]
    if errors:
        raise ContractViolation(errors)


def evaluate(items):
    result = {}
    for regime in REGIMES:
        selected = regime_rows(items, regime)
        count = len(selected)
        errors = [item["prediction"] - item["row"]["realized_mw"] for item in selected]
        result[regime] = {
            "count": count,
            "signed_bias_mw": sum(errors) / count if count else None,
            "mae_mw": sum(abs(error) for error in errors) / count if count else None,
            "clipping_rate": sum(item["clipped"] for item in selected) / count if count else None,
        }
    return result


def validate_contract(config, rows, baseline_manifest, candidate_manifest):
    errors = []
    try:
        target = config["target"]
        family = config["family"]
        horizons = [number(value) for value in config["horizons_hours"]]
        capacity = number(config["capacity_mw"])
        quantile = number(config["high_renewable_quantile"])
        minimum = config["minimum_regime_rows"]
        cadence_hours = number(config["origin_cadence_hours"])
        delivery_seconds = config["delivery_seconds"]
        bounds = {name: parse_time(config[name]) for name in (
            "train_delivery_end", "validation_delivery_start", "validation_delivery_end", "holdout_delivery_start",
            "train_fit_origin", "validation_selection_origin", "holdout_evaluation_origin",
        )}
    except (KeyError, TypeError, ValueError) as error:
        raise ContractViolation([f"config:{error}"]) from error

    if config.get("contract_version") != "BKL-040-v1":
        errors.append("config:contract_version")
    if config.get("input_kind") not in {"synthetic", "real"}:
        errors.append("config:input_kind")
    if target not in TARGETS:
        errors.append("config:target")
    if not isinstance(family, str) or not family or not isinstance(config.get("as_issued_archive"), str) or not config["as_issued_archive"]:
        errors.append("config:family_or_archive")
    if not isinstance(config.get("reuse_rights"), str) or not config["reuse_rights"]:
        errors.append("config:reuse_rights")
    if config.get("origin_timezone") != "UTC":
        errors.append("config:origin_timezone")
    required_predictors = config.get("required_predictors")
    if not isinstance(required_predictors, list) or len(required_predictors) != 2 or set(required_predictors) != {"baseline", "weather"}:
        errors.append("config:required_predictors")
        required_predictors = ["baseline", "weather"]
    if not horizons or len(set(horizons)) != len(horizons) or any(value <= 0 for value in horizons):
        errors.append("config:horizons")
    if capacity <= 0 or not 0 < quantile < 1 or cadence_hours <= 0:
        errors.append("config:capacity_quantile_or_cadence")
    if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 1:
        errors.append("config:minimum_regime_rows")
    if isinstance(delivery_seconds, bool) or not isinstance(delivery_seconds, int) or delivery_seconds <= 0:
        errors.append("config:delivery_seconds")
    if not re.fullmatch(r"[0-9a-f]{64}", config.get("baseline_input_sha256", "")):
        errors.append("config:baseline_input_sha256")
    if not isinstance(config.get("baseline_version"), str) or not config["baseline_version"]:
        errors.append("config:baseline_version")
    if not bounds["train_delivery_end"] < bounds["validation_delivery_start"] or not bounds["validation_delivery_end"] < bounds["holdout_delivery_start"]:
        errors.append("partition_bounds")
    if bounds["validation_delivery_start"] >= bounds["validation_delivery_end"]:
        errors.append("partition_bounds")
    if not bounds["train_fit_origin"] <= bounds["validation_selection_origin"] <= bounds["holdout_evaluation_origin"]:
        errors.append("origin_order")
    if not isinstance(rows, list) or not rows:
        raise ContractViolation([*errors, "rows:empty"])

    parsed = []
    for index, row in enumerate(rows):
        try:
            times = {name: parse_time(row[name]) for name in (
                "issue_time", "delivery_start", "delivery_end", "published_at", "final_at",
            )}
            horizon = number(row["horizon_hours"])
            baseline = number(row["baseline_mw"])
            realized = number(row["realized_mw"])
            item = {"row": row, "times": times, "horizon": horizon, "baseline_mw": baseline, "realized_mw": realized,
                    "key": row_key(row), "delivery": delivery_id(row)}
            parsed.append(item)
            if row["target"] != target or row["family"] != family or horizon not in horizons:
                errors.append(f"family_or_horizon:{index}")
            if row["partition"] not in PARTITIONS:
                errors.append(f"partition:{index}")
                continue
            if times["delivery_end"] <= times["delivery_start"]:
                errors.append(f"delivery_interval:{index}")
            if int((times["delivery_end"] - times["delivery_start"]).total_seconds()) != delivery_seconds:
                errors.append(f"delivery_resolution:{index}")
            if times["delivery_start"] - times["issue_time"] != timedelta(hours=horizon):
                errors.append(f"horizon_relation:{index}")
            cadence_seconds = int(cadence_hours * 3600)
            if cadence_seconds != cadence_hours * 3600 or int(times["issue_time"].timestamp()) % cadence_seconds:
                errors.append(f"origin_cadence:{index}")
            available_times = row["predictor_available_times"]
            if not isinstance(available_times, dict) or set(available_times) != set(required_predictors):
                errors.append(f"predictor_schema:{index}")
            else:
                for available in available_times.values():
                    if parse_time(available) > times["issue_time"]:
                        errors.append(f"predictor_availability:{index}")
            for lineage_field in ("predictor_run_id", "baseline_run_id"):
                if not isinstance(row[lineage_field], str) or not row[lineage_field]:
                    errors.append(f"predictor_run_lineage:{index}")
            if not isinstance(row["revision_id"], str) or not row["revision_id"]:
                errors.append(f"revision:{index}")
            if times["published_at"] > times["final_at"]:
                errors.append(f"publication_order:{index}")
            origin = bounds[{"training": "train_fit_origin", "validation": "validation_selection_origin", "holdout": "holdout_evaluation_origin"}[row["partition"]]]
            if times["final_at"] > origin:
                errors.append(f"label_finality:{index}")
            if baseline < 0 or baseline > capacity or realized < 0:
                errors.append(f"range:{index}")
            if not isinstance(row["negative_price"], bool):
                errors.append(f"negative_price_regime:{index}")
            partition = row["partition"]
            if partition == "training" and times["delivery_end"] > bounds["train_delivery_end"]:
                errors.append(f"partition_bounds:{index}")
            if partition == "validation" and not (times["delivery_start"] >= bounds["validation_delivery_start"] and times["delivery_end"] <= bounds["validation_delivery_end"]):
                errors.append(f"partition_bounds:{index}")
            if partition == "holdout" and times["delivery_start"] < bounds["holdout_delivery_start"]:
                errors.append(f"partition_bounds:{index}")
        except (KeyError, TypeError, ValueError) as error:
            errors.append(f"row:{index}:{error}")

    keys = [canonical_json(item["key"]) for item in parsed]
    if len(set(keys)) != len(keys):
        errors.append("duplicate_key")
    expected_manifest = [item["key"] for item in parsed]
    if baseline_manifest != candidate_manifest or baseline_manifest != expected_manifest:
        errors.append("manifest_mismatch")
    if config.get("rows_sha256") != rows_sha256(rows):
        errors.append("input_hash_mismatch")
    if config.get("keys_sha256") != keys_sha256(expected_manifest):
        errors.append("key_hash_mismatch")

    partitions = {name: [item for item in parsed if item["row"]["partition"] == name] for name in PARTITIONS}
    if any(not partitions[name] for name in PARTITIONS):
        errors.append("partition_empty")
    delivery_partitions = {}
    delivery_horizons = {}
    for item in parsed:
        delivery = canonical_json(item["delivery"])
        delivery_partitions.setdefault(delivery, set()).add(item["row"]["partition"])
        delivery_horizons.setdefault(delivery, set()).add(item["horizon"])
    for delivery, assigned in delivery_partitions.items():
        if len(assigned) > 1:
            errors.append("delivery_overlap")
            if len(delivery_horizons[delivery]) > 1:
                errors.append("multi_horizon_duplicate")
    for left_index, left in enumerate(parsed):
        for right in parsed[left_index + 1:]:
            if left["row"]["partition"] == right["row"]["partition"]:
                continue
            if max(left["times"]["delivery_start"], right["times"]["delivery_start"]) < min(left["times"]["delivery_end"], right["times"]["delivery_end"]):
                errors.append("delivery_interval_overlap")

    validation_issues = [item["times"]["issue_time"] for name in ("validation", "holdout") for item in partitions[name]]
    holdout_issues = [item["times"]["issue_time"] for item in partitions["holdout"]]
    if validation_issues and bounds["train_fit_origin"] > min(validation_issues):
        errors.append("later_origin_fit")
    if holdout_issues and bounds["validation_selection_origin"] > min(holdout_issues):
        errors.append("later_origin_selection")
    if errors:
        raise ContractViolation(errors)

    normalized_partitions = {}
    for name, items in partitions.items():
        normalized_partitions[name] = []
        for item in items:
            normalized = dict(item["row"])
            normalized["baseline_mw"] = item["baseline_mw"]
            normalized["realized_mw"] = item["realized_mw"]
            normalized_partitions[name].append(normalized)
    return {
        "partitions": normalized_partitions,
        "bounds": bounds,
        "capacity": capacity,
        "quantile": quantile,
        "minimum": minimum,
    }


def run_experiment(config, rows, baseline_manifest, candidate_manifest):
    validated = validate_contract(config, rows, baseline_manifest, candidate_manifest)
    partitions = validated["partitions"]
    capacity = validated["capacity"]
    threshold = training_threshold(partitions["training"], validated["quantile"])
    check_regime_counts(partitions["holdout"], threshold, validated["minimum"])
    models = {
        "baseline": None,
        "training_error_mean": fit_error_mean(partitions["training"]),
        "affine_residual": fit_affine(partitions["training"], capacity),
    }
    validation_predictions = {name: predictions(name, model, partitions["validation"], capacity, threshold) for name, model in models.items()}
    holdout_predictions = {name: predictions(name, model, partitions["holdout"], capacity, threshold) for name, model in models.items()}
    validation_mae = {name: evaluate(items)["overall"]["mae_mw"] for name, items in validation_predictions.items()}
    selected = min(MODELS, key=lambda name: (validation_mae[name], MODELS.index(name)))
    holdout_models = {name: evaluate(items) for name, items in holdout_predictions.items()}
    baseline_metrics = holdout_models["baseline"]
    selected_metrics = holdout_models[selected]
    no_worse = all(selected_metrics[regime]["mae_mw"] <= baseline_metrics[regime]["mae_mw"] for regime in ("overall", "high_predicted_renewable", "negative_price"))
    improves = selected_metrics["overall"]["mae_mw"] < baseline_metrics["overall"]["mae_mw"]
    recommendation = "candidate_no_worse_owner_gated_review_required" if selected != "baseline" and no_worse and improves else "retain_unchanged_baseline"
    synthetic = config["input_kind"] == "synthetic"
    return {
        "status": "SYNTHETIC_PASS" if synthetic else "OK",
        "evidence_scope": "temporal_contract_only_not_forecast_evidence" if synthetic else "realized_feed_in_only_no_curtailment_or_production_skill_claim",
        "contract": config,
        "rows_sha256": rows_sha256(rows),
        "keys_sha256": keys_sha256(key_manifest(rows)),
        "partitions": {name: len(items) for name, items in partitions.items()},
        "training": {
            "fit_origin": config["train_fit_origin"],
            "max_final_at": max(row["final_at"] for row in partitions["training"]),
            "embargoed_labels": 0,
            "high_predicted_renewable_threshold_mw": threshold,
            "baseline_version": config["baseline_version"],
        },
        "validation": {"selection_origin": config["validation_selection_origin"], "mae_mw": validation_mae},
        "selected_candidate": selected,
        "holdout": {"evaluation_origin": config["holdout_evaluation_origin"], "models": holdout_models},
        "recommendation": recommendation,
        "limitations": [
            "Realized public net feed-in only; no measured curtailment or available-generation potential.",
            "Negative price is evaluation-only; no realized future price or cbpf is a predictor.",
            "Any integration requires separate Owner approval and the existing per-target guard.",
        ],
    }


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Immutable JSON contract, rows and identical model manifests")
    args = parser.parse_args(argv)
    try:
        payload = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = run_experiment(payload["contract"], payload["rows"], payload["baseline_manifest"], payload["candidate_manifest"])
        result["input_file_sha256"] = sha256(args.manifest.read_bytes()).hexdigest()
    except (ContractViolation, KeyError, TypeError, ValueError, OSError, json.JSONDecodeError) as error:
        errors = error.errors if isinstance(error, ContractViolation) else [str(error)]
        print(canonical_json({"status": "BLOCKED", "errors": errors, "metrics_computed": False}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
