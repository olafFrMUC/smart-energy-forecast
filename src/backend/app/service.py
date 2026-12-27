import json
import logging
import math
import os
import time
from contextlib import asynccontextmanager
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .domain import ContractError, jsonable, utc
from .fixtures import fixture_bundle
from .runtime import CalibrationScheduler, LiveForecastRuntime


@dataclass
class AccessControl:
    keys: dict[str, str]
    revoked: set[str] = field(default_factory=set)
    enabled: bool = True
    limit: int = 60
    calls: dict[str, deque] = field(default_factory=lambda: defaultdict(deque))

    @classmethod
    def from_environment(cls):
        pairs = [pair.split(":", 1) for pair in os.getenv("SEF_API_KEYS", "local:development-only-key").split(",") if ":" in pair]
        return cls(dict(pairs), set(filter(None, os.getenv("SEF_REVOKED_KEY_IDS", "").split(","))), os.getenv("SEF_EXTERNAL_ACCESS_ENABLED", "true").lower() == "true", int(os.getenv("SEF_API_RATE_LIMIT", "60")))

    def check(self, key: str | None):
        revoked_secrets = {self.keys[item] for item in self.revoked if item in self.keys}
        if not key or key not in self.keys.values() or key in revoked_secrets:
            return 401, "invalid_api_key"
        if not self.enabled:
            return 403, "external_access_disabled"
        key_id = next(name for name, value in self.keys.items() if value == key)
        now = time.monotonic()
        calls = self.calls[key_id]
        while calls and now - calls[0] >= 60:
            calls.popleft()
        if len(calls) >= self.limit:
            return 429, "abuse_limit"
        calls.append(now)
        return None


def _disabled_recalibration_health(bundle, request_recalibration_enabled=False):
    return {
        "request_recalibration_enabled": bool(request_recalibration_enabled),
        "scheduler": {"enabled": False, "alive": False, "due": False, "timezone": "Europe/Berlin", "local_time": "01:00", "latest_due_day": None, "latest_due_at": None, "next_due_at": None, "consecutive_failures": 0, "backoff_seconds_remaining": 0.0, "last_failure": None},
        "last_run_key": None, "last_attempt_at": None, "last_completed_at": None,
        "outcome": None, "input_cutoff": None, "input_hash_prefix": None,
        "active_versions": {"renewable": bundle.get("calibration_version") if bundle else None, "load_price": bundle.get("load_price_version") if bundle else None, "co2": bundle.get("co2_model_version") if bundle else None},
        "selected_active_versions": {}, "selected_target_versions": {}, "families": {},
        "last_successful_run_key": None, "last_success_age_seconds": None,
        "consecutive_failures": 0, "stale": False, "degraded": False,
        "lease": {"held": False, "fencing_generation": None, "expires_at": None},
    }


