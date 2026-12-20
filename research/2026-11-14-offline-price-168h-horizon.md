# BKL-048: Offline 168h Single-Origin Horizon Check for A1+A2

**Date:** 2026-11-14  
**Unit:** `BKL-048`  
**Status:** Offline evaluation complete (awaiting independent strong review)  
**Script:** `scripts/offline_price_168h_horizon.py`  
**Tests:** `scripts/test_offline_price_168h_horizon.py` (5/5 fail-first unit tests PASS)

## Explicit Methodological & Honesty Disclaimer

- **LATEST-REVISED offline historical ablation only.** Evaluated on `src/backend/var/history-2024-2026.db` (`164,438,016` bytes, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`, opened strictly with `mode=ro` and `PRAGMA query_only=ON`; SHA256 verified identical before and after).
- **NOT a point-in-time operational skill proof.** The database contains latest-revised historical realizations rather than as-issued weather/load forecast vintages (`BKL-040`/`BKL-042` remain `blocked`).
- **Zero holdout tuning:** Evaluates the exact predeclared `BKL-047` `A1+A2` configuration (`Q=(0.15, 0.85)`, `alpha_normal=1000.0`, `alpha_extreme=500.0`, `window_days=7`, `anchor_weight=0.75`) fitted strictly on the `10,252` training rows (`2024-11-01T00:00:00Z` to `2025-10-24T05:15:00Z`), alongside `unchanged_baseline`, `A1`, and `A2` on identical origin-interval pairs.
- **Strict origin-anchor causality (`<= origin_ts`):** For every 168h forecast (`[origin_ts + 15m, origin_ts + 168h]`, 672 intervals) issued at `origin_ts`, the A2 7-day anchor is computed **exclusively from realized prices in `[origin_ts - 7d, origin_ts]`** — never reading any realized price `> origin_ts`, even for horizons `> 24h`. Proven by fail-first test `test_strict_origin_anchor_causality_168h_bit_identical` (mutating any price `> origin_ts` leaves all 672 predictions bit-identical).

## Evaluation Setup

- **Origins:** `39` daily `00:00Z` origins from `2025-10-25T00:00:00Z` to `2025-12-02T00:00:00Z` across the `4,395` holdout rows (`2025-10-24T05:30:00Z` to `2025-12-09T00:00:00Z`).
- **Total origin-interval pairs:** `39 * 672 = 26,208` identical pairs per model:
  - `0-24h`: `3,744` pairs (`96` per origin)
  - `24-72h`: `7,488` pairs (`192` per origin)
  - `72-168h`: `14,976` pairs (`384` per origin)
- **Regime definitions (train-derived `high_price` threshold `14.447 ct/kWh`):**
  - `negative_price < 0`: `n = 96`
  - `high_price >= 14.447`: `n = 2,688`
  - `evening_peak` (`17..20 Europe/Berlin`): `n = 4,368`

## Overall 168h Holdout Metrics (`26,208` pairs) & Single-Origin Runtime

| Model | Overall MAE | Overall RMSE | Overall Bias | Neg MAE (`n=96`) | High MAE (`n=2688`) | Evening MAE (`n=4368`) | 672-pt Median (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `unchanged_baseline` | 2.354563 | 3.270350 | -0.527080 | 3.014707 | **4.485442** | 2.654116 | **15.643** |
| `A1` (`three_regime_structure_v1`) | **1.852167** | **2.902361** | -0.456728 | 2.358387 | 4.646555 | **2.181666** | 32.204 |
| `A2` (`causal_anchor_calendar_v1`) | 2.470539 | 3.392957 | +0.170016 | 1.915950 | 4.641059 | 3.060970 | 35.595 |
| `A1+A2` (`three_regime_anchored_v1`) | 2.024256 | 3.001839 | **+0.109661** | **1.574643** | 4.663498 | 2.504915 | 66.760 |

## Horizon-Bucket Breakdown (`0-24h`, `24-72h`, `72-168h`)

| Bucket | Model | Overall MAE | Overall RMSE | Overall Bias | Neg MAE | High MAE | Evening MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| `0-24h` (`n=3744`, neg=42, high=290, eve=624) | `unchanged_baseline` | 2.339158 | 3.244691 | -0.828269 | 3.233346 | 5.029981 | 2.585352 |
| `0-24h` | `A1` | 1.818344 | 2.862654 | -0.638805 | 2.501721 | 5.141681 | **2.118520** |
| `0-24h` | `A2` | 2.143183 | 3.004775 | -0.127992 | 2.153693 | **4.570225** | 2.744691 |
| `0-24h` | `A1+A2` | **1.762489** | **2.709135** | **-0.073915** | **1.728161** | 4.622292 | 2.212593 |
| `24-72h` (`n=7488`, neg=42, high=718, eve=1248) | `unchanged_baseline` | 2.400147 | 3.320554 | -0.690954 | 3.276057 | 4.659446 | 2.671987 |
| `24-72h` | `A1` | **1.864471** | 2.918702 | -0.588391 | 2.532606 | 4.718865 | **2.173350** |
| `24-72h` | `A2` | 2.375595 | 3.274306 | **+0.002566** | 2.132747 | 4.501219 | 2.963462 |
| `24-72h` | `A1+A2` | 1.921006 | **2.892700** | -0.021310 | **1.786791** | **4.474595** | 2.387807 |
| `72-168h` (`n=14976`, neg=12, high=1680, eve=2496) | `unchanged_baseline` | 2.335622 | 3.251390 | -0.369846 | 1.334746 | **4.317078** | 2.662372 |
| `72-168h` | `A1` | **1.854470** | **2.904026** | -0.345377 | 1.246953 | 4.530183 | **2.201611** |
| `72-168h` | `A2` | 2.599849 | 3.539571 | +0.328244 | 0.325065 | 4.713051 | 3.188793 |
| `72-168h` | `A1+A2` | 2.141323 | 3.122596 | **+0.221041** | **0.294808** | 4.751345 | 2.636550 |

## Scientific Interpretation & Honest Recommendation

1. **Why BKL-047 looked uniformly better than BKL-048:** In `BKL-047`, the rolling 7d anchor used `[t - 7d, t - 24h]` for each target `t`, which continuously updated with recent realized prices up to `t - 24h`. When clamped strictly to `<= origin_ts` over a full 168h (7-day) single-origin horizon, the scalar `[origin_ts - 7d, origin_ts]` anchor **decays in relevance beyond 24–72h** and turns into a stale level shift (`+0.221` to `+0.328 ct/kWh` positive bias in `72-168h`).
2. **Horizon behavior:**
   - **`0-24h`:** `A1+A2` is clearly strongest (`1.762489` vs `2.339158` `-24.7%`, beating baseline on every regime including `negative_price` `-46.6%` and `high_price` `-8.1%`).
   - **`24-72h`:** `A1+A2` still beats baseline on all 4 metrics, though `A1` alone already beats `A1+A2` on overall (`1.864` vs `1.921`) and evening peak (`2.173` vs `2.388`).
   - **`72-168h` (57% of the 168h horizon):** The stale 7d anchor degrades `A1+A2` (`2.141323` vs `A1` `1.854470`) and causes **`high_price` regression vs `unchanged_baseline`** (`4.751345` vs `4.317078`, **+10.1%**). Consequently, across the full 168h horizon, `A1+A2` regresses on `high_price` (`4.663498` vs `4.485442`, **+4.0%**) and `A2` alone regresses overall (`2.470539` vs `2.354563`, **+4.9%**).
3. **Runtime:** `66.760 ms` median locally per 672-point single-origin `A1+A2` run (`15.643 ms` baseline) — runtime is fast and not a bottleneck.
4. **Honest recommendation: `ITERATE` / `KEEP BASELINE` (NO GO for product integration of constant-weight `A1+A2` over 168h).**
   - Do **not** integrate constant-weight `A1+A2` (`anchor_weight=0.75` across all 168h) into `src/backend/` because it degrades `high_price` by `+4.0%` overall and `+10.1%` in `72-168h` when strictly clamped to `<= origin_ts`.
   - Keep `unchanged_baseline` in production for now.
   - If the Owner wants to iterate once more offline, the direct evidence-backed next hypothesis is a **horizon-decayed anchor weight** (`anchor_weight(h)` decaying from `0.75` in `0-24h` toward `0.0` by `48-72h`, reverting to pure `A1` or `A1`+tapered calendar for `72-168h`).
