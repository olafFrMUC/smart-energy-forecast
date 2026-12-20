# BKL-044: Offline latest-revised ablation of price structure features (Iteration 2)

- Date: 2026-11-14
- Status: `in-progress` (awaiting independent strong review)
- Honesty class: **LATEST-REVISED offline historical ablation** (same class as `BKL-037` / `BKL-043`). `src/backend/var/history-2024-2026.db` lacks `published_at`, `final_at`, `revision_id` and original as-issued predictor lineage; this is NOT a point-in-time operational skill proof.
- Reproducible script: `python scripts/offline_price_iteration2.py`
- Focused unit tests: `python -m pytest scripts/test_offline_price_iteration2.py` (5/5 PASS)

## 1. Immutable Data & Anti-Snooping Split Discipline

- Database: `src/backend/var/history-2024-2026.db` (`164,438,016` bytes)
- Read-only enforcement: `mode=ro` + `PRAGMA query_only=ON`
- SHA256 before run: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`
- SHA256 after run: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` (unchanged)
- Dataset (identical `14,647` joined price rows as `BKL-043`):
  - Outer Train (70% earliest): `10,252` rows (`2024-11-01T00:00:00+00:00` .. `2025-10-24T05:15:00+00:00`)
    - Inner Train (70% earliest of Outer Train): `7,176` rows (`2024-11-01T00:00:00+00:00` .. `2025-08-26T23:00:00+00:00`)
    - Inner Validation (30% strictly later of Outer Train): `3,076` rows (`2025-08-27T00:00:00+00:00` .. `2025-10-24T05:15:00+00:00`)
    - Inner-train P90 high-price threshold: `14.648 ct/kWh`
  - Outer Holdout (30% strictly later, untouched during selection): `4,395` rows (`2025-10-24T05:30:00+00:00` .. `2025-12-09T00:00:00+00:00`)
  - Outer-train P90 high-price threshold: `14.447 ct/kWh`

## 2. Predeclared Candidates (Zero Future Target Leakage)

All candidates reuse only the causal `[t - 24h, t]` residual-load spread/deviation, `1h`/`3h` ramps, and 6-region north-south wind features from `BKL-043`, removing the unregularized quadratic terms (`surplus_sq`, `scarcity_sq`):

1. `structure_linear_v2`: 9 features (`1.0`, `merit`, `res/10000`, `spread_24h`, `dev_24h`, `ramp_1h`, `ramp_3h`, `wind_diff`, `wind_log_ratio`), OLS (`linear_regression`), plus hour/month offsets.
2. `structure_ridge_v2`: same 9 linear features with L2 Ridge regularization on standardized non-intercept features (`alpha` grid: `0.1, 1.0, 10.0, 50.0, 100.0, 500.0, 1000.0`).
3. `structure_capped_hinge_v2`: 11 features adding `surplus_hinge = min(2.0, max(0.0, -res_i) / 10000.0)` and `scarcity_hinge = min(2.0, max(0.0, res_i - 45000.0) / 10000.0)` (capped at 2.0 to prevent quadratic explosion) with Ridge L2 (`alpha` grid: `0.0, 0.1, 1.0, 10.0, 50.0, 100.0, 500.0, 1000.0`).

Predeclared selection rule on `inner_val`: select the `(variant, alpha)` with lowest `inner_val` `overall` MAE among candidates that do not worsen `negative_price` or `high_price` MAE vs `inner_val` baseline; if none qualify on both extreme regimes simultaneously, fall back to lowest `inner_val` `overall` MAE.

## 3. Inner-Validation Selection Results (`N = 3,076`, Holdout Untouched)

