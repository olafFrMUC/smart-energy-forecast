# BKL-047: Offline 3-Regime Price Model (A1) & Causal 7d/14d Anchor + Weekday/Weekend Profile (A2)

**Date:** 2026-11-14  
**Unit:** `BKL-047`  
**Status:** Offline evaluation complete (awaiting independent strong review)  
**Script:** `scripts/offline_price_regime_anchor.py`  
**Tests:** `scripts/test_offline_price_regime_anchor.py` (5/5 fail-first unit tests PASS)

## Explicit Methodological & Honesty Disclaimer

- **LATEST-REVISED offline historical ablation only.** This study evaluates on `src/backend/var/history-2024-2026.db` (`164,438,016` bytes, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`, opened strictly with `mode=ro` and `PRAGMA query_only=ON`; SHA256 verified identical before and after).
- **NOT a point-in-time operational skill proof.** The database contains latest-revised historical realizations rather than as-issued weather/load forecast vintages (`BKL-040`/`BKL-042` remain `blocked`).
- **Zero holdout snooping:** All variant and hyperparameter selections (`54` non-baseline configs across `A1`, `A2`, `A1+A2`) were executed strictly on the inner chronological split (`7,176` train / `3,076` val) inside the `10,252` training rows (`2024-11-01T00:00:00Z` to `2025-10-24T05:15:00Z`). Each family's inner-val winner and `unchanged_baseline` were then refitted on all `10,252` training rows and evaluated **once** on the untouched `4,395` holdout rows (`2025-10-24T05:30:00Z` to `2025-12-09T00:00:00Z`).
- **Strict causality of rolling anchor:** For any target timestamp `t`, the rolling residual-error anchor uses ONLY realized prices in `[t - window_days, t - 24h]` (never `t` itself and never `> t - 24h`). Proven by fail-first causality test `test_strict_causality_of_rolling_anchor_no_future_or_self_leakage`.

## Candidate Designs

1. **`unchanged_baseline`:** `fit_merit_order` (`src/backend/app/load_price.py`).
2. **A1 (`three_regime_structure_v1`):** Splits rows into three disjoint regimes by training residual-load quantiles (`low_surplus <= Q_low`, `normal (Q_low..Q_high]`, `high_scarcity > Q_high`). Extremes use conservative 3-feature merit-order-near Ridge (`[1, merit, residual]`); `normal` uses the full 9-feature causal spread/ramp/north-south Ridge model. Shared `hour_offsets` + `month_offsets`.
3. **A2 (`causal_anchor_calendar_v1`):** Adds `Europe/Berlin` separate **weekday vs. weekend** hour offsets on top of `fit_merit_order`, plus a strictly causal rolling residual-error anchor over `[t - W, t - 24h]` (`W in {7d, 14d}`, `anchor_weight in {0.5, 0.75, 1.0}`).
4. **A1 + A2 (`three_regime_anchored_v1`):** Combines A1's 3-regime Ridge models with A2's weekday/weekend hour offsets, month offsets, and causal rolling anchor.

## Inner-Validation Selection (`7,176` train / `3,076` val, `high_price >= 14.648 ct/kWh`)

Predeclared rule: select lowest `inner_val` overall MAE among candidates that do **not** degrade `inner_val` `negative_price` or `high_price` MAE vs `unchanged_baseline`.

| Candidate | Params | Overall MAE (`n=3076`) | Neg MAE (`n=217`) | High MAE (`n=258`) | Evening MAE (`n=508`) | Qualified Both Extremes? |
|---|---|---:|---:|---:|---:|---|
| `unchanged_baseline` | — | 2.360682 | **1.155607** | **4.958560** | 3.636761 | Yes (control) |
| Best `A1` | `Q=(0.15, 0.85), alpha_norm=1000, alpha_ext=100` | 1.831646 | 1.430509 | 5.028349 | **3.001187** | No |
| Best `A2` | `window=7d, weight=0.75` | 2.332860 | 1.107771 | 5.217876 | 3.588661 | No |
| Best `A1+A2` | `Q=(0.15, 0.85), alpha_norm=1000, alpha_ext=500, window=7d, weight=0.75` | **1.824655** | 1.193252 | 5.098602 | 3.070477 | No |

**Inner-val outcome:** `0 / 54` non-baseline candidates simultaneously avoided regressing on both extremes on `inner_val` (`A1+A2` missed `negative_price` by `+0.0376 ct/kWh` and `high_price` by `+0.1400 ct/kWh`). Therefore, the strict predeclared gate selects **`unchanged_baseline`**.

## Once-Only Holdout Evaluation (`4,395` rows, `high_price >= 14.447 ct/kWh`)

For scientific transparency, `unchanged_baseline` (the `inner_val` winner) and the best `inner_val` configuration of each family (`A1`, `A2`, `A1+A2`) were refitted on all `10,252` training rows and evaluated once on `holdout`:

| Model | Overall MAE (`n=4395`) | Overall RMSE | Overall Bias | Neg MAE (`n=50`) | High MAE (`n=420`) | Evening MAE (`n=736`) | 672-pt Median (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`unchanged_baseline` (inner-val winner)** | 2.384084 | 3.243088 | -0.689809 | 3.113627 | 4.317078 | 2.618674 | 15.760 |
| `A1` (`three_regime_structure_v1`) | 1.900026 | 2.879715 | -0.647277 | 3.141602 | 4.715152 | **2.174884** | 32.643 |
| `A2` (`causal_anchor_calendar_v1`) | 2.280800 | 3.091738 | -0.054692 | 2.037991 | **4.073407** | 2.790213 | 48.252 |
| `A1+A2` (`three_regime_anchored_v1`) | **1.866119** | **2.762888** | **-0.050832** | **1.700209** | 4.265064 | 2.320688 | 87.298 |

## Interpretation & Honest Recommendation

1. **Strict predeclared gate:** Because `0/54` candidates passed the strict non-regression gate on `inner_val`, **`unchanged_baseline`** is the formal winner under the predeclared rule -> **keep baseline** for immediate production (no `src/backend/` changes).
2. **Scientific finding:** Unlike `BKL-043`, `BKL-044`, and `BKL-046`, **`A1+A2` beats `unchanged_baseline` on EVERY holdout regime simultaneously**:
   - Overall MAE: `2.384084 -> 1.866119 ct/kWh` (**-21.7%**)
   - Negative-price MAE (`n=50`): `3.113627 -> 1.700209 ct/kWh` (**-45.4%**)
   - High-price MAE (`n=420`): `4.317078 -> 4.265064 ct/kWh` (**-1.2%**)
   - Evening-peak MAE (`n=736`): `2.618674 -> 2.320688 ct/kWh` (**-11.4%**)
   - Overall bias drops from `-0.689809` to `-0.050832 ct/kWh`, and 672-point inference is `87.298 ms` median locally.
3. **Why A1+A2 works:** `A2` (7d causal rolling anchor + weekday/weekend profile) eliminates the seasonal/fuel-level bias (`-0.69 -> -0.05 ct/kWh`) that hurt extreme regimes in `BKL-043..046`, while `A1` (3-regime isolation) captures normal-regime spread/ramp/north-south structure without distorting extremes.
4. **Recommendation (`iterate / targeted follow-up before integration`):** Do **not** integrate into `src/backend/` yet because (a) `unchanged_baseline` won the strict `inner_val` gate, (b) this is latest-revised data, and (c) in a **single-origin 672-point (28-day)** forecast, a `[t-7d..t-24h]` anchor is only causal for day-ahead (`t <= origin + 24h..48h`) unless anchored at `<= origin_issue_time` across the 672-point horizon. If the Owner wants to pursue `A1+A2`, the next bounded step is testing `<= origin_issue_time` horizon-clamped anchoring on 672-point rolling origins.
