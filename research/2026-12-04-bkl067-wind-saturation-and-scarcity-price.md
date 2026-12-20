# BKL-067: Offline Evaluation of Wind Saturation Curve and Scarcity Price Ramp

**Date:** 2026-12-04  
**Status:** Complete (offline ablation, pending independent review)  
**Script:** `scripts/offline_wind_and_scarcity_eval.py`  
**Tests:** `scripts/test_offline_wind_and_scarcity_eval.py` (`6/6 PASS`)

> **Disclaimer (LATEST-REVISED offline ablation):** This study is a **LATEST-REVISED offline ablation** on immutable `src/backend/var/history-2024-2026.db` (`mode=ro`, `PRAGMA query_only=ON`, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` verified before and after). It is **NOT** a point-in-time operational skill proof. No `src/` product files, `BEHAVIOUR.md`, or live Pi state were modified.

---

## Executive Summary

| Part | Subject | Inner-Val Winner | Holdout Impact vs. Baseline | Recommendation |
|---|---|---|---|---|
| **A** | Wind saturation (`calibration.py`) | `tanh_sat_v11` (onshore), `tanh_sat_v10` (offshore) | Onshore MAE `-42.4%` (`3,866.82 -> 2,225.56 MW`), RMSE `-60.6%`; Offshore MAE `-66.7%` (`6,378.62 -> 2,126.03 MW`), RMSE `-63.0%` | **GO** (separate Owner-approved guarded integration) |
| **B** | Scarcity price (`> 30 ct/kWh` above `83 GW` stack) | `A1_zero_anchor_cap30` (all 8 candidates bit-identical) | `0` rows exceed `83,000 MW` stack capacity in train/inner-val/holdout (`max = 61,647.6 MW`); `0.0%` delta | **KEEP BASELINE** (do not change `83 GW` scarcity cap) |

---

## Part A — Wind Saturation Curve (`calibration.py`)

### Setup & Anti-Snooping Split
- **Dataset:** `38,689` 15-minute `energy-charts` (`wind_onshore`, `wind_offshore`) rows joined with 6-region `open-meteo` (`weather` / `wind_100m_ms`) observations.
- **Chronological Split:** `27,082` train rows (through `2025-08-10T02:15Z`) / `11,607` holdout rows (from `2025-08-10T02:30Z`).
- **Inner Selection Split (inside `27,082` train rows only):** `18,957` `inner_train` (through `2025-05-17T11:00Z`) / `8,125` `inner_val` (from `2025-05-17T11:15Z`).
- **Predeclared Curves:**
  - `unchanged_cubic_baseline`: $v_{\text{eff}} = \max(0, v)^3$
  - `hard_cap`: $v_{\text{eff}} = \min(\max(0, v), v_{\text{rated}})^3$ for $v_{\text{rated}} \in \{10, 11, 12, 13, 14\}$ m/s (plus $\{15, 16\}$ m/s for offshore `+2 m/s` offset)
  - `tanh_sat`: $v_{\text{eff}} = (v_{\text{rated}} \cdot \tanh(\max(0, v) / v_{\text{rated}}))^3$ over the same $v_{\text{rated}}$ grid.

### Inner-Val Selection (`n = 8,125`)
- **`wind_onshore`:** `unchanged_cubic_baseline` (`MAE 2,993.40`, `RMSE 5,066.41`, `Bias +1,345.14 MW`) is beaten by all saturation candidates; `tanh_sat_v11` achieves the lowest `inner_val` MAE (`2,112.35 MW`, `RMSE 2,811.71 MW`, `Bias +498.22 MW`).
- **`wind_offshore`:** `unchanged_cubic_baseline` (`MAE 5,253.65`, `RMSE 6,620.31`, `Bias +5,162.68 MW`) is beaten strongly by `tanh_sat_v10` (`MAE 1,564.35 MW`, `RMSE 2,043.91 MW`, `Bias +1,404.96 MW`).

### Holdout Results (`n = 11,607`, Refitted on All `27,082` Train Rows)

| Target | Model | Overall MAE (MW) | Overall RMSE (MW) | Overall Bias (MW) | High-Wind (`>= Train P75`) MAE (MW) | High-Wind RMSE (MW) | High-Wind Bias (MW) |
|---|---|---|---|---|---|---|---|
| `wind_onshore` (`P75 = 17,099.9 MW`, `n_high = 3,611`) | `unchanged_cubic_baseline` | `3,866.82` | `7,560.91` | `+1,273.94` | `8,309.65` | `13,038.27` | `+5,897.02` |
| `wind_onshore` | **`tanh_sat_v11`** | **`2,225.56` (`-42.4%`)** | **`2,978.01` (`-60.6%`)** | **`-766.65`** | **`3,422.15` (`-58.8%`)** | **`4,214.90` (`-67.7%`)** | **`-2,015.15`** |
| `wind_offshore` (`P75 = 4,364.6 MW`, `n_high = 4,398`) | `unchanged_cubic_baseline` | `6,378.62` | `7,416.55` | `+6,307.69` | `9,008.42` | `9,098.39` | `+9,000.48` |
| `wind_offshore` | **`tanh_sat_v10`** | **`2,126.03` (`-66.7%`)** | **`2,746.85` (`-63.0%`)** | **`+2,009.45`** | **`2,746.10` (`-69.5%`)** | **`3,336.82` (`-63.3%`)** | **`+2,683.42`** |

### Part A Recommendation: **GO**
Pure cubic $v^3$ severely overpredicts high wind speeds (`+5.9 GW` onshore high-wind bias, `+9.0 GW` offshore high-wind bias) because real wind turbines pitch/saturate above rated wind speed (`~10–12 m/s`). Smooth `tanh_sat` (`v_rated * tanh(v / v_rated)`) cuts holdout MAE by `42.4%` (onshore) and `66.7%` (offshore) and RMSE by `>60%`. Recommend **GO** for a separate Owner-approved guarded integration into `src/backend/app/calibration.py` (`wind_mode` / `v_rated` under `guarded_recalibrate()` with legacy JSON backward compatibility).

---

## Part B — Scarcity Price Curve (`> 30 ct/kWh` above `83 GW` Stack)

### Setup & Anti-Snooping Split
- **Dataset:** `14,647` joined price rows (`10,252` train / `4,395` holdout; `7,176` `inner_train` / `3,076` `inner_val`).
- **Evaluation Horizons:** `17` daily `00:00Z` 168h origins (`11,424` pairs) in `inner_val`; `39` daily `00:00Z` 168h origins (`26,208` pairs) in `holdout`.
- **Predeclared Candidates:**
  - `A1_zero_anchor_cap30` (productive `fit_three_regime_price` with `scarcity_price_ct_kwh = 30.0`)
  - Step caps: `scarcity_price_ct_kwh in {45.0, 60.0, 80.0, 100.0}`
  - Piecewise linear ramps above `STACK_CAPACITY_MW = 83,000.0 MW`: `12.0 + slope * (residual_mw - 83000) / 1000` with `slope in {2.0, 5.0, 10.0}` ct/kWh per GW.

### Root-Cause Finding: Zero Stack-Capacity Exceedances
`DEFAULT_STACK` has `83,000.0 MW` total capacity (`18 GW` lignite + `20 GW` coal + `30 GW` gas + `15 GW` imports). Across the entire `history-2024-2026.db` price dataset:

| Split | Rows `n` | Max Residual Load (MW) | Rows `> 83,000 MW` | Max Price (`ct/kWh`) | Rows `>= 30.0 ct/kWh` |
|---|---|---|---|---|---|
| `train` | `10,252` | `60,433.6` | **`0`** | `93.628` | `90` |
| `inner_val` | `3,076` | `52,844.2` | **`0`** | `50.838` | `37` |
| `holdout` | `4,395` | `61,647.6` | **`0`** | `39.993` | `39` |

Because **zero** rows ever exceed `83,000 MW`, all 8 scarcity candidates produce **bit-identical** `inner_val` predictions (`MAE 2.002611`, `RMSE 3.390224`, `Bias -1.060819 ct/kWh`), and the Owner selection rule retains `A1_zero_anchor_cap30`.

### Holdout Results (`39` Daily 168h Origins = `26,208` Pairs)
- **Overall (`n = 26,208`):** `MAE 2.130211 ct/kWh`, `RMSE 3.120101 ct/kWh`, `Bias +0.849156 ct/kWh`, `sum(|e|*0.25h) = 13,957.145 ct*h`, `sum(e^2*0.25h) = 63,783.908 ct^2*h`.
- **High Price (`>= train P90 = 14.447 ct/kWh`, `n = 2,688`):** `MAE 4.539286 ct/kWh`, `RMSE 5.660094 ct/kWh`, `Bias +0.450942 ct/kWh`.
- **Extreme Spike (`>= 30.0 ct/kWh`, `n = 270`):** `MAE 11.488707 ct/kWh`, `RMSE 11.927484 ct/kWh`, `Bias -11.488707 ct/kWh`.

### Part B Recommendation: **KEEP BASELINE**
Raising or ramping `scarcity_price_ct_kwh` above `83,000 MW` has **zero effect** on historical or holdout forecasts because actual residual load peaks at `61.6 GW`, well below `83 GW`. Real `>= 30 ct/kWh` price spikes occur inside the `50–62 GW` residual-load band (likely driven by thermal ramp constraints, cross-border tightness, or reserve scarcity rather than `83 GW` stack exhaustion). Recommend **KEEP BASELINE** for the `83 GW` scarcity parameter.
