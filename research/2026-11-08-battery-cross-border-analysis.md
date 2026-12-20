# BKL-033 battery storage and cross-border electricity trade

- **Date:** 2026-11-08
- **Role:** Researcher/Registrar; research and external-prompt preparation only
- **Status:** CLOSED under CHG-062; independent review `5eb7ee20` PASS with no actionable findings
- **Boundary:** no product/model/provider/scheduler change, no Gemini or provider call, no new empirical forecast-skill claim and no Owner implementation decision

## Executive conclusion

Battery storage and cross-border trade both change the supply/demand balance, but neither has a universally signed effect on prices, curtailment or CO2.

- **Storage** adds demand while charging and supply while discharging. It can reduce renewable curtailment and peak residual load when usable power, energy capacity and state of charge (SOC) align with surplus/scarcity. Round-trip losses increase total input energy, so storage can increase emissions when charging is carbon-intensive or when it displaces relatively clean generation later.
- **Net imports** reduce the domestic generation requirement; **net exports** increase it. Trade can absorb renewable surplus or relieve scarcity, but flows are constrained by networks and are simultaneously determined with coupled-market prices. Observed imports are therefore not an exogenous explanation of low prices.
- **Merit-order effects are nonlinear.** Charging can move the clearing point to a more expensive marginal unit; discharging or imports can move it to a cheaper unit. The effect depends on the stack, availability, network constraints and market rules, not just average residual load. Negative prices must remain possible.
- **Surplus is not curtailment.** Negative residual load is only potential surplus. Actual exports, storage charging, renewable curtailment and other flexibility must be observed or explicitly allocated; the current model does not identify that split.
- **Average CO2 intensity is not avoided emissions.** A defensible emissions comparison needs time-varying charging and displaced marginal generation, plus country/time-specific import factors. Export subtraction may serve a territorial accounting convention but is not proof of a global emissions benefit.

The current application already exposes a zero-default deterministic `StorageScenario`, a configurable residual merit-order stack and aggregate Energy-Charts `cbpf` import/export series. It does **not** currently provide a physically consistent battery-energy trajectory, joint storage/trade dispatch, partner-specific trade/carbon modeling, observed curtailment or measured-CO2 validation. The lean path proposed below is: establish accounting/unit correctness and baselines first, evaluate an explicitly non-causal heuristic scenario second, add historical response features only on incremental later-holdout evidence, and consider joint optimization only if its additional data and complexity are justified. This is a staged recommendation, not an Owner selection.

## Evidence method and limitations

This record uses targeted static inspection of the current implementation and tests:

- storage and CO2: `src/backend/app/co2.py:7-56`, `:59-102` and `src/backend/app/forecast.py:53-129`;
- residual/price fitting and holdouts: `src/backend/app/load_price.py:31-39`, `:71-79`, `:88-139`, `:191-228` and `src/backend/app/merit_order.py:3-43`;
- cross-border ingestion and persistence: `src/backend/app/adapters.py:13-20`, `:139-178`, `src/backend/app/backfill.py:34-57` and `src/backend/app/persistence.py:96-121`;
- current behavior tests: `src/backend/tests/test_co2.py:28-75` and `src/backend/tests/test_live_runtime.py:26-31`, `:75-89`.

Earlier bounded project research supplies the historical context and public references listed at the end. No source was contacted again. The local `src/backend/var/` directory is empty in this checkout, so the previously documented SQLite history was not available for a fresh read-only empirical analysis. Consequently, this unit reports code-derived facts and previously recorded data evidence, not new storage/trade coefficients, counterfactual emissions or forecast metrics.

Labels below distinguish **observed implementation** from **physical interpretation** and **proposal**. Unknown means not established by the allowed checks.

## 1. Physical mechanisms versus model meaning

### 1.1 Residual-load accounting

Define, for one interval:

- `L`: electrical load in MW;
- `G`: renewable plus other generation already deducted by the application in MW;
- `B >= 0`: battery AC charging power in MW;
- `D >= 0`: battery AC discharge power in MW;
- `M >= 0`: imports into the modeled region in MW;
- `X >= 0`: exports out of the modeled region in MW.

Under a domestic-generation balancing convention, a useful physical interpretation is:

`R_domestic = L + B + X - D - M - G`.

Before storage and trade adjustments, the application uses the simpler modeling quantity:

`R_app = L - G = L - wind_onshore - wind_offshore - solar - biomass - hydro`.

