"""BKL-041 local one-shot archive; standard library only, no network or product imports."""

import argparse
import errno
import json
import math
import os
import re
import secrets
import stat
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SCHEMA_VERSION = "prospective-feed-in-archive-v1"
SCHEMA_VERSION_V2 = "prospective-feed-in-archive-v2"
REGION_COORDINATES_V2 = {
    "de_coast": (54.0, 9.0, 0.20),
    "de_inland_north": (52.5, 10.0, 0.15),
    "de_east": (51.5, 12.5, 0.15),
    "de_west": (51.5, 7.0, 0.20),
    "de_south": (48.1, 11.6, 0.30),
    "offshore": (54.5, 6.5, 1.0),
}
SOLAR_REGION_WEIGHTS_V2 = {
    region: weight
    for region, (_, _, weight) in REGION_COORDINATES_V2.items()
    if region != "offshore"
}
COORDINATE_TOLERANCE_DEG = 0.25
TARGET = "solar"
FAMILY = {
    "id": "de-solar-utc-15m-fixed-1h-v1",
    "origin_timezone": "UTC",
    "origin_cadence_hours": 1,
    "delivery_seconds": 900,
    "horizon_hours": 1,
}
RAW_NAMES = ("weather", "baseline", "label")
CAPTURE_ID = re.compile(r"cap-[0-9a-f]{24}")
SHA256 = re.compile(r"[0-9a-f]{64}")
EXPECTED_MANIFEST_KEYS = {
    "schema_version", "capture_id", "target", "family", "issue_time",
    "delivery_start", "delivery_end", "horizon_hours", "collected_at",
    "revision_id", "weather", "baseline", "label", "raw_payloads",
    "provenance", "experiment", "manifest_sha256",
}


class ContractViolation(ValueError):
    def __init__(self, errors):
        if isinstance(errors, str):
            errors = [errors]
        self.errors = sorted(set(errors))
        super().__init__("; ".join(self.errors))


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(value):
    return sha256(canonical_json(value).encode("utf-8")).hexdigest()


def parse_time(value, field="timestamp"):
    if not isinstance(value, str) or not value:
        raise ContractViolation(f"missing_or_invalid_metadata:{field}")
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone required")
        return parsed.astimezone(UTC)
    except ValueError as error:
        raise ContractViolation(f"missing_or_invalid_metadata:{field}") from error


def iso(value):
    return value.isoformat()


def required(mapping, key, path):
    if not isinstance(mapping, dict) or key not in mapping:
        raise ContractViolation(f"missing_metadata:{path}.{key}")
    return mapping[key]


def nonempty(value, field):
    if not isinstance(value, str) or not value:
        raise ContractViolation(f"missing_metadata:{field}")
    return value


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractViolation(f"invalid_number:{field}")
    result = float(value)
    if not math.isfinite(result):
        raise ContractViolation(f"invalid_number:{field}")
    return result


def decode_raw(raw, name):
    if not isinstance(raw, bytes):
        raise ContractViolation(f"raw_not_bytes:{name}")
    try:
        text = raw.decode("utf-8")
        value = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ContractViolation(f"invalid_raw_json:{name}") from error
    if not isinstance(value, dict):
        raise ContractViolation(f"invalid_raw_json:{name}")
    return text, value


def validate_family(family):
    if family != FAMILY:
        raise ContractViolation("unsupported_target_or_family")
    return family


def open_meteo_time(value, offset_seconds):
    if not isinstance(value, str) or isinstance(offset_seconds, bool) or not isinstance(offset_seconds, int):
        raise ContractViolation("weather_timestamp_contract")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ContractViolation("weather_timestamp_contract") from error
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC) - timedelta(seconds=offset_seconds)
    return parsed.astimezone(UTC)


def parse_weather(payload, delivery_start):
    if payload.get("utc_offset_seconds") != 0:
        raise ContractViolation("weather_timezone_must_be_utc")
    hourly = required(payload, "hourly", "weather")
    times = required(hourly, "time", "weather.hourly")
    values = required(hourly, "shortwave_radiation", "weather.hourly")
    if not isinstance(times, list) or not isinstance(values, list) or len(times) != len(values):
        raise ContractViolation("weather_series_length")
    matches = [
        number(value, "weather.shortwave_radiation")
        for timestamp, value in zip(times, values)
        if open_meteo_time(timestamp, payload["utc_offset_seconds"]) == delivery_start
    ]
    if len(matches) != 1:
        raise ContractViolation("weather_delivery_match")
    units = required(payload, "hourly_units", "weather")
    if units.get("shortwave_radiation") != "W/m²":
        raise ContractViolation("weather_unit")
    return matches[0]


def parse_baseline(payload, issue_time, delivery_start):
    version = nonempty(required(payload, "baseline_version", "baseline"), "baseline.baseline_version")
    run_id = nonempty(required(payload, "baseline_run_id", "baseline"), "baseline.baseline_run_id")
    input_hash = nonempty(required(payload, "input_sha256", "baseline"), "baseline.input_sha256")
    if not SHA256.fullmatch(input_hash):
        raise ContractViolation("baseline_input_sha256")
    if parse_time(required(payload, "issued_at", "baseline"), "baseline.issued_at") != issue_time:
        raise ContractViolation("baseline_issue_mismatch")
    predictions = required(payload, "predictions", "baseline")
    if not isinstance(predictions, list) or not predictions:
        raise ContractViolation("baseline_predictions")
    selected = []
    seen = set()
    for prediction in predictions:
        timestamp = parse_time(required(prediction, "timestamp", "baseline.predictions"), "baseline.prediction.timestamp")
        if timestamp in seen:
            raise ContractViolation("baseline_duplicate_timestamp")
        seen.add(timestamp)
        value = number(required(prediction, "value_mw", "baseline.predictions"), "baseline.prediction.value_mw")
        if value < 0:
            raise ContractViolation("baseline_negative_prediction")
        if timestamp == delivery_start:
            selected.append(value)
    if len(selected) != 1:
        raise ContractViolation("baseline_delivery_match")
    provenance = nonempty(required(payload, "provenance", "baseline"), "baseline.provenance")
    licence = nonempty(required(payload, "licence", "baseline"), "baseline.licence")
    return {
        "version": version,
        "run_id": run_id,
        "input_sha256": input_hash,
        "prediction_sha256": sha256_json(predictions),
        "value_mw": selected[0],
        "provenance": provenance,
        "licence": licence,
    }


