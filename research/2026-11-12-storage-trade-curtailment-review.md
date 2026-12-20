# BKL-039 storage, cross-border trade and renewable-curtailment review

Status: **CLOSED under CHG-069 after same-reviewer final PASS**.
BKL039-01 is closed with no actionable findings; this remains research, not an
implementation approval.
Date: 2026-11-12. Change: CHG-069. This unit makes recommendations, not the
Owner's modeling decision. No product or model experiment was executed.

## Executive decision matrix

| Component | Recommendation | Rationale grounded in current code | Minimum additional evidence | Expected limitation even after that evidence |
|---|---|---|---|---|
| Storage | **retain as scenario** | BKL-034 corrected quarter-hour energy accounting, separate charge/discharge efficiencies and SOC/headroom. The remaining rule is an exogenous surplus heuristic without telemetry, terminal SOC or a dispatch objective. | For any historical-response model: timestamped charge/discharge, usable power/energy, availability and SOC semantics, all available at the forecast issue time. For optimization: additionally network location, operating objective and terminal-SOC convention. | National aggregate scenarios do not identify real fleet dispatch, network relief, causal price effects or avoided curtailment/CO2. |
| Cross-border trade | **retain as scenario** | BKL-035 adds only incremental exogenous `F`; realized national `cbpf` remains CO2-only and the synthetic import stack remains separate. Physical future flows would leak, and flows and prices are jointly determined. | For a later statistical candidate: archived issue-time commercial schedules (`cbet` or an equivalent), lagged flows with publication/revision evidence, and a boundary that excludes double counting. Physical optimization additionally needs transfer capacities, partner markets and network constraints. | A statistical flow association is not an exogenous causal price response; national net flows hide partners, loop flows and carbon origins. |
| Wind/PV curtailment and optimistic feed-in | **run bounded offline experiment** for a realized-feed-in regime correction; **integrate only after evidence** | Training already fits realized public net feed-in, so average curtailment and other realized losses are implicitly embedded in scales/monthly factors. A second generic percentage or wind-speed correction would be undocumented double correction. The open question is whether issue-time regime features reduce later-holdout positive bias. | Identical realized-feed-in rows, archived as-issued weather/model inputs, frozen unchanged baseline and strictly later holdout. A genuine potential-versus-curtailment model additionally needs interval-matched observed curtailment or available-generation energy with clear semantics. | Without observed curtailment, the candidate estimates only realized feed-in, not curtailment or potential generation. Regime associations need not transfer across market rules, fleet or network changes. |

No joint storage/trade/network optimization is recommended now. It has the
largest data burden and cannot manufacture missing counterfactual targets.

## Scope, method and evidence discipline

The review inspected the current implementation and the BKL-033/034/035/037
records, with BKL-034/035 taking precedence over superseded BKL-033 storage and
trade findings. The local `src/backend/var` directory was empty at the single
check in this unit. No local database, forecast archive or observed-curtailment
series was available; historical metrics quoted by earlier units were not
reused as new evidence. No forecast-skill, causal, measured-CO2 or measured-
curtailment conclusion is made.

External research was limited to targeted documentation. At most three direct
attempts were used for a source line; failed paths and remaining gaps are
recorded below rather than replaced by Gemini values. No bulk dataset, account,
paid request, production refresh, provider history pull or Gemini request was
used.

## 1. Exact current-state findings

### 1.1 Storage after BKL-034

Observed in `src/backend/app/co2.py:16-56` and
`src/backend/app/forecast.py:37-40,84-104`:

- `StorageScenario` remains frozen, zero-default and programmatically injected.
  It validates finite nonnegative capacity/power/SOC, SOC within capacity and
  `0 < round_trip_efficiency <= 1`.
- Both production forecast calls pass `dt_hours=0.25`. With
  `eta_c = eta_d = sqrt(round_trip_efficiency)`, charging adds
  `charge * eta_c * dt` to SOC and discharging subtracts
  `discharge * dt / eta_d`.
- Charge power is bounded by residual surplus, configured power and
  `(capacity-SOC)/(eta_c*dt)`. Discharge is bounded by positive residual,
  configured power and `eta_d*SOC/dt`. Charge and discharge are mutually
  exclusive.
