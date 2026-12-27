# Handoff - BKL-088 Non-blocking refresh, failure backoff, and decoupled /health

- Date: 2026-12-27
- Role: Author/Registrar
- Change: `CHG-123`
- Behaviour: `BEH-051`
- Backlog: closes `BKL-088` (markers bumped to `BKL-089` / `BEH-052`)
- Artifact impact: `src/backend/app/runtime.py`, `src/backend/app/service.py`, `src/backend/app/adapters.py`, `src/backend/Dockerfile`, `src/backend/tests/test_live_runtime.py`, `src/backend/tests/test_api.py`, `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, `INDEX.md`, `TRACEABILITY.md`, `graph.json`

## Summary

Fixed the production lock pile-up (`PIDS = 314`, `unhealthy`, UI stuck at `Loading forecast...`) caused by `LiveForecastRuntime.get()` holding `self.lock` across hanging upstream `urlopen(..., timeout=30)` calls (such as `api.energy-charts.info`) without failure backoff and `/health` triggering blocking refreshes with no client timeout.

## Changes

1. `src/backend/app/runtime.py`:
   - Added `failure_backoff_seconds=300.0`, `self.refresh_retry_after = float("-inf")`, and `self.last_refresh_failed = False` to `LiveForecastRuntime.__init__()`.
   - Added `_stale_bundle(bundle, restored_after_restart)` and lock-free `cached_bundle()` (returns last known bundle with honest `stale_last_good` metadata if `last_refresh_failed`, never calling providers or waiting on `self.lock`).
   - Updated `LiveForecastRuntime.get()`: for `not force` requests when `self.bundle is not None`, immediately returns cached/stale bundle within the 3600s cache window, within the failure backoff window (`now < self.refresh_retry_after`), or when `self.lock.acquire(blocking=False)` fails. `force=True` and cold start (`self.bundle is None`) continue acquiring `self.lock` normally.
   - Resets `refresh_retry_after = float("-inf")` and `last_refresh_failed = False` on refresh success; sets `last_refresh_failed = True` and `refresh_retry_after = self.clock() + self.failure_backoff_seconds` on failure with cached bundle.
2. `src/backend/app/service.py`:
   - Decoupled `/health` from `current_bundle()`; it now reads `app.state.runtime.cached_bundle()` (falling back to `app.state.bundle`) without triggering external refreshes or waiting on `self.lock`. JSON schema and `ready`/`failed` semantics are preserved.
3. `src/backend/app/adapters.py`:
   - Lowered `fetch_json()` `urlopen` timeout from `30` to `10` seconds.
4. `src/backend/Dockerfile`:
   - Added `timeout=5` to `HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=5)"`. Note: `src/docker-compose.yml` does not define a `healthcheck:` block; the container healthcheck lives in `src/backend/Dockerfile`.
5. Tests:
   - Added 4 regression tests in `src/backend/tests/test_live_runtime.py`:
     - `test_bkl088_failure_backoff_returns_stale_without_calling_provider`
     - `test_bkl088_recovery_after_backoff_resets_failure_state`
     - `test_bkl088_concurrent_get_returns_cached_bundle_without_blocking`
     - `test_bkl088_health_endpoint_does_not_block_or_trigger_provider_refresh`
   - Updated 3 existing immediate-recovery tests in `src/backend/tests/test_live_runtime.py` to advance a fake clock past `300.0`s.
   - Updated `src/backend/tests/test_api.py::test_initial_live_failure_retries_runtime_and_recovers` to verify `/health` never calls `runtime.get()` while `/api/v1/forecast` drives retry and recovery.

## Validation

- `tests/test_live_runtime.py`: `19 passed, 1 warning in 76.77s`
- Full backend `pytest`: `147 passed, 1 failed` (`test_api.py::test_initial_live_failure_retries_runtime_and_recovers`, which assumed `/health` invoked `runtime.get()`)
- `tests/test_api.py` (after test update): `10 passed, 1 warning in 24.44s`
- No commits, pushes, or deployments performed; excluded untracked files untouched.
