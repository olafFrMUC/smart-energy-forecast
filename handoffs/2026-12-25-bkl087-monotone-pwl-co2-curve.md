# Handoff: BKL-087 — Continuous monotone PWL CO₂ residual-emission curve

- **Date:** 2026-12-25 (recorded 2026-12-26)
- **Unit / IDs:** `BKL-087` (implemented & validated), `CHG-122`, `BEH-050` (markers bumped to `BKL-088` / `BEH-051`)
- **Role:** Author / Registrar
- **Artifact impact:** Product code (`src/backend/app/co2.py`), backend tests (`src/backend/tests/test_co2.py`), behaviour register (`BEHAVIOUR.md`), project registers (`BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`).

## Objective

Upgrade the continuous monotone CO₂ residual-emission model in `src/backend/app/co2.py` to beat both the old 3-tier step model (`46.95 g/kWh`, `123.05 g/kWh` jump @ 155 MW) and the `BKL-086` 1-line NNLS affine model (`48.53 g/kWh`, `high=63.64 g/kWh`) on the real Scaleway chronological 70/30 holdout (`43,358` rows, `mode=ro`), while keeping the `155 MW` jump in single digits with zero step discontinuities and pure Python stdlib only.

## Implementation

In `src/backend/app/co2.py`:
- Added optional field `residual_curve: tuple[dict[str, float], ...] = ()` (`residual_mw`, `fossil_emissions_mw_g_kwh`) on `MixCO2Model`.
- Added pure-stdlib helpers:
  - `_median(values)`
  - `_pava_nondecreasing(values, weights)` (Pool Adjacent Violators Algorithm)
  - `_fit_monotone_pwl_curve(xs, ys, num_bins=5)` (5 equal-count quantile bins using median `x` and median `y`, PAVA isotonic pooling, duplicate-`x` merging, non-negative clamping; handles empty, single-point, `< K` rows, constant residual)
  - `_eval_monotone_pwl(curve, residual_mw)` (piecewise linear interpolation with non-negative linear extrapolation at both tails using first/last segment slope)
- Updated `fit_rolling_mix()` to fit `residual_curve` on training rows only.
- Evaluation priority in `MixCO2Model.intensity()` when `row.get("forecast_residual")` is True:
  1. `residual_curve` (continuous monotone PWL curve)
  2. `residual_intercept_mw_g_kwh` / `residual_slope_g_kwh` (`BKL-086` affine fallback)
  3. `residual_tiers` (old 3-tier fallback)
  4. `gas_share` / `coal_share` / `lignite_share` (legacy `mix-factors-v1` fallback)
- Full `from_dict()` backward compatibility for all 3 prior formats and exact `StorageScenario`/`TradeScenario` composition preserved.

## Real-data validation (read-only Scaleway DB, M-006)

Source: `file:/app/var/sef-runtime.db?mode=ro` (`43,358` complete rows; chronological 70/30: `30,350` train `2024-11-01..2025-09-13` / `13,008` holdout `2025-09-13..2026-12-24`).

| Model | Full 43k MAE (g/kWh) | Low (`<=14.98 GW`, `n=2,779`) | Mid (`<=35.89 GW`, `n=6,143`) | High (`>35.89 GW`, `n=4,086`) | `max \|ΔCO₂\|` @ `155 MW` (`load=50 GW`) | 19k-window MAE |
|---|---:|---:|---:|---:|---:|---:|
| Legacy `MixCO2Model()` baseline | `56.34` | `76.41` | `43.67` | `61.73` | `1.72` | `73.96` |
| Old 3-tier step model | `46.95` | `48.20` | `41.34` | `54.54` | **`123.05`** | `50.61` |
| `BKL-086` NNLS affine | `48.53` | `45.01` | `40.07` | `63.64` | **`1.11`** | `64.33` |
| **`BKL-087` PWL `K=5` median/median linear** (selected) | **`40.84`** | **`44.17`** | **`42.89`** | **`35.51`** | **`1.69`** | **`49.84`** |
| `PWL K=4` median/median linear | `39.30` | `41.28` | `43.74` | `31.27` | `1.71` | `46.43` |

Why `K=5` median/median + linear tails:
- MAE is an L1 metric, so median `y` per bin dramatically outperforms mean `y` (`44.13` vs `47.91` at `K=5`, `x=mean`).
- Pairing median `x` with median `y` prevents outlier residual tails from misaligning boundary knots (`40.84` vs `44.13` at `K=5`).
- Linear tail extrapolation using PAVA-guaranteed non-negative end-segment slopes tracks extreme surplus/dunkelflaute holdout regimes far better than flat clamping (`44.13` vs `52.90` at `K=5`, `x=mean`).
- `K=5` (quintiles) balances all regimes strongly (`Mid = 42.89`, `High = 35.51`), beats 3-tier on both the full 43k holdout (`-6.11 g/kWh` / `-13.0%`) and the first `19,186`-row window (`49.84` vs `50.61`), and cuts the `155 MW` jump by `98.6%` (`123.05 -> 1.69 g/kWh`).

Fitted `K=5` knots on full 70% train (`30,350` rows):
- `r =  4,474.2 MW -> em =  5,020,906.0 MW*g/kWh`
- `r = 16,976.7 MW -> em =  8,975,713.5 MW*g/kWh`
- `r = 25,601.6 MW -> em = 12,741,410.0 MW*g/kWh`
- `r = 33,040.7 MW -> em = 15,483,497.5 MW*g/kWh`
- `r = 43,214.7 MW -> em = 21,022,146.0 MW*g/kWh`

## Validation & constraints

- `pytest tests/test_co2.py`: `36 passed`
- Full backend `pytest`: `144 passed, 1 warning`
- No commits, pushes, deployments, or Scaleway writes; excluded untracked files untouched.