- Charging occurs only for negative residual and discharging otherwise. This is
  a transparent surplus heuristic, not arbitrage, learned dispatch, reserve or
  price/CO2 optimization.
- The bias-anchor scenario is evaluated from initial SOC; the main interval
  loop owns the persisted SOC trajectory. Trade is applied after storage.
- There is still no terminal-SOC target/value, degradation, time-varying
  availability, separate fleet locations, observed dispatch or SOC telemetry,
  and no public charge/discharge/SOC forecast series. Initial-SOC and horizon
  effects therefore remain scenario assumptions.

The corrected arithmetic makes the scenario physically coherent at interval
level; it does not establish that the heuristic represents the German fleet or
improves forecasts. BKL-035's frozen deltas are sensitivities, not skill.

### 1.2 Trade after BKL-035 and the current source semantics

Observed in `src/backend/app/adapters.py:157-167`,
`src/backend/app/backfill.py:41-50`, `src/backend/app/co2.py:59-92`,
`src/backend/app/forecast.py:88-105,122-124` and
`src/backend/app/merit_order.py:5-15`:

- Both ingestion paths sum non-null partner values except `sum`, convert GW to
  MW, and persist only national derived import `max(F,0)` and export
  `max(-F,0)`. Partner identities/directions are discarded.
- Energy-Charts OpenAPI now independently confirms that `cbpf` is **cross-border
  physical flow**, positive import and negative export [S1]. `cbet` is a
  different series: scheduled commercial exchanges [S1].
- Actual import/export enters the current mix-CO2 numerator. It is not a price
  or residual predictor and is not required for every learning row. The
  configurable 15,000 MW import unit in the residual stack is synthetic.
- `TradeScenario.net_import_delta_mw = F` is exogenous and zero by default.
  Every estimated interval and the bias anchor use
  `R_scenario = R_after_storage - F`; the CO2 numerator adds
  `F * current_import_factor`. Load and `source_copy` prices are unchanged.
- Positive `F` is an incremental net-import sensitivity, not total physical
  flow, NTC, partner mix, loop flow or a trade forecast. The baseline synthetic
  import block is deliberately retained.

Boundary rules remain mandatory. Subtracting realized net imports while also
retaining an equivalent synthetic import supply would double count supply.
Conversely, treating the synthetic block as an endogenous import forecast is
also invalid. Future realized `cbpf` is leakage unless its issue-time
availability is proven, which physical realization normally does not provide.
Even archived commercial schedules or lagged flows remain endogenous market
outcomes: low prices can attract imports and high prices can induce discharge or
exports. A coefficient is therefore associational, not a causal elasticity.

### 1.3 Renewable targets, potential surplus and curtailment

Observed in `src/backend/app/calibration.py:53-95,103-134`,
`src/backend/app/adapters.py:13-23,102-115` and
`src/backend/app/merit_order.py:18-26`:

- `fit_candidate` fits onshore wind, offshore wind and solar separately against
  observed `public_power` values. Median observed/raw ratios determine a global
  scale and monthly factors. Prediction clips to configured capacity.
- Those targets are **realized public net electricity production**, not
  available-generation potential [S1]. Consequently, historical average
  curtailment, outages, other non-weather losses and weather-grid/fleet
  representativeness are already mixed into the fitted scales and monthly
  factors. The fit cannot identify their individual contributions.
- Applying another blanket wind-speed threshold or percentage reduction to this
  realized-feed-in model would correct some historical average effects twice.
  Only a separately justified potential-generation model would change that
  target boundary.
- Current weather inputs are six representative regional/grid samples using
  `wind_speed_100m` and irradiance. They are not plant-level hub-height wind,
  geographically distributed turbine curves or a national availability model.
- The residual dispatch's `surplus_export_curtailment` and `surplus_mw=-R` are
  potential-surplus labels only. They do not allocate exports, storage charging,
  other flexibility or curtailment and do not integrate observed curtailment
  MWh.
- `hydro_pumped_storage` generation is ingested, but it is neither charging
  power nor SOC and is not a curtailment observation. No observed curtailment,
  available-generation or counterfactual renewable target exists in the current
  backend contract.