If `F = M - X` is net import and the accounting boundary is verified, then:

`R_domestic = R_app + B - D - F`.

This equation is **not** permission to subtract `cbpf` blindly from the current series. The exact Energy-Charts `load`/generation boundary and any embedded exchange, pumped-storage or curtailment semantics must be checked first. Otherwise imports, exports or storage can be counted twice.

Physical consequences:

1. Charging raises the remaining generation requirement by `B`; discharging lowers it by `D`.
2. Imports lower domestic generation by `M`; exports raise it by `X`.
3. Over a full cycle, `sum(D * dt) < sum(B * dt)` for round-trip efficiency below one. Storage shifts energy but is a net energy consumer.
4. The equation does not prove plant-level dispatch. Network location, transfer capacity, outages, ramping, must-run generation and market coupling can prevent the simple balance from determining actual flows or prices.

### 1.2 Merit-order prices

In an unconstrained single-node approximation, generators are ordered by short-run marginal cost and the last accepted unit sets the common clearing price. Low-marginal-cost renewables shift the residual demand seen by conventional units [S1]. Storage and trade alter that residual demand:

| Action | Immediate balance effect | Possible price effect, not a guarantee |
|---|---|---|
| Charge battery | More demand | Can raise the price in charging hours or move the marginal unit upward; negative prices can still remain negative |
| Discharge battery | More supply | Can reduce scarcity and lower the price in discharge hours |
| Increase net imports | Less domestic generation required | Can displace expensive domestic units and lower the domestic clearing price |
| Increase net exports | More domestic generation required | Can pull more expensive domestic units into the stack and raise the domestic price |

The response is discontinuous at unit boundaries and need not be proportional to MW. Real coupled markets determine flows and prices together. Network constraints, block orders, ramping, must-run CHP, availability, fuel/carbon costs and strategic bidding break the simple stack. A regression coefficient on observed imports must therefore not be interpreted as the causal effect of an additional import MW.

Negative day-ahead prices are real observations, not invalid values. Prior project inspection found 743 negative hourly observations, minimum -250.32 EUR/MWh, among 14,647 prices [S1/S2 research record]. Negative prices can reflect inflexibility, must-run/contractual constraints, curtailment economics and other effects not identified by the current data. Models should preserve them and evaluate negative-price periods separately rather than clamp at zero.

### 1.3 Surplus, exports and curtailment

A negative residual can be written as potential surplus `S = max(-R, 0)` MW. It is not an observation of curtailment. In a simplified balance, surplus can be absorbed by exports, storage charging or other flexibility; only the remaining renewable energy that could have been generated but was withheld is curtailed:

`potential surplus = exports used to absorb surplus + storage charging from surplus + other flexibility + curtailment`,

with interval-energy conversion and all terms bounded by physical/network availability. The actual decomposition is generally not identified by national net flow and generation alone.

Storage reduces curtailment only when it charges from energy that otherwise would have been curtailed. Charging that displaces exports or other flexible demand does not establish the same curtailment benefit. Export capacity and battery power/energy limits must be applied jointly, not sequentially with each option absorbing the same MW.

### 1.4 CO2: average accounting and marginal effects

For a scenario comparison, an interval-level marginal emissions approximation is:

`delta_emissions = I_charge_marginal * B * dt - I_displaced_marginal * D * dt`,

summed over time, where the first term includes the energy that will be lost in storage and the second identifies what discharge actually displaces. The sign is ambiguous. Charging with coal-heavy imports and later displacing low-carbon generation can increase emissions; charging otherwise-curtailed renewables and displacing coal/gas can decrease them.

For imports, a consumption-based accounting approximation adds `M * I_origin` and, only under a consistent territorial/consumption boundary, accounts exports with a corresponding factor. This is not the same as measuring marginal avoided emissions. Partner-specific, time-varying origin mixes and network loops matter; one fixed import factor is an assumption.

The IPCC factors used by the application are lifecycle-informed planning proxies, not measured operational or country-specific intensities [S3]. The existing CO2 holdout compares model variants against a carrier-mix proxy calculated with default factors, not measured CO2. It cannot establish real emissions forecast skill.

## 2. Current implementation: support and exact gaps

### 2.1 `StorageScenario`

