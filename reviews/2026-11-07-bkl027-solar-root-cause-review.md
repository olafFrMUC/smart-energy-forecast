# Independent review: BKL-027 solar root cause and guarded capacity correction

**Date:** 2026-11-07  
**Reviewer:** Kimi k3.1-pro — independent; not an author of CHG-052  
**Verdict:** **PASS — no actionable findings.**  
**Boundary:** BKL-027 remains **OPEN** pending the separately Owner-gated deployment. The candidate was not activated; this review is not deployment or live-accuracy approval.

## Artifacts and scope reviewed

- `handoffs/2026-11-07-solar-root-cause.md`, including the coordinator addendum.
- `research/2026-11-07-solar-root-cause.md` and the actual working-tree diff.
- `src/backend/app/calibration.py`, its tests, the existing forecast/runtime paths, persistence/deserialization and the BKL-026 restoration regressions.
- BACKLOG/BEHAVIOUR/CHANGELOG/STATE/INDEX/graph changes and graph consistency checks.

## Verification results

### 1. Ratio distribution rejects a constant-multiplicative explanation — PASS

Using a read-only SQLite URI against the existing `src/backend/var/history-2024-2026.db`, I independently reconstructed the legacy scale-250 predictions for 2025-12-01 through 2025-12-07. The join contains exactly 168 hourly rows and 65 pairs meeting model >1 MW and actual >0 MW.

With exclusive quartiles and sample standard deviation, the recomputation matches the research exactly to its published rounding:

| Minimum | Q1 | Median | Q3 | Maximum | Mean | Sample SD | CV |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.031078 | 0.476692 | 0.856463 | 1.334022 | 13.840062 | 1.388840 | 2.298419 | 1.654920 |

The hourly medians also reproduce, including 13.329725 at 07 UTC, 2.462724 at 08 UTC, 0.856463 at 12 UTC, 0.339671 at 14 UTC and 0.051592 at 15 UTC. The spread and time dependence are incompatible with one constant multiplicative correction. Weekly solar MAE independently recomputes to 864.519002 MW at scale 250 and 1,484.845699 MW at scale 18.

### 2. Units and 15-minute handling — PASS

- The persisted units are exactly `open-meteo/radiation = W/m2` (58,176 rows) and `energy-charts/solar = MW` (38,689 rows).
- The adapter maps Open-Meteo `shortwave_radiation` directly to `radiation_wm2`; Energy-Charts `public_power` is required to be MW.
- `CalibrationModel.predict` returns interval power in MW. `WeeklyForecaster.generate` advances by 15 minutes and appends those MW values; it does not integrate energy.
- Consequently no ×0.25 h, ×4 or ×96 belongs in this prediction path. Such factors would apply to energy integration or interval counts, not instantaneous/interval-average power. The new `capacity_MW / 1000_W_m-2 × irradiance_W_m-2` normalization is dimensionally MW.

### 3. Physical capacity and training-only fitting — PASS

- The old default solar multiplier 250 is removed. Solar now uses the existing configurable 130,000 MW planning capacity as a physical multiplier and cap, divided by the 1,000 W/m² reference irradiance. The capacity value itself remains the pre-existing planning configuration, not a newly claimed learned installed-capacity measurement.
- `guarded_recalibrate` sorts rows chronologically, passes only the first 70% to `fit_candidate`, and reserves the later 30% for evaluation. The holdout is not used to fit scale or monthly weights.
- I independently reconstructed the median-ratio fit from the 6,771 training rows. It exactly reproduced unit performance **0.7841747403949847** and all twelve published monthly values. Months present in training are therefore data-derived, not hand-tuned. September and October have no training rows and retain the existing neutral **1.0** fallback; they are not secretly fitted values.
- The chronological boundaries are exact: training ends 2025-08-10T02:00Z; holdout starts 2025-08-10T03:00Z. The candidate's `trained_until` equals the final training timestamp.
- The remaining cloud/sun-path/form uncertainty is appropriately left bounded rather than being “fixed” with another factor.

### 4. Holdout metrics and all-target guard — PASS

I recomputed every MAE directly from the 2,902 later-holdout rows, reconstructing the previous scale-250 algorithm as `legacy_scale_v1` and the seasonal baseline from training observations only:

| Target | Candidate MW | Previous MW | Seasonal baseline MW |
|---|---:|---:|---:|
| Solar | 2,621.608508 | 4,754.520300 | 8,661.260770 |
| Onshore wind | 3,825.123315 | 3,637.522253 | 8,054.461046 |
| Offshore wind | 6,364.778197 | 10,007.869889 | 1,855.695630 |

These values match the research; solar improves by 44.87% against previous and 69.73% against seasonal baseline. An independent in-memory guarded run saved candidate `national-20261107T000000Z` but returned **retained** and kept `national-seasonal-v1` active. This is required by the unchanged all-target guard because onshore candidate MAE exceeds previous and offshore candidate MAE exceeds its seasonal baseline. Solar's improvement alone does not force activation.

### 5. Legacy compatibility, BKL-026 and observable BEH-021 — PASS

- Serialization persists `solar_form`; evidence lacking that field deserializes as `legacy_scale_v1`, so historical scale-18/250 coefficients are not reinterpreted under the physical formula. New candidates persist `physical_capacity_v2`.
- BEH-021's regressions reproduce exact legacy outputs 916.067309 MW (scale 18) and 12,723.157070 MW (scale 250), check the recorded 12,943 MW actual only as a broad order-of-magnitude control, verify physical capacity doubling, and leave both wind outputs unchanged.
- The three focused BKL-026 restoration tests pass with the new field/default. Runtime restoration and retained-candidate object preservation remain unchanged; explicit injection still takes precedence.
- `forecast.py`, `runtime.py` and `test_live_runtime.py` have no CHG-052 diff. The actual product-code change is confined to `calibration.py`; the remaining changes are its test, required research/registers and generated graph artifacts. No unrelated UI, color, marker, validator, CI or runtime-restoration change was found.

## Independent execution

- Focused calibration plus BKL-026 tests: **11 passed** (8 calibration, 3 restoration), with only the known Starlette deprecation warning. Bytecode and pytest cache writing were disabled.
- Read-only independent data/metric/guard recomputation: **PASS**, with the exact values above. The real history database was not opened through a writing repository and no provider request was made.
- `git --no-pager diff --check`: **PASS**; only the existing LF/CRLF advisory for CHANGELOG.md.
- Behaviour coverage: **0 uncovered**. Graph orphans: only known **CHG-004**.
- The full backend/frontend suites were not rerun by this reviewer; the author's reported results are not claimed as independent execution.

No fixes, live/Pi calls, deployment, production activation, commit or push were performed. This review created only `reviews/2026-11-07-bkl027-solar-root-cause-review.md`.
