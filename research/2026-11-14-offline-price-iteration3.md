# BKL-046: Offline latest-revised ablation of price structure features (Iteration 3)

- Date: 2026-11-14
- Status: `in-progress` (awaiting independent strong review)
- Honesty class: **LATEST-REVISED offline historical ablation** (same class as `BKL-037` / `BKL-043` / `BKL-044`). `src/backend/var/history-2024-2026.db` lacks `published_at`, `final_at`, `revision_id` and original as-issued predictor lineage; this is NOT a point-in-time operational skill proof.
- Reproducible script: `python scripts/offline_price_iteration3.py`
- Focused unit tests: `python -m pytest scripts/test_offline_price_iteration3.py` (5/5 PASS)

## 1. Immutable Data & Anti-Snooping Split Discipline

- Database: `src/backend/var/history-2024-2026.db` (`164,438,016` bytes)
- Read-only enforcement: `mode=ro` + `PRAGMA query_only=ON`
- SHA256 before run: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`
- SHA256 after run: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` (unchanged)
- Dataset (identical `14,647` joined price rows as `BKL-043` / `BKL-044`):
  - Outer Train (70% earliest): `10,252` rows (`2024-11-01T00:00:00+00:00` .. `2025-10-24T05:15:00+00:00`)
    - Inner Train (70% earliest of Outer Train): `7,176` rows (`2024-11-01T00:00:00+00:00` .. `2025-08-26T23:00:00+00:00`)
    - Inner Validation (30% strictly later of Outer Train): `3,076` rows (`2025-08-27T00:00:00+00:00` .. `2025-10-24T05:15:00+00:00`)
    - Inner-train P90 high-price threshold: `14.648 ct/kWh`
  - Outer Holdout (30% strictly later, untouched during selection): `4,395` rows (`2025-10-24T05:30:00+00:00` .. `2025-12-09T00:00:00+00:00`)
  - Outer-train P90 high-price threshold: `14.447 ct/kWh`

## 2. Predeclared Candidates (Zero Future Target Leakage)

All `v3` candidates wrap the `BKL-044` regularized `structure_capped_hinge_v2` (`alpha=1000.0`) structure adjustment around the unchanged `fit_merit_order` baseline:

1. `unchanged_baseline`: control (`fit_merit_order`).
2. `regime_gated_structure_v3`: applies `structure_capped_hinge_v2` (`alpha=1000.0`) only when the baseline prediction lies inside training-quantile cutoffs `[low_cutoff, high_cutoff)` (`(low_q, high_q)` in `{(0.05, 0.90), (0.10, 0.90), (0.10, 0.85), (0.15, 0.85)}`) and falls back identically to `fit_merit_order` in the extreme tails.
3. `bounded_delta_structure_v3`: clamps `delta = struct_pred - base_pred` to `[-delta_max, +delta_max]` for `delta_max` in `{0.5, 1.0, 2.0, 3.0}` ct/kWh, each evaluated both without tail gate and with `(0.10, 0.90)` training-quantile baseline tail fallback.

Predeclared selection rule on `inner_val` (`3,076` rows): select the candidate with lowest `inner_val` `overall` MAE among those that do **not** worsen `inner_val` `negative_price` (`1.155607 ct/kWh`) or `high_price` (`4.958560 ct/kWh`) MAE vs `inner_val` baseline. Because `unchanged_baseline` is in the qualifying pool, failure of all `v3` candidates on either extreme regime automatically selects `unchanged_baseline`.

## 3. Inner-Validation Selection Results (`N = 3,076`, Holdout Untouched)

