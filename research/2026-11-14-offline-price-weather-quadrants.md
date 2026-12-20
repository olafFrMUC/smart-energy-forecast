# BKL-051: Offline 4-Quadrant Weather Evaluation of Productive `A1_zero_anchor`

**Date:** 2026-11-15  
**Unit:** `BKL-051`  
**Status:** Offline evaluation complete (`in-progress`, awaiting independent strong review)  
**Script:** `scripts/offline_price_weather_quadrants.py`  
**Tests:** `scripts/test_offline_price_weather_quadrants.py` (5/5 fail-first unit tests PASS)

## Explicit Methodological & Honesty Disclaimer

- **LATEST-REVISED offline historical ablation only.** Evaluated on `src/backend/var/history-2024-2026.db` (`164,438,016` bytes, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`, opened strictly with `mode=ro` and `PRAGMA query_only=ON`; SHA256 verified identical before and after).
- **NOT a point-in-time operational skill proof.** The database contains latest-revised historical realizations rather than as-issued weather/load forecast vintages (`BKL-040`/`BKL-042` remain `blocked`).
- **Actual productive functions evaluated:** `fit_three_regime_price` (`three_regime_zero_anchor`, `Q=(0.15, 0.85)`, `low_cutoff=8065.10 MW`, `high_cutoff=39869.90 MW`, `alpha_normal=1000.0`, `alpha_extreme=500.0`, `anchor_weight=0.0`) + `compute_causal_regime_contexts` + `predict_price_with_context` vs. `fit_merit_order` (`residual_merit_order`, `unchanged_baseline`) from `src/backend/app/load_price.py`.
- **Exact `BKL-048`/`BKL-049` chronological split & causal prediction:** `10,252` training rows; `39` daily `00:00Z` 168h origins (`2025-10-25T00:00:00Z` to `2025-12-02T00:00:00Z`, `26,208` pairs) inside the `4,395`-row holdout, using strictly causal `predict_load(ts)` and `<= origin_ts` context (`[origin_ts - 24h, origin_ts]`) with zero future leakage.
- **Training-only weather thresholds (zero holdout snooping):**
  - `wind_total = wind_onshore + wind_offshore`: training `P50` = **`12,211.60 MW`** (`n_train = 10,252`).
  - `solar`: training `P50` over positive-solar training rows (`solar > 0`) = **`5,147.00 MW`** (`n_solar_pos = 7,300 / 10,252`), preventing nighttime `0.0` rows from collapsing the solar threshold.
  - Partition (`<=` vs `>`): mutually exclusive and collectively exhaustive across all `26,208` holdout pairs (`6,089 + 14,316 + 1,701 + 4,102 = 26,208`, 100.0%).

## Overall 168h Summary (`39` origins, `26,208` pairs)

- **`unchanged_baseline` (`fit_merit_order`):** MAE `2.354563 ct/kWh`, RMSE `3.270350 ct/kWh`, Bias `-0.527080 ct/kWh`, `sum(|e|*0.25h) = 15427.094`, `sum(e^2*0.25h) = 70074.869`, 672-pt runtime `17.741 ms` median / `19.071 ms` mean.
- **Productive `A1_zero_anchor` (`fit_three_regime_price`):** MAE **`1.863740 ct/kWh`** (**`-20.85%`**), RMSE **`2.906041 ct/kWh`** (**`-11.14%`**), Bias **`-0.466531 ct/kWh`**, `sum(|e|*0.25h) = 12211.222` (**`-20.85%`**), `sum(e^2*0.25h) = 55332.143` (**`-21.04%`**), 672-pt runtime `52.147 ms` median / `55.063 ms` mean.

## 4-Quadrant Overall 168h Results (`26,208` pairs)

| Quadrant | `n` | Base MAE | Prod MAE | MAE Delta | Base RMSE | Prod RMSE | RMSE Delta | Base Bias | Prod Bias | Base `sum(\|e\|*0.25h)` | Prod `sum(\|e\|*0.25h)` | Base `sum(e^2*0.25h)` | Prod `sum(e^2*0.25h)` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `low_wind_low_solar` | 6,089 | 3.419687 | **2.678507** | **-21.67%** | 4.656290 | **4.153579** | **-10.80%** | +0.912649 | **+0.340067** | 5205.618 | **4077.357** | 33003.954 | **26262.192** |
| `high_wind_low_solar` | 14,316 | 1.943435 | **1.499135** | **-22.86%** | 2.418250 | **2.115331** | **-12.53%** | -0.855084 | **-0.569497** | 6955.553 | **5365.403** | 20929.749 | **16014.682** |
| `low_wind_high_solar` | 1,701 | 2.705170 | **2.286036** | **-15.49%** | 4.493410 | **4.193584** | **-6.67%** | **+0.156064** | -0.329691 | 1150.373 | **972.137** | 8586.108 | **7478.509** |
| `high_wind_high_solar` | 4,102 | 2.062945 | **1.751658** | **-15.09%** | 2.714258 | **2.331971** | **-14.08%** | -1.802759 | **-1.361237** | 2115.550 | **1796.325** | 7555.058 | **5576.760** |
| **All (`168h`)** | **26,208** | 2.354563 | **1.863740** | **-20.85%** | 3.270350 | **2.906041** | **-11.14%** | -0.527080 | **-0.466531** | 15427.094 | **12211.222** | 70074.869 | **55332.143** |

## Per-Quadrant Horizon-Bucket Breakdown (`0-24h`, `24-72h`, `72-168h`)

| Quadrant | Bucket | `n` | Base MAE | Prod MAE | MAE Delta | Base RMSE | Prod RMSE | RMSE Delta | Base Bias | Prod Bias | Base `sum(\|e\|*0.25h)` | Prod `sum(\|e\|*0.25h)` | Base `sum(e^2*0.25h)` | Prod `sum(e^2*0.25h)` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `low_wind_low_solar` | `0-24h` | 706 | 3.322037 | **2.558473** | **-22.98%** | 4.716442 | **4.229172** | **-10.33%** | +0.589690 | **-0.055406** | 586.339 | **451.571** | 3926.212 | **3156.861** |
| `low_wind_low_solar` | `24-72h` | 1,647 | 3.421748 | **2.637341** | **-22.92%** | 4.708743 | **4.182408** | **-11.18%** | +0.722737 | **+0.129599** | 1408.905 | **1085.925** | 9129.429 | **7202.553** |
| `low_wind_low_solar` | `72-168h` | 3,736 | 3.437231 | **2.719337** | **-20.89%** | 4.621465 | **4.126321** | **-10.71%** | +1.057401 | **+0.507584** | 3210.374 | **2539.861** | 19948.314 | **15902.778** |
| `high_wind_low_solar` | `0-24h` | 2,163 | 1.977959 | **1.532765** | **-22.51%** | 2.468080 | **2.159097** | **-12.52%** | -1.005730 | **-0.685636** | 1069.581 | **828.842** | 3293.936 | **2520.815** |
| `high_wind_low_solar` | `24-72h` | 4,134 | 2.013749 | **1.542441** | **-23.40%** | 2.509323 | **2.173366** | **-13.39%** | -0.969022 | **-0.638803** | 2081.209 | **1594.113** | 6507.641 | **4881.757** |
| `high_wind_low_solar` | `72-168h` | 8,019 | 1.897874 | **1.467738** | **-22.66%** | 2.356035 | **2.072644** | **-12.03%** | -0.755712 | **-0.502441** | 3804.762 | **2942.448** | 11128.173 | **8612.110** |
| `low_wind_high_solar` | `0-24h` | 219 | 2.862404 | **2.331778** | **-18.54%** | 4.705217 | **4.363153** | **-7.27%** | **+0.056475** | -0.568541 | 156.717 | **127.665** | 1212.114 | **1042.281** |
| `low_wind_high_solar` | `24-72h` | 478 | 2.707354 | **2.263267** | **-16.40%** | 4.520850 | **4.204655** | **-6.99%** | **+0.112144** | -0.396554 | 323.529 | **270.460** | 2442.351 | **2112.655** |
| `low_wind_high_solar` | `72-168h` | 1,004 | 2.669833 | **2.286899** | **-14.34%** | 4.432604 | **4.150348** | **-6.37%** | **+0.198697** | -0.245759 | 670.128 | **574.012** | 4931.643 | **4323.572** |
| `high_wind_high_solar` | `0-24h` | 656 | 2.297651 | **1.898876** | **-17.36%** | 2.944571 | **2.458530** | **-16.51%** | -2.064533 | **-1.544168** | 376.815 | **311.416** | 1421.962 | **991.276** |
| `high_wind_high_solar` | `24-72h` | 1,229 | 2.211333 | **1.828600** | **-17.31%** | 2.887304 | **2.417715** | **-16.26%** | -1.962472 | **-1.449937** | 679.432 | **561.837** | 2561.397 | **1795.983** |
| `high_wind_high_solar` | `72-168h` | 2,217 | 1.911237 | **1.665443** | **-12.86%** | 2.538543 | **2.243419** | **-11.63%** | -1.636763 | **-1.257938** | 1059.303 | **923.072** | 3571.698 | **2789.501** |

## Findings

1. **Uniform improvement across all 4 weather quadrants and all 12 quadrant-by-horizon cells:** The productive `A1_zero_anchor` (`fit_three_regime_price`) outperforms `fit_merit_order` on MAE, RMSE, `sum(|e|*0.25h)`, and `sum(e^2*0.25h)` in every single quadrant and every horizon bucket (`0-24h`, `24-72h`, `72-168h`).
2. **Largest absolute & relative gains in low-solar regimes:** `high_wind_low_solar` (`-22.86%` MAE, `-12.53%` RMSE, `n=14,316`) and `low_wind_low_solar` (`-21.67%` MAE, `-10.80%` RMSE, `n=6,089`; Dunkelflaute & Nacht, cutting MAE from `3.42` to `2.68 ct/kWh` and bias from `+0.91` to `+0.34 ct/kWh`).
3. **High-solar regimes also improve substantially:** `low_wind_high_solar` (`-15.49%` MAE, `-6.67%` RMSE, `n=1,701`) and `high_wind_high_solar` (`-15.09%` MAE, `-14.08%` RMSE, `-26.19%` squared-error integral, `n=4,102`).
4. **No horizon degradation:** Gains hold across `0-24h`, `24-72h`, and `72-168h` without the `72-168h` stale-anchor drift observed earlier in `BKL-048` (`anchor_weight=0.75`).