def parse_label(payload, delivery_start):
    if payload.get("schema_version") != "2.0" or payload.get("endpoint") != "public_power":
        raise ContractViolation("label_source_contract")
    if payload.get("country") != "de" or payload.get("unit") != "MW":
        raise ContractViolation("label_country_or_unit")
    if payload.get("resolution") != "PT15M" or payload.get("interval_minutes") != 15:
        raise ContractViolation("label_resolution")
    if payload.get("deprecated") is not False:
        raise ContractViolation("label_deprecated_or_missing")
    series = required(payload, "series", "label")
    if not isinstance(series, list) or not any(
        isinstance(item, dict) and item.get("id") == TARGET and item.get("unit", "MW") == "MW"
        for item in series
    ):
        raise ContractViolation("label_target_series")
    data = required(payload, "data", "label")
    if not isinstance(data, list):
        raise ContractViolation("label_data")
    selected = []
    seen = set()
    for record in data:
        timestamp = parse_time(required(record, "timestamp", "label.data"), "label.data.timestamp")
        if timestamp in seen:
            raise ContractViolation("label_duplicate_timestamp")
        seen.add(timestamp)
        values = required(record, "values", "label.data")
        value = number(required(values, TARGET, "label.data.values"), f"label.{TARGET}")
        if value < 0:
            raise ContractViolation("label_negative_value")
        if timestamp == delivery_start:
            selected.append(value)
    if len(selected) != 1:
        raise ContractViolation("label_delivery_match")
    generated_at = parse_time(required(payload, "generated_at", "label"), "label.generated_at")
    licence = nonempty(required(payload, "license", "label"), "label.license")
    return selected[0], iso(generated_at), licence


def validate_endpoint(metadata, initialization):
    endpoint = nonempty(required(metadata, "endpoint", "weather"), "weather.endpoint")
    parsed = urlsplit(endpoint)
    query = parse_qs(parsed.query)
    if parsed.scheme != "https" or parsed.netloc != "single-runs-api.open-meteo.com" or parsed.path != "/v1/forecast":
        raise ContractViolation("weather_endpoint_contract")
    if query.get("models") != [metadata.get("model")] or query.get("hourly") != ["shortwave_radiation"]:
        raise ContractViolation("weather_request_contract")
    runs = query.get("run", [])
    if len(runs) != 1 or parse_time(runs[0], "weather.request.run") != initialization:
        raise ContractViolation("weather_run_request_mismatch")
    return endpoint


def _parse_query_float(values, field):
    if len(values) != 1:
        raise ContractViolation(f"weather_coordinate_mismatch:{field}")
    try:
        parsed = float(values[0])
    except ValueError as error:
        raise ContractViolation(f"weather_coordinate_mismatch:{field}") from error
    if not math.isfinite(parsed):
        raise ContractViolation(f"weather_coordinate_mismatch:{field}")
    return parsed


def validate_endpoint_v2(region_meta, region):
    endpoint = nonempty(
        required(region_meta, "endpoint", f"weather.regions.{region}"),
        f"weather.regions.{region}.endpoint",
    )
    parsed = urlsplit(endpoint)
    query = parse_qs(parsed.query)
    if parsed.scheme != "https" or parsed.netloc != "api.open-meteo.com" or parsed.path != "/v1/forecast":
        raise ContractViolation("weather_endpoint_contract")
    if "models" in query or "run" in query:
        raise ContractViolation("weather_request_contract")
    if query.get("timezone") != ["UTC"]:
        raise ContractViolation("weather_timezone_must_be_utc")
    hourly_fields = {
        item.strip()
        for entry in query.get("hourly", [])
        for item in entry.split(",")
        if item.strip()
    }
    if not {"shortwave_radiation", "cloud_cover"}.issubset(hourly_fields):
        raise ContractViolation("weather_request_contract")
    expected_lat, expected_lon, _ = REGION_COORDINATES_V2[region]
    q_lat = _parse_query_float(query.get("latitude", []), f"{region}.latitude")
    q_lon = _parse_query_float(query.get("longitude", []), f"{region}.longitude")
    if abs(q_lat - expected_lat) > 1e-6 or abs(q_lon - expected_lon) > 1e-6:
        raise ContractViolation("weather_coordinate_mismatch")
    return endpoint


def parse_weather_v2_region(payload, region, delivery_start):
    if payload.get("utc_offset_seconds") != 0:
        raise ContractViolation("weather_timezone_must_be_utc")
    expected_lat, expected_lon, _ = REGION_COORDINATES_V2[region]
    lat = number(required(payload, "latitude", f"weather.{region}"), f"weather.{region}.latitude")
    lon = number(required(payload, "longitude", f"weather.{region}"), f"weather.{region}.longitude")
    if abs(lat - expected_lat) > COORDINATE_TOLERANCE_DEG or abs(lon - expected_lon) > COORDINATE_TOLERANCE_DEG:
        raise ContractViolation("weather_coordinate_mismatch")
    hourly = required(payload, "hourly", f"weather.{region}")
    times = required(hourly, "time", f"weather.{region}.hourly")
    radiations = required(hourly, "shortwave_radiation", f"weather.{region}.hourly")
    clouds = required(hourly, "cloud_cover", f"weather.{region}.hourly")
    if (
        not isinstance(times, list)
        or not isinstance(radiations, list)
        or not isinstance(clouds, list)
        or not (len(times) == len(radiations) == len(clouds))
    ):
        raise ContractViolation("weather_series_length")
    matches = []
    for timestamp, rad_val, cloud_val in zip(times, radiations, clouds):
        if open_meteo_time(timestamp, payload["utc_offset_seconds"]) == delivery_start:
            rad = number(rad_val, f"weather.{region}.shortwave_radiation")
            cloud = number(cloud_val, f"weather.{region}.cloud_cover")
            if rad < 0.0 or not (0.0 <= cloud <= 100.0):
                raise ContractViolation("weather_value_range")
            matches.append((rad, cloud))
    if len(matches) != 1:
        raise ContractViolation("weather_delivery_match")
    units = required(payload, "hourly_units", f"weather.{region}")
    if units.get("shortwave_radiation") != "W/m²" or units.get("cloud_cover") != "%":
        raise ContractViolation("weather_unit")
    return {
        "latitude": lat,
        "longitude": lon,
        "shortwave_radiation_w_m2": matches[0][0],
        "cloud_cover_pct": matches[0][1],
    }


def readiness(manifest):
    reasons = []
    issue = parse_time(manifest["issue_time"], "issue_time")
    weather = manifest["weather"]
    baseline = manifest["baseline"]
    if manifest.get("schema_version") == SCHEMA_VERSION_V2:
        if parse_time(weather["issued_at"], "weather.issued_at") > issue:
            reasons.append("weather_issued_after_issue")
    else:
        if parse_time(weather["initialization"], "weather.initialization") > issue:
            reasons.append("original_run_after_issue")
    for name, available in (
        ("weather", weather["available_time"]),
        ("baseline", baseline["available_time"]),
    ):
        if parse_time(available, f"{name}.available_time") > issue:
            reasons.append(f"predictor_availability:{name}")
    if manifest["label"]["finality_status"] != "FINAL":
        reasons.append("label_not_final")
    if manifest["provenance"]["input_kind"] == "source_contract":
        reasons.append("source_contract_only")
    return {"status": "ELIGIBLE" if not reasons else "NOT_READY", "reasons": sorted(reasons)}