Energy-Charts also exposes `public_power_forecast` for current, intraday,
day-ahead and week-ahead net-production forecasts [S1]. The schema does not make
these available-generation or curtailment forecasts, and a response
`generated_at` is not an archive of original issue times. They cannot be used
as leakage-safe historical predictors without immutable as-issued provenance.

## 2. Gemini narrative and supplied HTML audit

The Owner-provided file is
`research/interactive_visual_im_f3e2b2d8ec119957.html`, SHA256
`89ce7ffd93e28ceaa32ba118d0be1a7f4ce82d5dd65719ffdab6a7ae2b308e16`.
It was read only and left unchanged. The handoff-carried prose values are
hypotheses; the HTML itself contains no evidence that calibrates them to German
observations.

### 2.1 What the HTML actually computes

At HTML lines 1680-1688 and 1820-1865, the constants/defaults are installed
wind `80 GW`, conventional must-run `10 GW`, net export plus storage `15 GW`,
winter load `65 GW`, grid limit `52 GW`, and a single curve with thresholds
3/12/25/30 m/s:

- below 3 m/s: zero;
- 3 to below 12 m/s: `80 * ((v-3)/9)^3` GW;
- 12 through 25 m/s: 80 GW;
- above 25 through 30 m/s: linear storm reduction to zero;
- above 30 m/s: zero;
- `balanceLimit = winterLoad - 10 + 15`;
- `effectiveLimit = min(balanceLimit, gridLimit)`;
- `used = min(pTheo, effectiveLimit)` and
  `grid/balance reduction = max(0, pTheo-effectiveLimit)`.

Thus the default `52 GW` used and `28 GW` reduced are arithmetic consequences
of the selected cap, not measurements. The displayed default rate is exactly
`(80-52)/80 = 35%`. A deterministic reproduction of the formula also gives, at
26 m/s and unchanged other controls, potential 64 GW, used 52 GW,
grid/balance reduction 12 GW, storm loss 16 GW and displayed 35%.

### 2.2 Unsupported or misleading quantitative claims

| Claim/theme | Correction required before model use |
|---|---|
| **9-11 m/s** as a general curtailment/rated-wind threshold | No independent support was established. The HTML instead chooses rated output at 12 m/s. Rated wind speed is turbine-specific; neither it nor a single wind speed is a national curtailment threshold. Do not use 9-11 or 12 m/s as a correction switch. Two bounded NREL PDF attempts failed, so no alternative numeric turbine constants are adopted. |
| **45-55 GW** north-south/network transfer | No source, corridor definition, direction, time, contingency or transfer-capacity method is supplied. A national scalar applied to all wind output is not a network model and cannot identify north-south congestion. |
| **52 GW** network limit | This is a slider default in the HTML. It directly creates the default 28 GW/35% result. It is not observed available transfer capacity, realized north-south flow or a fitted parameter. |
| **20-45% curtailment** | The HTML produces scenario-dependent quotients from chosen limits, not observed curtailment frequencies or energy shares. The default is 35%; slider changes can move it without any observations. No such range is suitable as a calibration constant. |
| **80 GW potential at one wind speed** | This assumes one national curve and ignores turbine diversity, spatial weather, density/air density, hub heights, availability and fleet aggregation. Weather-grid wind at representative coordinates cannot be equated with simultaneous rated conditions at every turbine. |
| **15 GW net export + storage** | This merges different mechanisms and omits schedules, transfer constraints, charging power, SOC, efficiency and opportunity costs. It is a scenario sink, not measured surplus absorption. |

Open-Meteo documentation reinforces the provenance distinction: its normal
forecast series reflects the latest available model initialization and selected
weather grid cells; historical forecast verification requires the Historical
Forecast or Single Runs products [S2]. Neither a weather-grid value nor a
single-turbine curve supplies the missing national network/curtailment data.

### 2.3 Mechanisms that must not be conflated

1. A **single-turbine curve** maps hub-height wind to that turbine's output. A
   **fleet curve** requires plant/weather/availability aggregation. Neither is a
   national balance or transfer constraint.
2. **Weather-grid wind** is a model value at a selected height/cell, not a
   measured wind speed at every hub [S2].
