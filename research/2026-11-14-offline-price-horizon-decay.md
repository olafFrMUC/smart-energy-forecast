# BKL-049: Offline 168h Evaluation of A1+A2 with Horizon-Decaying Anchor

**Date:** 2026-11-14  
**Unit:** `BKL-049`  
**Status:** Offline evaluation complete (awaiting independent strong review)  
**Script:** `scripts/offline_price_horizon_decay.py`  
**Tests:** `scripts/test_offline_price_horizon_decay.py` (5/5 fail-first unit tests PASS)

## Explicit Methodological & Honesty Disclaimer

- **LATEST-REVISED offline historical ablation only.** Evaluated on `src/backend/var/history-2024-2026.db` (`164,438,016` bytes, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`, opened strictly with `mode=ro` and `PRAGMA query_only=ON`; SHA256 verified identical before and after).
- **NOT a point-in-time operational skill proof.** The database contains latest-revised historical realizations rather than as-issued weather/load forecast vintages (`BKL-040`/`BKL-042` remain `blocked`).
- **Strict anti-snooping selection:** All `15` predeclared candidates (`unchanged_baseline`, `A1_zero_anchor` `w=0.0`, `A1_A2_constant_0.75`, and `12` linear-decay schedules `w(h) = w0 * max(0.0, 1.0 - h / H_decay)` with `w0 in {0.5, 0.75, 1.0}`, `H_decay in {24.0, 48.0, 72.0, 96.0}`) were evaluated **strictly on 168h single-origin horizons inside `inner_val` (`3,076` rows of the `10,252` training rows)** with zero holdout access.
- **Owner-directed selection criterion:** Select the candidate with the **lowest `inner_val` overall MAE** (`sum(|e|*0.25h)`) among candidates whose `inner_val` **overall RMSE** (`e^2*0.25h`) is `<= unchanged_baseline` overall RMSE, with **no sub-regime veto**.
- **Strict `<= origin_ts` causality:** For every 168h forecast (`[origin_ts + 15m, origin_ts + 168h]`), the 7d anchor uses exclusively realized prices in `[origin_ts - 7d, origin_ts]`.

## Inner-Validation Selection (`17` daily `00:00Z` origins, `11,424` pairs)

- `inner_train`: `7,176` rows; `inner_val`: `3,076` rows (`2025-10-01T00:00:00Z` to `2025-10-17T00:00:00Z`, `17` complete 168h origins = `11,424` pairs).

| Candidate | `RMSE <= Base` | Overall MAE (`ct/kWh`) | Overall RMSE (`ct/kWh`) | Bias (`ct/kWh`) | `sum(\|e\|*0.25h)` (`ct/kWh*h`) | `sum(e^2*0.25h)` (`(ct/kWh)^2*h`) |
|---|---:|---:|---:|---:|---:|---:|
| `unchanged_baseline` | True | 2.507120 | 3.503550 | +0.277791 | 7160.335 | 35057.002 |
| **`A1_zero_anchor` (`w0=0.0`, WINNER)** | **True** | **1.892519** | **3.054912** | -0.113366 | **5405.035** | **26653.584** |
| `A1_A2_decay_w0.5_H24` | True | 1.892570 | 3.056089 | -0.111094 | 5405.179 | 26674.127 |
| `A1_A2_decay_w0.75_H24` | True | 1.892875 | 3.056893 | -0.109958 | 5406.051 | 26688.156 |
| `A1_A2_decay_w1.0_H24` | True | 1.893368 | 3.057839 | -0.108822 | 5407.460 | 26704.690 |
| `A1_A2_decay_w0.5_H48` | True | 1.893570 | 3.058006 | -0.108798 | 5408.035 | 26707.594 |
| `A1_A2_decay_w0.75_H48` | True | 1.894556 | 3.059985 | -0.106514 | 5410.851 | 26742.173 |
| `A1_A2_decay_w0.5_H72` | True | 1.894814 | 3.059882 | -0.106502 | 5411.588 | 26740.385 |
| `A1_A2_decay_w1.0_H48` | True | 1.895888 | 3.062251 | -0.104230 | 5414.656 | 26781.802 |
| `A1_A2_decay_w0.5_H96` | True | 1.896186 | 3.061670 | -0.104206 | 5415.506 | 26771.640 |
| `A1_A2_decay_w0.75_H72` | True | 1.896630 | 3.063016 | -0.103070 | 5416.774 | 26795.177 |
| `A1_A2_decay_w1.0_H72` | True | 1.898950 | 3.066579 | -0.099638 | 5423.400 | 26857.562 |
| `A1_A2_decay_w0.75_H96` | True | 1.898971 | 3.065912 | -0.099626 | 5423.461 | 26845.876 |
| `A1_A2_decay_w1.0_H96` | True | 1.902367 | 3.070726 | -0.095045 | 5433.161 | 26930.250 |
| `A1_A2_constant_0.75` | True | 1.938260 | 3.094872 | -0.065148 | 5535.671 | 27355.426 |

**Inner-Val Finding:** `A1_zero_anchor` (`w0 = 0.0`, pure `A1` 3-regime structure + weekday/weekend-hour & month offsets without 7d anchor) achieves the lowest `inner_val` overall MAE (`1.892519`) AND lowest `inner_val` overall RMSE (`3.054912`). Both overall MAE and overall RMSE degrade monotonically as `w0` or `H_decay` increases.

## Once-Only 168h Holdout Evaluation (`39` origins, `26,208` pairs)

Refitted on all `10,252` training rows (`train_p90 = 14.447 ct/kWh`) and evaluated once on `39` daily `00:00Z` origins (`2025-10-25T00:00:00Z` to `2025-12-02T00:00:00Z`, `26,208` pairs):

| Model | Overall MAE | Overall RMSE | Overall Bias | `sum(\|e\|*0.25h)` (`ct/kWh*h`) | `sum(e^2*0.25h)` (`(ct/kWh)^2*h`) | Neg MAE (`n=96`) | High MAE (`n=2688`) | Evening MAE (`n=4368`) | 672-pt Median / Mean (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `unchanged_baseline` | 2.354563 | 3.270350 | -0.527080 | 15427.094 | 70074.869 | 3.014707 | **4.485442** | 2.654116 | **16.019 / 16.430** |
| **`A1_zero_anchor` (`w=0.0`, WINNER)** | **1.863112** | **2.906360** | -0.456487 | **12207.108** | **55344.280** | 2.426448 | 4.621315 | **2.289576** | 33.028 / 33.699 |
| `A1_A2_constant_0.75` (`w=0.75`) | 2.024256 | 3.001839 | **+0.109661** | 13262.928 | 59040.319 | **1.574643** | 4.663498 | 2.504915 | 69.996 / 70.547 |

### Horizon-Bucket Breakdown (`0-24h`, `24-72h`, `72-168h`)

| Bucket | Model | Overall MAE | Overall RMSE | Overall Bias | Neg MAE | High MAE | Evening MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| `0-24h` (`n=3744`) | `unchanged_baseline` | 2.339158 | 3.244691 | -0.828269 | 3.233346 | 5.029981 | 2.585352 |
| `0-24h` | `A1_zero_anchor` | 1.832671 | 2.872536 | -0.640063 | 2.558778 | 5.088114 | 2.234008 |
| `0-24h` | `A1_A2_constant_0.75` | **1.762489** | **2.709135** | **-0.073915** | **1.728161** | **4.622292** | **2.212593** |
| `24-72h` (`n=7488`) | `unchanged_baseline` | 2.400147 | 3.320554 | -0.690954 | 3.276057 | 4.659446 | 2.671987 |
| `24-72h` | `A1_zero_anchor` | **1.876248** | 2.922882 | -0.587458 | 2.638652 | 4.684281 | **2.271753** |
| `24-72h` | `A1_A2_constant_0.75` | 1.921006 | **2.892700** | **-0.021310** | **1.786791** | **4.474595** | 2.387807 |
| `72-168h` (`n=14976`) | `unchanged_baseline` | 2.335622 | 3.251390 | -0.369846 | 1.334746 | **4.317078** | 2.662372 |
| `72-168h` | `A1_zero_anchor` | **1.864154** | **2.906482** | -0.345107 | 1.220577 | 4.513827 | **2.312379** |
| `72-168h` | `A1_A2_constant_0.75` | 2.141323 | 3.122596 | **+0.221041** | **0.294808** | 4.751345 | 2.636550 |

## Recommendation under Owner-Directed Overall-Integral Criterion

- **Recommendation: `GO FOR GUARDED PRODUCT INTEGRATION` of the inner-val winner `A1_zero_anchor` (`w=0.0`, i.e., `A1` 3-regime structure without 7d anchor) — NOT constant or decaying 7d anchor.**
  1. On `inner_val` (`17` 168h origins), `A1_zero_anchor` strictly outperforms every decaying anchor schedule (`w0 in {0.5, 0.75, 1.0}`, `H_decay in {24, 48, 72, 96}`) and constant `w=0.75` on both overall MAE and overall RMSE.
  2. On the untouched `39`-origin (`26,208`-pair) holdout, `A1_zero_anchor` reduces overall MAE by **`-20.9%`** (`2.354563 -> 1.863112 ct/kWh`), `|e|*dt` integral by **`-20.9%`** (`15,427.094 -> 12,207.108 ct/kWh*h`), overall RMSE by **`-11.1%`** (`3.270350 -> 2.906360 ct/kWh`), and `e^2*dt` integral by **`-21.0%`** (`70,074.869 -> 55,344.280 (ct/kWh)^2*h`), while also improving `negative_price` (`-19.5%`) and `evening_peak` (`-13.7%`).
  3. Under the Owner's explicit directive (overall deviation / error integrals are decisive; no veto from isolated sub-regime regressions), the `+3.0%` `high_price` difference (`4.485442 -> 4.621315`) does not block integration.
  4. CPU runtime is `33.028 ms` median (`33.699 ms` mean) per 672-point run locally, with zero 7d anchor history lookup required.
  5. **Boundary:** Remains a **LATEST-REVISED** offline ablation; any subsequent product integration must be a separate Owner-approved task behind `guarded_recalibrate` / shadow validation.