**Observed support.** `StorageScenario` has `capacity_mwh`, `power_mw`, `round_trip_efficiency`, `initial_soc_mwh` and `name`. Defaults are zero capacity/power, 100% efficiency, zero initial SOC and name `none`; the live runtime uses this zero default unless a scenario is injected programmatically. No public scenario endpoint or persisted scenario configuration was found.

For active capacity/power, the implementation clamps SOC to `[0, C]` and applies, per call:

- if `R < 0`:
  - `charge = min(-R, P, C - SOC)`;
  - `R_adjusted = R + charge`;
  - `SOC_new = SOC + charge * eta`.
- otherwise:
  - `discharge = min(R, P, SOC)`;
  - `R_adjusted = R - discharge`;
  - `SOC_new = SOC - discharge`.

The forecaster calls this sequentially over 672 15-minute intervals. Adjusted residual is exposed as `residual_load_mw`, passed to estimated price prediction and passed to the mix-CO2 calculation. Known day-ahead prices remain `source_copy`; storage does not alter them. The bias-anchor calculation uses the same storage adjustment convention.

**Material gaps.**

1. **MW/MWh time conversion:** `apply()` receives no interval duration. `charge_mw` and `discharge_mw` update `soc_mwh` directly even though the caller invokes them every 15 minutes. As written, one call behaves like a one-hour energy step. SOC energy conservation is therefore not physically consistent with the 15-minute forecast.
2. **Efficiency convention:** the full round-trip factor is applied on charging and discharge is 1:1. That can be a convention, but charge headroom is `C-SOC`, not `(C-SOC)/eta`, so charging near full is unnecessarily restricted. There is no validation that `0 < eta <= 1`; values above one can create stored energy.
3. **Dispatch rule:** charge occurs only for negative residual and discharge only for non-negative residual. This is a surplus heuristic, not price arbitrage, cost/CO2 optimization, reserve dispatch or a learned operating strategy. There is no terminal-SOC requirement, dynamic availability, degradation, separate charge/discharge efficiencies, pumping/turbine distinction or network location.
4. **Initial/terminal state:** only initial SOC is configured. Results can depend on a full initial battery or on emptying it by the horizon end; no cyclic/terminal-value control prevents a misleading horizon effect.
5. **CO2 asymmetry:** on rows with a complete actual carrier set, `forecast_residual=False`, so adjusted residual does not change CO2 emissions. On forecast-residual rows, only positive adjusted residual adds fossil emissions. The current charge-only-in-negative-residual rule therefore cannot add charging emissions or round-trip-loss emissions; storage can reduce or leave model CO2, but cannot increase it through that mechanism.
6. **Output exposure:** adjusted residual is exposed, but charge, discharge and SOC trajectories are not forecast API series. Actual battery/pumped-storage dispatch and SOC are not learned or presented as telemetry.
7. **Unit tests are contract tests, not physical validation:** the existing test expects 50 MW charging with `eta=0.8` to produce 40 MWh in one direct call. It confirms current arithmetic but does not test 15-minute energy conservation, a multi-interval cycle, losses, invalid efficiencies or terminal SOC.

### 2.2 Residual merit-order price model

**Observed support.** Historical and predicted residual are `load - wind_onshore - wind_offshore - solar - biomass - hydro`. Renewable capacities in the residual stack are zero to prevent dispatching them twice. The configurable default stack is:

| Unit | Capacity MW | Marginal cost EUR/MWh |
|---|---:|---:|
| wind / solar / hydro / biomass | 0 each | 0 |
| nuclear | 0 | 10 |
| lignite | 18,000 | 25 |
| hard coal | 20,000 | 45 |
| gas | 30,000 | 90 |
| imports | 15,000 | 120 |

For negative residual, dispatch returns `marginal_unit=surplus_export_curtailment`, `surplus_mw=-R` and:

`merit_cost_ct_kwh = -5 + R / 10000`.

For residual above all domestic plus import capacities it returns `scarcity_beyond_imports` at 30 ct/kWh. These surplus/scarcity values, capacities and marginal costs are configurable assumptions, not observed bids, plant availability, transfer capacity or measured curtailment.

The learned estimated-price formula is:

`price_ct_kwh = intercept + merit_spread * merit_cost_ct_kwh + residual_coefficient * R / 10000 + hour_offset + month_offset`.

Training fits intercept, spread and residual coefficient by least squares, then hour/month corrections and empirical training-error p10/p90. The learned path has no output-price clamp, so negative estimates are possible. A separate legacy fallback used when no learned price model handles an unknown price still applies `max(2, 24 - wind/5000 - solar/7000)` and cannot represent negative estimates.