3. The **national balance** relates load, all generation, exchanges and
   flexibility. The HTML omits PV and other time-varying generation from its
   balance limit and combines exports/storage as a fixed sink.
4. **Network transfer** is locational and time-dependent. Redispatch or other
   generation/storage adjustments for system security cannot be inferred from a
   national wind cap. Current EnWG §13a separately documents operator-requested
   generation/storage adjustments and their actual timing, extent, duration and
   reasons [S4].
5. **Einspeisemanagement/renewable curtailment** needs a defined reporting
   taxonomy and counterfactual energy baseline. The bounded research did not
   establish a current interval-matched public series or its revision/license
   terms; this remains an explicit source gap, not a zero-curtailment finding.
6. **Market-related curtailment/negative prices** is not identical to network
   curtailment. EEG §51 reduces the payment value to zero during negative spot
   prices, subject to its stated exceptions; that payment rule is not a GW
   measurement of physically withheld energy [S5].
7. **Storm shutdown/availability loss** is not automatically Einspeisemanagement,
   Redispatch or market curtailment. It changes available generation before any
   network/market allocation and needs its own label.

### 2.4 Internal formula/display inconsistencies

- The KPI labeled `Abgeregelt (Netz/Bilanz)` displays only `pCurtGrid`, but above
  25 m/s the percentage adds storm loss and divides by nameplate 80 GW. At
  26 m/s, the displayed 12 GW is neither `35% * 80 GW` nor `35% * 64 GW`; the 35%
  also includes the separately displayed 16 GW storm loss. The numerator,
  denominator and KPI quantity therefore do not describe one consistent rate.
- Below/at 25 m/s the rate divides grid/balance reduction by post-storm
  `pTheo`; above 25 m/s it divides grid/balance plus storm by 80 GW. This
  denominator/numerator switch prevents a single time-series interpretation.
- `pTheo` is called theoretical potential but already includes the storm
  reduction, while `pStormLoss` is measured against 80 GW nameplate. Potential,
  available and curtailed energy are therefore not cleanly separated.
- `vHasStorm(v)` uses `>=25`, whereas storm loss uses `v>25`. At exactly 25 the
  chart marks a storm series although the computed storm loss is zero.
- The cause text chooses `Nord-Süd` whenever `gridLimit <= balanceLimit`, but the
  same min-cap arithmetic cannot establish a physical north-south bottleneck.
- The graph combines a national balance cap and a claimed network cap without
  identifying Redispatch, Einspeisemanagement, market curtailment and storm as
  separate quantities.

The HTML is usable only as an illustrative assumption explorer after relabeling;
it is not evidence or calibration for this forecast.

## 3. Source and data boundaries

### 3.1 Sources actually used

All web sources below were retrieved on 2026-11-12.

- **[S1] Energy-Charts API OpenAPI 3.1, version 2.0**,
  https://api.energy-charts.info/openapi.json . Defines interval-start
  timestamps, response `generated_at`/availability fields, `public_power` as
  public **net** production, `public_power_forecast`, `cbpf` physical flows and
  `cbet` scheduled commercial exchanges with positive-import signs. The schema
  has no observed-curtailment or available-generation endpoint. Unless stated
  otherwise API data are CC BY 4.0 with attribution; price licenses are
  zone-specific and some other zones are private/internal only. Default rate
  limits and dynamic throttling apply. No time-series endpoint was requested.
- **[S2] Open-Meteo Weather Forecast API documentation**,
  https://open-meteo.com/en/docs . Documents weather-model grids, grid-cell
  selection/downscaling, latest-initialization stitching, and Historical
  Forecast/Single Runs APIs for archived as-issued forecast verification.
  Usage license depends on non-commercial/commercial/self-hosted context. Only
  documentation was retrieved.
- **[S3] Bundesnetzagentur/SMARD, Electricity generation and consumption**,
  https://www.smard.de/page/en/wiki-article/5884/6042 . Discusses realized
  feed-in, conventional flexibility and simultaneous renewable surplus/exports.
  It does not expose or define an available-generation/curtailment target.
