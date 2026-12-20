# OQ-004 research — horizon-dependent forecast-quality targets

2026-11-01 · Researcher input only; no threshold, gate or release-quality decision

## 1. Scope and evidence convention

- ✓ This report addresses REQ-004, REQ-006 and REQ-007 for electricity price, grid demand and CO₂ intensity at 24 h, 48 h, 72 h and 168 h. DEC-005 fixes the product grid at 15 minutes (672 intervals per week). Project sources: `01-requirements/requirements.md`, `DECISIONS.md` and `reviews/2026-11-01-phase-02-owner-gate.md`, OQ-004.
- ✓ The source candidate in REQ-007 is a predecessor-relative MAE activation limit of 1.02; it is not yet evidence that 2% is a statistically detectable or product-meaningful difference.
- ‽ No implemented model, archived forecast/actual pairs or measured German national-system backtest was available for this research. Consequently, no numeric candidate below is a verified product threshold or release-quality claim.
- **Marks:** ✓ = directly checked in the cited project document or external source; ~ = inference or proposed design parameter, not a measured fact; ‽ = unresolved evidence gap. External values are study results, not universally transferable benchmarks.

## 2. Executive finding

- ✓ Out-of-sample relative MAE (`rMAE = model MAE / reference MAE on the same pairs`) is an established way to compare forecasts while retaining the original MAE and RMSE diagnostics. Lago et al. specifically recommend rMAE for electricity-price evaluation and use a weekly seasonal-naive denominator.[S1]
- ✓ A predecessor-only 1.02 gate can preserve a weak incumbent indefinitely. A reference ceiling is needed in addition to the predecessor comparison.[S1][S2]
- ~ Horizon-specific acceptance is sound, but it should be implemented through **separate reference errors at each lead band**, not through an assumed mathematical error-growth curve. The reference itself normally becomes weaker with lead time; therefore even a constant rMAE ceiling can permit a larger absolute error at longer horizons.
- ~ The most defensible sequence is measurement-first baseline parity (Option 2), followed by an informed choice between the concrete target envelope (Option 1) and a stronger reference-champion gate (Option 3). This is a research recommendation, not an Owner selection.
- ‽ The targeted search found no single comparable study providing MAE and RMSE for all three German targets at all four required lead times, on the same issue-time information set and at 15-minute resolution. Absolute literature values must therefore not be copied into a product gate.

## 3. Checked external evidence

### 3.1 Evaluation methodology

- ✓ Hyndman and Athanasopoulos define MAE and RMSE as scale-dependent measures; MAPE is undefined or unstable at zero/near-zero actuals; MASE and skill scores provide scale-free comparisons. They recommend genuine out-of-sample evaluation and rolling-origin time-series cross-validation.[S2]
- ✓ Lago et al. find MAPE particularly misleading for German electricity prices because negative and near-zero values occur. They recommend rMAE, a chronological test segment, ex-ante tuning, daily recalibration and at least one year of test data for electricity-price research.[S1]
- ✓ Their German EPEX benchmark used hourly data and a two-year test period. Its weekly-seasonal-naive-relative MAE was 0.377 for the DNN ensemble and 0.395 for the LEAR ensemble; corresponding MAE values were 3.441 and 3.609 EUR/MWh.[S1, Table 3]
- ✓ Lago et al. also show why an absolute value is regime-specific: study markets and periods have different price/spike behaviour. The paper calls for comparison on common data rather than treating one study's MAE as a universal target.[S1]

### 3.2 Grid demand

- ✓ Giacomazzi et al. report hourly day-ahead and week-ahead load results for German distribution-grid and US datasets. On the German grid-level configuration with demand, weather and calendar inputs, LSTM MAPE increased from 3.52% day-ahead to 4.24% week-ahead; the corresponding US values increased from 4.89% to 11.77%.[S3, Table 5]
- ✓ Their best German hierarchical TFT configuration gave MAPE 2.43% day-ahead and 2.52% week-ahead. Thus errors often grow with horizon, but the amount and even strict monotonicity are model/dataset dependent.[S3]
- ✓ That study used observed weather as a proxy for future weather and explicitly states that this underestimates operational forecast error.[S3, Section 6]
- ‽ These MAPE values are not convertible into rMAE gates without the underlying errors and reference forecasts. They are also distribution-grid results, not verified German national-demand results.

