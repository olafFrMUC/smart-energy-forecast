import json
import logging
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta, timezone

import pytest

from app.adapters import MarketFixtureAdapter, WeatherFixtureAdapter
from app.calibration import REGION_COORDINATES
from app.domain import ContractError, utc
from app.fixtures import BASE, market_rows, weather_payload
from app.persistence import SQLiteRepository


NOW = datetime(2026, 1, 3, 0, 0, tzinfo=timezone.utc)
DAY = date(2026, 1, 3)


def learning_rows(count=60, end=NOW):
    rows = []
    for index in range(count):
        ts = end - timedelta(hours=count - 1 - index)
        rows.append({
            "ts": ts.isoformat(),
            "load": 50000.0 + index,
            "day_ahead_price": 80.0 + index % 12,
            "wind_onshore": 1000.0,
            "wind_offshore": 500.0,
            "solar": 300.0,
            "biomass": 400.0,
            "hydro": 300.0,
            "nuclear": 0.0,
            "gas": 200.0,
            "coal": 100.0,
            "lignite": 50.0,
            "import": 20.0,
            "export": 10.0,
        })
    return rows


def renewable_rows(count=60, end=NOW):
    return [{"ts": row["ts"], "wind_onshore": row["wind_onshore"], "wind_offshore": row["wind_offshore"], "solar": row["solar"]} for row in learning_rows(count, end)]


def install_guards(monkeypatch, calls, failures=None, delay=0, previous_is_candidate=False):
    failures = dict(failures or {})

    def guard(family):
        def run(repository, rows, now, minimum=48):
            calls.append(family)
            if delay and family == "renewable":
                time.sleep(delay)
            if failures.get(family, 0) and calls.count(family) <= failures[family]:
                raise RuntimeError("sensitive test failure")
            version = family + "-" + now.strftime("%Y%m%dT%H%M%SZ")
            selected = version if previous_is_candidate else "previous-" + family
            evidence = {"candidate_version": version, "previous_version": selected, "target_decisions": {"target": {"status": "retained", "selected_version": selected}}, "rows": len(rows)}
            repository.save_candidate_model(version, evidence)
            return {"status": "retained", "version": selected, "candidate": version, "evidence": evidence}
        return run

    monkeypatch.setattr("app.runtime.guarded_recalibrate", guard("renewable"))
    monkeypatch.setattr("app.runtime.guarded_load_price_recalibrate", guard("load_price"))
    monkeypatch.setattr("app.runtime.guarded_mix_recalibrate", guard("co2"))


def orchestrator(repository, monkeypatch=None, wall=None):
    from app.runtime import RecalibrationOrchestrator
    return RecalibrationOrchestrator(repository, wall_clock=lambda: wall[0] if wall is not None else NOW, lease_seconds=10)


def run_calibration(instance, rows=None, renewable=None):
    learning = learning_rows() if rows is None else rows
    renewable = renewable_rows() if renewable is None else renewable
    return instance.run(DAY, NOW, lambda: list(renewable), lambda: list(learning))


def candidate_count(repository):
    return repository.connection.execute("SELECT COUNT(*) FROM candidate_models").fetchone()[0]


def test_bkl036_same_day_restart_uses_persistent_hash_and_never_refits(monkeypatch, tmp_path):
    calls = []
    install_guards(monkeypatch, calls, previous_is_candidate=True)
    repository = SQLiteRepository(str(tmp_path / "runtime.db"))

    first = run_calibration(orchestrator(repository))
    assert first["status"] == "completed"
    assert first["run_key"].startswith("2026-01-03:")
    assert len(first["run_key"].split(":", 1)[1]) == 64
    assert calls == ["renewable", "load_price", "co2"]
    assert candidate_count(repository) == 3
    for family in first["families"].values():
        base_version = family["candidate_version"].removesuffix("-" + first["input_hash"])
        assert family["selected_active_version"] == base_version
        assert family["result"]["evidence"]["previous_version"] == base_version
        assert family["result"]["evidence"]["target_decisions"]["target"]["selected_version"] == base_version

    restarted = orchestrator(SQLiteRepository(str(tmp_path / "runtime.db")))
    second = restarted.run(DAY, NOW, lambda: pytest.fail("successful day reloaded renewable input"), lambda: pytest.fail("successful day reloaded learning input"))
    assert second["run_key"] == first["run_key"]
    assert second["idempotent"] is True
    assert calls == ["renewable", "load_price", "co2"]
    assert candidate_count(repository) == 3


