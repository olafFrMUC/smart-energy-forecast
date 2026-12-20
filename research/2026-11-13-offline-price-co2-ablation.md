# BKL-043: Offline latest-revised ablation of price structure features and CO2 residual mix

- Date: 2026-11-13
- Status: `in-progress` (awaiting independent strong review)
- Honesty class: **LATEST-REVISED offline historical ablation** (same class as BKL-037). `src/backend/var/history-2024-2026.db` lacks `published_at`, `final_at`, `revision_id` and original as-issued predictor lineage; this is NOT a point-in-time operational skill proof and NOT a measured grid CO2 proof (`BKL-002` remains blocked).
- Reproducible script: `python scripts/offline_price_co2_ablation.py`
- Focused unit tests: `python -m pytest scripts/test_offline_price_co2_ablation.py` (6/6 PASS)

## 1. Immutable Data & Chronological Splits

- Database: `src/backend/var/history-2024-2026.db` (164,438,016 bytes)
- Read-only enforcement: `mode=ro` + `PRAGMA query_only=ON`
- SHA256 before run: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`
- SHA256 after run: `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` (unchanged)
- **Price ablation dataset** (joined `day_ahead_price` + `load` + renewable carriers + 6-region `open-meteo` weather):
  - Total: `14,647` rows
  - Train (70% earliest): `10,252` rows (`2024-11-01T00:00:00+00:00` .. `2025-10-24T05:15:00+00:00`)
  - Holdout (30% strictly later): `4,395` rows (`2025-10-24T05:30:00+00:00` .. `2025-12-09T00:00:00+00:00`)
  - High-price threshold (train P90): `14.447 ct/kWh`
- **CO2 proxy ablation dataset** (joined `public_power` with `load`, renewables, `lignite`, `coal`, `gas`, `import`, `export`):
  - Total: `38,689` rows (15-minute resolution)
  - Train (70% earliest): `27,082` rows (`2024-11-01T00:00:00+00:00` .. `2025-08-10T02:15:00+00:00`)
  - Holdout (30% strictly later): `11,607` rows (`2025-08-10T02:30:00+00:00` .. `2025-12-09T00:00:00+00:00`)
  - Residual regime cutoffs (train Q25 / Q75): `14,765.1 MW` / `35,490.1 MW`

## 2. Candidate 1: Price Structure & Bottleneck Features

### Feature definitions (strictly causal `<= t`, zero future target leakage)
1. Baseline: unchanged `fit_merit_order` (`src/backend/app/load_price.py`), using calendar `predict_load(ts)`, `merit_cost` from `DEFAULT_STACK`, `residual / 10000`, and hour/month offsets.
2. Candidate (`price_structure_v1`): adds strictly causal features over `[t - 24h, t]` and current 6-region weather:
   - `spread_24h`: `(max - min) / 10000` of causal residual load in `[t - 24h, t]`
   - `dev_24h`: `(res_t - mean_24h) / 10000`
   - `ramp_1h`, `ramp_3h`: causal residual-load deltas `(res_t - res_{t-1h}) / 10000`, `(res_t - res_{t-3h}) / 10000`
   - `north_south_wind_diff`: `(mean(w^3 for de_coast, de_inland_north, offshore) - w^3(de_south)) / 1000`
   - `north_south_wind_log_ratio`: `ln((wind_north + 1) / (wind_south + 1))`
   - `surplus_sq`: `(max(0, -res_t) / 10000)^2`
   - `scarcity_sq`: `(max(0, res_t - 45000) / 10000)^2`
   - Verified bit-identical for `<= t` under massive mutation of future `> t` load, prices, renewables, and weather.

### Holdout metrics (ct/kWh, identical 4,395 holdout rows)

| Regime | N | Baseline MAE | Candidate MAE | Baseline RMSE | Candidate RMSE | Baseline Bias | Candidate Bias |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overall | 4,395 | 2.384084 | **2.055063** | 3.243088 | **3.055731** | -0.689809 | -0.831171 |
| Negative price (`< 0`) | 50 | **3.113627** | 4.846731 | **3.471465** | 5.858533 | -3.113627 | -4.675969 |
| High price (`>= 14.447`) | 420 | **4.317078** | 4.666375 | **6.546301** | 7.050544 | -2.798245 | -3.665379 |
| Evening peak (`17-20h Berlin`) | 736 | 2.618674 | **2.207748** | 3.600932 | **3.423737** | +0.446961 | -0.790207 |

### Pi-lightweight runtime footprint (50 runs x 672 points, local CPU)
- Baseline `fit_merit_order` inference: **14.251 ms** median (14.733 ms mean) per 672-point run
- Candidate `price_structure_v1` inference: **29.744 ms** median (31.143 ms mean) per 672-point run
- Assessment: ~30 ms per weekly forecast is easily lightweight enough for Raspberry Pi 5.

### Price recommendation: **ITERATE**
- Overall MAE drops by **-13.8%** (`2.384 -> 2.055 ct/kWh`) and evening-peak MAE by **-15.7%** (`2.619 -> 2.208 ct/kWh`), showing real signal in the causal spread/ramps and north-south wind features.
- However, unregularized quadratic terms (`surplus_sq`, `scarcity_sq`) degrade both extreme regimes out-of-sample (`negative_price` MAE `+1.73 ct/kWh`, `high_price` MAE `+0.35 ct/kWh`). Do **not** integrate as-is; iterate by dropping or capping/regularizing the quadratic extrapolation terms.

## 3. Candidate 2: Data-Driven Fossil CO2 Residual Mix (incl. Lignite)

All CO2 metrics below measure **carrier-mix proxy consistency** against observed `public_power` + IPCC `DEFAULT_FACTORS` (with `lignite = 900 g/kWh` included), NOT measured grid carbon intensity.

### (a) Lignite accounting check on observed `public_power` (11,607 holdout rows)
`src/backend/app/co2.py` currently omits `lignite` from `REQUIRED` and `MixCO2Model.intensity()`, even though `lignite` averages **8,040.0 MW** across the dataset (the largest single fossil carrier, ahead of `gas` 5,893.1 MW and `coal` 3,240.1 MW).
- Observed proxy mean **without** `lignite`: `138.743026 g/kWh`
- Observed proxy mean **with** `lignite`: `270.180539 g/kWh`
- Mean omission bias: **`-131.437513 g/kWh`** (max `253.738562 g/kWh`, RMSE `139.863288 g/kWh`)

### (b) Forecast-residual proxy evaluation (11,607 holdout rows)
Across the dataset, average `residual = load - (wind + solar + biomass + hydro)` is `24,944.5 MW`, whereas average `lignite + coal + gas` is `17,173.2 MW` (coverage ~68.8%; the remaining ~7,771 MW is net imports, pumped storage, waste/other, and grid losses).
- `baseline_80_20`: fixed `80% gas / 20% coal` (`556.0 g/kWh`) applied to `residual > 0` (+ `import/export` at `400 g/kWh`).
- `flat_train_candidate`: train-average fossil mix (`46.64% lignite / 19.45% coal / 33.91% gas` = `745.42 g/kWh`) applied 1:1 to `residual > 0`.
- `residual_tier_candidate`: 8 train-quantile residual tiers (`763.93 -> 710.56 g/kWh` as residual rises and gas share increases from `29.9%` to `42.3%`) applied 1:1 to `residual > 0`.
- `residual_tier_covered_candidate`: 8 train-quantile residual tiers calibrating `effective_intensity = fossil_emissions / positive_residual` on train only (capturing both the fossil mix and the domestic fossil coverage ratio, without double-counting `import/export`).

| Model | Overall MAE (`N=11,607`) | Overall RMSE | Overall Bias | Low-Res MAE (`N=2,973`) | Mid-Res MAE (`N=5,922`) | High-Res MAE (`N=2,712`) |
|---|---:|---:|---:|---:|---:|---:|
| `baseline_80_20` | 57.160743 | 71.044104 | +28.080520 | 51.163850 | 49.572190 | 80.305348 |
| `flat_train_candidate` | 132.827316 | 155.979602 | +114.455931 | 51.998136 | 134.815942 | 217.092990 |
| `residual_tier_candidate` | 133.051903 | 154.410046 | +114.954677 | 52.663317 | 142.342338 | 200.890144 |
| `residual_tier_covered_candidate` | **35.344521** | **49.810064** | **-5.833957** | **42.571398** | **28.265914** | **42.879184** |

### CO2 recommendation: **INTEGRATE (lignite accounting + residual-tier covered mix)**; **REJECT naive unscaled mix replacement**
- Simply replacing `80/20` (`556 g/kWh`) with the true German fossil mix (`745 g/kWh`) without accounting for the ~31% non-fossil share of `residual_load` **worsens** proxy MAE from `57.16` to `133.05 g/kWh` (`+114.95 g/kWh` bias), because `80/20` previously hid the residual-coverage gap through accidental error cancellation.
- Including `lignite` in `co2.py` accounting AND calibrating `effective_intensity` per residual-load tier on train (`residual_tier_covered_candidate`) cuts proxy MAE by **-38.2%** (`57.16 -> 35.34 g/kWh`) and eliminates the `131.4 g/kWh` lignite omission bias.

## 4. Limitations
- Latest-revised historical DB (`history-2024-2026.db`); no `published_at` / `final_at` / as-issued weather-run lineage.
- Price evaluation uses realized renewable feed-in in `predict_price`, matching `guarded_load_price_recalibrate`, not operational NWP forecast errors.
- CO2 evaluation validates internal carrier-mix proxy consistency against `public_power` + IPCC factors; `BKL-002` (measured grid carbon intensity) remains open/blocked.