**Gaps relevant to storage/trade.**

- The 15 GW import stack unit is a synthetic domestic residual-supply option. It is not actual `cbpf`, has no partner direction, no NTC/flow-based constraint and no time-varying foreign price or availability.
- Historical fitting does not include import, export, net flow, storage, SOC, pumped-storage generation or curtailment features. Storage-adjusted residual can be supplied at prediction time, but there is no corresponding storage feature in historical fitting and no counterfactual training target.
- Source-copy prices stay fixed under scenarios while estimated prices change. A dashboard must label this mixed actual/scenario presentation and avoid claiming a fully re-cleared historical market.
- Hour/month offsets and p10/p90 are retained when residual is scenario-adjusted; the uncertainty intervals are not reconditioned on storage/trade regimes.
- A fitted spread or residual coefficient need not enforce monotonic physical price response out of sample. Stack sanity checks are needed separately from statistical error.
- Curtailment and export are one label with a potential-surplus MW value. No observed curtailment target, MWh integration or allocation among exports, storage and curtailment exists.

### 2.3 Actual `cbpf` use, country and direction

**Observed ingestion.** Both live and bounded-backfill paths request Energy-Charts `cbpf` with `country="de"`. For each timestamp they sum every non-null `values` entry except the key `sum`, convert GW to MW with `*1000`, and derive:

`import = max(signed_sum, 0)` and `export = max(-signed_sum, 0)`.

Thus the implementation interprets positive partner-signed sums as imports into Germany and negative sums as exports from Germany. Excluding `sum` avoids adding an aggregate on top of partner entries. A recorded test uses Austria +0.5 GW and France -1.0 GW and expects 0 MW import/500 MW export. The test confirms code semantics; this unit did not independently reverify the provider's sign documentation.

Raw persistence stores only these two derived national series with location `DE`, origin `derived`, source field `cbpf`, UTC timestamp and run/quality metadata. Partner identities and individual directions are discarded. Both import and export rows are emitted, one normally zero.

**Actual downstream use.**

- Import/export are included in the current mix-CO2 numerator.
- They are not included in `residual_load()`, `fit_load_price()`, `fit_merit_order()` or the residual stack's import capacity calibration.
- They are not used to control storage dispatch or to allocate `surplus_export_curtailment` between exports and curtailment.
- `learning_examples()` requires load, price and five renewable/other targets but not import/export, so complete learning rows need not contain a flow observation.
- On forecast hours without any exact-hour carriers, the forecaster constructs historical averages for available series, including import/export, and zeros fossil averages before separate residual allocation. This is an estimated-flow assumption, not a trade forecast.

**Double-counting and interpretation risks.**

1. Subtracting actual net imports from residual while retaining the 15 GW synthetic import unit would count import supply twice. A later model must choose a consistent boundary: observed/exogenous net flow with the synthetic import unit removed or appropriately adjusted, or endogenous import dispatch without separately subtracting the same flow.
2. Historical load, generation, pumped-storage and physical flows may already embody storage/trade responses. Applying another storage scenario on top without defining a baseline can double count existing flexibility.
3. `public_power` includes a `hydro_pumped_storage` generation field, but residual fitting does not use it. It is not battery SOC, charge energy, efficiency or total storage capacity and must not be substituted for them.
4. National net aggregation hides partner-specific simultaneous imports/exports, transit/loop flows and carbon origins. Netting can make gross flexibility needs invisible.
5. Actual future `cbpf` would be target leakage in an operational price forecast unless a corresponding forecast/schedule was genuinely available at issue time. Physical realized flows are not automatically valid future features.

### 2.4 Current CO2 formula and trade/storage boundaries

For required carrier set `K`, the implementation computes approximately:

`E = sum(G_i * f_i for i in K) + M * f_import - X * f_import + forecast_flag * max(R_adjusted, 0) * (gas_share * f_gas + coal_share * f_coal)`

and returns `E / load` in g/kWh. Defaults include coal 820, lignite 900, gas 490, biomass 230, hydro 24, nuclear 12, wind 11 and solar 48 g CO2e/kWh. Default import factor is 400; rolling fitting replaces it with a fossil-mix intensity rather than a partner-country measurement.

Additional observed limits:

- The `REQUIRED`/emissions carrier tuple omits lignite even though a lignite factor exists and public-power ingestion captures lignite. Actual lignite is therefore not included in the emissions sum. Rolling import-factor fitting combines hard coal plus lignite in the coal denominator and applies the hard-coal factor to that aggregate.
- Exports use the same factor as imports, which is a simple accounting convention, not proof of exporter/importer marginal emissions.
- Negative residual does not subtract emissions. No artificial 20 g/kWh floor remains, but this does not make the result a validated grid-intensity forecast.
- Complete actual carriers suppress the residual-fossil term. Partial actual carriers can coexist with `forecast_residual=True`; summing those carriers plus a positive full residual-fossil allocation risks double counting.
- Storage changes predicted residual, not the load denominator, charging-source mix, losses or partner factors. Physical storage emissions effects are therefore only partially represented.

## 3. What existing persisted data can and cannot answer

### Available with existing raw observations

The raw store can retain timestamped national load, day-ahead price, generation carriers (including pumped-storage generation), aggregate derived import/export and weather, with source/origin/run/quality metadata. Previously documented history covered 2024-11-01 through 2025-12-09, with 943,753 raw rows and 14,647 complete load/price learning examples; December 2025 was partial and continuous 24-month coverage was not achieved. Those are prior records, not data re-queried in this unit.

With a suitable restored/exported history, existing fields support:

- descriptive net-flow analysis `F=import-export`, direction, seasonality and contemporaneous associations with residual/price;
- chronological candidate models using only features available at forecast issue time, with explicit leakage controls;
- scenario sensitivities after a separately reviewed correction of storage energy accounting;
- observed pumped-storage **generation** as a limited covariate or validation context, clearly not SOC or battery telemetry;
- negative-price and high/low-residual regime analyses;
- arithmetic sanity checks and ablations against the current no-storage/no-explicit-flow baseline.

### Not established by existing data

- battery/pumped-storage charging power, SOC, usable energy/power capacity, efficiency, availability, dispatch objective or terminal state;
- partner-level flow direction after persistence, commercial schedules, NTC/available transfer capacity, outages, flow-based constraints, loop flows or network bottlenecks;
- actual renewable curtailment/redispatch and the counterfactual energy that would have been generated;
- plant bids, fuel/carbon price inputs, unit availability, ramping and must-run constraints;
- time- and partner-specific import emission factors, marginal displaced generation and measured grid-CO2 targets with necessary rights;
- point-in-time revisions/publication availability for every feature or complete continuous 24-month history.

Additional sources are therefore required for causal storage/trade dispatch, joint network optimization, actual curtailment evaluation and real CO2 claims. BKL-002 remains the separate Owner blocker for Electricity Maps access/rights and continuous history; this research neither resolves nor bypasses it.

## 4. Three lean modeling options

### Option A — explicit heuristic scenario dispatch

**Form.** Define storage power/energy/efficiency/SOC rules and an exogenous net-trade schedule or sensitivity. Apply them to residual, then use the existing stack and clearly labeled CO2 accounting assumptions.

A physically explicit later convention could use interval `dt` hours, internal stored energy `SOC` in MWh, charge efficiency `eta_c` and discharge efficiency `eta_d`:

- `charge = min(surplus_or_dispatch_request, P_charge, (C-SOC)/(eta_c*dt))`;
- `SOC_new = SOC + eta_c*charge*dt`;
- `discharge = min(positive_residual_or_dispatch_request, P_discharge, eta_d*SOC/dt)`;
- `SOC_new = SOC - discharge*dt/eta_d`;
- `R_adjusted = R + charge - discharge - F`, only after verifying the trade boundary.

No simultaneous charge/discharge, exact interval-energy accounting and terminal-SOC treatment should be explicit. Either observed net trade or the synthetic import supply unit must be used consistently.

**Strengths:** smallest transparent extension; useful for sensitivity and communication; deterministic scenarios need no claim that historical storage responds the same way.

**Limits:** rule choice drives results; no price/CO2 optimum, causal effect or forecast skill follows. A price-taker rule can respond to prices but cannot by itself estimate the market-price feedback of a large storage fleet. Existing unit and CO2 asymmetries must be resolved before interpreting results.

**Best use:** first offline benchmark and dashboard scenario engine, always labeled scenario rather than forecast/telemetry.

### Option B — data-driven historical response

**Form.** Add net flow and legitimate lagged/calendar/regime features to load/residual/price candidates; optionally model pumped-storage generation or net flow as separate targets. Compare storage-only, trade-only and joint feature ablations against identical baselines.

