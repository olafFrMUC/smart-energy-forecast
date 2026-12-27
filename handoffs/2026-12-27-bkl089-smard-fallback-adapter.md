# Handoff: SMARD.de Fallback Adapter behind IF-002 (BKL-089)

**Date:** 2026-12-27  
**Role:** Author/Registrar  
**Status:** Implemented & locally verified (no commit, push, or deploy)  
**Artifact impact:** Product code (`src/backend/app/adapters.py`, `src/backend/app/runtime.py`), offline test suite (`src/backend/tests/test_smard_adapter.py`), registers (`BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`), and generated index/traceability/graph artifacts (`INDEX.md`, `TRACEABILITY.md`, `graph.json`); closes `BKL-089` under `CHG-124` / `BEH-052`.

## What Changed

1. **`src/backend/app/adapters.py` (pure Python stdlib):**
   - Added `SMARD_BASE_URL`, `SMARD_SERIES`, `SMARD_REQUIRED_SERIES`, and `SmardLiveAdapter(start, end, transport=fetch_json)`.
   - Downloads only overlapping weekly chunks from `index_quarterhour.json` (never full history).
   - Converts quarter-hour energy (`MWh/15min`) by `× 4.0` to `MW` for generation/load series (`load=410`, `wind_onshore=4067`, `wind_offshore=1225`, `solar=4068`, `biomass=4066`, `hydro=1226`, `gas=4071`, `coal=4069`, `lignite=1223`); keeps `day_ahead_price` (`4169`) in `EUR_MWH` (no `× 4.0`).
   - Preserves `next_day` cutoff semantics (clips prices to `end` when `next_day=False`; allows prices after `end` when `next_day=True`).
   - Labels `source_field=smard:{filter_id}`, `origin="source_copy"`, UTC timestamps, and `carrier=None` for `load`/`day_ahead_price`.
   - Skips `None`/lagging `solar` (`4068`) entries without fabricating zeros; raises `ContractError("missing_required_series", ...)` if any core series in `SMARD_REQUIRED_SERIES` is completely absent.
   - Added `FallbackMarketAdapter(primary, fallback)` which falls back strictly on `ContractError("provider_unavailable")` (re-raising `schema_error` and other errors) and records `used_fallback` and `provider_name`.
2. **`src/backend/app/runtime.py`:**
   - Added `SMARD_FALLBACK_LIMITATION` and `default_market_factory(start, end)` wrapping `EnergyChartsLiveAdapter` and `SmardLiveAdapter` in `FallbackMarketAdapter`.
   - Changed `LiveForecastRuntime.__init__` default `market_factory` to `default_market_factory` (custom injected `market_factory` untouched).
   - Tracks `self.market_provider_fallback`, appends `SMARD_FALLBACK_LIMITATION` to `source_limitations` when fallback is used, and preserves it on `stale_last_good`.
3. **`src/backend/tests/test_smard_adapter.py`:**
   - Added 7 offline deterministic tests covering `× 4.0` vs `EUR_MWH`, chunk windowing, `next_day` cutoff, lagging `solar` without zero fabrication, `missing_required_series`, `FallbackMarketAdapter` primary/fallback/`schema_error` passthrough, end-to-end `WeeklyForecaster`/`LiveForecastRuntime` integration + `stale_last_good` attribution preservation, and `default_market_factory`.

## Live SMARD Probe / Smoke Check (Read-Only, 2026-12-27)

- **Solar lag check:** Confirmed `solar` (`4068`) has the same latest timestamp in both `index_quarterhour.json` (`2026-12-25T22:45:00+00:00`, 192 trailing `None`s) and `index_hour.json` (`2026-12-25T22:00:00+00:00`, 48 trailing `None`s) — ~25h upstream publication lag.
- **End-to-end smoke check (`SmardLiveAdapter` → `WeeklyForecaster`):** `971` real points fetched across 9 series (`load=31,784.88 MW`, `wind_onshore=38,332.68 MW`, `day_ahead_price=5.30 EUR_MWH`, `solar` empty/lagging); `WeeklyForecaster` produced `672` `retail_ct_kwh` and `672` `co2_g_kwh` points cleanly.

## Verification

- `.venv-sef/Scripts/python.exe -m pytest tests/test_smard_adapter.py -v`: `7 passed`
- `.venv-sef/Scripts/python.exe -m pytest`: `155 passed, 1 warning`
- `python tools/build_index.py`, `query_graph.py`, `tools` unittest, `git diff --check`: run right after writing this handoff.