def create_app(bundle=None, access: AccessControl | None = None, with_ui: bool = False) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        if app.state.scheduler is not None:
            app.state.scheduler.start()
        try:
            yield
        finally:
            if app.state.scheduler is not None:
                app.state.scheduler.stop()

    app = FastAPI(title="Smart Energy Forecast", version="1.0.0", docs_url="/openapi", openapi_url="/openapi.json", lifespan=lifespan)
    app.state.runtime = None
    app.state.scheduler = None
    if bundle is None and os.getenv("SEF_DATA_MODE", "fixture") == "live":
        app.state.runtime = LiveForecastRuntime()
        if hasattr(app.state.runtime, "recalibration_health"):
            app.state.scheduler = CalibrationScheduler(app.state.runtime, on_bundle=lambda value: setattr(app.state, "bundle", value))
        if app.state.scheduler is None or not app.state.scheduler.enabled or not getattr(app.state.runtime, "request_recalibration_enabled", True):
            try:
                bundle = app.state.runtime.get()
            except ContractError:
                logging.exception("Initial live forecast startup failed")
        elif bundle is None:
            bundle = app.state.runtime.bundle
    app.state.bundle = fixture_bundle() if bundle is None and app.state.runtime is None else bundle
    app.state.access = access or AccessControl.from_environment()
    app.state.with_ui = with_ui

    def current_bundle():
        if app.state.runtime is not None and (app.state.scheduler is None or not app.state.scheduler.enabled or not getattr(app.state.runtime, "request_recalibration_enabled", True)):
            try:
                app.state.bundle = app.state.runtime.get()
            except ContractError:
                app.state.bundle = None
        return app.state.bundle

    @app.get("/health", tags=["runtime"])
    def health():
        if app.state.runtime is not None and hasattr(app.state.runtime, "cached_bundle"):
            bundle = app.state.runtime.cached_bundle()
            if bundle is None:
                bundle = app.state.bundle
        else:
            bundle = app.state.bundle
        recalibration = app.state.runtime.recalibration_health(app.state.scheduler) if app.state.runtime is not None and hasattr(app.state.runtime, "recalibration_health") else _disabled_recalibration_health(bundle, request_recalibration_enabled=getattr(app.state.runtime, "request_recalibration_enabled", False) if app.state.runtime is not None else False)
        return {"status": "ready" if bundle is not None else "failed", "profile": os.getenv("SEF_PROFILE", "local"), "data_mode": bundle["data_mode"] if bundle is not None else "live_unavailable", "source_limitations": bundle.get("source_limitations", []) if bundle is not None else ["Initial live provider refresh failed."], "calibration_version": bundle.get("calibration_version") if bundle is not None else None, "calibration_status": bundle.get("calibration_status") if bundle is not None else None, "load_price_version": bundle.get("load_price_version") if bundle is not None else None, "load_price_status": bundle.get("load_price_status") if bundle is not None else None, "co2_model_version": bundle.get("co2_model_version") if bundle is not None else None, "co2_model_status": bundle.get("co2_model_status") if bundle is not None else None, "storage_scenario": bundle.get("storage_scenario") if bundle is not None else None, "co2_guard_status": bundle.get("co2_guard_status") if bundle is not None else None, "recalibration": recalibration}

    @app.get("/api/v1/forecast", tags=["forecast"])
    def forecast(issued_at: str | None = None, ts: str | None = None):
        bundle = current_bundle()
        if bundle is None:
            return error(503, "forecast_unavailable", "No complete forecast is available")
        if issued_at is not None and utc(issued_at) != utc(bundle["issued_at"]):
            return error(404, "forecast_not_found", "Requested forecast issue was not found")
        payload = jsonable(bundle)
        if ts is not None:
            selected = utc(ts)
            matches = [point for point in payload["exchange_ct_kwh"] if utc(point["ts"]) == selected]
            if not matches:
                return error(422, "invalid_interval", "Timestamp is not an exact forecast interval")
            payload["selected_interval"] = {name: next(point for point in values if utc(point["ts"]) == selected) for name, values in payload.items() if name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh", "wind_mw", "solar_mw", "biomass_mw", "hydro_mw", "load_mw", "residual_load_mw")}
        return payload

    @app.get("/api/v1/external/forecast", tags=["external"])
    def external(request: Request):
        denied = app.state.access.check(request.headers.get("x-api-key"))
        if denied:
            return error(denied[0], denied[1], "External forecast request denied")
        if current_bundle() is None:
            return error(503, "forecast_unavailable", "No complete forecast is available")
        payload = jsonable(current_bundle())
        return {key: payload[key] for key in ("issued_at", "interval_seconds", "horizon_hours", "exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh", "model_version", "data_mode")}

    @app.get("/api/v1/prospective-archive/summary", tags=["archive"])
    def prospective_archive_summary():
        return _read_prospective_archive_summary()

    if with_ui:
        from fastapi.staticfiles import StaticFiles
        app.mount("/", StaticFiles(directory=os.getenv("SEF_STATIC_DIR", "static"), html=True), name="ui")
    return app


def _finite_float(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _read_prospective_archive_summary() -> dict:
    empty_metrics = {"count": 0, "mae_mw": None, "bias_mw": None}
    target_pairs = (
        ("solar_mw", "solar_mw"),
        ("wind_mw", "wind_mw"),
        ("biomass_mw", "biomass_mw"),
        ("hydro_mw", "hydro_mw"),
        ("load_mw", "load_mw"),
        ("residual_load_mw", "residual_load_mw"),
        ("exchange_ct_kwh", "exchange_ct_kwh"),
        ("co2_g_kwh", "co2_proxy_g_kwh"),
    )
    empty_target_metrics = {
        key: {"count": 0, "mae": None, "bias": None}
        for key, _ in target_pairs
    }
    empty_target_series = {key: [] for key, _ in target_pairs}
    raw_dir = os.getenv("SEF_PROSPECTIVE_ARCHIVE_DIR", "").strip()
    if not raw_dir:
        return {"available": False, "total_captures": 0, "pending_count": 0, "final_count": 0, "period_start": None, "period_end": None, "exchange_price_mode": "sidecar_fallback", "final_metrics": empty_metrics, "target_metrics": empty_target_metrics, "target_series": empty_target_series, "captures": []}
    archive_dir = Path(raw_dir)
    if not archive_dir.is_dir():
        return {"available": False, "total_captures": 0, "pending_count": 0, "final_count": 0, "period_start": None, "period_end": None, "exchange_price_mode": "sidecar_fallback", "final_metrics": empty_metrics, "target_metrics": empty_target_metrics, "target_series": empty_target_series, "captures": []}

    captures_dir = archive_dir / "v1" / "captures"
    if not captures_dir.is_dir():
        return {"available": True, "total_captures": 0, "pending_count": 0, "final_count": 0, "period_start": None, "period_end": None, "exchange_price_mode": "sidecar_fallback", "final_metrics": empty_metrics, "target_metrics": empty_target_metrics, "target_series": empty_target_series, "captures": []}

    sidecar_dir = archive_dir / "v1" / "multi_target"
    captures = []
    pending_count = 0
    final_count = 0
    final_errors = []
    final_abs_errors = []
    final_delivery_starts: list[str] = []
    target_errors: dict[str, list[float]] = {key: [] for key, _ in target_pairs}
    raw_target_series: dict[str, list[tuple[tuple[str, str, str], dict]]] = {key: [] for key, _ in target_pairs}

    for path in sorted(captures_dir.glob("cap-*.json")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            envelope = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(envelope, dict):
            continue
        manifest = envelope.get("manifest")
        if not isinstance(manifest, dict):
            continue
        baseline = manifest.get("baseline") if isinstance(manifest.get("baseline"), dict) else {}
        label = manifest.get("label") if isinstance(manifest.get("label"), dict) else {}
        experiment = manifest.get("experiment") if isinstance(manifest.get("experiment"), dict) else {}

        capture_id = str(manifest.get("capture_id") or path.stem)
        finality_status = str(label.get("finality_status") or "UNKNOWN")
        baseline_solar_mw = _finite_float(baseline.get("value_mw"))
        observed_solar_mw = _finite_float(label.get("value_mw")) if finality_status == "FINAL" else None

        error_mw = None
        abs_error_mw = None
        if finality_status == "FINAL" and baseline_solar_mw is not None and observed_solar_mw is not None:
            error_mw = baseline_solar_mw - observed_solar_mw
            abs_error_mw = abs(error_mw)
            final_errors.append(error_mw)
            final_abs_errors.append(abs_error_mw)

        sidecar_data = None
        if sidecar_dir.is_dir():
            sidecar_path = sidecar_dir / f"{capture_id}.json"
            if sidecar_path.is_file() and not sidecar_path.is_symlink():
                try:
                    raw_sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
                    if isinstance(raw_sidecar, dict):
                        sidecar_data = raw_sidecar
                except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                    sidecar_data = None

        delivery_start = manifest.get("delivery_start")
        issue_time = manifest.get("issue_time")
        sort_key = (str(delivery_start or ""), str(issue_time or ""), str(capture_id or ""))

        pred_map = sidecar_data.get("predicted") if isinstance(sidecar_data, dict) and isinstance(sidecar_data.get("predicted"), dict) else {}
        obs_map = sidecar_data.get("observed") if isinstance(sidecar_data, dict) and isinstance(sidecar_data.get("observed"), dict) else {}
        for pred_key, obs_key in target_pairs:
            pred_val = _finite_float(pred_map.get(pred_key))
            obs_val = _finite_float(obs_map.get(obs_key)) if finality_status == "FINAL" else None
            if pred_key == "solar_mw":
                if pred_val is None:
                    pred_val = baseline_solar_mw
                if obs_val is None and finality_status == "FINAL":
                    obs_val = observed_solar_mw
            if finality_status == "FINAL" and pred_val is not None and obs_val is not None:
                target_errors[pred_key].append(pred_val - obs_val)
            raw_target_series[pred_key].append((
                sort_key,
                {
                    "ts": delivery_start,
                    "predicted": pred_val,
                    "observed": obs_val if finality_status == "FINAL" else None,
                    "finality_status": finality_status,
                },
            ))

        if finality_status == "PENDING":
            pending_count += 1
        elif finality_status == "FINAL":
            final_count += 1
            if isinstance(delivery_start, str) and delivery_start:
                final_delivery_starts.append(delivery_start)

        captures.append({
            "capture_id": capture_id,
            "schema_version": manifest.get("schema_version"),
            "target": manifest.get("target"),
            "issue_time": manifest.get("issue_time"),
            "delivery_start": manifest.get("delivery_start"),
            "delivery_end": manifest.get("delivery_end"),
            "collected_at": manifest.get("collected_at"),
            "finality_status": finality_status,
            "readiness_status": experiment.get("status"),
            "baseline_solar_mw": baseline_solar_mw,
            "observed_solar_mw": observed_solar_mw,
            "error_mw": error_mw,
            "abs_error_mw": abs_error_mw,
        })

    captures.sort(key=lambda item: (str(item.get("delivery_start") or ""), str(item.get("issue_time") or ""), str(item.get("capture_id") or "")), reverse=True)
    count = len(final_errors)
    final_metrics = {
        "count": count,
        "mae_mw": (sum(final_abs_errors) / count) if count else None,
        "bias_mw": (sum(final_errors) / count) if count else None,
    }
    target_metrics = {}
    for pred_key, _ in target_pairs:
        errs = target_errors[pred_key]
        t_count = len(errs)
        target_metrics[pred_key] = {
            "count": t_count,
            "mae": (sum(abs(e) for e in errs) / t_count) if t_count else None,
            "bias": (sum(errs) / t_count) if t_count else None,
        }
    target_series = {
        pred_key: [point for _, point in sorted(raw_target_series[pred_key], key=lambda entry: entry[0])]
        for pred_key, _ in target_pairs
    }
    exchange_price_mode = "sidecar_fallback"
    last_est_path = archive_dir / "v1" / "last_estimated_prices.json"
    if last_est_path.is_file() and not last_est_path.is_symlink():
        try:
            raw_last_est = json.loads(last_est_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            raw_last_est = None
        entries = raw_last_est.get("entries") if isinstance(raw_last_est, dict) else None
        if isinstance(entries, dict):
            est_points: list[dict] = []
            est_errors: list[float] = []
            for item in entries.values():
                if not isinstance(item, dict):
                    continue
                ts_val = item.get("ts")
                pred_val = _finite_float(item.get("predicted_ct_kwh"))
                if not isinstance(ts_val, str) or not ts_val or pred_val is None:
                    continue
                fin_status = str(item.get("finality_status") or "PENDING")
                obs_val = _finite_float(item.get("observed_ct_kwh")) if fin_status == "FINAL" else None
                if fin_status == "FINAL" and obs_val is not None:
                    est_errors.append(pred_val - obs_val)
                est_points.append({
                    "ts": ts_val,
                    "predicted": pred_val,
                    "observed": obs_val,
                    "finality_status": fin_status,
                })
            if est_points:
                est_points.sort(key=lambda p: p["ts"])
                target_series["exchange_ct_kwh"] = est_points
                est_count = len(est_errors)
                target_metrics["exchange_ct_kwh"] = {
                    "count": est_count,
                    "mae": (sum(abs(e) for e in est_errors) / est_count) if est_count else None,
                    "bias": (sum(est_errors) / est_count) if est_count else None,
                }
                exchange_price_mode = "last_estimated"
    period_start = min(final_delivery_starts) if final_delivery_starts else None
    period_end = max(final_delivery_starts) if final_delivery_starts else None
    return {
        "available": True,
        "total_captures": len(captures),
        "pending_count": pending_count,
        "final_count": final_count,
        "period_start": period_start,
        "period_end": period_end,
        "exchange_price_mode": exchange_price_mode,
        "final_metrics": final_metrics,
        "target_metrics": target_metrics,
        "target_series": target_series,
        "captures": captures,
    }


def error(status: int, code: str, message: str):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": {}}})


app = create_app()