**Strengths:** reuses national historical data and existing guarded chronological evaluation; can discover nonlinear/regime-dependent associations and test whether trade features add predictive value.

**Limits:** prices, imports/exports and storage dispatch are simultaneous. High prices can attract imports and cause discharge; treating observed flow as the cause reverses causal direction. Lagging a variable does not automatically make it exogenous. Realized future flow is leakage. Without SOC, capacities, network constraints and curtailment observations, this remains associational and cannot support a reliable storage/trade counterfactual or CO2 avoidance claim.

Negative-price behavior may require regime-aware or probabilistic models; an unbounded linear candidate is a lean baseline, not a complete market model. Any model must preserve negative outputs and evaluate calibration by regime.

**Best use:** second stage only if it improves strictly later holdouts over Option A/current controls without unavailable future inputs.

### Option C — optimization-based joint storage/trade dispatch

**Form.** Optimize storage and interconnector schedules over a horizon with SOC/power/efficiency constraints, import/export limits and a stated objective such as system cost, price-spread arbitrage, curtailment or emissions. For market-price feedback, clear supply/demand jointly rather than treating prices as unaffected exogenous inputs.

**Strengths:** enforces energy, capacity and network constraints; prevents double allocation of the same surplus; can model multi-interval coupling, terminal SOC, trade capacity and scenario objectives coherently.

**Limits:** highest data/calibration/operations burden. NTC or flow-based data, plant availability/costs, foreign stacks, losses, ramping and CO2 origins become important. Optimization finds the best response to assumptions, not necessarily observed market behavior. A price-taker arbitrage optimum cannot estimate the price impact of the optimizer's own aggregate dispatch. Validation must distinguish constraint feasibility from forecast accuracy.

**Best use:** later research when joint physical counterfactuals are explicitly required and their input data justify the complexity; not the lean first implementation.

### Comparison and staged recommendation

| Criterion | A. Heuristic | B. Historical response | C. Joint optimization |
|---|---|---|---|
| Existing-data readiness | High after accounting correction | Medium for associations, low for causal claims | Low for a coupled physical system |
| Transparency | High | Medium | High for constraints, but many calibrated inputs |
| Price feedback | Existing simplified stack only | Statistical association, endogenous | Possible only with joint clearing; absent in price-taker form |
| Curtailment identification | Potential-surplus scenarios only | Not without target/counterfactual data | Scenario allocation only unless observations calibrate it |
| CO2 validity | Assumption-led sensitivity | No real-CO2 skill without measured target | Scenario accounting; still depends on origin/marginal factors |
| Complexity/cost | Lowest | Moderate | Highest |

**Recommended sequence, without an Owner decision:** do not jump to optimization. First make the baseline accounting/test contract physically coherent; then use Option A for transparent offline sensitivities; allow Option B only on incremental out-of-time evidence; retain Option C as a separate later research gate if joint network/dispatch questions remain.

## 5. Staged holdout and validation design

### Stage 0 — accounting, provenance and deterministic controls

1. Freeze a data dictionary for load, generation, imports/exports, pumped storage, residual and curtailment boundaries. Verify the `cbpf` sign and timestamp/finality semantics before new modeling.
2. Test MW-to-MWh conversion at 15/60 minutes, multi-cycle energy balance, efficiency bounds, SOC/power limits, no simultaneous charge/discharge, initial/terminal SOC and zero-default identity.
3. Test trade direction and partner aggregation, missing/null flows, GW/MW conversion, no `sum` duplication and no double counting between observed flows and the import stack unit.
4. Define CO2 accounting boundaries, including lignite, partial-carrier behavior, imports/exports and storage losses. Keep measured intensity, lifecycle proxy and marginal avoided emissions distinct.
5. Preserve the current model as the control. No activation follows from passing physical sanity tests alone.

### Stage 1 — frozen chronological benchmark

1. Use point-in-time data actually available by each forecast cutoff. Separate training, validation and a final strictly later untouched test period. Do not tune on the final test.
2. Use rolling-origin folds across seasons and high/low-renewable, negative-price and scarcity regimes. A single 70/30 split can remain a lean initial screen, not the sole evidence.
3. Run identical rows for current baseline, storage-only, trade-only and joint candidates. Heuristic parameters and thresholds are selected only on training/validation; the later test is evaluative only.
4. Ensure actual future `cbpf`, generation, CO2 or revised capacity is not used as an operational predictor unless its issue-time availability is proven. Report any latest-revised historical analysis separately.
5. Include the existing previous model, fresh linear candidate and calendar/hour baselines. Keep no-worse activation guards per target and require independent review before any later Owner activation decision.