- **[S4] EnWG §13a, Erzeugungsanpassung und ihr bilanzieller und finanzieller
  Ausgleich**, https://www.gesetze-im-internet.de/enwg_2005/__13a.html .
  Establishes a legal generation/storage-adjustment mechanism and the need to
  communicate actual time, extent, duration and reasons; it is not a public
  national curtailment time series.
- **[S5] EEG §51, Verringerung des Zahlungsanspruchs bei negativen Preisen**,
  https://www.gesetze-im-internet.de/eeg_2014/__51.html . Establishes the
  negative-price payment rule, not physical curtailment measurement.

### 3.2 Bounded failed accesses and unresolved questions

- Netztransparenz: the first targeted Einspeisemanagement path returned an
  application 503; the site root was reachable but did not expose the required
  dataset semantics in the fetched text. No dataset was downloaded. Current
  publication cadence, interval resolution, counterfactual methodology,
  revisions and reuse license for an observed-curtailment series remain
  **unverified**.
- Bundesnetzagentur: one guessed Netzengpassmanagement path returned 404. The
  SMARD article above was retrieved instead. No current BNetzA curtailment table
  was obtained.
- The old EEG §14 URL now says `weggefallen`; it was not used as current law.
  The bounded legal/source line was then stopped. No claim is made that current
  Einspeisemanagement reporting is unavailable in principle.
- NREL reference-turbine PDF: both `www.nrel.gov` and `docs.nrel.gov` retrieval
  attempts failed at transport level. No turbine thresholds or alternative
  numeric curve were adopted.
- Local history: the single `src/backend/var` listing was empty. Earlier
  database hashes, row counts and sensitivity values remain historical records
  only; no data analysis was reproduced in BKL-039.

### 3.3 Minimum data contract for any later experiment

1. Realized onshore/offshore/solar feed-in with interval start/end, units,
   source, retrieval time, revision/finality and license.
2. Immutable as-issued weather or net-production forecasts with original model
   run and publication time. Latest-revised archive weather is not an
   operational forecast substitute.
3. If claiming curtailment: observed withheld energy or available generation
   with plant/category coverage, counterfactual definition, interval alignment,
   publication/revision time and reuse rights. Negative residual, negative
   prices and public net-production forecasts are not substitutes.
4. If adding trade: archived issue-time commercial schedules and/or lagged
   physical flows with revision history; preserve partner/gross/net boundary and
   remove any equivalent synthetic supply from the same accounting identity.
5. If learning storage: actual charge and discharge, SOC/usable capacity,
   efficiency/availability and dispatch semantics. Pumped-storage generation
   alone is insufficient.

## 4. Lean options compared separately

| Component | Current transparent scenario / no new feature | Data-driven historical response | Explicit physical/optimization approach |
|---|---|---|---|
| Storage | **Recommended now.** Keep corrected deterministic sensitivity and `none` default; expose no telemetry or skill claim. | Not yet justified. Requires dispatch/SOC and issue-time features; associations would not identify counterfactual dispatch. | **Not recommended now.** Multi-interval optimization needs objective, terminal SOC, fleet/network data and independent validation. Feasibility would not prove accuracy. |
| Trade | **Recommended now.** Keep incremental `F` separate from actual `cbpf` and synthetic imports. | Later bounded candidate only with as-issued schedules/lagged flows and strict boundary tests; **integrate only after evidence**. Endogeneity remains. | **Not recommended now.** Meaningful coupling needs transfer/network/partner stacks and foreign prices; a price-taker flow rule cannot estimate its own price feedback. |
| Curtailment | Keep potential-surplus label but do not interpret it as curtailment; no blanket correction of the realized-feed-in fit. | **Run the bounded experiment below.** It tests realized-feed-in bias correction only unless observed curtailment becomes available. | **Integrate only after evidence.** A potential-minus-curtailment or network optimization model requires observed curtailment/available generation, locations and constraints; otherwise its allocation is untestable. |

## 5. Smallest leakage-safe optimistic-forecast experiment

This is a proposal for a later Owner-approved unit. It was **not run** in
BKL-039. The smallest useful candidate is a direct correction of realized
feed-in, not a storage/trade/curtailment joint model.

### 5.1 Frozen rows, targets and executable temporal contract

