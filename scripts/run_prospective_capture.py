"""BKL-055 automated prospective capture runner; standard library only."""

import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))

import prospective_feed_in_archive as archive


class NoFitGuardError(RuntimeError):
    """Raised when /health does not prove request-recalibration is disabled."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _default_http_get(url: str, timeout: float = 20.0) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "sef-prospective-capture/1.0", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if error.code == 429:
            retry_after_raw = error.headers.get("Retry-After", "30")
            try:
                delay = min(max(float(retry_after_raw), 1.0), 65.0)
            except ValueError:
                delay = 30.0
            time.sleep(delay)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        raise


def check_preflight_no_fit(health_url: str, http_get) -> dict:
    payload = json.loads(http_get(health_url).decode("utf-8"))
    if not isinstance(payload, dict):
        raise NoFitGuardError("health_payload_not_object")
    recal = payload.get("recalibration")
    if not isinstance(recal, dict):
        raise NoFitGuardError("health_missing_recalibration")
    if recal.get("request_recalibration_enabled") is not False:
        raise NoFitGuardError("request_recalibration_not_disabled")
    return payload


def load_ledger(ledger_path: Path) -> dict[str, str]:
    if not ledger_path.exists():
        return {}
    anchors: dict[str, str] = {}
    for line_no, raw_line in enumerate(ledger_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        entry = json.loads(line)
        cap_id = entry.get("capture_id")
        manifest_sha = entry.get("manifest_sha256")
        if not isinstance(cap_id, str) or not archive.CAPTURE_ID.fullmatch(cap_id):
            raise archive.ContractViolation(f"ledger_invalid_capture_id:line_{line_no}")
        if not isinstance(manifest_sha, str) or not archive.SHA256.fullmatch(manifest_sha):
            raise archive.ContractViolation(f"ledger_invalid_manifest_sha256:line_{line_no}")
        if cap_id in anchors and anchors[cap_id] != manifest_sha:
            raise archive.ContractViolation(f"ledger_anchor_conflict:{cap_id}")
        anchors[cap_id] = manifest_sha
    return anchors


def append_ledger(ledger_path: Path, manifest: dict, recorded_at: datetime) -> None:
    cap_id = manifest["capture_id"]
    manifest_sha = manifest["manifest_sha256"]
    existing = load_ledger(ledger_path)
    if cap_id in existing:
        if existing[cap_id] == manifest_sha:
            return
        raise archive.ContractViolation(f"ledger_anchor_conflict:{cap_id}")

    parent = ledger_path.parent
    created_parent = not parent.exists()
    parent.mkdir(parents=True, exist_ok=True)
    if created_parent and os.name != "nt":
        os.chmod(parent, 0o700)

    entry = {
        "capture_id": cap_id,
        "manifest_sha256": manifest_sha,
        "issue_time": manifest["issue_time"],
        "delivery_start": manifest["delivery_start"],
        "finality_status": manifest["label"]["finality_status"],
        "previous_capture_id": manifest["label"]["previous_capture_id"],
        "recorded_at": archive.iso(recorded_at),
    }
    line = (archive.canonical_json(entry) + "\n").encode("utf-8")
    created_file = not ledger_path.exists()
    fd = os.open(ledger_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        offset = 0
        while offset < len(line):
            offset += os.write(fd, line[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    if created_file and os.name != "nt":
        os.chmod(ledger_path, 0o600)


def scan_archive_manifests(archive_root: Path) -> list[dict]:
    captures_dir = archive_root / "v1" / "captures"
    if not captures_dir.exists():
        return []
    manifests = []
    for path in sorted(captures_dir.glob("cap-*.json")):
        envelope = json.loads(path.read_text(encoding="utf-8"))
        manifest = envelope.get("manifest")
        if isinstance(manifest, dict):
            manifests.append(manifest)
    return manifests


def open_meteo_region_url(lat: float, lon: float) -> str:
    query = urlencode({
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,cloud_cover,shortwave_radiation,wind_speed_100m",
        "daily": "sunrise,sunset",
        "forecast_days": 8,
        "forecast_hours": 168,
        "timezone": "UTC",
        "wind_speed_unit": "ms",
    })
    return f"https://api.open-meteo.com/v1/forecast?{query}"


def energy_charts_public_power_url(start: datetime, end: datetime) -> str:
    query = urlencode({
        "country": "de",
        "start": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"),
        "end": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"),
    })
    return f"https://api.energy-charts.info/public_power?{query}"


def energy_charts_price_url(start: datetime, end: datetime) -> str:
    query = urlencode({
        "bzn": "DE-LU",
        "start": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"),
        "end": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"),
    })
    return f"https://api.energy-charts.info/price?{query}"


CO2_EMISSION_FACTORS = {
    "coal": 820.0,
    "lignite": 900.0,
    "gas": 490.0,
    "biomass": 230.0,
    "hydro": 24.0,
    "nuclear": 12.0,
    "wind_onshore": 11.0,
    "wind_offshore": 11.0,
    "solar": 48.0,
}

CO2_PROXY_NOTE = (
    "Derived carrier-mix proxy from Energy-Charts generation mix and IPCC factors "
    "(not measured grid carbon intensity)."
)

MULTI_TARGET_FORECAST_KEYS = (
    "solar_mw",
    "wind_mw",
    "biomass_mw",
    "hydro_mw",
    "load_mw",
    "residual_load_mw",
    "exchange_ct_kwh",
    "co2_g_kwh",
)


def extract_predicted_multi_target(forecast_payload: dict, delivery_start: datetime) -> dict[str, float | None]:
    target_ts = delivery_start.astimezone(UTC)
    predicted: dict[str, float | None] = {}
    for key in MULTI_TARGET_FORECAST_KEYS:
        val: float | None = None
        series = forecast_payload.get(key)
        if isinstance(series, list):
            for point in series:
                if not isinstance(point, dict) or "ts" not in point:
                    continue
                try:
                    pt_ts = archive.parse_time(point["ts"], f"forecast.{key}.ts")
                except archive.ContractViolation:
                    continue
                if pt_ts == target_ts and isinstance(point.get("value"), (int, float)):
                    val = float(point["value"])
                    break
        predicted[key] = val
    return predicted


def extract_observed_multi_target(
    public_power_bytes: bytes,
    price_bytes: bytes | None,
    delivery_start: datetime,
) -> dict[str, float | None]:
    deliv_unix = int(delivery_start.astimezone(UTC).timestamp())
    power_payload = json.loads(public_power_bytes.decode("utf-8"))
    series_by_name: dict[str, dict[int, float]] = {}
    if isinstance(power_payload, dict) and "unix_seconds" in power_payload and "production_types" in power_payload:
        unix_arr = power_payload.get("unix_seconds") or []
        for pt in power_payload.get("production_types") or []:
            if not isinstance(pt, dict) or not isinstance(pt.get("name"), str):
                continue
            data_arr = pt.get("data") or []
            series_by_name[pt["name"]] = {
                int(u): float(v) for u, v in zip(unix_arr, data_arr) if v is not None
            }

    def _val(name: str) -> float | None:
        return series_by_name.get(name, {}).get(deliv_unix)

    solar_mw = _val("Solar")
    wind_onshore = _val("Wind onshore")
    wind_offshore = _val("Wind offshore")
    wind_mw = (
        (wind_onshore or 0.0) + (wind_offshore or 0.0)
        if (wind_onshore is not None or wind_offshore is not None)
        else None
    )
    biomass_mw = _val("Biomass")
    hydro_mw = _val("Hydro Run-of-River")
    load_mw = _val("Load")
    if (
        load_mw is not None
        and solar_mw is not None
        and wind_mw is not None
        and biomass_mw is not None
        and hydro_mw is not None
    ):
        residual_load_mw: float | None = load_mw - (wind_mw + solar_mw + biomass_mw + hydro_mw)
    else:
        residual_load_mw = None

    carrier_map = {
        "Fossil hard coal": "coal",
        "Fossil brown coal / lignite": "lignite",
        "Fossil gas": "gas",
        "Biomass": "biomass",
        "Hydro Run-of-River": "hydro",
        "Nuclear": "nuclear",
        "Wind onshore": "wind_onshore",
        "Wind offshore": "wind_offshore",
        "Solar": "solar",
    }
    co2_proxy_g_kwh: float | None = None
    if load_mw is not None and load_mw > 0 and any(_val(ec_name) is not None for ec_name in carrier_map):
        emissions = sum(
            (_val(ec_name) or 0.0) * CO2_EMISSION_FACTORS[key]
            for ec_name, key in carrier_map.items()
        )
        co2_proxy_g_kwh = emissions / load_mw

    exchange_ct_kwh: float | None = None
    if price_bytes is not None:
        try:
            price_payload = json.loads(price_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            price_payload = {}
        if isinstance(price_payload, dict) and "unix_seconds" in price_payload and "price" in price_payload:
            price_map = {
                int(u): float(p)
                for u, p in zip(price_payload.get("unix_seconds") or [], price_payload.get("price") or [])
                if p is not None
            }
            eur_mwh = price_map.get(deliv_unix)
            if eur_mwh is None:
                hour_unix = deliv_unix - (deliv_unix % 3600)
                eur_mwh = price_map.get(hour_unix)
            if eur_mwh is not None:
                exchange_ct_kwh = eur_mwh * 0.1

    return {
        "solar_mw": solar_mw,
        "wind_mw": wind_mw,
        "biomass_mw": biomass_mw,
        "hydro_mw": hydro_mw,
        "load_mw": load_mw,
        "residual_load_mw": residual_load_mw,
        "exchange_ct_kwh": exchange_ct_kwh,
        "co2_proxy_g_kwh": co2_proxy_g_kwh,
    }


def write_multi_target_sidecar(archive_root: Path, sidecar: dict) -> Path:
    sidecar_dir = archive_root / "v1" / "multi_target"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    target_path = sidecar_dir / f"{sidecar['capture_id']}.json"
    encoded = (json.dumps(sidecar, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    try:
        fd = os.open(target_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        return target_path
    try:
        offset = 0
        while offset < len(encoded):
            offset += os.write(fd, encoded[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    return target_path


LAST_ESTIMATED_PRICES_SCHEMA = "prospective-last-estimated-prices-v1"


def _last_estimated_prices_path(archive_root: Path) -> Path:
    return archive_root / "v1" / "last_estimated_prices.json"


def load_last_estimated_prices(archive_root: Path) -> dict[str, dict]:
    path = _last_estimated_prices_path(archive_root)
    if not path.exists() or path.is_symlink() or not path.is_file():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict) or not isinstance(payload.get("entries"), dict):
        return {}
    entries: dict[str, dict] = {}
    for key, val in payload["entries"].items():
        if isinstance(key, str) and isinstance(val, dict):
            entries[key] = dict(val)
    return entries


def save_last_estimated_prices(archive_root: Path, entries: dict[str, dict]) -> Path:
    v1_dir = archive_root / "v1"
    v1_dir.mkdir(parents=True, exist_ok=True)
    target_path = _last_estimated_prices_path(archive_root)
    if target_path.is_symlink():
        raise archive.ContractViolation("last_estimated_prices_symlink")
    payload = {
        "schema_version": LAST_ESTIMATED_PRICES_SCHEMA,
        "entries": {k: entries[k] for k in sorted(entries)},
    }
    encoded = (json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    tmp_path = v1_dir / f"last_estimated_prices.json.tmp.{os.getpid()}"
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        offset = 0
        while offset < len(encoded):
            offset += os.write(fd, encoded[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp_path, target_path)
    return target_path


def update_last_estimated_prices_from_forecast(
    archive_root: Path,
    forecast_payload: dict,
    issue_time: datetime,
) -> int:
    series = forecast_payload.get("exchange_ct_kwh")
    if not isinstance(series, list):
        return 0
    entries = load_last_estimated_prices(archive_root)
    issue_iso = archive.iso(issue_time)
    updated = 0
    for point in series:
        if not isinstance(point, dict) or point.get("origin") != "estimated":
            continue
        raw_val = point.get("value")
        if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
            continue
        fval = float(raw_val)
        if not math.isfinite(fval):
            continue
        raw_ts = point.get("ts")
        if not isinstance(raw_ts, str):
            continue
        try:
            pt_ts = archive.parse_time(raw_ts, "forecast.exchange_ct_kwh.ts")
        except archive.ContractViolation:
            continue
        ts_iso = archive.iso(pt_ts)
        existing = entries.get(ts_iso)
        if isinstance(existing, dict) and existing.get("finality_status") == "FINAL":
            continue
        entries[ts_iso] = {
            "ts": ts_iso,
            "issue_time": issue_iso,
            "predicted_ct_kwh": fval,
            "origin": "estimated",
            "observed_ct_kwh": None,
            "finality_status": "PENDING",
        }
        updated += 1
    if updated > 0:
        save_last_estimated_prices(archive_root, entries)
    return updated


def finalize_last_estimated_prices(
    *,
    archive_root: Path,
    http_get,
    now: datetime,
    sleep_fn,
    max_revisions: int,
    finality_delay_hours: float,
    rate_limit_delay: float,
    used_energy_charts: bool,
    dry_run: bool,
) -> int:
    if max_revisions <= 0 or dry_run:
        return 0
    entries = load_last_estimated_prices(archive_root)
    if not entries:
        return 0
    delay_delta = timedelta(hours=finality_delay_hours)
    eligible: list[tuple[datetime, str]] = []
    for ts_iso, entry in entries.items():
        if not isinstance(entry, dict) or entry.get("finality_status") != "PENDING":
            continue
        try:
            ts_dt = archive.parse_time(ts_iso, "last_estimated_prices.ts")
        except archive.ContractViolation:
            continue
        delivery_end = ts_dt + timedelta(minutes=15)
        if now >= delivery_end + delay_delta:
            eligible.append((ts_dt, ts_iso))
    if not eligible:
        return 0
    eligible.sort(key=lambda item: item[0])

    batches: list[list[tuple[datetime, str]]] = []
    current_date = None
    for ts_dt, ts_iso in eligible:
        d = ts_dt.astimezone(UTC).date()
        if d != current_date:
            if len(batches) >= max_revisions:
                break
            current_date = d
            batches.append([])
        batches[-1].append((ts_dt, ts_iso))

    finalized = 0
    for batch in batches:
        window_start = min(dt for dt, _ in batch) - timedelta(hours=2)
        window_end = max(dt for dt, _ in batch) + timedelta(hours=1)
        if used_energy_charts and rate_limit_delay > 0:
            sleep_fn(rate_limit_delay)
        price_url = energy_charts_price_url(window_start, window_end)
        used_energy_charts = True
        try:
            price_bytes = http_get(price_url)
            price_payload = json.loads(price_bytes.decode("utf-8"))
        except (OSError, urllib.error.URLError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(price_payload, dict) or "unix_seconds" not in price_payload or "price" not in price_payload:
            continue
        price_map = {
            int(u): float(p)
            for u, p in zip(price_payload.get("unix_seconds") or [], price_payload.get("price") or [])
            if p is not None
        }
        for ts_dt, ts_iso in batch:
            ts_unix = int(ts_dt.astimezone(UTC).timestamp())
            eur_mwh = price_map.get(ts_unix)
            if eur_mwh is None:
                hour_unix = ts_unix - (ts_unix % 3600)
                eur_mwh = price_map.get(hour_unix)
            if eur_mwh is not None:
                entries[ts_iso]["observed_ct_kwh"] = eur_mwh * 0.1
                entries[ts_iso]["finality_status"] = "FINAL"
                finalized += 1
    if finalized > 0:
        save_last_estimated_prices(archive_root, entries)
    return finalized


def adapt_label_payload(
    raw_bytes: bytes,
    delivery_start: datetime,
    now: datetime,
    *,
    allow_pending_placeholder: bool,
) -> tuple[bytes, bool]:
    _, payload = archive.decode_raw(raw_bytes, "label")
    if payload.get("schema_version") == "2.0" and payload.get("endpoint") == "public_power":
        archive.parse_label(payload, delivery_start)
        return raw_bytes, True
    if "unix_seconds" not in payload or "production_types" not in payload:
        raise archive.ContractViolation("label_source_contract")
    unix_arr = payload.get("unix_seconds") or []
    solar_arr = next(
        (pt.get("data", []) for pt in payload.get("production_types", []) if isinstance(pt, dict) and pt.get("name") == "Solar"),
        [],
    )
    val_map = {int(u): float(v) for u, v in zip(unix_arr, solar_arr) if v is not None}
    deliv_unix = int(delivery_start.astimezone(UTC).timestamp())
    has_actual = deliv_unix in val_map
    if not has_actual and not allow_pending_placeholder:
        raise archive.ContractViolation("label_delivery_match")
    val = val_map.get(deliv_unix, 0.0)
    adapted = {
        "schema_version": "2.0",
        "endpoint": "public_power",
        "country": "de",
        "unit": "MW",
        "resolution": "PT15M",
        "interval_minutes": 15,
        "deprecated": bool(payload.get("deprecated", False)),
        "generated_at": archive.iso(now),
        "license": "CC BY 4.0 (energy-charts.info)",
        "series": [{"id": "solar", "unit": "MW"}],
        "data": [{"timestamp": archive.iso(delivery_start), "values": {"solar": max(0.0, val)}}],
    }
    return json.dumps(adapted, sort_keys=True).encode("utf-8"), has_actual


def adapt_baseline_payload(forecast_payload: dict, issue_time: datetime) -> bytes:
    version = (
        forecast_payload.get("calibration_version")
        or forecast_payload.get("model_version")
        or "unknown"
    )
    solar_series = forecast_payload.get("solar_mw")
    if not isinstance(solar_series, list) or not solar_series:
        raise archive.ContractViolation("forecast_missing_solar_mw")
    predictions = [
        {"timestamp": point["ts"], "value_mw": point["value"]}
        for point in solar_series
    ]
    baseline = {
        "baseline_version": str(version),
        "baseline_run_id": f"sef-forecast:{version}:{archive.iso(issue_time)}",
        "input_sha256": archive.sha256_json({
            "issued_at": archive.iso(issue_time),
            "baseline_version": str(version),
            "predictions": predictions,
        }),
        "issued_at": archive.iso(issue_time),
        "predictions": predictions,
        "provenance": f"pi-local-forecast:{forecast_payload.get('data_mode', 'unknown')}",
        "licence": "internal-sef-baseline",
    }
    return json.dumps(baseline, sort_keys=True).encode("utf-8")


def _run_pending_capture(
    *,
    archive_root: Path,
    ledger_path: Path,
    forecast_url: str,
    http_get,
    now: datetime,
    existing_manifests: list[dict],
    anchors: dict[str, str],
    dry_run: bool,
) -> tuple[dict, bool]:
    forecast_payload = json.loads(http_get(forecast_url).decode("utf-8"))
    issue_time = archive.parse_time(forecast_payload.get("issued_at"), "forecast.issued_at")
    delivery_start = issue_time + timedelta(hours=archive.FAMILY["horizon_hours"])
    issue_iso = archive.iso(issue_time)
    delivery_iso = archive.iso(delivery_start)

    for existing in existing_manifests:
        if existing.get("issue_time") == issue_iso and existing.get("delivery_start") == delivery_iso:
            return {
                "status": "SKIPPED_EXISTING",
                "capture_id": existing["capture_id"],
                "issue_time": issue_iso,
                "delivery_start": delivery_iso,
            }, False

    if dry_run:
        return {
            "status": "DRY_RUN_WOULD_CREATE",
            "issue_time": issue_iso,
            "delivery_start": delivery_iso,
        }, False

    update_last_estimated_prices_from_forecast(archive_root, forecast_payload, issue_time)

    region_urls = {}
    weather_raw = {}
    for region in sorted(archive.REGION_COORDINATES_V2):
        lat, lon, _ = archive.REGION_COORDINATES_V2[region]
        url = open_meteo_region_url(lat, lon)
        region_urls[region] = url
        weather_raw[region] = http_get(url)

    label_url = energy_charts_public_power_url(
        delivery_start - timedelta(hours=2),
        delivery_start + timedelta(hours=1),
    )
    try:
        label_raw = http_get(label_url)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        label_raw = json.dumps({
            "unix_seconds": [],
            "production_types": [],
            "deprecated": False,
        }).encode("utf-8")
    try:
        label_raw, _ = adapt_label_payload(
            label_raw,
            delivery_start,
            now,
            allow_pending_placeholder=True,
        )
    except archive.ContractViolation as error:
        if error.errors == ["label_delivery_match"]:
            return {
                "status": "DEFERRED_LABEL_NOT_AVAILABLE",
                "issue_time": issue_iso,
                "delivery_start": delivery_iso,
            }, True
        raise

    baseline_raw = adapt_baseline_payload(forecast_payload, issue_time)
    available_dt = min(now, issue_time)
    now_iso = archive.iso(now)
    metadata = {
        "schema_version": archive.SCHEMA_VERSION_V2,
        "input_kind": "real",
        "collected_at": now_iso,
        "target": archive.TARGET,
        "family": dict(archive.FAMILY),
        "issue_time": issue_iso,
        "delivery_start": delivery_iso,
        "weather": {
            "issued_at": issue_iso,
            "available_time": archive.iso(available_dt),
            "licence": "CC BY 4.0 (open-meteo.com)",
            "attribution": "Open-Meteo.com",
            "regions": {
                region: {"endpoint": region_urls[region]}
                for region in sorted(archive.REGION_COORDINATES_V2)
            },
        },
        "baseline": {
            "available_time": archive.iso(available_dt),
        },
        "label": {
            "endpoint": label_url.replace("/public_power", "/v2/public_power"),
            "published_at": None,
            "finality_status": "PENDING",
            "final_at": None,
            "first_seen_at": now_iso,
            "last_seen_at": now_iso,
            "previous_capture_id": None,
        },
    }

    try:
        path, manifest = archive._create_capture(
            archive_root,
            metadata,
            {"weather": weather_raw, "baseline": baseline_raw, "label": label_raw},
            anchors,
        )
    except FileExistsError:
        return {
            "status": "SKIPPED_EXISTING",
            "issue_time": issue_iso,
            "delivery_start": delivery_iso,
        }, True

    append_ledger(ledger_path, manifest, now)
    anchors[manifest["capture_id"]] = manifest["manifest_sha256"]
    archive.verify_capture(
        path,
        archive_root=archive_root,
        expected_manifest_hash=manifest["manifest_sha256"],
        predecessor_anchors=anchors,
    )
    write_multi_target_sidecar(
        archive_root,
        {
            "schema_version": "prospective-multi-target-sidecar-v1",
            "capture_id": manifest["capture_id"],
            "finality_status": "PENDING",
            "issue_time": issue_iso,
            "delivery_start": delivery_iso,
            "delivery_end": manifest["delivery_end"],
            "previous_capture_id": None,
            "predicted": extract_predicted_multi_target(forecast_payload, delivery_start),
            "observed": None,
            "co2_proxy_note": CO2_PROXY_NOTE,
        },
    )
    return {
        "status": "CREATED",
        "capture_id": manifest["capture_id"],
        "manifest_sha256": manifest["manifest_sha256"],
        "issue_time": issue_iso,
        "delivery_start": delivery_iso,
        "experiment": manifest["experiment"],
    }, True


def _run_final_revisions(
    *,
    archive_root: Path,
    ledger_path: Path,
    http_get,
    now: datetime,
    sleep_fn,
    existing_manifests: list[dict],
    anchors: dict[str, str],
    max_revisions: int,
    finality_delay_hours: float,
    rate_limit_delay: float,
    used_energy_charts: bool,
    dry_run: bool,
) -> list[dict]:
    if max_revisions <= 0:
        return []

    referenced = {
        m["label"]["previous_capture_id"]
        for m in existing_manifests
        if m.get("label", {}).get("previous_capture_id") is not None
    }
    eligible = []
    delay_delta = timedelta(hours=finality_delay_hours)
    for manifest in existing_manifests:
        if manifest.get("label", {}).get("finality_status") != "PENDING":
            continue
        if manifest["capture_id"] in referenced:
            continue
        delivery_end = archive.parse_time(manifest["delivery_end"], "delivery_end")
        if now >= delivery_end + delay_delta:
            eligible.append(manifest)

    eligible.sort(key=lambda m: (m["delivery_start"], m["issue_time"], m["capture_id"]))

    results = []
    attempted = 0
    for pending in eligible:
        if attempted >= max_revisions:
            break
        pending_id = pending["capture_id"]
        delivery_start = archive.parse_time(pending["delivery_start"], "delivery_start")
        delivery_end = archive.parse_time(pending["delivery_end"], "delivery_end")
        pending_path = archive_root / "v1" / "captures" / f"{pending_id}.json"

        try:
            archive.verify_capture(
                pending_path,
                archive_root=archive_root,
                expected_manifest_hash=pending["manifest_sha256"],
                predecessor_anchors=anchors,
            )
        except archive.ContractViolation as error:
            if str(error).startswith("manifest_reconstruction_mismatch:"):
                results.append({
                    "status": "SKIPPED_VERIFY_ERROR",
                    "previous_capture_id": pending_id,
                    "delivery_start": pending["delivery_start"],
                    "error": str(error),
                })
                continue
            raise

        if dry_run:
            results.append({
                "status": "DRY_RUN_WOULD_FINALIZE",
                "previous_capture_id": pending_id,
                "delivery_start": pending["delivery_start"],
            })
            attempted += 1
            continue

        attempted += 1
        if used_energy_charts and rate_limit_delay > 0:
            sleep_fn(rate_limit_delay)

        label_url = energy_charts_public_power_url(
            delivery_start - timedelta(hours=2),
            delivery_start + timedelta(hours=1),
        )
        raw_public_power = http_get(label_url)
        used_energy_charts = True

        label_raw, _ = adapt_label_payload(
            raw_public_power,
            delivery_start,
            now,
            allow_pending_placeholder=False,
        )

        if rate_limit_delay > 0:
            sleep_fn(rate_limit_delay)
        price_url = energy_charts_price_url(
            delivery_start - timedelta(hours=2),
            delivery_start + timedelta(hours=1),
        )
        try:
            price_raw: bytes | None = http_get(price_url)
        except (OSError, urllib.error.URLError):
            price_raw = None
        _, label_payload = archive.decode_raw(label_raw, "label")
        new_label_value, _, _ = archive.parse_label(label_payload, delivery_start)
        new_revision_id = "sha256:" + archive.sha256_json({
            "target": archive.TARGET,
            "delivery_start": archive.iso(delivery_start),
            "value_mw": new_label_value,
        })

        pending_envelope = json.loads(pending_path.read_text(encoding="utf-8"))
        pending_raw_texts = pending_envelope["raw_payloads"]
        if pending.get("schema_version") == archive.SCHEMA_VERSION_V2:
            weather_raw = {
                region: text.encode("utf-8")
                for region, text in pending_raw_texts["weather"].items()
            }
        else:
            weather_raw = pending_raw_texts["weather"].encode("utf-8")
        baseline_raw = pending_raw_texts["baseline"].encode("utf-8")

        final_at_dt = delivery_end + delay_delta
        now_iso = archive.iso(now)
        same_revision = new_revision_id == pending["revision_id"]
        first_seen_iso = (
            pending["label"]["first_seen_at"]
            if same_revision
            else now_iso
        )
        prev_published = pending["label"]["published_at"]
        if prev_published is not None:
            published_at_iso = prev_published
        elif same_revision:
            published_at_iso = first_seen_iso
        else:
            published_at_iso = archive.iso(final_at_dt)

        metadata = archive.metadata_from_manifest(pending)
        metadata["collected_at"] = now_iso
        metadata["label"].update({
            "endpoint": label_url.replace("/public_power", "/v2/public_power"),
            "published_at": published_at_iso,
            "finality_status": "FINAL",
            "final_at": archive.iso(final_at_dt),
            "first_seen_at": first_seen_iso,
            "last_seen_at": now_iso,
            "previous_capture_id": pending_id,
        })

        try:
            path, final_manifest = archive._create_capture(
                archive_root,
                metadata,
                {"weather": weather_raw, "baseline": baseline_raw, "label": label_raw},
                anchors,
            )
            verify_anchors = {**anchors, final_manifest["capture_id"]: final_manifest["manifest_sha256"]}
            archive.verify_capture(
                path,
                archive_root=archive_root,
                expected_manifest_hash=final_manifest["manifest_sha256"],
                predecessor_anchors=verify_anchors,
            )
        except archive.ContractViolation as error:
            if str(error).startswith("manifest_reconstruction_mismatch:"):
                results.append({
                    "status": "SKIPPED_VERIFY_ERROR",
                    "previous_capture_id": pending_id,
                    "delivery_start": pending["delivery_start"],
                    "error": str(error),
                })
                continue
            raise
        append_ledger(ledger_path, final_manifest, now)
        anchors[final_manifest["capture_id"]] = final_manifest["manifest_sha256"]
        pending_sidecar_path = archive_root / "v1" / "multi_target" / f"{pending_id}.json"
        if pending_sidecar_path.is_file() and not pending_sidecar_path.is_symlink():
            try:
                predicted_multi = json.loads(pending_sidecar_path.read_text(encoding="utf-8")).get("predicted") or {}
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                predicted_multi = {}
        else:
            predicted_multi = {"solar_mw": pending.get("baseline", {}).get("value_mw")}
        write_multi_target_sidecar(
            archive_root,
            {
                "schema_version": "prospective-multi-target-sidecar-v1",
                "capture_id": final_manifest["capture_id"],
                "finality_status": "FINAL",
                "issue_time": final_manifest["issue_time"],
                "delivery_start": final_manifest["delivery_start"],
                "delivery_end": final_manifest["delivery_end"],
                "previous_capture_id": pending_id,
                "predicted": predicted_multi,
                "observed": extract_observed_multi_target(raw_public_power, price_raw, delivery_start),
                "co2_proxy_note": CO2_PROXY_NOTE,
            },
        )
        results.append({
            "status": "FINALIZED",
            "capture_id": final_manifest["capture_id"],
            "manifest_sha256": final_manifest["manifest_sha256"],
            "previous_capture_id": pending_id,
            "delivery_start": pending["delivery_start"],
            "experiment": final_manifest["experiment"],
        })

    return results


def run_once(
    *,
    archive_root: Path,
    ledger_path: Path,
    health_url: str,
    forecast_url: str,
    http_get=None,
    now_fn=None,
    sleep_fn=None,
    max_revisions: int = 2,
    finality_delay_hours: float = 24.0,
    rate_limit_delay: float = 31.0,
    dry_run: bool = False,
) -> dict:
    http_get = http_get or _default_http_get
    now_fn = now_fn or _utc_now
    sleep_fn = sleep_fn or time.sleep

    check_preflight_no_fit(health_url, http_get)
    now = now_fn()
    anchors = load_ledger(ledger_path)
    existing_manifests = scan_archive_manifests(archive_root)

    pending_result, used_energy_charts = _run_pending_capture(
        archive_root=archive_root,
        ledger_path=ledger_path,
        forecast_url=forecast_url,
        http_get=http_get,
        now=now,
        existing_manifests=existing_manifests,
        anchors=anchors,
        dry_run=dry_run,
    )

    revisions = _run_final_revisions(
        archive_root=archive_root,
        ledger_path=ledger_path,
        http_get=http_get,
        now=now,
        sleep_fn=sleep_fn,
        existing_manifests=existing_manifests,
        anchors=anchors,
        max_revisions=max_revisions,
        finality_delay_hours=finality_delay_hours,
        rate_limit_delay=rate_limit_delay,
        used_energy_charts=used_energy_charts,
        dry_run=dry_run,
    )

    finalize_last_estimated_prices(
        archive_root=archive_root,
        http_get=http_get,
        now=now,
        sleep_fn=sleep_fn,
        max_revisions=max_revisions,
        finality_delay_hours=finality_delay_hours,
        rate_limit_delay=rate_limit_delay,
        used_energy_charts=used_energy_charts or bool(revisions and not dry_run),
        dry_run=dry_run,
    )

    return {
        "status": "OK",
        "dry_run": dry_run,
        "ran_at": archive.iso(now),
        "pending_capture": pending_result,
        "revisions": revisions,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--health-url", default="http://127.0.0.1:8000/health")
    parser.add_argument("--forecast-url", default="http://127.0.0.1:8000/api/v1/forecast")
    parser.add_argument("--max-revisions", type=int, default=2)
    parser.add_argument("--finality-delay-hours", type=float, default=24.0)
    parser.add_argument("--rate-limit-delay", type=float, default=31.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = run_once(
            archive_root=args.archive,
            ledger_path=args.ledger,
            health_url=args.health_url,
            forecast_url=args.forecast_url,
            http_get=_default_http_get,
            now_fn=_utc_now,
            sleep_fn=time.sleep,
            max_revisions=args.max_revisions,
            finality_delay_hours=args.finality_delay_hours,
            rate_limit_delay=args.rate_limit_delay,
            dry_run=args.dry_run,
        )
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
        return 0
    except (NoFitGuardError, archive.ContractViolation, OSError, KeyError, TypeError, ValueError, json.JSONDecodeError, urllib.error.URLError) as error:
        errors = error.errors if isinstance(error, archive.ContractViolation) else [str(error)]
        print(archive.canonical_json({"status": "REJECTED", "errors": errors}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
