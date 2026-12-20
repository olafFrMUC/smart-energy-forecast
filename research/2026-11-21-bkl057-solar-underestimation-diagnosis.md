# BKL-057: Offline Root-Cause Diagnosis of November Solar Underestimation & Phase Bias

- **Date:** 2026-11-21
- **Task:** `BKL-057` (`CHG-088`), read-only offline diagnosis on `src/backend/var/history-2024-2026.db`
- **Status:** LATEST-REVISED offline diagnostic study only (NOT a production change; no `src/`, `docs/`, or `BEHAVIOUR.md` files modified)
- **Immutable DB:** `src/backend/var/history-2024-2026.db` (164,438,016 bytes)
  - SHA256 before: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`
  - SHA256 after:  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`
  - Opened strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Reproducible script & tests:**
  - `scripts/offline_solar_november_diagnosis.py`
  - `scripts/test_offline_solar_november_diagnosis.py` (`5/5 PASS`)

---

## 1. Problem Statement & Productive Code Inspection

The Pi prospective archive (`36` `FINAL` captures, `15` daytime points `2026-11-15..2026-11-20`) exhibits a systematic diurnal solar error:
- `09:00` & `12:00 UTC` (`10/10` cases): underestimated by `-1.8` to `-6.2 GW` (`DAY_MAE = 3,264.0 MW`, `DAY_BIAS = -2,869.0 MW`).
- `15:00 UTC` (`4/4` cases): overestimated by `+0.3` to `+1.5 GW`.

Inspection of `src/backend/app/calibration.py`, `src/backend/app/adapters.py`, and `src/backend/app/forecast.py` reveals three structural mechanisms:
1. **H1 (`seasonal_daylight` + `monthly_weights`):** `CalibrationModel.predict()` (`calibration.py:75-76, 84`) multiplies Open-Meteo `radiation_wm2` (`shortwave_radiation`) by `seasonal_daylight = 0.75 + 0.25 * math.sin(2 * math.pi * (hour_of_year - 800) / 8760)`. In mid-November (`tm_yday ≈ 322`), `seasonal_daylight ≈ 0.508` — halving `radiation_wm2`, even though `shortwave_radiation` already encodes solar elevation and day length. `fit_candidate()` (`calibration.py:103-130`) fits a global median `scale` and per-month `monthly_weights[month]` (clamped `[0.0, 3.0]`) using unweighted ratios `observed / raw` for all `raw > 1e-9`.
2. **H2 (Preceding-hour timestamp alignment):** `OpenMeteoLiveAdapter.read()` (`adapters.py:99-115`) stores `shortwave_radiation` at the nominal hourly timestamp `t`. By Open-Meteo specification, `shortwave_radiation` at `t` is the **mean over the preceding hour `[t - 1h, t]`** (true midpoint `t - 30 min`). Both `CalibrationModel.predict()` (`calibration.py:68-70`) and `WeeklyForecaster.generate()` (`forecast.py:65`) perform nearest-neighbor lookup at `ts`. At `09:00 UTC` (rising sun), `[08:00..09:00]` is lower than instantaneous `09:00 UTC`; at `15:00 UTC` (sunset ~15:30 UTC in mid-November), `[14:00..15:00]` is still substantial while instantaneous `15:00 UTC` is near zero.
3. **H3 (`1 - cloud_cover_pct / 150` + regional weights):** `CalibrationModel.predict()` (`calibration.py:84`) multiplies `radiation_wm2` by `(1 - cloud_cover_pct / 150)`. However, Open-Meteo `shortwave_radiation` is already **all-sky** surface irradiance (cloud attenuation is already included). At ~75% November cloud cover, `1 - 75/150 = 0.50` halves already-attenuated irradiance again.

---

## 2. Dataset & Chronological Split

- Joined `energy-charts` `solar` (15-min) and 5 onshore `REGION_COORDINATES` `open-meteo` (`radiation`, `cloud_cover`, hourly) rows: **`38,689` total rows**.
- Chronological 70/30 split (`chronological_split`):
  - **Train (`70%`):** `27,082` rows (`2024-11-01T00:00:00+00:00` .. `2025-08-10T02:15:00+00:00`), including `nov_train_rows = 2,880` (November 2024).
  - **Holdout (`30%`):** `11,607` rows (`2025-08-10T02:30:00+00:00` .. `2025-12-09T00:00:00+00:00`), including `nov_holdout_rows = 2,880` (November 2025; `1,200` daytime `07:00..16:45 UTC` rows; `30` exact `:00Z` rows each at `09:00Z`, `12:00Z`, `15:00Z`).

---

## 3. Quantified Results (November 2025 Holdout & Full Holdout)

All errors are `pred - obs` in **MW** (negative bias = underestimation, positive bias = overestimation).

### 3.1 November 2025 Holdout (`n = 2,880` total; `n = 1,200` daytime `07–16Z`; `n = 30` per `:00Z` hour)