1. Select one target at a time (`wind_onshore`, `wind_offshore`, `solar`) and
   freeze the current baseline implementation/version and all input hashes.
   Before reading outcomes, predeclare one forecast-origin/horizon family:
   target, weather model/run family, forecast cadence, origin timezone, delivery
   resolution, the retained horizon or horizon set, and any rolling-origin fit
   cadence. The minimal design retains exactly one origin cadence and one fixed
   horizon so delivery time and issue time have an unambiguous relationship.
2. Use the immutable row identity
   `K = (target, origin/horizon-family, issue_time, delivery_start,
   delivery_end, horizon)` and the delivery identity `D = (target,
   delivery_start, delivery_end)`. Freeze `K`, `D`, `horizon`, predictor
   `available_time`, target `published_at`, target `final_at` and target
   `revision_id` in the join manifest. A label is admissible at origin `o` only
   when its selected revision satisfies `final_at <= o`; if only publication
   metadata exists, require `published_at <= o` and a predeclared finality rule.
   A missing timestamp, an ambiguous selected revision or a later revision that
   would change the selected label makes the row inadmissible. Delivery time or
   retrieval time alone never proves label availability.
3. Build chronological rows with realized public net feed-in `Y_t` and only
   predictors whose `available_time <= issue_time`: archived weather forecast
   values, baseline predicted renewable/load/residual and calendar fields. No
   latest-revised weather, realized future `cbpf`, realized future prices or
   curtailment may enter a predictor. The target-publication rule in step 2 is
   an additional fitting restriction, not permission to use realized targets as
   issue-time features.
4. Predeclare ordered cutoffs `D_train_end < D_validation_start` and
   `D_validation_end < D_holdout_start` on delivery intervals. Partition by
   **delivery interval**, not merely by forecast issue time:
   `D_train <= D_train_end`, `D_validation` lies between the validation bounds,
   and `D_holdout >= D_holdout_start`. If multiple origins or horizons are
   retained, assign all rows with the same `D` to one partition (grouping) or
   purge every duplicate `D` outside its assigned partition. No target interval
   may occur in more than one partition, even under different origins/horizons.
5. For each evaluation origin `o`, form its fit using only the predeclared
   training partition and labels admissible at `o`. Define
   `max_training_final_at <= o`; therefore the last eligible training interval
   must satisfy both its delivery-partition bound and the observed publication
   lag. With a single fit at origin `o*`, impose a horizon/publication-lag
   embargo: exclude any training row whose `final_at > o*`, including an
   earlier-delivery row finalized only after `o*`. If the fit is refreshed,
   define rolling origins `o_1..o_k` before evaluation and refit at each `o_i`
   using only labels with `final_at <= o_i`; never reuse coefficients, regime
   thresholds or clipping decisions learned from a later origin. Validation
   follows the same origin-specific cutoff rule, and the final holdout remains
   evaluative only.
6. Join baseline and candidate on exactly the same frozen `K` within each
   evaluation fold, not only on delivery timestamps. Record row counts, gaps,
   dropped duplicate-delivery groups, embargoed labels and a SHA256 hash of the
   ordered join manifest. Fit the unchanged baseline and every
   correction/threshold only on the origin-eligible training rows; use
   validation only for the predeclared candidate choice and never tune on the
   final holdout.

The temporal checks are executable assertions over the frozen manifest, not
narrative assurances:

- `K` is unique per model/fold input, and baseline/candidate `K` sets are
  identical within each compared fold;
- pairwise set intersections of `D` across training, validation and final
  holdout are empty, including across all retained origins and horizons;
- every predictor has `available_time <= issue_time`;
- every fitting label has `final_at <= fit_origin` (or satisfies the frozen
  publication/finality rule), and every validation-selection label satisfies
  the same cutoff at its selection origin;
- each rolling fit's maximum admitted `final_at` is no later than its origin,
  and no final-holdout label enters any fit, threshold or candidate decision;
- all delivery bounds, horizon values, duplicate-delivery grouping/purge counts
  and embargo exclusions match the predeclared contract.

Any failed assertion stops the experiment before metrics are computed.

### 5.2 Candidate and regimes