def test_bkl036_failure_after_renewable_retries_only_incomplete_family_under_same_key(monkeypatch):
    calls = []
    install_guards(monkeypatch, calls, failures={"load_price": 1})
    repository = SQLiteRepository()
    instance = orchestrator(repository)

    first = run_calibration(instance)
    assert first["outcome"] == "partial"
    assert first["families"]["renewable"]["status"] == "retained"
    assert first["families"]["load_price"]["status"] == "failed"
    assert first["families"]["load_price"]["safe_failure"] == "RuntimeError"
    assert first["families"]["co2"]["status"] == "retained"

    second = run_calibration(instance)
    assert second["run_key"] == first["run_key"]
    assert second["status"] == "completed"
    assert second["families"]["renewable"]["attempts"] == 1
    assert second["families"]["load_price"]["attempts"] == 2
    assert second["families"]["co2"]["attempts"] == 1
    assert calls == ["renewable", "load_price", "co2", "load_price"]


def test_bkl036_two_runtimes_have_only_one_fitting_writer(monkeypatch, tmp_path):
    calls = []
    install_guards(monkeypatch, calls, delay=0.1)
    path = str(tmp_path / "shared.db")
    SQLiteRepository(path).close()
    instances = [orchestrator(SQLiteRepository(path)), orchestrator(SQLiteRepository(path))]
    barrier = threading.Barrier(3)
    results = []

    def compete(instance):
        barrier.wait()
        results.append(run_calibration(instance))

    threads = [threading.Thread(target=compete, args=(instance,)) for instance in instances]
    for thread in threads:
        thread.start()
    barrier.wait()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)
    assert len(results) == 2
    assert calls == ["renewable", "load_price", "co2"]
    assert sum(result.get("status") == "completed" and not result.get("idempotent") for result in results) == 1
    successful = next(result for result in results if result.get("status") == "completed" and not result.get("idempotent"))
    assert {result["run_key"] for result in results if result["run_key"] is not None} == {successful["run_key"]}


@pytest.mark.parametrize("gap_kind", ["insufficient_data", "stale_input"])
def test_bkl036_01_gap_day_does_not_make_evaluated_rows_new(monkeypatch, gap_kind):
    from app.runtime import RecalibrationOrchestrator

    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    repository.set_active_model("previous-renewable", {"evidence": "preserved"})
    repository.set_config("active_load_price_model", json.dumps({"model": {"version": "previous-load_price"}}))
    repository.set_config("active_mix_model", json.dumps({"model": {"version": "previous-co2"}}))
    instance = orchestrator(repository)
    first = run_calibration(instance)
    assert first["outcome"] == "succeeded"
    assert candidate_count(repository) == 3
    assert calls == ["renewable", "load_price", "co2"]

    if gap_kind == "insufficient_data":
        gap = instance.run(DAY + timedelta(days=1), NOW + timedelta(days=1), list, list)
        assert {family["status"] for family in gap["families"].values()} == {"insufficient_data"}
    else:
        old_renewable = renewable_rows(end=NOW - timedelta(hours=72))
        old_learning = learning_rows(end=NOW - timedelta(hours=72))
        gap = instance.run(DAY + timedelta(days=1), NOW + timedelta(days=1), lambda: old_renewable, lambda: old_learning)
        assert {family["status"] for family in gap["families"].values()} == {"stale_input"}
        assert {family["result"]["reason"] for family in gap["families"].values()} == {"input_age_exceeded"}
    assert gap["outcome"] == "degraded"
    assert candidate_count(repository) == 3
    active_before = (repository.get_active_model(), repository.get_config("active_load_price_model"), repository.get_config("active_mix_model"))

    later = NOW + timedelta(days=2)
    recovered = RecalibrationOrchestrator(repository, wall_clock=lambda: later, max_input_age_hours=100)
    third = recovered.run(DAY + timedelta(days=2), later, lambda: renewable_rows(), learning_rows)
    assert {family["status"] for family in third["families"].values()} == {"stale_input"}
    assert {family["result"]["reason"] for family in third["families"].values()} == {"no_new_input"}
    assert calls == ["renewable", "load_price", "co2"]
    assert candidate_count(repository) == 3
    assert (repository.get_active_model(), repository.get_config("active_load_price_model"), repository.get_config("active_mix_model")) == active_before