def capture_id(manifest):
    identity = {
        "target": manifest["target"],
        "family": manifest["family"]["id"],
        "issue_time": manifest["issue_time"],
        "delivery_start": manifest["delivery_start"],
        "delivery_end": manifest["delivery_end"],
        "horizon_hours": manifest["horizon_hours"],
        "revision_id": manifest["revision_id"],
        "raw_payloads": manifest["raw_payloads"],
        "weather_available_time": manifest["weather"]["available_time"],
        "baseline_available_time": manifest["baseline"]["available_time"],
        "published_at": manifest["label"]["published_at"],
        "final_at": manifest["label"]["final_at"],
        "first_seen_at": manifest["label"]["first_seen_at"],
        "last_seen_at": manifest["label"]["last_seen_at"],
        "previous_capture_id": manifest["label"]["previous_capture_id"],
    }
    return "cap-" + sha256_json(identity)[:24]


def manifest_hash(manifest):
    return sha256_json({key: value for key, value in manifest.items() if key != "manifest_sha256"})


def _parse_common_capture_header(metadata):
    if not isinstance(metadata, dict):
        raise ContractViolation("metadata_object")
    input_kind = required(metadata, "input_kind", "capture")
    if input_kind not in {"synthetic", "source_contract", "real"}:
        raise ContractViolation("input_kind")
    if required(metadata, "target", "capture") != TARGET:
        raise ContractViolation("unsupported_target_or_family")
    validate_family(required(metadata, "family", "capture"))
    issue = parse_time(required(metadata, "issue_time", "capture"), "issue_time")
    delivery_start = parse_time(required(metadata, "delivery_start", "capture"), "delivery_start")
    delivery_end = delivery_start + timedelta(seconds=FAMILY["delivery_seconds"])
    if delivery_start - issue != timedelta(hours=FAMILY["horizon_hours"]):
        raise ContractViolation("horizon_relation")
    if int(issue.timestamp()) % (FAMILY["origin_cadence_hours"] * 3600):
        raise ContractViolation("origin_cadence")
    collected_at = parse_time(required(metadata, "collected_at", "capture"), "collected_at")
    return input_kind, issue, delivery_start, delivery_end, collected_at


def _parse_label_meta(label_meta, collected_at):
    label_endpoint = nonempty(required(label_meta, "endpoint", "label"), "label.endpoint")
    parsed_label_endpoint = urlsplit(label_endpoint)
    if (
        parsed_label_endpoint.scheme != "https"
        or parsed_label_endpoint.netloc != "api.energy-charts.info"
        or parsed_label_endpoint.path != "/v2/public_power"
        or parse_qs(parsed_label_endpoint.query).get("country") != ["de"]
    ):
        raise ContractViolation("label_endpoint_contract")
    finality = required(label_meta, "finality_status", "label")
    if finality not in {"PENDING", "FINAL"}:
        raise ContractViolation("label_finality_status")
    final_value = required(label_meta, "final_at", "label")
    published_value = required(label_meta, "published_at", "label")
    if finality == "PENDING":
        if final_value is not None:
            raise ContractViolation("pending_final_at_forbidden")
        final_at = None
        published_at = iso(parse_time(published_value, "label.published_at")) if published_value is not None else None
    else:
        final_at = iso(parse_time(final_value, "label.final_at"))
        published_at = iso(parse_time(published_value, "label.published_at"))
    first_seen = parse_time(required(label_meta, "first_seen_at", "label"), "label.first_seen_at")
    last_seen = parse_time(required(label_meta, "last_seen_at", "label"), "label.last_seen_at")
    if first_seen > last_seen or last_seen > collected_at:
        raise ContractViolation("label_observation_order")
    if published_at is not None:
        if parse_time(published_at, "label.published_at") > first_seen:
            raise ContractViolation("publication_observation_order")
        if final_at is not None and parse_time(published_at, "label.published_at") > parse_time(final_at, "label.final_at"):
            raise ContractViolation("publication_finality_order")
    if final_at is not None and parse_time(final_at, "label.final_at") > last_seen:
        raise ContractViolation("finality_observation_order")
    previous_id = required(label_meta, "previous_capture_id", "label")
    if previous_id is not None and (not isinstance(previous_id, str) or not CAPTURE_ID.fullmatch(previous_id)):
        raise ContractViolation("previous_capture_id")
    return label_endpoint, finality, final_at, published_at, first_seen, last_seen, previous_id


def build_manifest(metadata, raw_bytes):
    """Reconstruct the complete v1 or v2 manifest from metadata and exact raw bytes."""
    if not isinstance(metadata, dict):
        raise ContractViolation("metadata_object")
    schema_version = metadata.get("schema_version", SCHEMA_VERSION)
    if schema_version == SCHEMA_VERSION_V2:
        return _build_manifest_v2(metadata, raw_bytes)
    if schema_version != SCHEMA_VERSION:
        raise ContractViolation("unsupported_schema_version")
    input_kind, issue, delivery_start, delivery_end, collected_at = _parse_common_capture_header(metadata)
    if set(raw_bytes) != set(RAW_NAMES):
        raise ContractViolation("raw_payload_schema")

    raw_texts = {}
    payloads = {}
    for name in RAW_NAMES:
        raw_texts[name], payloads[name] = decode_raw(raw_bytes[name], name)
    raw_hashes = {name: sha256(raw_bytes[name]).hexdigest() for name in RAW_NAMES}

    weather_meta = required(metadata, "weather", "capture")
    model = nonempty(required(weather_meta, "model", "weather"), "weather.model")
    initialization = parse_time(required(weather_meta, "run", "weather"), "weather.run")
    endpoint = validate_endpoint(weather_meta, initialization)
    weather_available = parse_time(required(weather_meta, "available_time", "weather"), "weather.available_time")
    weather_licence = nonempty(required(weather_meta, "licence", "weather"), "weather.licence")
    weather_attribution = nonempty(required(weather_meta, "attribution", "weather"), "weather.attribution")
    weather_value = parse_weather(payloads["weather"], delivery_start)

    baseline_value = parse_baseline(payloads["baseline"], issue, delivery_start)
    baseline_meta = required(metadata, "baseline", "capture")
    baseline_available = parse_time(required(baseline_meta, "available_time", "baseline"), "baseline.available_time")

    label_value, source_generated_at, label_licence = parse_label(payloads["label"], delivery_start)
    label_meta = required(metadata, "label", "capture")
    label_endpoint, finality, final_at, published_at, first_seen, last_seen, previous_id = _parse_label_meta(
        label_meta, collected_at
    )
    if weather_available < initialization:
        raise ContractViolation("availability_before_initialization")
    if weather_available > collected_at or baseline_available > collected_at:
        raise ContractViolation("availability_observation_order")

    revision_id = "sha256:" + sha256_json({
        "target": TARGET,
        "delivery_start": iso(delivery_start),
        "value_mw": label_value,
    })
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "capture_id": "cap-pending",
        "target": TARGET,
        "family": dict(FAMILY),
        "issue_time": iso(issue),
        "delivery_start": iso(delivery_start),
        "delivery_end": iso(delivery_end),
        "horizon_hours": FAMILY["horizon_hours"],
        "collected_at": iso(collected_at),
        "revision_id": revision_id,
        "weather": {
            "provider": "open-meteo",
            "endpoint": endpoint,
            "model": model,
            "run_id": f"open-meteo:{model}:{iso(initialization)}",
            "initialization": iso(initialization),
            "available_time": iso(weather_available),
            "value": {"shortwave_radiation_w_m2": weather_value},
            "raw_sha256": raw_hashes["weather"],
            "licence": weather_licence,
            "attribution": weather_attribution,
            "run_id_kind": "archive_local_model_plus_verified_request_run",
        },
        "baseline": {
            **baseline_value,
            "available_time": iso(baseline_available),
            "raw_sha256": raw_hashes["baseline"],
        },
        "label": {
            "provider": "energy-charts",
            "endpoint": label_endpoint,
            "published_at": published_at,
            "finality_status": finality,
            "final_at": final_at,
            "revision_id": revision_id,
            "first_seen_at": iso(first_seen),
            "last_seen_at": iso(last_seen),
            "previous_capture_id": previous_id,
            "value_mw": label_value,
            "source_generated_at": source_generated_at,
            "raw_sha256": raw_hashes["label"],
            "licence": label_licence,
            "attribution": "energy-charts.info",
            "revision_id_kind": "archive_local_selected_label_sha256_not_provider_revision",
        },
        "raw_payloads": raw_hashes,
        "provenance": {
            "input_kind": input_kind,
            "retrieval_time_semantics": "availability_evidence_only_not_original_run_or_finality",
            "generated_at_semantics": "response_generation_only_not_publication_or_finality",
        },
    }
    manifest["experiment"] = readiness(manifest)
    manifest["capture_id"] = capture_id(manifest)
    manifest["manifest_sha256"] = manifest_hash(manifest)
    return manifest, raw_texts