- Candidate: a simple training-fitted residual correction
  `Y_hat = max(0, Y_hat_baseline + g(X_issue))`, with the existing capacity cap
  handling frozen and explicitly evaluated for clipping. `g` may be a linear or
  similarly small model using baseline forecast level, predicted residual/load
  and calendar/weather-regime terms. Compare it with the unchanged baseline and
  a training-only seasonal/error-mean control.
- Derive any high-renewable threshold from **training-predicted** values, not
  holdout outcomes and not hand-tuned m/s or percentages. Apply that frozen
  threshold to issue-time holdout predictions.
- Use realized negative day-ahead prices only as a post-hoc evaluation regime;
  do not use them as predictors unless that delivery interval's price was
  actually published by issue time.
- Report per-target signed bias (`forecast - realized`) and MAE overall, in the
  high-renewable regime and in the negative-price regime, with counts. Include
  the other regimes and clipping rates so an average improvement cannot hide a
  high-surplus deterioration.

### 5.3 If observed curtailment becomes available

Define available potential separately as `P_t = Y_t + C_t` only when `C_t` is an
interval-matched, semantically compatible observed withheld-power series.
Then evaluate potential forecast and curtailment forecast errors separately and
reconcile `Y_hat = P_hat - C_hat`. Do not add storm availability loss, exports,
storage charging, Redispatch energy and Einspeisemanagement into one `C_t`
unless the source methodology explicitly supports that boundary. Without such
`C_t`, this decomposition and any measured-curtailment claim are forbidden;
only the realized-feed-in candidate above is allowed.

### 5.4 Done and abort criteria for that later unit

Done requires: the predeclared origin/horizon family and delivery-partition
keys; the frozen `K`/`D` join manifest and data hashes; demonstrated original
issue times and target publication/finality times; empty delivery intersections
across all partitions; origin-specific label cutoffs and any required embargo
or rolling-origin refits; passing key, availability and non-overlap assertions;
training-only fitted correction; identical baseline/candidate fold rows;
overall and regime bias/MAE with counts; unchanged baseline results; and a
retain/integrate recommendation based on predeclared no-worse controlling-
target and high-regime criteria. Any integration remains a separate Owner
decision and must pass the existing per-target guard and independent review.

Abort before fitting or metrics, without a skill conclusion, on any duplicate
`K`, delivery-interval overlap between partitions, missing/ambiguous origin or
horizon, predictor available after issue time, fitting label with
`final_at > fit_origin`, unavailable publication/finality evidence, failed
rolling-origin/embargo rule, or baseline/candidate key mismatch. Also abort if
rows/licenses are insufficient, future-revised inputs are unavoidable, or
regime samples are too sparse for the predeclared reporting rule. If observed
curtailment is absent, report that source gap and restrict the result to
realized feed-in. Do not impute a curtailment target from negative residual or
the Gemini simulator.

## 6. Recommended sequence and open findings

1. **Owner choice first:** retain the corrected storage and incremental-trade
   scenarios; do not add either as a forecast feature under current evidence.
2. **Data readiness:** secure immutable realized-feed-in and as-issued weather
   archives. Separately resolve current TSO curtailment semantics/revisions and
   reuse rights if a physical curtailment target is desired.
3. **One bounded experiment:** test only the realized-feed-in regime correction
   on identical later rows. This directly tests optimistic bias without a second
   undocumented average-curtailment correction.
4. **Evidence-gated extension:** consider a true potential/curtailment model
   only after observed curtailment or available generation is established.
   Consider historical trade/storage features only after their own telemetry and
   issue-time contracts exist.
5. **No optimization jump:** joint physical/network optimization remains a
   later research question, not an implementation recommendation.

Open findings are source/data gaps, not hidden implementation approvals:
current TSO curtailment publication/revision/license details are unresolved;
no local database is present; no as-issued forecast archive was established;
storage dispatch/SOC telemetry is absent; partner/issue-time trade data and
network constraints are absent. Same-reviewer final PASS closed BKL039-01 and
BKL-039 with no actionable findings on 2026-11-12; no implementation follow-up
ID is created before the Owner selects an option.

Commit draft: `Evaluate storage trade and renewable curtailment`.