| Variant | Gate `(low_q, high_q)` | `delta_max` | Overall MAE | Neg-Price MAE (`n=217`) | High-Price MAE (`n=258`) | Evening-Peak MAE (`n=508`) |
|---|---|---:|---:|---:|---:|---:|
| **`unchanged_baseline` (selected)** | - | - | 2.360682 | **1.155607** | 4.958560 | 3.636761 |
| `regime_gated_structure_v3` | `(0.05, 0.90)` | - | 1.932289 | 1.495652 | 5.066475 | 3.523000 |
| `regime_gated_structure_v3` | `(0.10, 0.90)` | - | 1.915484 | 1.202482 | 5.066475 | 3.487873 |
| `regime_gated_structure_v3` | `(0.10, 0.85)` | - | 1.973324 | 1.202482 | 4.990857 | 3.624311 |
| `regime_gated_structure_v3` | `(0.15, 0.85)` | - | 1.992574 | 1.164740 | 4.990857 | 3.579382 |
| `bounded_delta_structure_v3` | - | 0.5 | 2.161581 | 1.369439 | 4.908954 | 3.471516 |
| `bounded_delta_structure_v3` | `(0.10, 0.90)` | 0.5 | 2.182598 | 1.169432 | 4.997133 | 3.561774 |
| `bounded_delta_structure_v3` | - | 1.0 | 2.027484 | 1.616709 | 4.869590 | 3.329523 |
| `bounded_delta_structure_v3` | `(0.10, 0.90)` | 1.0 | 2.055698 | 1.181099 | 5.032611 | 3.504819 |
| `bounded_delta_structure_v3` | - | 2.0 | 1.899532 | 1.899765 | 4.782781 | 3.165357 |
| `bounded_delta_structure_v3` | `(0.10, 0.90)` | 2.0 | 1.933508 | 1.196296 | 5.065788 | 3.467850 |
| `bounded_delta_structure_v3` | - | 3.0 | **1.885567** | 1.978304 | **4.727146** | **3.144524** |
| `bounded_delta_structure_v3` | `(0.10, 0.90)` | 3.0 | 1.915678 | 1.202482 | 5.066475 | 3.484921 |

- **Inner-validation finding:** `qualified_non_baseline_count = 0`. No `regime_gated_structure_v3` or `bounded_delta_structure_v3` configuration simultaneously avoids regressing on both `negative_price` (`1.155607 ct/kWh`) and `high_price` (`4.958560 ct/kWh`). Specifically:
  - Tail-gating (`(0.15, 0.85)`) brings `negative_price` MAE down to `1.164740` (within `+0.009 ct/kWh` of baseline), while ungated `bounded_delta_structure_v3` (`delta_max=3.0`) beats baseline on `high_price` (`4.727146` vs `4.958560`) and `overall` (`1.885567` vs `2.360682`), **but** no single predeclared candidate satisfies both extreme-regime non-regression gates at once.
  - Under the strict predeclared rule, **`unchanged_baseline`** is selected.

## 4. Final Holdout Evaluation (`N = 4,395`, Refit on Full `10,252` Train Rows)

| Regime | N | Baseline MAE | Selected Winner (`unchanged_baseline`) MAE | Baseline RMSE | Winner RMSE | Baseline Bias | Winner Bias |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overall | 4,395 | 2.384084 | 2.384084 | 3.243088 | 3.243088 | -0.689809 | -0.689809 |
| Negative price (`< 0`) | 50 | 3.113627 | 3.113627 | 3.471465 | 3.471465 | -3.113627 | -3.113627 |
| High price (`>= 14.447`) | 420 | 4.317078 | 4.317078 | 6.546301 | 6.546301 | -2.798245 | -2.798245 |
| Evening peak (`17-20h Berlin`) | 736 | 2.618674 | 2.618674 | 3.600932 | 3.600932 | +0.446961 | +0.446961 |

### Pi-lightweight runtime footprint (50 runs x 672 points, local CPU)
- Baseline `fit_merit_order` inference: **34.223 ms** median (42.171 ms mean) per 672-point run
- Selected winner (`unchanged_baseline`) inference: **35.527 ms** median (40.194 ms mean) per 672-point run

## 5. Honest Recommendation: **KEEP BASELINE**

- Under strict anti-snooping inner-validation selection (`7,176 / 3,076`), **zero** non-baseline `v3` candidates passed both extreme-regime non-regression gates simultaneously (`qualified_non_baseline_count = 0`), so the predeclared control **`unchanged_baseline`** won cleanly.
- **Recommendation:** **Keep the unchanged `fit_merit_order` baseline in production** (`src/backend/app/load_price.py` and `merit_order.py` untouched). Do **not** integrate `v3` (or `v1`/`v2`) into `src/backend/app`. Any future price-modeling work should either use an asymmetric regime-specific approach (e.g. separate negative-price vs high-price non-linear/quantile models) or wait for genuine point-in-time as-issued training data (`BKL-040`/`BKL-042`).
