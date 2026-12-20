# BKL-052: 6-Region Archive Lineage (Option B1) & No-Fit Capture Analysis (Option B2)

**Date:** 2026-11-15  
**Task:** `BKL-052` (Owner-approved Schritt 1: Option B1 implementation + Option B2 code-grounded analysis)  
**Scope:** Local collector schema extension (`v2`) and read-only inspection of `src/backend/app/{adapters,calibration,runtime,service,persistence}.py`. No product code, `BEHAVIOUR.md`, or Pi runtime was modified; no network/Pi/provider calls occurred.

---

## 1. Option B1 Summary — How `v2` Resolves Blocker C1

In `reviews/2026-11-13-bkl042-review.md` (§1), blocker **C1** established that the productive weather adapter (`OpenMeteoLiveAdapter.read()` in `src/backend/app/adapters.py:101-118`) issues six parallel requests to `https://api.open-meteo.com/v1/forecast` (without `models` or `run` query parameters) for the six regions in `REGION_COORDINATES` (`src/backend/app/calibration.py:13-20`), and `CalibrationModel.predict()` (`calibration.py:53-95`) computes solar output from weighted `shortwave_radiation` and `cloud_cover` across the five onshore regions while reserving `offshore` for `wind_offshore`.

The frozen `prospective-feed-in-archive-v1` schema in `scripts/prospective_feed_in_archive.py` only accepted a single `single-runs-api.open-meteo.com/v1/forecast` payload with `models`/`run` and a single `shortwave_radiation` value, so any attempt to archive the productive 6-region forecast under `v1` failed with `ContractViolation: weather_endpoint_contract`.

**Option B1 implementation (`scripts/prospective_feed_in_archive.py`, `SCHEMA_VERSION_V2 = "prospective-feed-in-archive-v2"`):**
- Preserves `prospective-feed-in-archive-v1` and all 15 existing `v1` tests **completely unchanged**.
- Adds additive `v2` support requiring all 6 productive regions (`de_coast`, `de_inland_north`, `de_east`, `de_west`, `de_south`, `offshore`) with:
  - Per-region endpoint validation (`https://api.open-meteo.com/v1/forecast`, `timezone=UTC`, `hourly` containing `shortwave_radiation` and `cloud_cover`, exact query `latitude`/`longitude` matching `REGION_COORDINATES`, and `models`/`run` forbidden).
  - Per-region payload validation (`utc_offset_seconds == 0`, payload `latitude`/`longitude` within `0.25°` grid-snap tolerance of `REGION_COORDINATES`, `W/m²` and `%` units, finite non-negative `shortwave_radiation` and `0 <= cloud_cover <= 100`, exact single `delivery_start` match).
  - Per-region raw payload `sha256` in both `manifest["weather"]["regions"][region]["raw_sha256"]` and `manifest["raw_payloads"]["weather"][region]`, plus `weather.issued_at` / `collected_at` / `available_time` ordering checks.
  - Weighted solar input summary (`manifest["weather"]["weighted_solar_inputs"]`) using the exact productive onshore weights (`de_coast: 0.20`, `de_inland_north: 0.15`, `de_east: 0.15`, `de_west: 0.20`, `de_south: 0.30`; sum `1.0`).
  - Full cryptographic reconstruction (`build_manifest` + `metadata_from_manifest`), external operation-ledger anchor enforcement for `ELIGIBLE`/`export_bkl040_row`, and POSIX/Windows path-confinement invariants.

**C1 disposition:** Resolved locally for the collector contract. Productive 6-region `api.open-meteo.com/v1/forecast` bundles can now be archived, verified, and exported without modifying `OpenMeteoLiveAdapter`.

---

## 2. Option B2 Analysis — Durable No-Fit Capture Mechanics (Blocker C2)

### 2.1 Exact Code Mechanics of C2

1. **`src/backend/app/service.py:89-117` (`current_bundle`, `/health`, `/api/v1/forecast`):**
   - `current_bundle()` (`lines 89-95`) checks `if app.state.runtime is not None and (app.state.scheduler is None or not app.state.scheduler.enabled): app.state.bundle = app.state.runtime.get()`.
   - When `SEF_CALIBRATION_SCHEDULE_ENABLED=false` (the current Pi Compose default), **every** `GET /health` (`line 99`) and `GET /api/v1/forecast` (`line 105`) calls `app.state.runtime.get()`.
2. **`src/backend/app/runtime.py:510-540` (`LiveForecastRuntime.get()`):**
   - Returns `self.bundle` immediately only if `not force and self.bundle is not None and now - self.market_loaded < 3600` (`lines 513-514`).
   - Whenever the 1-hour in-memory market cache has expired (or after process restart, since `self.market_loaded = float("-inf")` at `line 486` even when `self.bundle = self.repository.load_forecast()` is restored at `line 487`), `get()` fetches weather/market, writes `capture_weather`/`capture_market` (`lines 529-530`), and **unconditionally invokes `self.recalibration.run(calibration_day, issued, ...)` at `line 532`** before `WeeklyForecaster().generate(...)`.
   - `CalibrationScheduler.enabled` (`lines 353-375`) only gates the background thread (`lifespan` in `service.py:63-64`) and `CalibrationScheduler.run_once()` (`line 409`); it does **not** gate `LiveForecastRuntime.get()` or `RecalibrationOrchestrator.run()`.