| Model | Alpha | Overall MAE | Neg-Price MAE (`n=217`) | High-Price MAE (`n=258`) | Evening-Peak MAE (`n=508`) |
|---|---:|---:|---:|---:|---:|
| `baseline` (`fit_merit_order`) | - | 2.360682 | **1.155607** | 4.958560 | 3.636761 |
| `structure_linear_v2` | - | 2.285253 | 1.265512 | 4.992093 | 3.678345 |
| `structure_ridge_v2` (best overall) | 1000.0 | 2.104183 | 1.453311 | 5.181282 | 3.690790 |
| `structure_capped_hinge_v2` | 0.0 | 1.997560 | 2.111359 | 4.643103 | 3.107893 |
| `structure_capped_hinge_v2` | 100.0 | 1.963471 | 2.053783 | **4.636081** | **3.102663** |
| `structure_capped_hinge_v2` | 500.0 | 1.908083 | 1.979634 | 4.654643 | 3.118195 |
| **`structure_capped_hinge_v2` (selected)** | **1000.0** | **1.888414** | 1.988994 | 4.716106 | 3.143729 |

- **Inner-validation finding:** None of the 16 predeclared `(variant, alpha)` candidates beat the inner-validation baseline on `negative_price` (`1.155607 ct/kWh`, `n=217`), so `qualified_both_extremes = false`. Under the predeclared fallback rule, **`structure_capped_hinge_v2` (`alpha = 1000.0`)** was selected (`overall` MAE `1.888414 ct/kWh`, RMSE `2.864322 ct/kWh`).

## 4. Final Holdout Evaluation (`N = 4,395`, Refit on Full `10,252` Train Rows)

| Regime | N | Baseline MAE | `structure_capped_hinge_v2` (`alpha=1000`) MAE | `BKL-043` `v1` MAE (ref) | Baseline RMSE | Winner RMSE | Baseline Bias | Winner Bias |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Overall | 4,395 | 2.384084 | **1.890719** | 2.055063 | 3.243088 | **2.861064** | -0.689809 | -0.576667 |
| Negative price (`< 0`) | 50 | **3.113627** | 3.867651 | 4.846731 | **3.471465** | 4.358585 | -3.113627 | -3.687686 |
| High price (`>= 14.447`) | 420 | **4.317078** | 4.543732 | 4.666375 | **6.546301** | 6.672015 | -2.798245 | -2.904782 |
| Evening peak (`17-20h Berlin`) | 736 | 2.618674 | **2.119111** | 2.207748 | 3.600932 | **3.288477** | +0.446961 | -0.453956 |

### Pi-lightweight runtime footprint (50 runs x 672 points, local CPU)
- Baseline `fit_merit_order` inference: **15.850 ms** median (15.979 ms mean) per 672-point run
- Winner `structure_capped_hinge_v2` inference: **33.790 ms** median (34.614 ms mean) per 672-point run
- Assessment: ~34 ms per weekly forecast is lightweight enough for Raspberry Pi 5.

## 5. Honest Recommendation: **ITERATE / DO NOT INTEGRATE AS-IS**

- Compared to `BKL-043` (`price_structure_v1`), removing the unbounded quadratic terms and adding capped hinges + Ridge regularization (`alpha=1000`) improves **all four** metrics on holdout: overall MAE drops further (`2.055 -> 1.891 ct/kWh`, **-20.7%** vs baseline), evening peak improves (`2.208 -> 2.119 ct/kWh`, **-19.1%** vs baseline), negative-price error drops by `-0.98 ct/kWh` (`4.847 -> 3.868 ct/kWh`), and high-price error drops (`4.666 -> 4.544 ct/kWh`).
- **However**, both extreme regimes still regress relative to the unchanged baseline (`negative_price`: `3.114 -> 3.868 ct/kWh`, `+24.2%`; `high_price`: `4.317 -> 4.544 ct/kWh`, `+5.2%`), and on inner validation no linear/ridge/capped-hinge candidate avoided `negative_price` regression.
- **Recommendation:** Do **not** integrate `structure_capped_hinge_v2` into `src/backend/app` yet. Keep the unchanged price baseline in production while keeping the `BKL-043` CO2 lignite + covered-tier-mix integration option separate. Any further price iteration should target regime-specific non-linearities (e.g., separate negative-price/high-price gating or tree/quantile models) rather than global linear/ridge offsets.