### 3.3 German price and CO₂ intensity beyond day-ahead

- ✓ Wendt et al. trained on five years of public German data and report a tool for the following 48 hours. For the first half of 2023 they report MAE 20.6 EUR/MWh for day-ahead energy prices and MAE 47.7 gCO₂eq/kWh for carbon intensity.[S4]
- ‽ The accessible abstract does not provide separate 24/48-hour lead-band errors, a naive/reference denominator, RMSE or 72/168-hour results. The two MAE values therefore cannot support a relative 48-hour ceiling by themselves.
- ‽ No defensible German national CO₂-intensity evidence for separate 24/48/72/168-hour bands was established within the bounded search. This is the largest target-specific evidence gap.

### 3.4 Consequences for absolute and relative acceptance

| Approach | Evidence-based assessment |
|---|---|
| Absolute MAE/RMSE limits per target and horizon | ✓ Easy to interpret in ct/kWh, MW and gCO₂eq/kWh. ✓ Published values differ greatly by period, market, aggregation and information set.[S1][S3][S4] ~ Useful later as product-cost/safety limits, but unsuitable as the only initial learning gate without local backtesting. |
| Predecessor-relative gate | ~ Useful to prevent regressions on identical validation pairs. ~ Alone it certifies only “not much worse than before”, not useful accuracy; it can preserve a consistently weak model. ✓ The current 1.02 is a source candidate, not a validated significance margin (REQ-007). |
| Reference-forecast comparison | ✓ rMAE/skill compares unlike units without dividing by an actual value near zero.[S1][S2] ~ Best primary acceptance approach when the reference is computable at the same issue time and on the same pairs. |
| Cross-target aggregate | ~ Permissible only after normalising each target/horizon error by its own reference error. ~ It should be supplementary; an aggregate alone can hide a target-specific failure. Raw ct/kWh, MW and gCO₂eq/kWh must never be averaged. |

## 4. Metric and horizon design

### 4.1 Required calculations

For target `k`, lead band `h`, model `m`, and common valid pair set `P(k,h)`:

- ✓ `MAE(k,h,m) = mean(abs(actual - forecast))`; `RMSE(k,h,m) = sqrt(mean((actual - forecast)^2))`.[S2]
- ~ `rMAE(k,h,m) = MAE(k,h,m) / MAE(k,h,reference)`, evaluated on exactly the same pairs and issue times.
- ~ `rRMSE(k,h,m) = RMSE(k,h,m) / RMSE(k,h,reference)` as a supporting large-error diagnostic; REQ-006 still retains native-unit MAE and RMSE for all 12 target/horizon cells per model.
- ~ Skill can be reported as `1 - rMAE`: positive means better than reference, zero means parity, negative means worse. A ratio above 1 must not be relabelled as a percentage improvement.
- ~ The activation control should use MAE/rMAE; RMSE should be reported and can be an additional regression guard. RMSE alone would overweight rare spikes and is less directly connected to linear electricity cost.[S1]

### 4.2 Lead bands, not cumulative windows

~ Use four disjoint lead bands for each forecast issued at `T`:

| Label | Included delivery lead | 15-minute intervals per issue |
|---|---:|---:|
| 24 h | `(T, T+24 h]` | 96 |
| 48 h | `(T+24 h, T+48 h]` | 96 |
| 72 h | `(T+48 h, T+72 h]` | 96 |
| 168 h | `(T+72 h, T+168 h]` | 384 |

~ Disjoint bands prevent the first 24 hours from being counted in every cumulative metric and make “longer-horizon tolerance” observable. Equal horizon weighting then gives each band one vote; unequal weighting must be explicit. If the Owner instead intends cumulative 0–H windows, that is a different metric definition and must be decided explicitly, not silently mixed with these bands.

### 4.3 Treatment of 15-minute values

- ~ Primary evaluation should pair forecast and actual at native 15-minute delivery intervals. All intervals receive equal weight within a target/band unless an energy-weighted business metric is separately defined.
- ~ If actuals are hourly, aggregate both forecast and actual identically to complete hourly intervals before scoring; do not compare 15-minute predictions with a repeated hourly actual and call that native 15-minute accuracy.
- ~ Electricity price and demand use time-weighted arithmetic means when coarsening. CO₂ intensity also requires a mean, never a sum; where source-supported, use the matching electricity-volume weighting and disclose it, otherwise use and label the unweighted interval mean.
- ~ Exact official source-copy intervals required by REQ-004 must be reported separately from model-predicted intervals. Including exact copied prices in a learned-model score would create artificial zero errors. Derived/interpolated values need their own diagnostic and must not be mistaken for independently measured 15-minute skill.
- ~ DST handling follows UTC delivery timestamps; a local day may have 23 or 25 hours, while the lead bands above remain elapsed-time bands.