3. **`src/backend/app/runtime.py:125-216` & `persistence.py:229-361` (`RecalibrationOrchestrator.run()`):**
   - Acquires a calibration lease (`acquire_calibration_lease`) and checks `existing = self.repository.get_recalibration_run(scheduled_day)` (`line 142`).
   - Only if `existing["status"] == "completed"` for that exact `scheduled_day` does it return idempotently at `lines 143-145` without calling `guarded_recalibrate`, `guarded_load_price_recalibrate`, or `guarded_mix_recalibrate`.
   - On any day rollover, incomplete run, or missing run, `get()` enters the guard/fit path (`lines 182-212`).

**Why this blocks C2:** A prospective capture script calling `GET /api/v1/forecast` or `GET /health` when `SEF_CALIBRATION_SCHEDULE_ENABLED=false` cannot guarantee *a priori* that `recalibration.run()` will not fit or activate a model during the capture request.

---

### 2.2 Comparison of Concrete B2 Sub-Options

#### Sub-Option B2a: Dedicated Read-Only Endpoint or Query Flag (`GET /api/v1/forecast?readonly=true` or `GET /api/v1/archive-snapshot`)
- **Required code/config changes:**
  - `src/backend/app/runtime.py`: Add `LiveForecastRuntime.get_cached_only()` that acquires `self.lock` and returns `self.bundle` (or `self.repository.load_forecast()` if `self.bundle is None`) **without** calling `weather_factory`, `market_factory`, `capture_*()`, `recalibration.run()`, or `replace_forecast()`.
  - `src/backend/app/service.py`: In `/api/v1/forecast` (add `readonly: bool = False`) or a new `/api/v1/archive-snapshot` route, bypass `current_bundle()` when `readonly=True` and call `app.state.runtime.get_cached_only()` (returning `503 forecast_unavailable` if no persisted/in-memory bundle exists). Optionally return `issued_at`, `refresh_status`, and active model versions in metadata.
  - No database schema or Compose/env changes required.
- **Estimated effort:**
  - **Files touched:** `src/backend/app/runtime.py`, `src/backend/app/service.py`, `src/backend/tests/test_live_runtime.py` (or `test_service.py`), `BEHAVIOUR.md` (new `BEH-027` or extending `BEH-024`), `docs/BENUTZERHANDBUCH.md` / OpenAPI if public route, plus independent review.
  - **Scope:** Small-to-medium (~30–60 LOC product + ~60–100 LOC tests + register/review cycle).
- **Pros:**
  - **Strongest HTTP-level C2 proof:** The read-only path is structurally incapable of calling `recalibration.run()` or mutating SQLite, regardless of cache age or day rollover.
  - Zero risk of triggering provider rate limits or recalibration during archive polling.
- **Cons / Risks:**
  - **Stale cache risk:** If no normal request or scheduler has refreshed the bundle within the last hour, `get_cached_only()` returns the last persisted forecast (`self.bundle`), which may have an older `issued_at` than the target `issue_time` needed for `de-solar-utc-15m-fixed-1h-v1`.
  - Still requires a separate mechanism (or normal traffic) to ensure a fresh forecast was generated at `issue_time`.

#### Sub-Option B2b: External Read-Only SQLite Snapshot (No Product Code Changes)
- **Required code/config changes:**
  - **Zero** changes to `src/backend/`, `src/frontend/`, `docs/`, or `BEHAVIOUR.md`.
  - Add a read-only extraction helper in `scripts/` (or Pi capture runbook) that opens the Pi's SQLite DB (`src_sef-data`) with `sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)` and `PRAGMA query_only=ON`, reading the latest row from `forecasts` (`persistence.py:151-153`) and corresponding `raw_observations` (`persistence.py:155-163`) for `weather` / `issued_at`.
- **Estimated effort:**
  - **Files touched:** Collector/runbook script + unit test only (`scripts/`). Zero `BEH`/`TC`/help/product impact.
  - **Scope:** Small (~40–80 LOC helper + tests).
- **Pros:**
  - **Absolute C2 guarantee:** Opening SQLite with `mode=ro` + `PRAGMA query_only=ON` makes any fit, model activation, or DB write physically impossible at the OS/SQLite layer, without touching product code or requiring a Pi redeployment.
  - Leaves `BEHAVIOUR.md`, `src/backend/`, and `src/frontend/` untouched.