def test_bkl036_expired_owner_is_fenced_and_cannot_write():
    repository = SQLiteRepository()
    first = repository.acquire_calibration_lease("2026-01-03", "first-owner", NOW, 10)
    assert first is not None
    assert repository.acquire_calibration_lease("2026-01-03", "competitor", NOW, 10) is None
    second = repository.acquire_calibration_lease("2026-01-03", "second-owner", NOW + timedelta(seconds=11), 10)
    assert second.fencing_generation == first.fencing_generation + 1
    with pytest.raises(ContractError) as error:
        repository.assert_calibration_lease(first, NOW + timedelta(seconds=11))
    assert error.value.code == "calibration_lease_lost"


def test_bkl036_crash_rolls_back_candidate_and_active_then_reconciles(monkeypatch):
    class HardCrash(BaseException):
        pass

    wall = [NOW]
    repository = SQLiteRepository()
    calls = []

    def crashing_guard(repository, rows, now, minimum=48):
        calls.append("renewable")
        repository.save_candidate_model("crash-candidate", {"secret": "not persisted"})
        repository.set_active_model("crash-active", {"invalid": "must roll back"})
        raise HardCrash()

    monkeypatch.setattr("app.runtime.guarded_recalibrate", crashing_guard)
    monkeypatch.setattr("app.runtime.guarded_load_price_recalibrate", lambda *args, **kwargs: pytest.fail("unreached"))
    monkeypatch.setattr("app.runtime.guarded_mix_recalibrate", lambda *args, **kwargs: pytest.fail("unreached"))
    with pytest.raises(HardCrash):
        run_calibration(orchestrator(repository, wall=wall))
    assert candidate_count(repository) == 0
    assert repository.get_active_model() is None
    crashed = repository.get_recalibration_run(DAY.isoformat())
    assert crashed["families"]["renewable"]["attempts"] == 1
    assert crashed["families"]["renewable"]["status"] == "running"

    install_guards(monkeypatch, calls)
    wall[0] = NOW + timedelta(seconds=11)
    recovered = run_calibration(orchestrator(repository, wall=wall))
    assert recovered["status"] == "completed"
    assert recovered["families"]["renewable"]["attempts"] == 2
    assert repository.get_active_model() is None
    assert candidate_count(repository) == 3