| Variant | `scale` | `nov_w` | Day `07-16Z` MAE | Day `07-16Z` Bias | `09:00Z` Bias | `12:00Z` Bias | `15:00Z` Bias | `15:00Z` MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_default` | `1.0000` | `1.0000` | `3,626.76` | `-3,033.07` | `-5,670.05` | `-5,275.04` | `+1,416.87` | `1,416.87` |
| `baseline_fitted_prod` | `0.7808` | `1.6435` | `3,058.95` | `-1,888.59` | `-4,446.90` | `-3,211.46` | `+2,039.61` | `2,039.61` |
| `h1_no_seasonal_default` | `1.0000` | `1.0000` | `3,166.65` | `+915.74` | `-1,447.00` | `+1,837.01` | `+3,568.17` | `3,568.17` |
| `h1_no_seasonal_fitted` | `0.6642` | `0.9728` | `3,067.88` | `-1,912.17` | `-4,470.29` | `-3,259.10` | `+2,028.49` | `2,028.49` |
| `h2_linear_unshifted_default` | `1.0000` | `1.0000` | `3,504.15` | `-3,034.59` | `-5,670.05` | `-5,275.04` | `+1,416.87` | `1,416.87` |
| `h2_shift30m_default` | `1.0000` | `1.0000` | `3,188.94` | `-3,053.67` | `-4,623.79` | `-5,861.40` | `+425.35` | **`481.81`** |
| `h2_shift30m_fitted` | `0.7062` | `1.6831` | **`2,602.73`** | `-2,295.40` | `-3,611.96` | `-4,597.76` | `+653.10` | `660.14` |
| `h3_no_cloud_default` | `1.0000` | `1.0000` | **`2,589.16`** | **`+410.48`** | `-2,132.34` | `+1,344.60` | `+2,943.73` | `2,943.73` |
| `h3_no_cloud_fitted` | `0.4789` | `1.4241` | `2,952.89` | `-1,969.84` | `-4,630.95` | `-3,077.87` | `+1,758.84` | `1,758.84` |
| `h3_uniform_weights_fitted` | `0.7893` | `1.7681` | `3,018.64` | `-1,665.54` | `-4,075.79` | `-2,756.21` | `+2,014.52` | `2,014.52` |
| `no_seasonal_no_cloud_default` | `1.0000` | `1.0000` | `8,108.07` | `+7,718.49` | `+5,545.26` | `+14,913.59` | `+6,589.46` | `6,589.46` |
| `no_seasonal_no_cloud_fitted` | `0.4096` | `0.8419` | `2,947.56` | `-1,973.24` | `-4,632.31` | `-3,087.23` | `+1,759.87` | `1,759.87` |
| `no_seasonal_no_cloud_shift` | `1.0000` | `1.0000` | `7,647.80` | `+7,642.67` | `+9,460.21` | `+12,645.42` | `+3,316.17` | `3,316.17` |
| `no_seasonal_no_cloud_shift_fitted` | `0.3815` | `0.8197` | `2,657.12` | `-2,472.08` | `-3,906.88` | `-4,679.06` | `+499.40` | **`543.09`** |

### 3.2 Full Holdout (`Aug–Dec 2025`, `n = 11,607` total; `n = 4,840` daytime `07–16Z`)

| Variant | All-Hours MAE | All-Hours Bias | Day `07–16Z` MAE | Day `07–16Z` Bias |
|---|---:|---:|---:|---:|
| `baseline_default` | `2,472.31` | `-1,032.17` | `5,323.05` | `-2,472.42` |
| `baseline_fitted_prod` | `2,746.63` | `-1,459.22` | `5,982.24` | `-3,449.44` |
| `h1_no_seasonal_fitted` | `2,293.56` | `-291.97` | `4,884.08` | `-753.72` |
| `h2_shift30m_default` | `2,073.53` | `-1,030.49` | `4,652.97` | `-2,616.55` |
| `h3_no_cloud_fitted` | `2,445.60` | `-1,863.40` | `5,276.93` | `-4,307.11` |
| `no_seasonal_no_cloud_fitted` | `1,793.16` | `-687.19` | `3,712.37` | `-1,580.02` |
| `no_seasonal_no_cloud_shift_fitted` | **`1,358.02`** | `-1,077.86` | **`3,062.81`** | `-2,611.71` |

---

## 4. Root-Cause Ranking & Explanation

1. **Exact reproduction of the Pi failure signature:** `baseline_default` on November 2025 (`daytime MAE = 3,626.76 MW`, `daytime Bias = -3,033.07 MW`, `09:00Z = -5,670 MW`, `12:00Z = -5,275 MW`, `15:00Z = +1,417 MW`) reproduces the Pi prospective archive (`DAY_MAE = 3,264.0 MW`, `DAY_BIAS = -2,869.0 MW`, `09:00/12:00Z = -1.8..-6.2 GW`, `15:00Z = +0.3..+1.5 GW`) directly.
2. **Rank 1 — H3 + H1 double damping (Primary underestimation driver):**
   - Both `(1 - cloud_cover / 150)` (**H3**, ~0.50x in cloudy Nov) and `seasonal_daylight` (**H1**, ~0.508x in mid-Nov) damp an Open-Meteo `shortwave_radiation` input that already includes cloud attenuation and solar elevation/day length — reducing raw solar to ~0.25x of physical irradiance.
   - Removing either one alone (`h3_no_cloud_default`, `h1_no_seasonal_default`) eliminates the `-3,033 MW` November daytime underestimation (`+410 MW` and `+916 MW` bias).
   - Removing both without recalibration (`scale=1.0`) overpredicts (`+7,718 MW` Nov daytime bias) because `130 GW` is an upper capacity bound while the effective national midday ratio `observed / (130 * GHI/1000)` is `~0.396` (Nov 2024: `9,466.3 MW / (130 * 183.83)`) to `~0.498` (Nov 2025: `12,562.8 MW / (130 * 193.91)`).
   - Current `baseline_fitted_prod` tries to patch the double damping via `nov_monthly_weight = 1.6435`, which slightly helps November (`3,627 -> 3,059 MW`) but **degrades** `full_holdout` MAE (`2,472 -> 2,747 MW`, `+11.1%` worse than default). By contrast, removing both double-dampings and fitting (`no_seasonal_no_cloud_fitted`) drops `full_holdout` MAE by **`-27.5%`** (`1,793.16 MW`), and adding the 30-min shift (`no_seasonal_no_cloud_shift_fitted`) drops `full_holdout` MAE by **`-45.1%`** (`1,358.02 MW`).
3. **Rank 2 — H2 preceding-hour timestamp lag (Primary `15:00 UTC` overestimation & morning lag driver):**
   - Pure unshifted linear interpolation (`h2_linear_unshifted_default`) leaves `:00Z` hours (`09:00Z`, `12:00Z`, `15:00Z`) unchanged.
   - Shifting evaluation by `+30 min` (`h2_shift30m_default`, aligning `[t-1h, t]` midpoints `t-30m` with `t`) cuts `15:00Z` MAE in November by **`-66.0%`** (`1,416.87 -> 481.81 MW`, bias `+1,416.87 -> +425.35 MW`) and reduces `09:00Z` underestimation by `+1,046 MW` (`-5,670.05 -> -4,623.79 MW`).
   - In `no_seasonal_no_cloud_shift_fitted`, `15:00Z` MAE drops by **`-73.4%`** vs `baseline_fitted_prod` (`2,039.61 -> 543.09 MW`).
4. **Rank 3 — Secondary: `fit_candidate()` twilight ratio bias & regional weights:**
   - Even after removing H1+H2+H3, `no_seasonal_no_cloud_shift_fitted` still has `-2,472 MW` November daytime bias because `fit_candidate()` computes an **unweighted median** of `obs / raw` over all `raw > 1e-9` (heavily skewed downward by low-irradiance sunrise/sunset hours where `obs ≈ 0`), yielding `0.3815 * 0.8197 = 0.3127` instead of Nov-2024's true midday ratio `0.3961` or Nov-2025's `0.4984` (+25.8% YoY solar capacity + weather).
   - Uniform regional weights (`h3_uniform_weights_fitted`) change November daytime MAE by only `-1.3%` (`3,058.95 -> 3,018.64 MW`), confirming regional weights are minor.

---

## 5. Candidate Fix Recommendations (for a subsequent Owner-approved unit)

1. **Remove double-damping in `CalibrationModel.predict()` (`solar_form = "physical_capacity_v3"`):**
   - Drop `seasonal_daylight` and `(1 - cloud_cover_pct / 150)` from `raw["solar"]` since Open-Meteo `shortwave_radiation` is already all-sky GHI.
2. **Align Open-Meteo preceding-hour `shortwave_radiation` (`+30 min` midpoint interpolation):**
   - Interpolate `radiation_wm2` at `ts + 30 min` (or shift Open-Meteo radiation timestamps by `-30 min` on ingestion/lookup) to eliminate the `15:00 UTC` sunset overestimation and `09:00 UTC` sunrise lag.
3. **Replace unweighted median ratio in `fit_candidate()` with irradiance-weighted / least-squares (or daytime-filtered MAE/ridge) fitting:**
   - Weighting by `raw` (or `sum(obs * raw) / sum(raw^2)` / ridge on daytime rows) prevents near-zero twilight hours from biasing `scale` and `monthly_weights` downward.
4. **Validate via `guarded_recalibrate()` + Pi prospective archive:**
   - Evaluate any `physical_capacity_v3` candidate strictly on chronological holdout and prospective `FINAL` captures before activation.