def _build_manifest_v2(metadata, raw_bytes):
    input_kind, issue, delivery_start, delivery_end, collected_at = _parse_common_capture_header(metadata)
    if set(raw_bytes) != set(RAW_NAMES):
        raise ContractViolation("raw_payload_schema")
    weather_raw_map = raw_bytes["weather"]
    if not isinstance(weather_raw_map, dict) or set(weather_raw_map) != set(REGION_COORDINATES_V2):
        raise ContractViolation("weather_regions_incomplete")

    weather_raw_texts = {}
    weather_payloads = {}
    weather_raw_hashes = {}
    for region in sorted(REGION_COORDINATES_V2):
        weather_raw_texts[region], weather_payloads[region] = decode_raw(
            weather_raw_map[region], f"weather.{region}"
        )
        weather_raw_hashes[region] = sha256(weather_raw_map[region]).hexdigest()

    baseline_text, baseline_payload = decode_raw(raw_bytes["baseline"], "baseline")
    label_text, label_payload = decode_raw(raw_bytes["label"], "label")
    raw_texts = {
        "weather": weather_raw_texts,
        "baseline": baseline_text,
        "label": label_text,
    }
    raw_hashes = {
        "weather": weather_raw_hashes,
        "baseline": sha256(raw_bytes["baseline"]).hexdigest(),
        "label": sha256(raw_bytes["label"]).hexdigest(),
    }

    weather_meta = required(metadata, "weather", "capture")
    weather_issued_at = parse_time(required(weather_meta, "issued_at", "weather"), "weather.issued_at")
    weather_available = parse_time(required(weather_meta, "available_time", "weather"), "weather.available_time")
    weather_licence = nonempty(required(weather_meta, "licence", "weather"), "weather.licence")
    weather_attribution = nonempty(required(weather_meta, "attribution", "weather"), "weather.attribution")
    regions_meta = required(weather_meta, "regions", "weather")
    if not isinstance(regions_meta, dict) or set(regions_meta) != set(REGION_COORDINATES_V2):
        raise ContractViolation("weather_regions_incomplete")

    regions_manifest = {}
    for region in sorted(REGION_COORDINATES_V2):
        expected_lat, expected_lon, weight = REGION_COORDINATES_V2[region]
        endpoint = validate_endpoint_v2(regions_meta[region], region)
        extracted = parse_weather_v2_region(weather_payloads[region], region, delivery_start)
        regions_manifest[region] = {
            "endpoint": endpoint,
            "latitude": expected_lat,
            "longitude": expected_lon,
            "weight": weight,
            "raw_sha256": weather_raw_hashes[region],
            "value": {
                "shortwave_radiation_w_m2": extracted["shortwave_radiation_w_m2"],
                "cloud_cover_pct": extracted["cloud_cover_pct"],
            },
        }

    weighted_radiation = sum(
        weight * regions_manifest[region]["value"]["shortwave_radiation_w_m2"]
        for region, weight in SOLAR_REGION_WEIGHTS_V2.items()
    )
    weighted_cloud_cover = sum(
        weight * regions_manifest[region]["value"]["cloud_cover_pct"]
        for region, weight in SOLAR_REGION_WEIGHTS_V2.items()
    )

    baseline_value = parse_baseline(baseline_payload, issue, delivery_start)
    baseline_meta = required(metadata, "baseline", "capture")
    baseline_available = parse_time(required(baseline_meta, "available_time", "baseline"), "baseline.available_time")

    label_value, source_generated_at, label_licence = parse_label(label_payload, delivery_start)
    label_meta = required(metadata, "label", "capture")
    label_endpoint, finality, final_at, published_at, first_seen, last_seen, previous_id = _parse_label_meta(
        label_meta, collected_at
    )
    if weather_issued_at > collected_at:
        raise ContractViolation("weather_issued_after_collected")
    if weather_available > collected_at or baseline_available > collected_at:
        raise ContractViolation("availability_observation_order")

    revision_id = "sha256:" + sha256_json({
        "target": TARGET,
        "delivery_start": iso(delivery_start),
        "value_mw": label_value,
    })
    manifest = {
        "schema_version": SCHEMA_VERSION_V2,
        "capture_id": "cap-pending",
        "target": TARGET,
        "family": dict(FAMILY),
        "issue_time": iso(issue),
        "delivery_start": iso(delivery_start),
        "delivery_end": iso(delivery_end),
        "horizon_hours": FAMILY["horizon_hours"],
        "collected_at": iso(collected_at),
        "revision_id": revision_id,
        "weather": {
            "provider": "open-meteo",
            "bundle_kind": "six_region_v1_forecast",
            "issued_at": iso(weather_issued_at),
            "available_time": iso(weather_available),
            "run_id": f"open-meteo-v1-forecast-6region:{iso(weather_issued_at)}",
            "run_id_kind": "archive_local_6region_v1_forecast_bundle",
            "regions": regions_manifest,
            "weighted_solar_inputs": {
                "shortwave_radiation_w_m2": weighted_radiation,
                "cloud_cover_pct": weighted_cloud_cover,
            },
            "licence": weather_licence,
            "attribution": weather_attribution,
        },
        "baseline": {
            **baseline_value,
            "available_time": iso(baseline_available),
            "raw_sha256": raw_hashes["baseline"],
        },
        "label": {
            "provider": "energy-charts",
            "endpoint": label_endpoint,
            "published_at": published_at,
            "finality_status": finality,
            "final_at": final_at,
            "revision_id": revision_id,
            "first_seen_at": iso(first_seen),
            "last_seen_at": iso(last_seen),
            "previous_capture_id": previous_id,
            "value_mw": label_value,
            "source_generated_at": source_generated_at,
            "raw_sha256": raw_hashes["label"],
            "licence": label_licence,
            "attribution": "energy-charts.info",
            "revision_id_kind": "archive_local_selected_label_sha256_not_provider_revision",
        },
        "raw_payloads": raw_hashes,
        "provenance": {
            "input_kind": input_kind,
            "retrieval_time_semantics": "availability_evidence_only_not_original_run_or_finality",
            "generated_at_semantics": "response_generation_only_not_publication_or_finality",
        },
    }
    manifest["experiment"] = readiness(manifest)
    manifest["capture_id"] = capture_id(manifest)
    manifest["manifest_sha256"] = manifest_hash(manifest)
    return manifest, raw_texts