def test_bkl036_stale_insufficient_and_unchanged_input_never_call_guards(monkeypatch):
    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    instance = orchestrator(repository)

    stale = run_calibration(instance, rows=learning_rows(end=NOW - timedelta(hours=72)), renewable=renewable_rows(end=NOW - timedelta(hours=72)))
    assert stale["outcome"] == "degraded"
    assert {family["status"] for family in stale["families"].values()} == {"stale_input"}
    assert calls == []

    insufficient = instance.run(DAY + timedelta(days=1), NOW + timedelta(days=1), list, list)
    assert {family["status"] for family in insufficient["families"].values()} == {"insufficient_data"}
    assert calls == []

    fresh = instance.run(DAY + timedelta(days=2), NOW + timedelta(days=2), lambda: renewable_rows(end=NOW + timedelta(days=2)), lambda: learning_rows(end=NOW + timedelta(days=2)))
    assert fresh["status"] == "completed"
    assert len(calls) == 3
    unchanged = instance.run(DAY + timedelta(days=3), NOW + timedelta(days=3), lambda: renewable_rows(end=NOW + timedelta(days=2)), lambda: learning_rows(end=NOW + timedelta(days=2)))
    assert {family["status"] for family in unchanged["families"].values()} == {"stale_input"}
    assert len(calls) == 3


class Weather:
    calls = 0

    def read(self):
        type(self).calls += 1
        return WeatherFixtureAdapter(weather_payload(locations=REGION_COORDINATES), locations=REGION_COORDINATES).read()


class Market:
    calls = 0
    failures = 0

    def __init__(self, start, end):
        pass

    def read(self, next_day=False):
        type(self).calls += 1
        if type(self).calls <= type(self).failures:
            raise ContractError("provider_unavailable", "secret test outage")
        return MarketFixtureAdapter(market_rows(192)).read()


def scheduled_runtime(repository, monkeypatch, monotonic):
    from app.runtime import LiveForecastRuntime
    Weather.calls = Market.calls = 0
    Market.failures = 0
    return LiveForecastRuntime(
        Weather,
        Market,
        clock=lambda: monotonic[0],
        wall_clock=lambda: NOW,
        repository=repository,
        recalibration_examples=lambda: renewable_rows(),
        learning_examples=learning_rows,
    )


def test_bkl036_fake_clock_due_run_needs_no_request_and_catches_up_only_latest(monkeypatch):
    from app.runtime import CalibrationScheduler
    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    repository.set_config("calibration_scheduler_last_due_day", "2026-01-01")
    monotonic = [0.0]
    runtime = scheduled_runtime(repository, monkeypatch, monotonic)
    scheduler = CalibrationScheduler(runtime, enabled=True, wall_clock=lambda: NOW, monotonic=lambda: monotonic[0])

    scheduler.run_once()
    assert calls == ["renewable", "load_price", "co2"]
    assert runtime.bundle["issued_at"] == NOW
    assert repository.get_recalibration_run("2026-01-02")["outcome"] == "missed"
    assert repository.get_recalibration_run("2026-01-01") is None
    market_calls = Market.calls
    scheduler.run_once()
    assert calls == ["renewable", "load_price", "co2"]
    assert Market.calls == market_calls

    restarted = CalibrationScheduler(scheduled_runtime(repository, monkeypatch, monotonic), enabled=True, wall_clock=lambda: NOW, monotonic=lambda: monotonic[0])
    restarted.run_once()
    assert calls == ["renewable", "load_price", "co2"]

    repository.set_config("calibration_scheduler_last_forecast_day", "")
    crash_recovery = CalibrationScheduler(scheduled_runtime(repository, monkeypatch, monotonic), enabled=True, wall_clock=lambda: NOW, monotonic=lambda: monotonic[0])
    crash_recovery.run_once()
    assert Market.calls == 1
    assert calls == ["renewable", "load_price", "co2"]