## 5. Reference definitions

### 5.1 Minimum internal references

~ Compute all references using only data available at issue time `T`:

1. **Daily seasonal naive:** value from the same delivery interval 24 h earlier.
2. **Weekly seasonal naive:** value from the same delivery interval 168 h earlier.
3. **Combined seasonal reference:** the lower-error of daily and weekly naive, selected separately per target/band on the validation asset. The selection rule must be frozen before final holdout scoring; an alternative is to report both and require passage against both.
4. **Incumbent/predecessor:** the currently activated model, scored on the same validation pairs as the challenger.

~ The weekly naive is particularly useful for electricity price because it is the established rMAE denominator in Lago et al.[S1] Daily and weekly references are both needed for demand and CO₂ because weekly/weekday and short-run persistence can differ.

### 5.2 Stronger references for Option 3

- ~ Price: a reproducible LEAR or DNN benchmark using issue-time-available inputs; Lago et al. provide an open benchmark and forecasts.[S1]
- ~ Demand: an available German TSO/system reference forecast issued before delivery, or a frozen seasonal/regularised model if no licensed archived external forecast exists.
- ~ CO₂: a frozen model using only issue-time weather/generation/demand forecasts; no suitable public archived German reference series was verified here.
- ‽ Any external reference must have archived issue timestamps and vintages. Comparing against a forecast revised after `T` or against realised weather would leak future information.

## 6. Three horizon-aware gate options

All numeric values in this section are **~ proposed design candidates**, not measured product capabilities or final thresholds. All options retain native MAE/RMSE for every target/band and prevent cross-target compensation in the activation decision.

### Option 1 — target-specific dual envelope with explicit horizon tolerances

**Rule:** for each target, require both (a) `rMAE <= ceiling` in every band and (b) a horizon-weighted predecessor ratio `new MAE / old MAE <= 1.02` using weights 0.40/0.30/0.20/0.10 for 24/48/72/168 h.

| Target | 24 h rMAE ceiling | 48 h | 72 h | 168 h | Candidate rationale |
|---|---:|---:|---:|---:|---|
| Exchange electricity price | 0.65 | 0.80 | 0.90 | 1.00 | ~ Conservative relative to the historical 0.377–0.395 day-ahead benchmark[S1], while allowing multi-day degradation. |
| Grid demand | 0.85 | 0.95 | 1.00 | 1.00 | ~ Requires useful short-term skill and at least baseline parity later; to be checked against national backtests. |
| CO₂ intensity | 0.85 | 0.95 | 1.00 | 1.00 | ~ Same provisional envelope pending the missing German multi-horizon evidence. |

- ~ Strength: concrete, target-specific, horizon-aware and prevents indefinite preservation of a model worse than its seasonal reference.
- ~ Trade-off: the numbers are plausible design candidates, not verified realistic values for this product. Requiring every band to pass can be noisy; the 2% predecessor allowance is not a significance test.
- ~ Data: at least the minimum internal references, incumbent forecasts and one year of rolling out-of-sample pairs before treating the envelope as realistic.

### Option 2 — measurement-first baseline parity (research recommendation for the current evidence stage)

**Rule:** for every target and band, require `rMAE <= 1.00` against the frozen combined seasonal reference and `new/old MAE <= 1.02` per target on the weighted score. Keep all four bands separate; do not relax the ratio merely because the lead time increases.

- ~ Horizon dependence comes from the reference's own error at each band: a larger absolute long-horizon error can be acceptable without assuming that the model should be 5%, 10% or any other fixed amount worse.
- ~ Strength: no unsupported target-specific numbers; every activated model must demonstrate non-negative skill versus a real reference. It directly addresses the weak-incumbent problem.
- ~ Trade-off: parity is a minimum, not evidence of a “good” product; a weak seasonal reference in unusual regimes can still make the gate easy. Daily/weekly reference selection and small-sample variability need monitoring.
- ~ Aggregation: target-specific controls only. The 0.40/0.30/0.20/0.10 weighting is a proposed short-horizon priority, not evidence; equal weights are a simpler Owner alternative.
- ~ Data: minimum internal references only, making this the earliest measurable option. No release-quality claim is justified until the protocol in Section 7 has run.