def metadata_from_manifest(manifest):
    schema_version = required(manifest, "schema_version", "manifest")
    weather = required(manifest, "weather", "manifest")
    baseline = required(manifest, "baseline", "manifest")
    label = required(manifest, "label", "manifest")
    provenance = required(manifest, "provenance", "manifest")
    if schema_version == SCHEMA_VERSION_V2:
        regions = required(weather, "regions", "manifest.weather")
        if not isinstance(regions, dict) or set(regions) != set(REGION_COORDINATES_V2):
            raise ContractViolation("weather_regions_incomplete")
        weather_meta = {
            "issued_at": required(weather, "issued_at", "manifest.weather"),
            "available_time": required(weather, "available_time", "manifest.weather"),
            "licence": required(weather, "licence", "manifest.weather"),
            "attribution": required(weather, "attribution", "manifest.weather"),
            "regions": {
                region: {"endpoint": required(regions[region], "endpoint", f"manifest.weather.regions.{region}")}
                for region in sorted(REGION_COORDINATES_V2)
            },
        }
    else:
        weather_meta = {
            "endpoint": required(weather, "endpoint", "manifest.weather"),
            "model": required(weather, "model", "manifest.weather"),
            "run": required(weather, "initialization", "manifest.weather"),
            "available_time": required(weather, "available_time", "manifest.weather"),
            "licence": required(weather, "licence", "manifest.weather"),
            "attribution": required(weather, "attribution", "manifest.weather"),
        }
    result = {
        "input_kind": required(provenance, "input_kind", "manifest.provenance"),
        "collected_at": required(manifest, "collected_at", "manifest"),
        "target": required(manifest, "target", "manifest"),
        "family": required(manifest, "family", "manifest"),
        "issue_time": required(manifest, "issue_time", "manifest"),
        "delivery_start": required(manifest, "delivery_start", "manifest"),
        "weather": weather_meta,
        "baseline": {"available_time": required(baseline, "available_time", "manifest.baseline")},
        "label": {
            "endpoint": required(label, "endpoint", "manifest.label"),
            "published_at": required(label, "published_at", "manifest.label"),
            "finality_status": required(label, "finality_status", "manifest.label"),
            "final_at": required(label, "final_at", "manifest.label"),
            "first_seen_at": required(label, "first_seen_at", "manifest.label"),
            "last_seen_at": required(label, "last_seen_at", "manifest.label"),
            "previous_capture_id": required(label, "previous_capture_id", "manifest.label"),
        },
    }
    if schema_version == SCHEMA_VERSION_V2:
        result["schema_version"] = SCHEMA_VERSION_V2
    return result


def windows_file_descriptor(handle, flags):
    import msvcrt
    return msvcrt.open_osfhandle(handle, flags)


def windows_descriptor_handle(descriptor):
    import msvcrt
    return msvcrt.get_osfhandle(descriptor)


