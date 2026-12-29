import hashlib
import json
import logging
import math
import os
import sqlite3
import time
import uuid
from dataclasses import asdict, is_dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import Event, Lock, Thread
from typing import cast
from zoneinfo import ZoneInfo

from .adapters import EnergyChartsLiveAdapter, FallbackMarketAdapter, OpenMeteoLiveAdapter, SmardLiveAdapter
from .calibration import CalibrationModel, guarded_recalibrate, model_from_dict
from .domain import CarbonPoint, ContractError, jsonable, utc
from .forecast import ForecastInput, WeeklyForecaster
from .fixtures import fixture_bundle
from .persistence import SQLiteRepository
from .load_price import LoadPriceModel, guarded_load_price_recalibrate, model_from_evidence
from .co2 import MixCO2Model, REQUIRED as MIX_REQUIRED, StorageScenario, guarded_mix_recalibrate, model_from_evidence as mix_from_evidence

logger = logging.getLogger(__name__)
SAFE_ERROR_DETAIL_KEYS = {"location", "endpoint", "fields", "series", "unit", "carriers"}

LIMITATIONS = [
    "CO2 is internally estimated from Energy-Charts generation mix and IPCC emission factors (derived proxy, not measured grid carbon intensity).",
    "A complete continuous 24-month live history is not proven by bounded boundary requests.",
]
SMARD_FALLBACK_LIMITATION = (
    "Market/grid data served via SMARD.de fallback (Bundesnetzagentur, CC BY 4.0) "
    "while Energy-Charts is unavailable."
)
SMARD_DELAYED_LIMITATION_PREFIX = "SMARD.de fallback omitted delayed series: "


def _smard_delayed_limitation(delayed_series: list[str] | tuple[str, ...]) -> str:
    return f"{SMARD_DELAYED_LIMITATION_PREFIX}{', '.join(delayed_series)}; wind/solar forecasts use Open-Meteo."


def default_market_factory(start, end):
    return FallbackMarketAdapter(EnergyChartsLiveAdapter(start, end), SmardLiveAdapter(start, end))

BERLIN = ZoneInfo("Europe/Berlin")
CALIBRATION_FAMILIES = ("renewable", "load_price", "co2")
TERMINAL_FAMILY_STATUSES = {"activated", "retained", "insufficient_data", "stale_input"}
_INITIAL_MODEL_SEED_PATH = Path(__file__).resolve().parent / "data" / "seed_active_models.json"


def _load_initial_model_seed() -> dict:
    if not _INITIAL_MODEL_SEED_PATH.is_file():
        return {}
    return json.loads(_INITIAL_MODEL_SEED_PATH.read_text(encoding="utf-8"))


def _parse_bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean (true/false)")