def test_bkl036_scheduler_is_disabled_without_thread_and_health_is_safe(monkeypatch, caplog):
    from app.runtime import CalibrationScheduler
    calls = []
    install_guards(monkeypatch, calls)
    monkeypatch.delenv("SEF_CALIBRATION_SCHEDULE_ENABLED", raising=False)
    repository = SQLiteRepository()
    monotonic = [0.0]
    runtime = scheduled_runtime(repository, monkeypatch, monotonic)
    scheduler = CalibrationScheduler(runtime, wall_clock=lambda: NOW, monotonic=lambda: monotonic[0])
    scheduler.start()
    assert scheduler.enabled is False
    assert scheduler.thread is None
    assert calls == []

    runtime.get()
    health = runtime.recalibration_health(scheduler)
    assert health["scheduler"]["enabled"] is False
    assert health["scheduler"]["alive"] is False
    assert health["scheduler"]["local_time"] == "01:00"
    assert health["last_run_key"].startswith("2026-01-03:")
    assert health["input_hash_prefix"] == health["last_run_key"].split(":", 1)[1][:12]
    assert health["last_completed_at"] is not None
    assert health["families"]["renewable"]["attempts"] == 1
    assert set(health["active_versions"]) == {"renewable", "load_price", "co2"}
    assert "owner_token" not in json.dumps(health)
    assert "sensitive test failure" not in caplog.text


def test_bkl036_scheduler_backoff_contains_refresh_failure_without_nanny(monkeypatch):
    from app.runtime import CalibrationScheduler
    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    monotonic = [0.0]
    runtime = scheduled_runtime(repository, monkeypatch, monotonic)
    Market.failures = 1
    scheduler = CalibrationScheduler(runtime, enabled=True, wall_clock=lambda: NOW, monotonic=lambda: monotonic[0])

    scheduler.run_once()
    assert Market.calls == 1
    assert scheduler.consecutive_failures == 1
    scheduler.run_once()
    assert Market.calls == 1
    monotonic[0] = 5.0
    scheduler.run_once()
    assert Market.calls == 2
    assert scheduler.consecutive_failures == 0
    assert calls == ["renewable", "load_price", "co2"]


def test_beh024_enabled_requests_do_not_refresh_or_activate_and_expose_health(monkeypatch):
    from fastapi.testclient import TestClient
    from app.service import create_app

    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    monotonic = [0.0]
    runtime = scheduled_runtime(repository, monkeypatch, monotonic)
    monkeypatch.setenv("SEF_DATA_MODE", "live")
    monkeypatch.setenv("SEF_CALIBRATION_SCHEDULE_ENABLED", "true")
    monkeypatch.setattr("app.service.LiveForecastRuntime", lambda: runtime)
    client = TestClient(create_app())

    response = client.get("/health")
    assert response.status_code == 200
    health = response.json()["recalibration"]
    assert health["scheduler"]["enabled"] is True
    assert health["scheduler"]["alive"] is False
    assert health["scheduler"]["due"] is True
    assert health["active_versions"] == {
        "renewable": runtime.calibration_model.version,
        "load_price": runtime.load_price_model.version,
        "co2": runtime.co2_model.version,
    }
    assert health["active_versions"]["renewable"].startswith("national-20261223")
    assert health["active_versions"]["load_price"].startswith("merit-order-20261223")
    assert health["active_versions"]["co2"].startswith("mix-20261223")
    assert Market.calls == 0
    assert calls == []