class SecureArchive:
    """Pinned archive directories; POSIX dir-fd/no-follow or Windows reparse-denying handles."""

    def __init__(self, root, create=False):
        self.root = Path(os.path.abspath(os.fspath(root)))
        self.create = create
        self.captures = self.root / "v1/captures"
        self.dir_fd = None
        self.handles = []

    def __enter__(self):
        try:
            if os.name == "nt":
                self._enter_windows()
            else:
                self._enter_posix()
            return self
        except ContractViolation:
            self._close()
            raise
        except OSError as error:
            self._close()
            raise ContractViolation(f"unsafe_archive_path:{error}") from error

    def __exit__(self, exc_type, exc_value, traceback):
        self._close()

    def _close(self):
        if self.dir_fd is not None:
            os.close(self.dir_fd)
            self.dir_fd = None
        if self.handles:
            for handle in reversed(self.handles):
                self._win_close(handle)
            self.handles = []

    def _enter_posix(self):
        if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
            raise ContractViolation("unsafe_archive_path:posix_no_follow_unavailable")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        parts = self.root.parts + ("v1", "captures")
        if not parts or parts[0] != os.sep:
            raise ContractViolation("unsafe_archive_path:absolute_root_required")
        descriptor = os.open(os.sep, flags)
        try:
            for component in parts[1:]:
                try:
                    next_descriptor = os.open(component, flags, dir_fd=descriptor)
                except FileNotFoundError:
                    if not self.create:
                        raise ContractViolation("archive_path_missing")
                    os.mkdir(component, dir_fd=descriptor)
                    next_descriptor = os.open(component, flags, dir_fd=descriptor)
                os.close(descriptor)
                descriptor = next_descriptor
        except Exception:
            os.close(descriptor)
            raise
        self.dir_fd = descriptor

    @staticmethod
    def _win_close(handle):
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int
        kernel32.CloseHandle(handle)

    @staticmethod
    def _winapi():
        import ctypes
        from ctypes import wintypes

        class UnicodeString(ctypes.Structure):
            _fields_ = [("length", wintypes.USHORT), ("maximum", wintypes.USHORT), ("buffer", wintypes.LPWSTR)]

        class ObjectAttributes(ctypes.Structure):
            _fields_ = [
                ("length", wintypes.ULONG), ("root", wintypes.HANDLE),
                ("name", ctypes.POINTER(UnicodeString)), ("attributes", wintypes.ULONG),
                ("security", wintypes.LPVOID), ("quality", wintypes.LPVOID),
            ]

        class IoStatusBlock(ctypes.Structure):
            _fields_ = [("status", wintypes.LONG), ("information", ctypes.c_size_t)]

        class FileBasicInfo(ctypes.Structure):
            _fields_ = [
                ("created", ctypes.c_longlong), ("accessed", ctypes.c_longlong),
                ("written", ctypes.c_longlong), ("changed", ctypes.c_longlong),
                ("attributes", wintypes.DWORD), ("padding", wintypes.DWORD),
            ]

        ntdll = ctypes.WinDLL("ntdll")
        ntdll.NtCreateFile.argtypes = [
            ctypes.POINTER(wintypes.HANDLE), wintypes.DWORD, ctypes.POINTER(ObjectAttributes),
            ctypes.POINTER(IoStatusBlock), wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
        ]
        ntdll.NtCreateFile.restype = wintypes.LONG
        ntdll.NtQueryInformationFile.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(IoStatusBlock), wintypes.LPVOID,
            wintypes.ULONG, wintypes.ULONG,
        ]
        ntdll.NtQueryInformationFile.restype = wintypes.LONG
        ntdll.NtSetInformationFile.argtypes = ntdll.NtQueryInformationFile.argtypes
        ntdll.NtSetInformationFile.restype = wintypes.LONG
        return ctypes, ntdll, UnicodeString, ObjectAttributes, IoStatusBlock, FileBasicInfo

    def _win_open(self, name, access, creation, directory, root=None, share=1):
        ctypes, ntdll, unicode_type, attributes_type, io_type, basic_type = self._winapi()
        buffer = ctypes.create_unicode_buffer(name)
        unicode = unicode_type(len(name) * 2, len(name) * 2, ctypes.cast(buffer, ctypes.c_wchar_p))
        attributes = attributes_type()
        attributes.length = ctypes.sizeof(attributes_type)
        attributes.root = root
        attributes.name = ctypes.pointer(unicode)
        io_status = io_type()
        handle = ctypes.wintypes.HANDLE()
        options = 0x00200000 | 0x00000020 | (0x00000001 if directory else 0x00000040)
        status = ntdll.NtCreateFile(
            ctypes.byref(handle), access, ctypes.byref(attributes), ctypes.byref(io_status),
            None, 0x80, share, creation, options, None, 0,
        )
        if status < 0:
            if status in {-1073741772, -1073741766}:
                raise FileNotFoundError(name)
            raise OSError(f"NtCreateFile NTSTATUS 0x{status & 0xffffffff:08x}")
        basic = basic_type()
        status = ntdll.NtQueryInformationFile(handle, ctypes.byref(io_status), ctypes.byref(basic), ctypes.sizeof(basic), 4)
        if status < 0:
            self._win_close(handle.value)
            raise OSError(f"NtQueryInformationFile NTSTATUS 0x{status & 0xffffffff:08x}")
        if basic.attributes & 0x400:
            self._win_close(handle.value)
            raise ContractViolation("unsafe_archive_path:reparse_point")
        if bool(basic.attributes & 0x10) != directory:
            self._win_close(handle.value)
            raise ContractViolation("unsafe_archive_path:wrong_file_type")
        return handle.value

    def _enter_windows(self):
        parts = self.root.parts + ("v1", "captures")
        if not parts or not self.root.is_absolute() or len(parts[0]) != 3 or parts[0][1:] != ":\\":
            raise ContractViolation("unsafe_archive_path:drive_root_required")
        current = parts[0]
        # All later operations are handle-relative, so renaming a shared ancestor
        # cannot redirect the selected directory or its capture files.
        handle = self._win_open("\\??\\" + current, 0x1000a1, 1, True, share=7)
        self.handles.append(handle)
        for component in parts[1:]:
            try:
                handle = self._win_open(component, 0x1000a1, 1, True, self.handles[-1], share=7)
            except OSError as error:
                if not self.create:
                    raise ContractViolation("archive_path_missing") from error
                handle = self._win_open(component, 0x1000a1, 2, True, self.handles[-1], share=7)
            self.handles.append(handle)

    def _win_link(self, source_handle, destination_name):
        ctypes, ntdll, _, _, io_type, _ = self._winapi()
        encoded = destination_name.encode("utf-16-le")
        size = 20 + len(encoded)
        information = (ctypes.c_byte * size)()
        ctypes.c_void_p.from_buffer(information, 8).value = self.handles[-1]
        ctypes.c_uint.from_buffer(information, 16).value = len(encoded)
        ctypes.memmove(ctypes.addressof(information) + 20, encoded, len(encoded))
        io_status = io_type()
        status = ntdll.NtSetInformationFile(source_handle, ctypes.byref(io_status), information, size, 11)
        if status == -1073741771:  # STATUS_OBJECT_NAME_COLLISION
            raise FileExistsError(errno.EEXIST, "capture already exists; overwrite forbidden", destination_name)
        if status < 0:
            raise OSError(f"NtSetInformationFile link NTSTATUS 0x{status & 0xffffffff:08x}")

    def _win_delete(self, handle):
        ctypes, ntdll, _, _, io_type, _ = self._winapi()
        delete = ctypes.c_byte(1)
        io_status = io_type()
        status = ntdll.NtSetInformationFile(handle, ctypes.byref(io_status), ctypes.byref(delete), 1, 13)
        if status < 0:
            raise OSError(f"NtSetInformationFile delete NTSTATUS 0x{status & 0xffffffff:08x}")

    def read_capture(self, identifier):
        if not CAPTURE_ID.fullmatch(identifier):
            raise ContractViolation("capture_id")
        name = f"{identifier}.json"
        if os.name == "nt":
            handle = self._win_open(name, 0x100081, 1, False, self.handles[-1])
            try:
                descriptor = windows_file_descriptor(handle, os.O_RDONLY)
            except Exception:
                self._win_close(handle)
                raise
        else:
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=self.dir_fd)
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                os.close(descriptor)
                raise ContractViolation("capture_not_regular_file")
        try:
            stream = os.fdopen(descriptor, "rb")
        except Exception:
            os.close(descriptor)
            raise
        with stream:
            return stream.read()

    def write_capture(self, identifier, envelope):
        name = f"{identifier}.json"
        temporary = f".tmp-{secrets.token_hex(16)}"
        if os.name == "nt":
            handle = self._win_open(temporary, 0x110186, 2, False, self.handles[-1], share=7)
            descriptor = windows_file_descriptor(handle, os.O_WRONLY)
        else:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            descriptor = os.open(temporary, flags, 0o600, dir_fd=self.dir_fd)
        try:
            content = (json.dumps(envelope, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
            offset = 0
            while offset < len(content):
                offset += os.write(descriptor, content[offset:])
            os.fsync(descriptor)
            if os.name == "nt":
                self._win_link(windows_descriptor_handle(descriptor), name)
            else:
                try:
                    os.link(temporary, name, src_dir_fd=self.dir_fd, dst_dir_fd=self.dir_fd, follow_symlinks=False)
                except FileExistsError as error:
                    raise FileExistsError(errno.EEXIST, "capture already exists; overwrite forbidden", name) from error
        finally:
            try:
                if os.name == "nt":
                    self._win_delete(windows_descriptor_handle(descriptor))
                else:
                    os.unlink(temporary, dir_fd=self.dir_fd)
            except FileNotFoundError:
                pass
            finally:
                os.close(descriptor)
        return self.captures / name


def validate_anchor(anchor, capture_identifier, required_anchor=True):
    if anchor is None:
        if required_anchor:
            raise ContractViolation(f"external_anchor_required:{capture_identifier}")
        return
    if not isinstance(anchor, str) or not SHA256.fullmatch(anchor):
        raise ContractViolation(f"external_anchor_invalid:{capture_identifier}")


def validate_previous(secure, manifest, anchors, seen):
    previous_id = manifest["label"]["previous_capture_id"]
    if previous_id is None:
        return
    anchor = anchors.get(previous_id)
    validate_anchor(anchor, previous_id)
    previous = verify_capture(
        None,
        expected_manifest_hash=anchor,
        predecessor_anchors=anchors,
        _secure=secure,
        _capture_id=previous_id,
        _seen=seen,
    )["manifest"]
    for field in ("target", "family", "issue_time", "delivery_start", "delivery_end", "horizon_hours"):
        if previous[field] != manifest[field]:
            raise ContractViolation("revision_key_mismatch")
    old = previous["label"]
    new = manifest["label"]
    if parse_time(old["last_seen_at"], "previous.last_seen_at") > parse_time(new["last_seen_at"], "label.last_seen_at"):
        raise ContractViolation("revision_time_regression")
    if old["revision_id"] == new["revision_id"]:
        if old["first_seen_at"] != new["first_seen_at"]:
            raise ContractViolation("first_seen_mismatch")
        if old["published_at"] is not None and old["published_at"] != new["published_at"]:
            raise ContractViolation("publication_mutation")
        if old["finality_status"] == "FINAL" and new["finality_status"] != "FINAL":
            raise ContractViolation("finality_regression")
        if old["finality_status"] == "FINAL" and old["final_at"] != new["final_at"]:
            raise ContractViolation("final_at_mutation")
    elif new["first_seen_at"] != new["last_seen_at"]:
        raise ContractViolation("first_seen_mismatch")


def _create_capture(archive_root, metadata, raw_bytes, predecessor_anchors=None):
    manifest, raw_texts = build_manifest(metadata, raw_bytes)
    anchors = predecessor_anchors or {}
    with SecureArchive(archive_root, create=True) as secure:
        validate_previous(secure, manifest, anchors, {manifest["capture_id"]})
        envelope = {"manifest": manifest, "raw_payloads": raw_texts}
        path = secure.write_capture(manifest["capture_id"], envelope)
    return path, manifest


def create_capture(archive_root, metadata, weather_raw, baseline_raw, label_raw, predecessor_anchors=None):
    raw_bytes = {"weather": weather_raw, "baseline": baseline_raw, "label": label_raw}
    return _create_capture(archive_root, metadata, raw_bytes, predecessor_anchors)[0]


def verify_capture(
    path,
    archive_root=None,
    expected_manifest_hash=None,
    predecessor_anchors=None,
    _secure=None,
    _capture_id=None,
    _seen=None,
):
    """Verify semantics and hashes; an external ledger anchor is mandatory for ELIGIBLE."""
    anchors = predecessor_anchors or {}
    seen = set() if _seen is None else _seen
    if _secure is None:
        if archive_root is None:
            raise ContractViolation("archive_root_required")
        candidate = Path(os.path.abspath(os.fspath(path)))
        expected_directory = Path(os.path.abspath(os.fspath(archive_root))) / "v1/captures"
        if candidate.parent != expected_directory or candidate.suffix != ".json" or not CAPTURE_ID.fullmatch(candidate.stem):
            raise ContractViolation("capture_path_contract")
        _capture_id = candidate.stem
        secure_context = SecureArchive(archive_root)
    else:
        secure_context = _secure
    if _capture_id in seen:
        raise ContractViolation("revision_cycle")
    seen.add(_capture_id)
    try:
        if _secure is None:
            with secure_context as entered:
                return _verify_open_capture(entered, _capture_id, expected_manifest_hash, anchors, seen)
        return _verify_open_capture(secure_context, _capture_id, expected_manifest_hash, anchors, seen)
    except FileNotFoundError as error:
        raise ContractViolation(f"capture_missing:{_capture_id}") from error
    finally:
        seen.remove(_capture_id)


def _verify_open_capture(secure, identifier, expected_hash, anchors, seen):
    try:
        envelope = json.loads(secure.read_capture(identifier))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ContractViolation("capture_read") from error
    if not isinstance(envelope, dict) or set(envelope) != {"manifest", "raw_payloads"}:
        raise ContractViolation("capture_envelope")
    manifest = envelope["manifest"]
    raw_texts = envelope["raw_payloads"]
    if not isinstance(manifest, dict) or set(manifest) != EXPECTED_MANIFEST_KEYS:
        raise ContractViolation("manifest_schema")
    if not isinstance(raw_texts, dict) or set(raw_texts) != set(RAW_NAMES):
        raise ContractViolation("capture_envelope")
    if manifest.get("manifest_sha256") != manifest_hash(manifest):
        raise ContractViolation("manifest_hash_mismatch")
    schema_version = manifest.get("schema_version")
    raw_bytes = {}
    if schema_version == SCHEMA_VERSION_V2:
        weather_texts = raw_texts.get("weather")
        expected_weather_hashes = manifest["raw_payloads"].get("weather")
        if (
            not isinstance(weather_texts, dict)
            or set(weather_texts) != set(REGION_COORDINATES_V2)
            or not isinstance(expected_weather_hashes, dict)
            or set(expected_weather_hashes) != set(REGION_COORDINATES_V2)
        ):
            raise ContractViolation("weather_regions_incomplete")
        weather_bytes = {}
        for region in sorted(REGION_COORDINATES_V2):
            if not isinstance(weather_texts[region], str):
                raise ContractViolation(f"raw_not_text:weather.{region}")
            weather_bytes[region] = weather_texts[region].encode("utf-8")
            if sha256(weather_bytes[region]).hexdigest() != expected_weather_hashes.get(region):
                raise ContractViolation(f"raw_hash_mismatch:weather.{region}")
        raw_bytes["weather"] = weather_bytes
        for name in ("baseline", "label"):
            if not isinstance(raw_texts[name], str):
                raise ContractViolation(f"raw_not_text:{name}")
            raw_bytes[name] = raw_texts[name].encode("utf-8")
            if sha256(raw_bytes[name]).hexdigest() != manifest["raw_payloads"].get(name):
                raise ContractViolation(f"raw_hash_mismatch:{name}")
    else:
        for name in RAW_NAMES:
            if not isinstance(raw_texts[name], str):
                raise ContractViolation(f"raw_not_text:{name}")
            raw_bytes[name] = raw_texts[name].encode("utf-8")
            if sha256(raw_bytes[name]).hexdigest() != manifest["raw_payloads"].get(name):
                raise ContractViolation(f"raw_hash_mismatch:{name}")
    rebuilt, rebuilt_texts = build_manifest(metadata_from_manifest(manifest), raw_bytes)
    if rebuilt_texts != raw_texts or rebuilt != manifest:
        differing = sorted(key for key in EXPECTED_MANIFEST_KEYS if rebuilt.get(key) != manifest.get(key))
        raise ContractViolation("manifest_reconstruction_mismatch:" + ",".join(differing))
    if identifier != manifest["capture_id"]:
        raise ContractViolation("capture_filename_mismatch")
    validate_anchor(expected_hash, identifier, required_anchor=manifest["experiment"]["status"] == "ELIGIBLE")
    if expected_hash is not None and expected_hash != manifest["manifest_sha256"]:
        raise ContractViolation("external_anchor_mismatch")
    validate_previous(secure, manifest, anchors, seen)
    return envelope


def export_bkl040_row(
    path,
    partition="training",
    negative_price=False,
    archive_root=None,
    expected_manifest_hash=None,
    predecessor_anchors=None,
):
    if partition not in {"training", "validation", "holdout"} or not isinstance(negative_price, bool):
        raise ContractViolation("export_arguments")
    validate_anchor(expected_manifest_hash, "export")
    manifest = verify_capture(
        path,
        archive_root=archive_root,
        expected_manifest_hash=expected_manifest_hash,
        predecessor_anchors=predecessor_anchors,
    )["manifest"]
    if manifest["experiment"]["status"] != "ELIGIBLE":
        raise ContractViolation(manifest["experiment"]["reasons"] or ["not_ready"])
    return {
        "target": manifest["target"],
        "family": manifest["family"]["id"],
        "issue_time": manifest["issue_time"],
        "delivery_start": manifest["delivery_start"],
        "delivery_end": manifest["delivery_end"],
        "horizon_hours": manifest["horizon_hours"],
        "partition": partition,
        "predictor_run_id": manifest["weather"]["run_id"],
        "baseline_run_id": manifest["baseline"]["run_id"],
        "predictor_available_times": {
            "baseline": manifest["baseline"]["available_time"],
            "weather": manifest["weather"]["available_time"],
        },
        "published_at": manifest["label"]["published_at"],
        "final_at": manifest["label"]["final_at"],
        "revision_id": manifest["revision_id"],
        "realized_mw": manifest["label"]["value_mw"],
        "baseline_mw": manifest["baseline"]["value_mw"],
        "negative_price": negative_price,
    }


def parse_anchor_arguments(values):
    anchors = {}
    for value in values:
        identifier, separator, anchor = value.partition("=")
        if not separator or not CAPTURE_ID.fullmatch(identifier) or not SHA256.fullmatch(anchor):
            raise ContractViolation("anchor_argument")
        if identifier in anchors and anchors[identifier] != anchor:
            raise ContractViolation("anchor_argument_conflict")
        anchors[identifier] = anchor
    return anchors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture", help="Create one immutable local capture; never performs HTTP")
    capture.add_argument("--metadata", type=Path, required=True)
    weather_group = capture.add_mutually_exclusive_group(required=True)
    weather_group.add_argument("--weather", type=Path)
    weather_group.add_argument("--weather-dir", type=Path)
    capture.add_argument("--baseline", type=Path, required=True)
    capture.add_argument("--label", type=Path, required=True)
    capture.add_argument("--archive", type=Path, required=True)
    capture.add_argument("--anchor", action="append", default=[], metavar="CAPTURE_ID=SHA256")
    verify = commands.add_parser("verify", help="Verify semantics; READY requires an external operation-ledger anchor")
    verify.add_argument("capture", type=Path)
    verify.add_argument("--archive", type=Path, required=True)
    verify.add_argument("--expected-manifest-hash")
    verify.add_argument("--anchor", action="append", default=[], metavar="CAPTURE_ID=SHA256")
    export = commands.add_parser("export-row", help="Export one anchored READY row in the unchanged BKL-040 shape")
    export.add_argument("capture", type=Path)
    export.add_argument("--archive", type=Path, required=True)
    export.add_argument("--expected-manifest-hash", required=True)
    export.add_argument("--anchor", action="append", default=[], metavar="CAPTURE_ID=SHA256")
    export.add_argument("--partition", choices=("training", "validation", "holdout"), default="training")
    export.add_argument("--negative-price", choices=("true", "false"), default="false")
    args = parser.parse_args(argv)
    try:
        anchors = parse_anchor_arguments(args.anchor)
        if args.command == "capture":
            metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
            if args.weather_dir is not None:
                weather_input = {
                    region: (args.weather_dir / f"{region}.json").read_bytes()
                    for region in sorted(REGION_COORDINATES_V2)
                }
            else:
                weather_input = args.weather.read_bytes()
            path, manifest = _create_capture(
                args.archive,
                metadata,
                {
                    "weather": weather_input,
                    "baseline": args.baseline.read_bytes(),
                    "label": args.label.read_bytes(),
                },
                anchors,
            )
            result = {
                "status": "CREATED",
                "capture_id": manifest["capture_id"],
                "path": str(path),
                "experiment": manifest["experiment"],
                "operation_anchor": {
                    "expected_manifest_sha256": manifest["manifest_sha256"],
                    "storage": "required_external_append_only_operation_ledger",
                },
            }
        elif args.command == "verify":
            manifest = verify_capture(
                args.capture,
                archive_root=args.archive,
                expected_manifest_hash=args.expected_manifest_hash,
                predecessor_anchors=anchors,
            )["manifest"]
            result = {
                "status": "VERIFIED",
                "capture_id": manifest["capture_id"],
                "experiment": manifest["experiment"],
                "readiness": "READY" if manifest["experiment"]["status"] == "ELIGIBLE" else "NOT_READY",
                "trust": "external_anchor_verified" if args.expected_manifest_hash else "self_consistency_only_not_ready",
            }
        else:
            result = export_bkl040_row(
                args.capture,
                partition=args.partition,
                negative_price=args.negative_price == "true",
                archive_root=args.archive,
                expected_manifest_hash=args.expected_manifest_hash,
                predecessor_anchors=anchors,
            )
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
        return 0
    except (ContractViolation, OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        errors = error.errors if isinstance(error, ContractViolation) else [str(error)]
        print(canonical_json({"status": "REJECTED", "errors": errors}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