def _canonical(value):
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, datetime):
        return utc(value).isoformat()
    if isinstance(value, dict):
        return {str(key): _canonical(item) for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))}
    if isinstance(value, (list, tuple)):
        items = [_canonical(item) for item in value]
        return sorted(items, key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")))
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Non-finite calibration input")
    return value


def _snapshot(rows):
    ordered = sorted(list(rows), key=lambda row: utc(row["ts"]))
    canonical = json.dumps(_canonical(ordered), sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    cutoff = max((utc(row["ts"]) for row in ordered), default=None)
    return ordered, cutoff.isoformat() if cutoff else None, digest


def _combined_hash(renewable, learning):
    canonical = json.dumps(_canonical({"renewable": renewable, "learning": learning}), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _replace_versions(value, versions):
    if isinstance(value, str):
        return versions.get(value, value)
    if isinstance(value, dict):
        return {key: item if key == "previous_version" or (key == "selected_version" and value.get("status") == "retained") else _replace_versions(item, versions) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_versions(item, versions) for item in value]
    return value


class _GuardRepository:
    """Give one immutable run deterministic candidate IDs without touching guard formulas."""
    def __init__(self, delegate, input_hash):
        self.delegate, self.input_hash, self.versions = delegate, input_hash, {}

    def get_active_model(self):
        return self.delegate.get_active_model()

    def get_config(self, key):
        return self.delegate.get_config(key)

    def save_candidate_model(self, version, evidence):
        deterministic = f"{version}-{self.input_hash}"
        self.versions[version] = deterministic
        self.delegate.save_candidate_model(deterministic, _replace_versions(evidence, self.versions))

    def set_active_model(self, version, evidence):
        self.delegate.set_active_model(self.versions.get(version, version), _replace_versions(evidence, self.versions))

    def set_config(self, key, value):
        if key in {"active_load_price_model", "active_mix_model"}:
            value = json.dumps(_replace_versions(json.loads(value), self.versions), sort_keys=True)
        self.delegate.set_config(key, value)

    def rewrite_result(self, result: dict) -> dict:
        rewritten = cast(dict, _replace_versions(result, self.versions))
        if result.get("status") == "retained" and "version" in result:
            rewritten["version"] = result["version"]
        return rewritten


def _safe_failure(error):
    if isinstance(error, ContractError):
        return f"ContractError:{error.code}"
    if isinstance(error, sqlite3.Error):
        return getattr(error, "sqlite_errorname", type(error).__name__)
    return type(error).__name__


class RecalibrationOrchestrator:
    def __init__(self, repository, on_family_result=None, active_versions=None, wall_clock=None, max_input_age_hours=None, lease_seconds=None):
        self.repository = repository
        self.on_family_result = on_family_result or (lambda family, result: None)
        self.active_versions = active_versions or self._persisted_active_versions
        self.wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        self.max_input_age_hours = float(max_input_age_hours if max_input_age_hours is not None else os.getenv("SEF_CALIBRATION_MAX_INPUT_AGE_HOURS", "36"))
        self.lease_seconds = float(lease_seconds if lease_seconds is not None else os.getenv("SEF_CALIBRATION_LEASE_SECONDS", "300"))
        if self.max_input_age_hours <= 0 or self.lease_seconds <= 0:
            raise ValueError("Calibration freshness and lease durations must be positive")

    def run(self, scheduled_day, now, renewable_loader, learning_loader):
        scheduled_day = scheduled_day.isoformat() if isinstance(scheduled_day, date) else str(scheduled_day)
        lease = self.repository.acquire_calibration_lease(scheduled_day, uuid.uuid4().hex, self.wall_clock(), self.lease_seconds)
        if lease is None:
            existing = self.repository.get_recalibration_run(scheduled_day)
            return {"run_key": existing["run_key"] if existing else None, "status": "lease_busy", "outcome": "lease_busy", "families": existing["families"] if existing else {}, "idempotent": False}
        try:
            result = self._run_with_lease(lease, scheduled_day, now, renewable_loader, learning_loader)
        except BaseException as error:
            # BaseException is a crash rehearsal: leave the lease for expiry/fencing recovery.
            if isinstance(error, Exception):
                self.repository.release_calibration_lease(lease)
            raise
        self.repository.release_calibration_lease(lease)
        return result

    def _run_with_lease(self, lease, scheduled_day, now, renewable_loader, learning_loader):
        existing = self.repository.get_recalibration_run(scheduled_day)
        if existing and existing["status"] == "completed":
            self._apply_recorded(existing)
            return {**existing, "idempotent": True}

        renewable_rows, renewable_cutoff, renewable_hash = _snapshot(renewable_loader())
        learning_rows, learning_cutoff, learning_hash = _snapshot(learning_loader())
        rows_by_family = {"renewable": renewable_rows, "load_price": learning_rows, "co2": learning_rows}
        cutoff_by_family = {"renewable": renewable_cutoff, "load_price": learning_cutoff, "co2": learning_cutoff}
        hash_by_family = {"renewable": renewable_hash, "load_price": learning_hash, "co2": learning_hash}
        combined_hash = _combined_hash(renewable_rows, learning_rows)
        input_cutoff = max((value for value in (renewable_cutoff, learning_cutoff) if value), default=None, key=utc)

        if existing:
            frozen_cutoff = existing["input_cutoff"]
            if frozen_cutoff:
                renewable_rows = [row for row in renewable_rows if utc(row["ts"]) <= utc(frozen_cutoff)]
                learning_rows = [row for row in learning_rows if utc(row["ts"]) <= utc(frozen_cutoff)]
                rows_by_family = {"renewable": renewable_rows, "load_price": learning_rows, "co2": learning_rows}
                renewable_rows, renewable_cutoff, renewable_hash = _snapshot(renewable_rows)
                learning_rows, learning_cutoff, learning_hash = _snapshot(learning_rows)
                cutoff_by_family = {"renewable": renewable_cutoff, "load_price": learning_cutoff, "co2": learning_cutoff}
                hash_by_family = {"renewable": renewable_hash, "load_price": learning_hash, "co2": learning_hash}
                combined_hash = _combined_hash(renewable_rows, learning_rows)
            run = existing
            snapshot_changed = combined_hash != existing["input_hash"]
        else:
            run_key = f"{scheduled_day}:{combined_hash}"
            family_snapshots = {
                family: {
                    "input_cutoff": cutoff_by_family[family],
                    "input_hash": hash_by_family[family],
                    **self._previous_active(family),
                }
                for family in CALIBRATION_FAMILIES
            }
            run = self.repository.create_recalibration_run(run_key, scheduled_day, combined_hash, input_cutoff, family_snapshots, self.wall_clock(), lease)
            snapshot_changed = False

        run_timestamp = datetime.fromisoformat(f"{scheduled_day}T00:00:00+00:00")
        for family, guard in (("renewable", guarded_recalibrate), ("load_price", guarded_load_price_recalibrate), ("co2", guarded_mix_recalibrate)):
            current = self.repository.get_recalibration_run(scheduled_day)["families"][family]
            if current["status"] in TERMINAL_FAMILY_STATUSES:
                if current["result"]:
                    self._apply_family_result(scheduled_day, family, current["result"])
                continue
            self.repository.begin_recalibration_family_attempt(run["run_key"], family, lease, self.wall_clock())
            if snapshot_changed:
                self._fail_family(run["run_key"], family, "input_snapshot_changed", lease)
                continue
            rows = rows_by_family[family]
            try:
                result = self._input_retention_result(family, scheduled_day, rows, cutoff_by_family[family], now)
                if result is None:
                    proxy = _GuardRepository(self.repository, existing["input_hash"] if existing else combined_hash)
                    with self.repository.transaction(immediate=True):
                        self.repository.assert_calibration_lease(lease, self.wall_clock())
                        result = proxy.rewrite_result(guard(proxy, rows, run_timestamp))
                        if result.get("status") not in {"activated", "retained", "insufficient_data"}:
                            raise ValueError("Invalid calibration guard result")
                        self._validate_activation(family, result, rows)
                        self.repository.assert_calibration_lease(lease, self.wall_clock())
                        self.repository.record_recalibration_family_result(run["run_key"], family, result, result.get("candidate") if result["status"] == "retained" else result.get("version") if result["status"] == "activated" else None, result.get("version") or current["previous_active_version"], lease, self.wall_clock())
                else:
                    with self.repository.transaction(immediate=True):
                        self.repository.record_recalibration_family_result(run["run_key"], family, result, None, current["previous_active_version"], lease, self.wall_clock())
            except Exception as error:
                self._fail_family(run["run_key"], family, _safe_failure(error), lease)
            else:
                # The result is committed here; application errors must not rewrite its ledger outcome.
                self._apply_family_result(scheduled_day, family, result)

        completed = self.repository.finalize_recalibration_run(run["run_key"], lease, self.wall_clock())
        self._apply_recorded(completed)
        return {**completed, "idempotent": False}

    def _apply_family_result(self, scheduled_day, family, result):
        try:
            self.on_family_result(family, result)
        except Exception as error:
            logger.warning("Recalibration committed result application failed: scheduled_day=%s family=%s failure=%s", scheduled_day, family, _safe_failure(error))
            try:
                persisted = self.repository.get_recalibration_run(scheduled_day)["families"][family]["result"]
                if not persisted or persisted.get("status") not in TERMINAL_FAMILY_STATUSES:
                    raise ValueError("Committed recalibration evidence is unavailable")
                self.on_family_result(family, persisted)
            except Exception as recovery_error:
                logger.warning("Recalibration persisted result recovery failed: scheduled_day=%s family=%s failure=%s", scheduled_day, family, _safe_failure(recovery_error))

    def _notify_family_failure(self, family):
        try:
            self.on_family_result(family, {"status": "failed"})
        except Exception as error:
            logger.warning("Recalibration failure notification failed: family=%s failure=%s", family, _safe_failure(error))

    def _fail_family(self, run_key, family, safe_failure, lease):
        try:
            self.repository.record_recalibration_family_failure(run_key, family, safe_failure, lease, self.wall_clock())
        except ContractError as error:
            if error.code != "calibration_lease_lost":
                raise
        else:
            self._notify_family_failure(family)
        logger.warning("Recalibration family failed: run_key=%s family=%s failure=%s", run_key, family, safe_failure)

    def _input_retention_result(self, family, scheduled_day, rows, cutoff, now):
        usable_rows = [row for row in rows if all(name in row and row[name] is not None for name in MIX_REQUIRED)] if family == "co2" else rows
        if len(usable_rows) < 48:
            return {"status": "insufficient_data", "observations": len(usable_rows), "required": 48, **({"skipped": len(rows) - len(usable_rows)} if family == "co2" else {})}
        if family == "co2":
            cutoff = max(utc(row["ts"]) for row in usable_rows).isoformat()
        if cutoff is None:
            return {"status": "insufficient_data", "observations": 0, "required": 48}
        cutoff_time = utc(cutoff)
        if utc(now) - cutoff_time > timedelta(hours=self.max_input_age_hours):
            return {"status": "stale_input", "reason": "input_age_exceeded", "input_cutoff": cutoff}
        previous_cutoff = self.repository.latest_completed_family_cutoff(family, scheduled_day)
        if previous_cutoff and utc(previous_cutoff) >= cutoff_time:
            return {"status": "stale_input", "reason": "no_new_input", "input_cutoff": cutoff}
        return None

    def _previous_active(self, family):
        if family == "renewable":
            row = self.repository.get_active_model()
            return {"previous_active_version": row["version"] if row else CalibrationModel.default().version, "previous_active_evidence": row["evidence"] if row else None}
        key, default = ("active_load_price_model", LoadPriceModel().version) if family == "load_price" else ("active_mix_model", MixCO2Model().version)
        raw = self.repository.get_config(key)
        version = json.loads(raw)["model"]["version"] if raw else default
        return {"previous_active_version": version, "previous_active_evidence": raw}

    def _persisted_active_versions(self):
        return {family: self._previous_active(family)["previous_active_version"] for family in CALIBRATION_FAMILIES}

    def _apply_recorded(self, run):
        for family, evidence in run["families"].items():
            if evidence["result"]:
                self._apply_family_result(run["scheduled_day"], family, evidence["result"])

    @staticmethod
    def _validate_activation(family, result, rows):
        if result["status"] != "activated":
            return
        ordered = sorted(rows, key=lambda row: row["ts"])
        holdout = ordered[max(1, int(len(ordered) * 0.7)):] or ordered[-1:]
        if family == "renewable":
            model = model_from_dict(result["evidence"]["model"])
            if set(model.targets) != set(CalibrationModel.default().targets):
                raise ValueError("Renewable calibration targets are incomplete")
            for row in holdout:
                prediction = model.predict(row["weather"], utc(row["ts"]))
                if not all(math.isfinite(value) for value in prediction.values()):
                    raise ValueError("Non-finite renewable activation prediction")
        elif family == "load_price":
            model = model_from_evidence(result["evidence"])
            for row in holdout:
                renewable = sum(float(row.get(target, 0.0)) for target in ("wind_onshore", "wind_offshore", "solar"))
                if not math.isfinite(model.predict_load(row["ts"])) or not math.isfinite(model.predict_price(row["ts"], renewable, 0)["value"]):
                    raise ValueError("Non-finite load/price activation prediction")
        else:
            model = mix_from_evidence(result["evidence"])
            if not all(math.isfinite(model.intensity(row)["value"]) for row in holdout):
                raise ValueError("Non-finite CO2 activation prediction")

    def health(self, scheduler=None, now=None):
        current = utc(now or self.wall_clock())
        evidence = self.repository.recalibration_run_evidence()
        latest, last_success = evidence["latest"], evidence["last_success"]
        families = {}
        selected_targets = {}
        for name in CALIBRATION_FAMILIES:
            family = latest["families"].get(name, {}) if latest else {}
            result = family.get("result") or {}
            decisions = (result.get("evidence") or {}).get("target_decisions", {})
            selected_targets[name] = {target: decision.get("selected_version") for target, decision in decisions.items()}
            families[name] = {
                "status": family.get("status", "pending"),
                "attempts": family.get("attempts", 0),
                "safe_failure": family.get("safe_failure"),
                "input_cutoff": family.get("input_cutoff"),
                "input_hash_prefix": (family.get("input_hash") or "")[:12] or None,
                "started_at": family.get("started_at"),
                "completed_at": family.get("completed_at"),
                "candidate_version": family.get("candidate_version"),
                "selected_active_version": family.get("selected_active_version"),
                "previous_active_version": family.get("previous_active_version"),
            }
        success_age = (current - utc(last_success["completed_at"])).total_seconds() if last_success and last_success["completed_at"] else None
        stale = success_age is None or success_age > self.max_input_age_hours * 3600 or any(family["status"] == "stale_input" for family in families.values())
        scheduler_state = scheduler.state(current) if scheduler else {"enabled": False, "alive": False, "due": False, "latest_due_day": None, "consecutive_failures": 0}
        latest_day = scheduler_state.get("latest_due_day") or (latest["scheduled_day"] if latest else None)
        return {
            "scheduler": scheduler_state,
            "last_run_key": latest["run_key"] if latest else None,
            "last_attempt_at": latest["last_attempt_at"] if latest else None,
            "last_completed_at": latest["completed_at"] if latest else None,
            "outcome": latest["outcome"] if latest else None,
            "input_cutoff": latest["input_cutoff"] if latest else None,
            "input_hash_prefix": latest["input_hash"][:12] if latest and latest["input_hash"] else None,
            "active_versions": self.active_versions(),
            "selected_active_versions": {name: family["selected_active_version"] for name, family in families.items()},
            "selected_target_versions": selected_targets,
            "families": families,
            "last_successful_run_key": last_success["run_key"] if last_success else None,
            "last_success_age_seconds": success_age,
            "consecutive_failures": max(evidence["consecutive_failures"], scheduler_state.get("consecutive_failures", 0)),
            "stale": stale,
            "degraded": stale or evidence["consecutive_failures"] >= 3 or (latest is not None and latest["outcome"] != "succeeded"),
            "lease": self.repository.calibration_lease_health(latest_day, current) if latest_day else {"held": False, "fencing_generation": None, "expires_at": None},
        }


class CalibrationScheduler:
    def __init__(self, runtime, enabled=None, wall_clock=None, monotonic=None, on_bundle=None):
        self.runtime = runtime
        self.enabled = os.getenv("SEF_CALIBRATION_SCHEDULE_ENABLED", "false").lower() == "true" if enabled is None else bool(enabled)
        self.wall_clock = wall_clock or runtime.wall_clock
        self.monotonic = monotonic or time.monotonic
        self.on_bundle = on_bundle
        self.timezone = ZoneInfo(os.getenv("SEF_CALIBRATION_SCHEDULE_TIMEZONE", "Europe/Berlin"))
        self.local_time = os.getenv("SEF_CALIBRATION_SCHEDULE_TIME", "01:00")
        try:
            hour, minute = (int(value) for value in self.local_time.split(":"))
            if not 0 <= hour <= 23 or not 0 <= minute <= 59 or len(self.local_time) != 5:
                raise ValueError
        except ValueError as error:
            raise ValueError("SEF_CALIBRATION_SCHEDULE_TIME must be HH:MM") from error
        self.hour, self.minute = hour, minute
        self.poll_seconds = float(os.getenv("SEF_CALIBRATION_SCHEDULE_POLL_SECONDS", "60"))
        self.thread = None
        self.stop_event = Event()
        self._alive = False
        self.consecutive_failures = 0
        self.retry_after = float("-inf")
        self.last_failure = None

    def latest_due(self, now):
        local = utc(now).astimezone(self.timezone)
        due = local.replace(hour=self.hour, minute=self.minute, second=0, microsecond=0)
        if local < due:
            due -= timedelta(days=1)
        return due

    def next_due(self, now):
        local = utc(now).astimezone(self.timezone)
        due = local.replace(hour=self.hour, minute=self.minute, second=0, microsecond=0)
        return due if local < due else due + timedelta(days=1)

    def state(self, now):
        latest = self.latest_due(now)
        day = latest.date().isoformat()
        run = self.runtime.repository.get_recalibration_run(day)
        remaining = max(0.0, self.retry_after - self.monotonic())
        return {
            "enabled": self.enabled,
            "alive": self._alive or (self.thread is not None and self.thread.is_alive()),
            "due": self.enabled and (run is None or run["status"] != "completed"),
            "timezone": str(self.timezone),
            "local_time": self.local_time,
            "latest_due_day": day,
            "latest_due_at": latest.astimezone(timezone.utc).isoformat(),
            "next_due_at": self.next_due(now).astimezone(timezone.utc).isoformat(),
            "consecutive_failures": self.consecutive_failures,
            "backoff_seconds_remaining": remaining,
            "last_failure": self.last_failure,
        }

    def run_once(self):
        if not self.enabled or self.monotonic() < self.retry_after:
            return None
        try:
            now = utc(self.wall_clock())
            due_day = self.latest_due(now).date()
            previous = self.runtime.repository.get_config("calibration_scheduler_last_due_day")
            if previous and previous < due_day.isoformat():
                missed = date.fromisoformat(previous) + timedelta(days=1)
                while missed < due_day:
                    self.runtime.repository.mark_missed_recalibration_day(missed.isoformat(), now)
                    missed += timedelta(days=1)
            existing = self.runtime.repository.get_recalibration_run(due_day.isoformat())
            self.runtime.repository.set_config("calibration_scheduler_last_due_day", due_day.isoformat())
            forecast_completed = self.runtime.bundle is not None and self.runtime.repository.get_config("calibration_scheduler_last_forecast_day") == due_day.isoformat()
            if existing and existing["status"] == "completed" and forecast_completed:
                self.consecutive_failures = 0
                self.last_failure = None
                return {**existing, "idempotent": True}
            bundle = self.runtime.get(force=True, scheduled_day=due_day)
            if self.on_bundle:
                self.on_bundle(bundle)
            if bundle.get("refresh_status") == "stale_last_good":
                raise ContractError("refresh_stale_last_good", "Scheduled refresh retained the last good forecast")
            self.runtime.repository.set_config("calibration_scheduler_last_forecast_day", due_day.isoformat())
            self.consecutive_failures = 0
            self.last_failure = None
            return bundle
        except Exception as error:
            self.consecutive_failures += 1
            self.last_failure = _safe_failure(error)
            self.retry_after = self.monotonic() + min(300.0, 5.0 * (2 ** min(self.consecutive_failures - 1, 6)))
            logger.warning("Scheduled live refresh failed: scheduled_day=%s failure=%s consecutive_failures=%s", self.latest_due(self.wall_clock()).date(), self.last_failure, self.consecutive_failures)
            return None

    def start(self):
        if not self.enabled or self.thread is not None:
            return
        self.stop_event.clear()
        self.thread = Thread(target=self._loop, name="sef-calibration-scheduler", daemon=True)
        self.thread.start()

    def _loop(self):
        self._alive = True
        try:
            while not self.stop_event.is_set():
                self.run_once()
                self.stop_event.wait(self.poll_seconds)
        finally:
            self._alive = False

    def stop(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=5)
            if not self.thread.is_alive():
                self.thread = None


class LiveForecastRuntime:
    """On-demand hourly market refresh, four-hour weather refresh and 13:15 next-day prices."""
    def __init__(self, weather_factory=OpenMeteoLiveAdapter, market_factory=default_market_factory, clock=time.monotonic, repository=None, calibration_model=None, recalibration_examples=None, load_price_model=None, learning_examples=None, co2_model=None, storage_scenario=None, wall_clock=None, request_recalibration_enabled=None, failure_backoff_seconds=300.0):
        self.weather_factory, self.market_factory, self.clock = weather_factory, market_factory, clock
        self.wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        self.request_recalibration_enabled = (
            _parse_bool_env("SEF_REQUEST_RECALIBRATION_ENABLED", True)
            if request_recalibration_enabled is None
            else bool(request_recalibration_enabled)
        )
        self.repository = repository or SQLiteRepository(os.getenv("SEF_DATABASE_PATH", ":memory:"))
        active_calibration = self.repository.get_active_model() if calibration_model is None else None
        active_load_price = self.repository.get_config("active_load_price_model") if load_price_model is None else None
        active_mix = self.repository.get_config("active_mix_model") if co2_model is None else None
        seed = (
            _load_initial_model_seed()
            if (
                (calibration_model is None and active_calibration is None)
                or (load_price_model is None and active_load_price is None)
                or (co2_model is None and active_mix is None)
            )
            else {}
        )
        if calibration_model is not None:
            self.calibration_model = calibration_model
        elif active_calibration is not None:
            self.calibration_model = model_from_dict(json.loads(active_calibration["evidence"])["model"])
        elif "renewable" in seed:
            entry = seed["renewable"]
            self.repository.set_active_model(entry["version"], {"model": entry["model"]})
            self.calibration_model = model_from_dict(entry["model"])
        else:
            self.calibration_model = CalibrationModel.default()
        self.recalibration_examples = recalibration_examples or self.repository.calibration_examples
        self.learning_examples = learning_examples or self.repository.learning_examples
        if load_price_model is not None:
            self.load_price_model = load_price_model
        elif active_load_price is not None:
            self.load_price_model = model_from_evidence(json.loads(active_load_price))
        elif "load_price" in seed:
            entry = seed["load_price"]
            self.repository.set_config("active_load_price_model", json.dumps({"model": entry["model"]}, sort_keys=True))
            self.load_price_model = model_from_evidence({"model": entry["model"]})
        else:
            self.load_price_model = LoadPriceModel()
        if co2_model is not None:
            self.co2_model = co2_model
        elif active_mix is not None:
            self.co2_model = mix_from_evidence(json.loads(active_mix))
        elif "co2" in seed:
            entry = seed["co2"]
            self.repository.set_config("active_mix_model", json.dumps({"model": entry["model"]}, sort_keys=True))
            self.co2_model = mix_from_evidence({"model": entry["model"]})
        else:
            self.co2_model = MixCO2Model()
        self.storage_scenario = storage_scenario or StorageScenario()
        self.mix_guard_status = "pending"
        self.weather = None
        self.night_intervals = []
        self.weather_loaded = float("-inf")
        self.market_loaded = float("-inf")
        self.failure_backoff_seconds = float(failure_backoff_seconds)
        self.refresh_retry_after = float("-inf")
        self.last_refresh_failed = False
        self.market_provider_fallback = False
        self.market_delayed_series: list[str] = []
        self.bundle = self.repository.load_forecast()
        self.restored_after_restart = self.bundle is not None
        self.lock = Lock()
        self.recalibration = RecalibrationOrchestrator(
            self.repository,
            on_family_result=self._on_calibration_result,
            active_versions=lambda: {"renewable": self.calibration_model.version, "load_price": self.load_price_model.version, "co2": self.co2_model.version},
            wall_clock=self.wall_clock,
        )

    def _on_calibration_result(self, family, result):
        if family == "renewable" and result.get("status") == "activated":
            self.calibration_model = model_from_dict(result["evidence"]["model"])
        elif family == "load_price" and result.get("status") == "activated":
            self.load_price_model = model_from_evidence(result["evidence"])
        elif family == "co2":
            self.mix_guard_status = result.get("status", "failed")
            if result.get("status") == "activated":
                self.co2_model = mix_from_evidence(result["evidence"])

    def recalibration_health(self, scheduler=None):
        health = self.recalibration.health(scheduler)
        health["request_recalibration_enabled"] = self.request_recalibration_enabled
        return health

    def _stale_bundle(self, bundle, restored_after_restart):
        limitations = [*LIMITATIONS]
        prior_limitations = bundle.get("source_limitations") or ()
        if self.market_provider_fallback or SMARD_FALLBACK_LIMITATION in prior_limitations:
            limitations.append(SMARD_FALLBACK_LIMITATION)
        if self.market_delayed_series:
            limitations.append(_smard_delayed_limitation(self.market_delayed_series))
        else:
            for item in prior_limitations:
                if isinstance(item, str) and item.startswith(SMARD_DELAYED_LIMITATION_PREFIX):
                    limitations.append(item)
                    break
        limitations.append("Latest refresh failed; showing last good live weather/market forecast.")
        if restored_after_restart:
            limitations.append("persisted forecast restored after restart/provider failure")
        return {**bundle, "refresh_status": "stale_last_good", "source_limitations": limitations}

    def cached_bundle(self):
        """Return the last known bundle without blocking on self.lock or calling providers."""
        bundle = self.bundle
        if bundle is None:
            return None
        if self.last_refresh_failed:
            return self._stale_bundle(bundle, self.restored_after_restart)
        return bundle

    def get(self, force=False, scheduled_day=None):
        now = self.clock()
        cached = self.bundle
        if not force and cached is not None:
            if now - self.market_loaded < 3600:
                return cached
            if now < self.refresh_retry_after:
                return self._stale_bundle(cached, self.restored_after_restart)
            if not self.lock.acquire(blocking=False):
                return self._stale_bundle(cached, self.restored_after_restart) if self.last_refresh_failed else cached
        else:
            self.lock.acquire()
        try:
            now = self.clock()
            if not force and self.bundle is not None:
                if now - self.market_loaded < 3600:
                    return self.bundle
                if now < self.refresh_retry_after:
                    return self._stale_bundle(self.bundle, self.restored_after_restart)
            refresh_stage = "weather"
            try:
                if self.weather is None or now - self.weather_loaded >= 4 * 3600:
                    weather_adapter = self.weather_factory()
                    self.weather = weather_adapter.read()
                    self.night_intervals = getattr(weather_adapter, "night_intervals", [])
                    self.weather_loaded = now
                issued = utc(self.wall_clock()).replace(minute=0, second=0, microsecond=0)
                berlin = issued.astimezone(BERLIN)
                next_day = (berlin.hour, berlin.minute) >= (13, 15)
                refresh_stage = "market"
                market_adapter = self.market_factory(issued - timedelta(hours=24), issued + timedelta(hours=48))
                market = market_adapter.read(next_day=next_day)
                used_fallback = bool(getattr(market_adapter, "used_fallback", False))
                delayed_series = sorted(getattr(market_adapter, "delayed_series", ()) or ()) if used_fallback else []
                refresh_stage = "internal"
                run_id = issued.isoformat()
                self.repository.capture_weather(self.weather, run_id)
                self.repository.capture_market(market, run_id)
                if self.request_recalibration_enabled or scheduled_day is not None:
                    calibration_day = scheduled_day.isoformat() if isinstance(scheduled_day, date) else scheduled_day or berlin.date().isoformat()
                    self.recalibration.run(calibration_day, issued, self.recalibration_examples, self.learning_examples)
                carbon = [CarbonPoint(issued + timedelta(hours=index), 0, "derived-development-no-electricity-maps", "derived") for index in range(168)]
                bundle = WeeklyForecaster().generate(ForecastInput(issued, self.weather, market, carbon, model_version="live-weather-market-v1", renewable_model=self.calibration_model, price_model=self.load_price_model, co2_model=self.co2_model, storage_scenario=self.storage_scenario, night_intervals=getattr(self, "night_intervals", [])))
                limitations = list(LIMITATIONS)
                if used_fallback:
                    limitations.append(SMARD_FALLBACK_LIMITATION)
                    if delayed_series:
                        limitations.append(_smard_delayed_limitation(delayed_series))
                bundle.update(data_mode="live_weather_market_derived_co2", source_limitations=limitations, refresh_status="current", refresh_policy="weather_4h_market_hourly_carbon_hourly_next_day_13_15_Europe_Berlin", co2_guard_status=self.mix_guard_status)
                self.repository.replace_forecast(issued, cast(dict, jsonable(bundle)))
                self.bundle = bundle
                self.market_provider_fallback = used_fallback
                self.market_delayed_series = delayed_series
                self.restored_after_restart = False
                self.market_loaded = now
                self.refresh_retry_after = float("-inf")
                self.last_refresh_failed = False
                return bundle
            except Exception as error:
                detail_keys = sorted(key for key in getattr(error, "details", {}) if key in SAFE_ERROR_DETAIL_KEYS)
                sqlite_cause = error.__cause__ if isinstance(error.__cause__, sqlite3.Error) else None
                logger.warning(
                    "Live forecast refresh failed: refresh_stage=%s error_type=%s code=%s detail_keys=%s cause_type=%s sqlite_category=%s stale_last_good=%s",
                    refresh_stage,
                    type(error).__name__,
                    getattr(error, "code", None),
                    detail_keys,
                    type(sqlite_cause).__name__ if sqlite_cause is not None else None,
                    getattr(sqlite_cause, "sqlite_errorname", None) if sqlite_cause is not None else None,
                    self.bundle is not None,
                )
                if self.bundle is not None:
                    self.last_refresh_failed = True
                    self.refresh_retry_after = self.clock() + self.failure_backoff_seconds
                    return self._stale_bundle(self.bundle, self.restored_after_restart)
                if isinstance(error, ContractError):
                    raise
                raise ContractError("provider_unavailable", "Initial live refresh failed") from error
        finally:
            self.lock.release()


def configured_bundle():
    mode = "fixture"
    try:
        import os
        mode = os.getenv("SEF_DATA_MODE", "fixture")
        if mode == "fixture":
            return fixture_bundle()
        if mode == "live":
            return LiveForecastRuntime().get()
        raise ContractError("invalid_data_mode", "SEF_DATA_MODE must be fixture or live")
    except ContractError:
        if mode == "live":
            return None
        raise
