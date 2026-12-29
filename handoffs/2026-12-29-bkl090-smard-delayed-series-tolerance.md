# Handoff: BKL-090 — SMARD.de Delayed-Series Tolerance (2026-12-29)

- **Role:** Author/Registrar (`apps/smart-energy-forecast`)
- **Date:** 2026-12-29
- **Change / Behaviour:** `CHG-126`, `BEH-053`
- **Artifact impact:** REQ-002, REQ-003, REQ-027, IF-002, RISK-002, BEH-052, BEH-053, `src/backend/app/adapters.py`, `src/backend/app/runtime.py`, `src/backend/tests/test_smard_adapter.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`.

## Context

Live incident on 2026-12-29: SMARD `wind_onshore` (`4067`), `wind_offshore` (`1225`), and `solar` (`4068`) lagged ~34h behind `load`, `day_ahead_price`, `biomass`, `hydro`, `gas`, `coal`, and `lignite`, causing `ContractError("missing_required_series")` and blocking live refreshes even though 168h wind/solar forecasts are generated from Open-Meteo weather.

## Changes

1. `src/backend/app/adapters.py`:
   - Narrowed `SMARD_REQUIRED_SERIES` to `("load", "day_ahead_price")`.
   - Added `self.delayed_series: list[str] = []` on `SmardLiveAdapter`, populated with sorted names of optional SMARD series returning zero points in `[start, end]` without fabricating zeros.
   - Still raises `ContractError("missing_required_series", ...)` if `load` or `day_ahead_price` is missing.
   - Exposed `self.delayed_series: list[str] = []` on `FallbackMarketAdapter` (reset to `[]` when primary succeeds; copied from fallback when fallback is used).
2. `src/backend/app/runtime.py`:
   - Added `self.market_delayed_series: list[str] = []` and `_smard_delayed_limitation(...)` / `SMARD_DELAYED_LIMITATION_PREFIX`.
   - Appends `"SMARD.de fallback omitted delayed series: <names>; wind/solar forecasts use Open-Meteo."` to `source_limitations` when `used_fallback` is true and `delayed_series` is non-empty.
   - Preserves the delayed-series limitation on `stale_last_good` (from `self.market_delayed_series` or prior bundle `source_limitations`).
3. `src/backend/tests/test_smard_adapter.py`:
   - Extended `_sample_values` with `omit_series`.
   - Added `test_smard_adapter_allows_lagging_wind_and_solar_without_fabricating_zeros` (including `WeeklyForecaster` 672-point verification).
   - Parametrized `test_smard_adapter_raises_when_required_core_series_missing` over both `load` (`410`) and `day_ahead_price` (`4169`).
   - Verified `FallbackMarketAdapter.delayed_series` on primary vs fallback paths.
   - Verified `LiveForecastRuntime` limitation attribution and `stale_last_good` preservation for delayed `solar` and delayed `solar, wind_offshore, wind_onshore`.
4. Registers: `BACKLOG.md` (`Next free BKL id: BKL-091`), `BEHAVIOUR.md` (`BEH-053`, `Next free BEH id: BEH-054`), `CHANGELOG.md` (`CHG-126`), `STATE.md`.

## Verification

- `python -m pytest tests/test_smard_adapter.py tests/test_live_runtime.py tests/test_api.py -q` (from `src/backend`): `39 passed`
- Register/graph rebuild and checks executed after editing registers.

## Constraints

- No commit, push, or deploy.
- Excluded untracked files untouched (`graph.html`, `handoffs/2026-12-06-public-release-scrub.md`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