### Option 3 — reference-champion gate after a validation asset exists

**Rule:** require `MAE(new) <= MAE(best admissible reference)` at 24/48/72 h and `MAE(new) <= 1.05 × MAE(best admissible reference)` at 168 h for each target, plus `new/old MAE <= 1.02` per target. “Best admissible” means the strongest of the combined seasonal reference and an Owner-approved target-specific reference from Section 5.2, identified on calibration data and frozen before holdout.

- ~ The 1.05 long-horizon allowance is a candidate tolerance, not a measured uncertainty interval; it may be replaced by a holdout-derived confidence bound.
- ~ Strength: strongest protection against both a weak predecessor and a weak naive denominator; suitable for a later quality claim if evidence is adequate.
- ~ Trade-off: highest data/governance cost, and external references are not yet verified for all targets. The best-reference selection can overfit unless frozen and independently confirmed.
- ~ Aggregation: target-specific. A normalised cross-target mean may be displayed for management, but cannot activate a model if any target fails.

### Options not recommended as sole controls

- ~ A fixed absolute MAE/RMSE table copied from literature: rejected as a current primary gate because periods, units, grid level and information sets are not comparable.[S1][S3][S4]
- ~ A single cross-target average: rejected as an activation control because one target can compensate for another. If desired, use the mean of the 12 rMAE cells only as a labelled diagnostic after every target has passed.
- ~ MAPE as a common metric: rejected for price and not preferred for cross-target normalisation because of zero/near-zero and asymmetric-denominator problems.[S1][S2]

## 7. Minimal validation asset and protocol

### 7.1 Immutable actual/forecast asset

~ Store one row per model/version, issue time, target, delivery interval and forecast value, with:

- forecast issue timestamp `T`, delivery start/end in UTC, lead minutes and band;
- model/version and configuration hash, training-data cutoff and reference version;
- forecast value, actual value and units, actual-source version/finality timestamp;
- source type (`official exact copy`, `derived`, `model-predicted`), weather/input vintage and missing-data flags;
- baseline predictions generated at the same `T` from information available then.

~ Keep the raw asset immutable; publish a reproducible scoring table with all 24 MAE/RMSE cells per compared model, reference ratios, valid/expected counts and exclusions.

### 7.2 Rolling-origin backtesting

- ✓ Genuine forecasts must be out-of-sample; rolling-origin evaluation and a final chronological test segment avoid training/test contamination.[S1][S2]
- ~ Minimum protocol: use the available 24 months to create daily rolling issue origins over the latest 12 months, retraining/recalibrating as production would. Tune only on data before each origin. Preserve a final untouched chronological holdout for confirmation after any design choice.
- ~ Report all four lead bands from every origin; do not count overlapping issue/forecast pairs as independent evidence when constructing confidence intervals. Use blocked-by-issue-time bootstrap or a suitable forecast-comparison test rather than treating 15-minute residuals as independent.
- ~ Include all seasons, weekdays/weekends, holidays, DST transitions and observed high-volatility periods in coverage reports. Lago et al. recommend at least one year for price evaluation; the same coverage is a prudent minimum here, not proof that one year is enough for every regime.[S1]

### 7.3 Common pairs and missing data

- ~ Old, new and every controlling reference must be scored on the same valid pair set within each target/band/window. No model may select its own favourable subset.
- ~ Never impute validation actuals. Missing/revised actuals, unavailable baseline inputs and source outages are reported separately. A target/band with no valid holdout evidence cannot pass or support a quality claim.
- ~ For activation, require complete expected output timestamps and a predeclared coverage rule. Any excluded origin must be logged with reason before unblinding model results; repeated/systematic exclusions fail validation rather than being silently dropped.
- ~ Apply corrections/vintages consistently. A revised actual may be used only under a frozen revision policy; forecasts must never be regenerated with later information and presented as historical predictions.

### 7.4 Evidence required before any release-quality claim

~ At minimum:

1. Reproducible code/configuration, model and data versions, exact issue-time information set and chronological splits.
2. Complete actual/forecast/reference pairs and all native MAE/RMSE plus rMAE results for each target/band.
3. Evidence of the selected gate on rolling windows and confirmation on an untouched holdout, including failures and missing-data counts.
4. A comparison with the incumbent and frozen baseline(s), with uncertainty/block-bootstrap intervals or a suitable paired forecast-comparison test; the 1.02/1.05 margins must not be described as statistically significant without this.
5. Separate learned-model, exact-source-copy and derived-resolution results; no claim of native 15-minute skill from copied/interpolated source values.
6. Regime/season/holiday/volatility slices and evidence that no target failure is hidden by an aggregate.

‽ Only real implementation and actual data can establish attainable rMAE distributions, forecast-error variance, appropriate horizon weights, confidence margins, external-reference availability, actual 15-minute behaviour, operational missingness and whether any candidate is realistic.

## 8. Owner decision block — choices still required

**Research recommendation:** ~ Begin with **Option 2** to obtain defensible local evidence; revisit Option 1 or 3 after the one-year rolling backtest and untouched holdout. This recommendation follows from missing comparable multi-horizon evidence, not from a product-quality verdict.

| Decision | A | B | C / additional choice |
|---|---|---|---|
| Gate approach | Option 1 dual envelope with candidate ceilings | **Option 2 measurement-first baseline parity** | Option 3 reference-champion after asset/reference approval |
| Horizon metric | Disjoint lead bands proposed here | Cumulative 0–H windows | Owner must choose one; no mixing |
| Controlling aggregation | Target-specific, all bands must pass (recommended) | Target-specific weighted score with per-band diagnostic | Normalised cross-target aggregate diagnostic only; Owner states whether it may ever control |
| Horizon weights for predecessor score | 0.40/0.30/0.20/0.10 candidate | Equal 0.25 each | Other Owner-approved weights |
| Baseline | Lower of daily/weekly seasonal naive, rule frozen | Require passage against both | Owner-approved external/strong reference for Option 3 |
| Candidate numeric ceilings | Accept for calibration only | Defer until backtest | Replace with measured holdout-derived values |
| Price basis | Control exchange-price model quality separately | Additionally evaluate configured end-customer transformation | Owner confirms whether both require independent activation controls |

**Exact Owner confirmations needed before implementation of a final OQ-004 decision:**

1. Option 1, 2 or 3 (or defer), and whether Option 2 is only an initial activation floor rather than a release-quality claim.
2. Disjoint versus cumulative horizons and the predecessor horizon weighting.
3. Target-specific control versus any permitted normalised cross-target control.
4. Baseline/reference definitions, including whether both daily and weekly naive must pass and which external references are admissible.
5. Final numeric ceilings/tolerances only after backtest evidence; treatment of the existing 1.02 candidate and Option 3's proposed 1.05 long-horizon allowance.
6. Whether exchange price alone is the learned-model control and how configured end-customer price transformations are validated without double-counting exchange-model error.

## Sources

- **[S1]** Lago, Marcjasz, De Schutter, Weron (2021), *Forecasting day-ahead electricity prices: A review of state-of-the-art algorithms, best practices and an open-access benchmark*, Applied Energy 293, 116983. DOI: https://doi.org/10.1016/j.apenergy.2021.116983 ; checked full author version, especially Sections 5, 6 and Tables 2–3: https://arxiv.org/html/2008.08004 (accessed 2026-11-01).
- **[S2]** Hyndman, Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed., Chapter 5, especially §§5.8–5.10: metrics, scaled errors, rolling-origin evaluation: https://otexts.com/fpp3/accuracy.html (accessed 2026-11-01).
- **[S3]** Giacomazzi, Haag, Hopf (2023), *Short-Term Electricity Load Forecasting Using the Temporal Fusion Transformer: Effect of Grid Hierarchies and Data Sources*, e-Energy '23. DOI: https://doi.org/10.1145/3575813.3597345 ; checked author version, Sections 4–6 and Table 5: https://arxiv.org/html/2305.10559 (accessed 2026-11-01).
- **[S4]** Wendt, Stobert, Schulte, Weigold (2024), *Development of Forecasting Models for German Energy Prices and Carbon Intensity as a Decision Basis for Energy Flexibility Measures*. DOI and checked abstract: https://www.energy-proceedings.org/development-of-forecasting-models-for-german-energy-prices-and-carbon-intensity-as-a-decision-basis-for-energy-flexibility-measures/ (accessed 2026-11-01).