- **Cons / Risks:**
  - **Coupling & freshness:** Reads internal SQLite schema directly (`forecasts`, `raw_observations`) and still depends on an external trigger (or existing live traffic) to populate a fresh forecast for the target `issue_time`.
  - Does not capture the raw HTTP JSON responses from Open-Meteo directly unless the product also persists raw payloads (currently `raw_observations` stores parsed numeric rows, not raw Open-Meteo JSON bytes—so weather raw payloads for `v2` still come from Open-Meteo or a capture wrapper).
  - Requires host-level read access to the Docker volume `src_sef-data` on the Pi.

#### Sub-Option B2c: Decouple `recalibration.run()` from Request-Driven `get()` (Env-Gated No-Fit Mode)
- **Required code/config changes:**
  - `src/backend/app/runtime.py`: Add a flag (e.g., `SEF_REQUEST_RECALIBRATION_ENABLED` defaulting to `"true"` for backward compatibility, or gating `self.recalibration.run(...)` at `line 532` behind `self.request_recalibration_enabled`, or decoupling `recalibration.run()` from `get()` when `SEF_CALIBRATION_SCHEDULE_ENABLED=false` if Owner approves changing `BEH-024` behavior).
  - Note: `BEH-024` currently specifies scheduler-disabled behavior; changing `SEF_CALIBRATION_SCHEDULE_ENABLED=false` to skip `recalibration.run()` in `get()` would change existing request-driven recalibration behavior, whereas an explicit opt-in `SEF_REQUEST_RECALIBRATION_ENABLED=false` (or `SEF_ARCHIVE_NOFIT_MODE=true`) preserves existing default behavior while allowing the Pi `.env` to disable request-driven fitting during prospective capture.
  - `src/backend/app/service.py`: Expose `request_recalibration_enabled` in `/health` `recalibration` block so the capture script can assert it before/after capture.
- **Estimated effort:**
  - **Files touched:** `src/backend/app/runtime.py`, `src/backend/app/service.py`, `src/backend/tests/test_recalibration_scheduler.py` / `test_live_runtime.py`, `BEHAVIOUR.md` (`BEH-027` or `BEH-024` update), `docs/BENUTZERHANDBUCH.md` (if documented), compose/`.env.example`, plus independent review + Pi deploy.
  - **Scope:** Medium (~40–70 LOC product + ~80–120 LOC tests + deploy).
- **Pros:**
  - **Freshness + C2 proof together:** `GET /api/v1/forecast` (and `LiveForecastRuntime.get()`) still refreshes live 6-region Open-Meteo weather and Energy-Charts market data on demand and generates a fresh forecast at `issue_time`, **while strictly skipping `recalibration.run()`** so no fit or model activation can ever occur.
  - `/health` can directly report `request_recalibration_enabled: false` as auditable runtime evidence.
- **Cons / Risks:**
  - Requires product code change, `BEH` registration, independent review, CI, and Pi redeployment before `BKL-042` can proceed.
  - While `SEF_REQUEST_RECALIBRATION_ENABLED=false` is active on the Pi, automatic request-driven recalibration is paused until re-enabled or `CalibrationScheduler` is enabled.

### 2.3 Comparative Summary & Recommendation

| Sub-Option | Product Code Change | `BEH` / `docs` Impact | Fresh Forecast at `issue_time`? | C2 No-Fit Proof Strength | Effort |
|---|---|---|---|---|---|
| **B2a** (`?readonly=true` / `get_cached_only`) | `runtime.py`, `service.py` | New `BEH` (or `BEH-024` ext.) | No (returns cached only) | High (code-path bypass) | Small-Medium |
| **B2b** (External `mode=ro` SQLite read) | None | None | No (reads persisted only) | Highest (OS/SQLite RO) | Small (scripts only) |
| **B2c** (`SEF_REQUEST_RECALIBRATION_ENABLED=false` in `get()`) | `runtime.py`, `service.py`, `.env` | `BEH-027` / `BEH-024` | **Yes** (refreshes weather+market without fitting) | High (env-gated + `/health` evidence) | Medium + Pi deploy |

**Recommendation for Owner decision:**
- If the prospective collector needs **fresh `issue_time` baselines** generated on the Pi during capture without risking a fit, **Sub-Option B2c** (`SEF_REQUEST_RECALIBRATION_ENABLED=false` exposed in `/health` and tested fail-first) is the cleanest architectural fit.
- If zero product changes are desired before collecting from an already-running Pi, **Sub-Option B2b** (`mode=ro` SQLite) proves no-fit at the DB layer, but still requires fresh weather/baseline generation from another source.

---

## 3. Status of `BKL-040` and `BKL-042`

- **`BKL-040` remains `blocked`:** Actual data readiness still requires prospective captures with `FINAL` labels and verified predictor/baseline lineage.
- **`BKL-042` remains `blocked`:** Option B1 (`prospective-feed-in-archive-v2`) resolves **C1** locally, but **C2** (no-fit capture path) and **Schritt 2** (target-POSIX symlink regression on Pi + Owner-approved Pi activation) remain unapproved and unexecuted.