def test_bkl036_02_post_commit_application_error_reloads_active_and_never_marks_failed(monkeypatch, caplog):
    from app.calibration import guarded_recalibrate as real_renewable_guard
    from app.runtime import LiveForecastRuntime, RecalibrationOrchestrator
    from test_calibration import examples

    calls = []
    install_guards(monkeypatch, calls)
    monkeypatch.setattr("app.runtime.guarded_recalibrate", real_renewable_guard)
    repository = SQLiteRepository()
    activated_calls = []
    applied_versions = []

    def apply_once_with_error(family, result):
        if family == "renewable" and result.get("status") == "activated":
            activated_calls.append(result["version"])
            if len(activated_calls) == 1:
                raise RuntimeError("post-commit application secret")
            applied_versions.append(result["version"])

    instance = RecalibrationOrchestrator(repository, on_family_result=apply_once_with_error, wall_clock=lambda: NOW, max_input_age_hours=100)
    run = instance.run(DAY, NOW, lambda: examples(observed_scale=1.2), learning_rows)
    family = run["families"]["renewable"]
    active = repository.get_active_model()
    assert run["status"] == "completed"
    assert run["outcome"] == "succeeded"
    assert family["status"] == "activated"
    assert family["safe_failure"] is None
    assert family["result"]["status"] == "activated"
    assert family["selected_active_version"] == active["version"]
    assert json.loads(active["evidence"])["model"]["version"] == active["version"]
    assert active["version"] in applied_versions
    assert len(activated_calls) >= 2
    assert candidate_count(repository) == 3

    restarted = LiveForecastRuntime(repository=repository)
    assert restarted.calibration_model.version == active["version"]
    assert restarted.calibration_model.status == "active"
    assert restarted.recalibration.run(DAY, NOW, lambda: pytest.fail("duplicate renewable fit"), lambda: pytest.fail("duplicate learning fit"))["idempotent"] is True
    assert candidate_count(repository) == 3

    def failing_guard(*args, **kwargs):
        raise RuntimeError("pre-commit guard secret")

    def failing_notification(family, result):
        if result.get("status") == "failed":
            raise RuntimeError("failure notification secret")

    monkeypatch.setattr("app.runtime.guarded_recalibrate", failing_guard)
    later = NOW + timedelta(days=1)
    notified = RecalibrationOrchestrator(repository, on_family_result=failing_notification, wall_clock=lambda: later, max_input_age_hours=100)
    failed = notified.run(DAY + timedelta(days=1), later, lambda: renewable_rows(end=NOW + timedelta(days=2)), lambda: learning_rows(end=NOW + timedelta(days=2)))
    assert failed["families"]["renewable"]["status"] == "failed"
    assert failed["families"]["renewable"]["safe_failure"] == "RuntimeError"
    assert candidate_count(repository) == 5
    assert "application secret" not in caplog.text
    assert "guard secret" not in caplog.text
    assert "notification secret" not in caplog.text


def test_beh024_real_guard_activation_is_deterministic_atomic_and_restorable():
    from app.runtime import LiveForecastRuntime
    from test_calibration import examples

    repository = SQLiteRepository()
    wall = datetime(2026, 1, 5, 0, 0, tzinfo=timezone.utc)
    monotonic = [0.0]
    Weather.calls = Market.calls = 0
    Market.failures = 0
    runtime = LiveForecastRuntime(
        Weather,
        Market,
        clock=lambda: monotonic[0],
        wall_clock=lambda: wall,
        repository=repository,
        recalibration_examples=lambda: examples(observed_scale=1.2),
        learning_examples=list,
    )
    runtime.get()
    run = repository.get_recalibration_run("2026-01-05")
    active = repository.get_active_model()
    assert run["status"] == "completed"
    assert run["families"]["renewable"]["status"] == "activated"
    assert run["families"]["renewable"]["selected_active_version"] == active["version"]
    assert active["version"].startswith("national-20260105T000000Z-")
    assert active["version"].endswith(run["input_hash"])
    assert json.loads(active["evidence"])["model"]["version"] == active["version"]
    assert runtime.calibration_model.version == active["version"]
    assert run["families"]["load_price"]["status"] == "insufficient_data"
    assert run["families"]["co2"]["status"] == "insufficient_data"

    restarted = LiveForecastRuntime(Weather, Market, wall_clock=lambda: wall, repository=repository, recalibration_examples=lambda: pytest.fail("duplicate fit"), learning_examples=lambda: pytest.fail("duplicate fit"))
    assert restarted.calibration_model.version == active["version"]
    assert restarted.recalibration.run("2026-01-05", wall, list, list)["idempotent"] is True
    assert candidate_count(repository) == 1


def test_bkl036_migration_preserves_existing_tables_and_adds_ledger(tmp_path):
    path = str(tmp_path / "legacy.db")
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE config (key TEXT PRIMARY KEY, value TEXT)")
    connection.execute("INSERT INTO config VALUES ('preserved', 'yes')")
    connection.commit()
    connection.close()

    repository = SQLiteRepository(path)
    assert repository.get_config("preserved") == "yes"
    tables = {row[0] for row in repository.connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"recalibration_runs", "recalibration_run_families", "recalibration_leases"} <= tables