### Stage 2 — metrics and counterfactual discipline

- **Price:** MAE and RMSE in ct/kWh overall and for 24/48/72/168-hour horizons; report negative-price/high-price subsets and interval coverage/calibration rather than hiding them in an average.
- **Residual/load:** MAE/RMSE in MW and bias; check residual identity and scenario deltas in MW, plus MWh over intervals.
- **Storage:** charge/discharge MWh, loss balance, SOC/energy feasibility, terminal-SOC sensitivity and cycles. These are physical consistency measures, not accuracy without observed dispatch.
- **Trade:** net/gross flow errors and direction metrics only if flows are actually forecast; NTC/network feasibility for scenarios. Do not use realized future flow both as predictor and target without a clear forecasting design.
- **Surplus/curtailment:** potential-surplus MWh separately from observed curtailment MWh. If no curtailment target exists, report only potential-surplus scenarios.
- **CO2:** retain the current proxy comparison only as proxy evidence. Real CO2 quality requires an authorized measured target and partner/marginal-factor evaluation. Report absolute and delta emissions with boundaries and no universal reduction claim.

Reject candidates with future leakage, infeasible SOC/energy balances, double-counted imports/generation, worse controlling target metrics or unexplained regime failures. A statistically better associational model still must not be marketed as a causal storage/trade effect.

### Stage 3 — optional optimization gate

Proceed only with a separately approved data/validation plan. Validate constraints on synthetic edge cases first, then backtest with point-in-time costs/capacities and foreign-market assumptions. Compare against the frozen simpler controls, conduct sensitivity to NTC, efficiencies, fuel/carbon costs and terminal SOC, and test rollback to the previous active model. If optimization does not outperform or answer a needed physical question, retain the leaner option.

## 6. External Gemini prompt

The self-contained prompt is in `research/2026-11-08-gemini-battery-cross-border-prompt.md`. It contains the product/dashboard goal, formulas and assumptions, existing-data contract, observed limitations, explicit critique questions, deterministic synthetic-data requirement, requested dashboard/output structure, citation rules and a ban on secrets, local-only paths and unsupported quality claims. It was prepared for Owner-controlled use outside the workspace and was **not executed**.

## 7. Public references and evidence status

No new retrieval was performed for BKL-033. The following references were retrieved and recorded by earlier bounded project research; they support general mechanisms, not validation of this application's storage/trade skill.

- **[S1]** Clean Energy Wire, “Setting the power price: the merit order effect,” 2015-01-23, https://www.cleanenergywire.org/factsheets/setting-power-price-merit-order-effect (retrieved 2026-11-05 in BKL-019): merit-order ordering, demand/supply clearing and renewable residual-demand mechanism.
- **[S2]** Bundesnetzagentur/SMARD, “Electricity generation and consumption,” https://www.smard.de/page/en/wiki-article/5884/6042 (retrieved 2026-11-05 in BKL-019): conventional generation bridges renewable/demand gaps and exports can coexist with renewable surplus. Historical negative-price counts are from the separately recorded local BKL-019 dataset, not from this web page.
- **[S3]** IPCC WGIII AR5 Annex III, “Technology-specific Cost and Performance Parameters,” https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf (recorded 2026-11-01 in BKL-009): source context for lifecycle-informed planning factors, not measured operational/country-specific intensity.
- **[S4]** Rafal Weron, “Electricity price forecasting: A review of the state-of-the-art with a look into the future,” International Journal of Forecasting 30(4), 2014, https://doi.org/10.1016/j.ijforecast.2014.08.008 (DOI recorded 2026-11-05 in BKL-019): broad fundamental/data-driven modeling distinction. No detailed quotation or unsupported causal method is attributed to it.

## Disposition

Research and the external prompt are CLOSED under CHG-062 after independent review `5eb7ee20` PASS with no actionable findings. BKL-033 is closed and removed; next-free BKL-034 remains unchanged. No implementation follow-up ID or BEH row is created. Any correction, model integration, provider request or production activation requires a later Owner-approved BKL. Commit draft: `Analyze battery and cross-border modeling`.
