# BKL-027 — solar root-cause diagnosis and guarded capacity candidate

## Scope and bounded evidence

Researcher/Author/Registrar unit CHG-052, starting at HEAD `d11590b`. The existing 250 default was confirmed in `calibration.py`; BKL-026 restoration code and its tests were not changed. No provider request, production model activation, deployment, commit or push occurred.

All measurements use the existing ignored `src/backend/var/history-2024-2026.db`, opened read-only for diagnosis: **943,753 raw rows**, 2024-11-01T00:00Z through 2025-12-09T23:00Z. No new data was fetched. Analyses were limited to the requested units/capacity/form hypotheses.

## 1. One-week deviation against Energy-Charts actuals

Selected complete recent week: **2025-12-01T00:00Z through 2025-12-07T23:00Z**, exactly **168 hourly joined weather/Energy-Charts examples**. The current pre-change `national-seasonal-v1` scale 250 prediction was compared with actual `energy-charts/DE/solar` MW at each timestamp.

For the 65 pairs with model output >1 MW and actual output >0 MW, actual/model ratio distribution was:

| Minimum | Q1 | Median | Q3 | Maximum | Mean | Standard deviation | CV |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.031078 | 0.476692 | 0.856463 | 1.334022 | 13.840062 | 1.388840 | 2.298419 | 1.654920 |

The ratio is not constant multiplicative. Hourly medians also demonstrate time/form dependence: 07 UTC **13.329725** (only two positive pairs), 08 UTC **2.462724**, 10 UTC **0.966954**, 12 UTC **0.856463**, 14 UTC **0.339671**, and 15 UTC **0.051592**. The 07 UTC value is explicitly a small-sample boundary, not a general sunrise coefficient. Weekly solar MAE was **864.519002 MW** at scale 250 and **1,484.845699 MW** when evaluating the former scale 18 on the same inputs.

**Finding:** the 18→250 patch masks an arbitrary scale but cannot correct the shape/time error. One week cannot uniquely apportion the remaining form error among cloud handling, sun-path/weather sampling and regional representativeness; no additional cloud or sun-path factor was introduced.

## 2. Radiation power versus energy and 15-minute handling

The persisted source units query returned `open-meteo/radiation = W/m2` (58,176 rows) and `energy-charts/solar = MW` (38,689 rows). The adapters read Open-Meteo `shortwave_radiation` into `radiation_wm2`. This is instantaneous power density, not Wh/m² energy.

`CalibrationModel.predict` and `WeeklyForecaster.generate` produce instantaneous MW for each interval. The forecast loop advances by 15 minutes but does not sum energy; therefore neither ×0.25 h nor ×4 belongs in the MW calculation. Energy-Charts actuals are likewise MW. A ×0.25 conversion would apply only when integrating MW to MWh over a quarter hour; ×96 would apply to daily interval counts, not this instantaneous prediction path. The data and code provide no evidence for a missing factor 4 or 96.

**Finding:** no units/conversion root cause was found. Adding a time-integration factor would be incorrect.

## 3. Capacity structure and correction

Before CHG-052 the solar calculation was `250 × weighted regional irradiance/cloud/season shape`. `capacity_mw=130000` was only an upper cap, not a physical generation multiplier. Thus the arbitrary dimensional coefficient was a confirmed structural defect, independently of the remaining time/form error.

The corrected `physical_capacity_v2` calculation is:

```text
solar_MW = capacity_MW / 1000_W_m-2
           × learned_unit_performance
           × learned_month_weight
           × weighted_regional_irradiance_cloud_season_shape_W_m-2
           + bias_MW
```

The uncalibrated unit performance is **1.0**, a unit reference at 1,000 W/m² rather than the removed hand-tuned 250. Candidate fitting learns the performance and monthly weights solely from chronological training observations using the existing non-negative median-ratio method. The existing capacity cap remains a planning cap, not an exact installed-capacity claim. Wind formulas are unchanged.

New model evidence stores `solar_form`. Evidence without that field deserializes as `legacy_scale_v1`, preserving historical scale-18/250 models and BKL-026 restoration semantics rather than reinterpreting old coefficients under the new formula.

BEH-021 regression uses the recorded 2026-11-07T12:00Z weather and Energy-Charts actual **12,943 MW**. It preserves exact legacy outputs 916.067309 MW (scale 18) and 12,723.157070 MW (scale 250), checks the physical default remains in the same order of magnitude (5,000–20,000 MW), and leaves both wind outputs unchanged. A second regression proves output doubles when physical capacity doubles and that legacy evidence without `solar_form` retains its old prediction.

## 4. Chronological training and later holdout

The existing 9,673 joined examples were sorted chronologically and split by the unchanged 70/30 guard:

- Training: **6,771 rows**, 2024-11-01T00:00Z through 2025-08-10T02:00Z.
- Later holdout: **2,902 rows**, 2025-08-10T03:00Z through 2025-12-09T00:00Z.
- Learned solar unit performance: **0.7841747403949847**.
- Learned monthly weights January–December: **1.3876271316169027, 1.172073555280337, 0.9196081577740942, 0.8865861572603068, 0.8684108603958106, 0.8265709966419417, 1.0072796410197908, 1.2633349244846348, 1.0, 1.0, 1.6368124478667734, 1.6602686500232244**.

Holdout MAE, with the actual previous scale-250 algorithm reconstructed as `legacy_scale_v1`:

| Target | Candidate MW | Previous MW | Seasonal baseline MW |
|---|---:|---:|---:|
| Solar | **2,621.608508** | **4,754.520300** | **8,661.260770** |
| Onshore wind | 3,825.123315 | 3,637.522253 | 8,054.461046 |
| Offshore wind | 6,364.778197 | 10,007.869889 | 1,855.695630 |

The solar candidate beats both required controls: **44.87% lower MAE than previous** and **69.73% lower than seasonal baseline**. This is a measured later-holdout improvement, not a general accuracy guarantee.

An actual guarded run used an in-memory repository seeded with the legacy scale-250 previous model. It saved candidate `national-20261107T000000Z` but returned **retained** and kept `national-seasonal-v1` active because the unchanged all-target guard failed on onshore wind (3,825.123315 > 3,637.522253) and offshore seasonal baseline (6,364.778197 > 1,855.695630). No production database was written and no production activation is claimed.

## 5. Bounded conclusion and validation

The evidenced root cause of the factor patch is the arbitrary non-capacity scale; a missing 4/96 units factor is ruled out. The ratio distribution also proves a separate time/form problem, but the available bounded data does not discriminate its exact physical cause. The correction therefore changes only capacity normalization and data-derived fitting; it does not pretend to solve cloud/sun-path physics.

Fail-first on the unfixed code was `..FF.....` in the calibration suite (both new BKL-027 tests failed because `solar_form` did not exist). After implementation, focused calibration **8/8 PASS** and full backend **55/55 PASS**. Unchanged frontend **13/13 PASS** and production build PASS. Generated graph **193 nodes/1,124 edges**, zero uncovered BEH and only the known CHG-004 orphan. Independent review remains required before any Owner-gated deployment.