def test_beh027_request_recalibration_disabled_never_fits_on_health_or_forecast_and_exposes_health(monkeypatch):
    from fastapi.testclient import TestClient
    from app.runtime import LiveForecastRuntime
    from app.service import create_app

    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    monotonic = [0.0]
    wall = [NOW]
    Weather.calls = Market.calls = 0
    Market.failures = 0
    monkeypatch.setenv("SEF_DATA_MODE", "live")
    monkeypatch.setenv("SEF_CALIBRATION_SCHEDULE_ENABLED", "false")
    monkeypatch.setenv("SEF_REQUEST_RECALIBRATION_ENABLED", "false")
    runtime = LiveForecastRuntime(
        Weather,
        Market,
        clock=lambda: monotonic[0],
        wall_clock=lambda: wall[0],
        repository=repository,
        recalibration_examples=lambda: renewable_rows(end=wall[0]),
        learning_examples=lambda: learning_rows(end=wall[0]),
    )
    recalibration_run_calls = []
    monkeypatch.setattr(runtime.recalibration, "run", lambda *args, **kwargs: recalibration_run_calls.append((args, kwargs)))
    monkeypatch.setattr("app.service.LiveForecastRuntime", lambda: runtime)
    client = TestClient(create_app())

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    recal_health = health_resp.json()["recalibration"]
    assert recal_health["request_recalibration_enabled"] is False
    assert recal_health["scheduler"]["enabled"] is False
    assert recal_health["last_run_key"] is None
    assert calls == []
    assert recalibration_run_calls == []
    assert candidate_count(repository) == 0

    first_forecast = client.get("/api/v1/forecast")
    assert first_forecast.status_code == 200
    assert utc(first_forecast.json()["issued_at"]) == NOW
    assert calls == []
    assert recalibration_run_calls == []
    assert candidate_count(repository) == 0

    monotonic[0] += 3601.0
    wall[0] = NOW + timedelta(days=1)
    second_forecast = client.get("/api/v1/forecast")
    assert second_forecast.status_code == 200
    assert utc(second_forecast.json()["issued_at"]) == wall[0]
    assert Market.calls == 2
    assert calls == []
    assert recalibration_run_calls == []
    assert candidate_count(repository) == 0


def test_beh027_request_recalibration_enabled_true_preserves_request_time_recalibration(monkeypatch):
    from fastapi.testclient import TestClient
    from app.runtime import LiveForecastRuntime
    from app.service import create_app

    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    monotonic = [0.0]
    Weather.calls = Market.calls = 0
    Market.failures = 0
    monkeypatch.setenv("SEF_DATA_MODE", "live")
    monkeypatch.setenv("SEF_CALIBRATION_SCHEDULE_ENABLED", "false")
    monkeypatch.setenv("SEF_REQUEST_RECALIBRATION_ENABLED", "true")
    runtime = LiveForecastRuntime(
        Weather,
        Market,
        clock=lambda: monotonic[0],
        wall_clock=lambda: NOW,
        repository=repository,
        recalibration_examples=lambda: renewable_rows(),
        learning_examples=learning_rows,
    )
    monkeypatch.setattr("app.service.LiveForecastRuntime", lambda: runtime)
    client = TestClient(create_app())

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["recalibration"]["request_recalibration_enabled"] is True
    assert calls == ["renewable", "load_price", "co2"]
    assert candidate_count(repository) == 3

    forecast_resp = client.get("/api/v1/forecast")
    assert forecast_resp.status_code == 200
    assert utc(forecast_resp.json()["issued_at"]) == NOW


