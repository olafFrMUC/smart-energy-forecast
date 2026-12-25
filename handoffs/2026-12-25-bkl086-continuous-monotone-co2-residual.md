# Handoff: BKL-086 — Continuous monotone CO₂ residual-emission model (Option A)

- **Date:** 2026-12-25 (recorded 2026-12-26)
- **Unit / IDs:** `BKL-086` (implemented & closed), `CHG-121`, `BEH-049` (markers bumped to `BKL-087` / `BEH-050`)
- **Role:** Author / Registrar
- **Artifact impact:** Product code (`src/backend/app/co2.py`), backend tests (`src/backend/tests/test_co2.py`), behaviour register (`BEHAVIOUR.md`), project registers (`BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`).

## Root cause

In the live Scaleway active model (`mix-20261223T000000Z-...`), hard `Q25`/`Q75` tier switching in `effective_intensity_g_kwh` caused discontinuous CO₂ jumps:
- Tier 0 (`<= 14,977.3 MW`): `922.9 g/kWh` (`cov = 1.22`, `fossil = 755.4`, `n = 3,358`)
- Tier 1 (`14,977.3..35,894.5 MW`): `506.3 g/kWh` (`cov = 0.67`, `fossil = 752.8`, `n = 6,714`)
- Tier 2 (`> 35,894.5 MW`): `461.7 g/kWh` (`cov = 0.64`, `fossil = 720.9`, `n = 3,358`)

At `2026-12-28T11:00Z`, a `-155 MW` residual drop triggered a `+94.2 g/kWh` CO₂ jump (`143.5 -> 237.7 g/kWh`).

## Implementation

In `src/backend/app/co2.py`:
- Added optional unit-explicit fields on `MixCO2Model`:
  - `residual_intercept_mw_g_kwh: float | None = None` (`MW * g/kWh`)
  - `residual_slope_g_kwh: float | None = None` (`g/kWh`)
- Added `_has_residual_affine()` and pure-stdlib exact 2-variable NNLS fitter `_fit_nonnegative_affine(xs, ys)` (`a >= 0, b >= 0`, handling empty, constant-`x`, negative-slope, and negative-intercept degenerate cases deterministically).
- Updated `fit_rolling_mix()` to fit `(intercept, slope)` on training rows only using signed residual load and fossil emissions (`lignite`, `coal`, `gas`).
- Updated `MixCO2Model.intensity()` to evaluate `max(0.0, a + b * residual) + trade_delta_mw * self.import_factor` when affine parameters are present, preserving `StorageScenario`/`TradeScenario` composition and `from_dict()` backward compatibility for both legacy `mix-factors-v1` and old 3-tier payloads without affine parameters.

## Real-data validation (read-only Scaleway DB, M-006)

Source: `file:/app/var/sef-runtime.db?mode=ro` (`43,358` complete rows; chronological 70/30: `30,350` train `2024-11-01..2025-09-13` / `13,008` holdout `2025-09-13..2026-12-24`).

| Model | Holdout MAE (g/kWh) | Low (`<=14.98 GW`, `n=2,779`) | Mid (`<=35.89 GW`, `n=6,143`) | High (`>35.89 GW`, `n=4,086`) | `max \|ΔCO₂\|` @ `155 MW` (`load=50 GW`) |
|---|---:|---:|---:|---:|---:|
| Legacy `MixCO2Model()` baseline | `56.34` | `76.41` | `43.67` | `61.73` | `1.72` |
| Current 3-tier step model | `46.95` | `48.20` | `41.34` | `54.54` | **`124.04`** |
| NNLS positive `a + b * max(0, r)` | `48.56` | `47.65` | `40.36` | `61.51` | `1.14` |
| **NNLS signed `max(0, a + b * r)`** (selected) | **`48.53`** | **`45.01`** | **`40.07`** | `63.64` | **`1.11`** |

Fitted parameters on full 70% train: `a = 3,789,668.5 MW * g/kWh`, `b = 358.57 g/kWh`.

First `19,186`-row window (`2024-11-01..2025-05-19`): baseline `73.96`, 3-tier `50.61`, NNLS positive `65.53`, NNLS signed `64.33 g/kWh`.

## Validation & constraints

- `pytest tests/test_co2.py`: `31 passed`
- Full backend `pytest`: `139 passed, 1 warning`
- No commits, pushes, deployments, or Scaleway writes; excluded untracked files untouched.