def test_beh027_request_recalibration_disabled_still_allows_scheduled_run_once(monkeypatch):
    from app.runtime import CalibrationScheduler, LiveForecastRuntime

    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    monotonic = [0.0]
    Weather.calls = Market.calls = 0
    Market.failures = 0
    monkeypatch.setenv("SEF_REQUEST_RECALIBRATION_ENABLED", "false")
    runtime = LiveForecastRuntime(
        Weather,
        Market,
        clock=lambda: monotonic[0],
        wall_clock=lambda: NOW,
        repository=repository,
        recalibration_examples=lambda: renewable_rows(),
        learning_examples=learning_rows,
    )
    scheduler = CalibrationScheduler(runtime, enabled=True, wall_clock=lambda: NOW, monotonic=lambda: monotonic[0])
    scheduler.run_once()
    assert calls == ["renewable", "load_price", "co2"]
    assert runtime.recalibration_health(scheduler)["request_recalibration_enabled"] is False


def test_beh027_invalid_request_recalibration_env_raises_value_error(monkeypatch):
    from app.runtime import LiveForecastRuntime

    monkeypatch.setenv("SEF_REQUEST_RECALIBRATION_ENABLED", "maybe")
    with pytest.raises(ValueError, match="SEF_REQUEST_RECALIBRATION_ENABLED"):
        LiveForecastRuntime(repository=SQLiteRepository())


def test_beh034_scheduler_enabled_with_request_recalibration_disabled_refreshes_hourly_without_fitting(monkeypatch):
    from fastapi.testclient import TestClient
    from app.runtime import LiveForecastRuntime
    from app.service import create_app

    calls = []
    install_guards(monkeypatch, calls)
    repository = SQLiteRepository()
    monotonic = [0.0]
    wall = [NOW]
    Weather.calls = Market.calls = 0
    Market.failures = 0
    monkeypatch.setenv("SEF_DATA_MODE", "live")
    monkeypatch.setenv("SEF_CALIBRATION_SCHEDULE_ENABLED", "true")
    monkeypatch.setenv("SEF_REQUEST_RECALIBRATION_ENABLED", "false")
    runtime = LiveForecastRuntime(
        Weather,
        Market,
        clock=lambda: monotonic[0],
        wall_clock=lambda: wall[0],
        repository=repository,
        recalibration_examples=lambda: renewable_rows(end=wall[0]),
        learning_examples=lambda: learning_rows(end=wall[0]),
    )
    assert runtime.request_recalibration_enabled is False
    recalibration_run_calls = []
    monkeypatch.setattr(runtime.recalibration, "run", lambda *args, **kwargs: recalibration_run_calls.append((args, kwargs)))
    monkeypatch.setattr("app.service.LiveForecastRuntime", lambda: runtime)
    client = TestClient(create_app())

    assert Weather.calls == 1
    assert Market.calls == 1
    assert calls == []
    assert recalibration_run_calls == []
    assert candidate_count(repository) == 0

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    recal_health = health_resp.json()["recalibration"]
    assert recal_health["scheduler"]["enabled"] is True
    assert recal_health["request_recalibration_enabled"] is False

    first_forecast = client.get("/api/v1/forecast")
    assert first_forecast.status_code == 200
    first_payload = first_forecast.json()
    assert utc(first_payload["issued_at"]) == NOW
    assert any(point["origin"] == "source_copy" for point in first_payload["exchange_ct_kwh"])
    assert Market.calls == 1
    assert calls == []
    assert recalibration_run_calls == []
    assert candidate_count(repository) == 0

    monotonic[0] += 3601.0
    wall[0] = NOW + timedelta(hours=2)
    second_forecast = client.get("/api/v1/forecast")
    assert second_forecast.status_code == 200
    second_payload = second_forecast.json()
    assert utc(second_payload["issued_at"]) == wall[0]
    assert any(point["origin"] == "source_copy" for point in second_payload["exchange_ct_kwh"])
    assert Market.calls == 2
    assert calls == []
    assert recalibration_run_calls == []
    assert candidate_count(repository) == 0
