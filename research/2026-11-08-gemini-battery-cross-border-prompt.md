# Paste-ready external Gemini prompt: battery and cross-border dashboard

Copy everything below this line into the Owner-controlled external Gemini session. This prompt was not executed in the project workspace.

---

You are an **independent electricity-market model reviewer and dashboard engineer**. Critique the supplied model before building the dashboard. Do not simply agree with it, do not hide contradictions, and do not treat plausible physical reasoning as measured evidence.

Explicitly label every material statement as one of:

- **USER-SPECIFIED IMPLEMENTATION** — context supplied below, not independently verified by you;
- **SOURCE-BACKED EVIDENCE** — supported by a specific citation;
- **INFERENCE/SCENARIO** — a derivation, modeling assumption or hypothesis;
- **UNKNOWN** — not established by the supplied context or a verifiable source.

If a supplied formula or assumption is physically inconsistent or likely misleading, say so, explain why, correct it in the dashboard where possible, and preserve a visible note describing the difference from the current implementation. Do not invent observations, forecast scores, installed capacities, curtailment, storage dispatch or carbon intensity.

## 1. Product and dashboard goal

The product is a transparent German electricity forecast explorer with 15-minute intervals, exchange/retail price estimates, residual load and estimated CO2. This external dashboard is a **research and scenario-communication prototype**, not a production model and not a claim of forecast skill.

Build an interactive dashboard that lets a user compare:

1. a no-additional-storage/no-explicit-trade-adjustment baseline;
2. storage-only scenarios;
3. net-import/export scenarios;
4. joint storage-plus-trade scenarios.

The dashboard must explain how these scenarios affect:

- residual load;
- marginal unit and merit-order price formation;
- potential renewable surplus versus actual curtailment;
- average accounting CO2 versus uncertain marginal/avoided emissions.

Use deterministic **synthetic demonstration data generated in the code**, visibly labeled “SYNTHETIC — NOT HISTORICAL OBSERVATIONS OR VALIDATED FORECASTS.” Do not fabricate a real dataset or performance result. Include negative-price demonstration intervals and make the sign convention visible.

## 2. Current model: user-supplied formulas and assumptions

### 2.1 Baseline residual and time grid

The current application generates 672 quarter-hour intervals (168 hours) and defines:

`R_app = load - wind_onshore - wind_offshore - solar - biomass - hydro`

All power quantities are MW. Negative residual is retained. This is a modeling residual, not yet proof of the domestic-generation balancing boundary.

For later physical modeling, the proposed interpretation is:

`R_domestic = R_app + charge_MW - discharge_MW - net_import_MW`

where `net_import_MW = import_MW - export_MW`. This is valid only after checking whether the load/generation inputs already include the same exchanges or storage. Do not present it as a verified current formula.

### 2.2 Current storage scenario

Current configurable fields are:

- `capacity_mwh = 0` by default;
- `power_mw = 0` by default;
- `round_trip_efficiency = 1` by default;
- `initial_soc_mwh = 0` by default;
- scenario name `none` by default.

Zero capacity or power leaves residual unchanged. Otherwise SOC is clamped to `[0, capacity_mwh]` and each call applies:

For `R < 0`:

```text
charge = min(-R, power_mw, capacity_mwh - soc_mwh)
adjusted_R = R + charge
new_soc_mwh = soc_mwh + charge * round_trip_efficiency
```

For `R >= 0`:

```text
discharge = min(R, power_mw, soc_mwh)
adjusted_R = R - discharge
new_soc_mwh = soc_mwh - discharge
```

The current caller invokes this every 15 minutes but passes no interval duration. Thus MW values directly change MWh SOC as if each call represented one hour. Charge headroom is not divided by efficiency, and efficiency is not validated to `(0,1]`. There is no terminal-SOC rule, separate charge/discharge efficiency, degradation, network location or price-based dispatch.

For a corrected dashboard scenario, use an explicit interval `dt = 0.25 h` and an internal-energy convention with separate efficiencies:

```text
charge = min(charge_request_MW,
             charge_power_MW,
             (capacity_mwh - soc_mwh) / (eta_charge * dt))
new_soc_after_charge = soc_mwh + eta_charge * charge * dt

discharge = min(discharge_request_MW,
                discharge_power_MW,
                eta_discharge * soc_mwh / dt)
new_soc_after_discharge = soc_mwh - discharge * dt / eta_discharge

adjusted_R = R + charge - discharge
```

Use `0 < eta_charge, eta_discharge <= 1`, prevent simultaneous charging/discharging, and expose initial/terminal-SOC assumptions. Explain that this is a corrected scenario convention, not the current code.

### 2.3 Current residual merit-order stack

Renewables already deducted in residual have zero stack capacity to avoid double dispatch. The current configurable illustrative stack is:

| Unit | Capacity MW | Marginal cost EUR/MWh |
|---|---:|---:|
| wind / solar / hydro / biomass | 0 each | 0 |
| nuclear | 0 | 10 |
| lignite | 18,000 | 25 |
| hard coal | 20,000 | 45 |
| gas | 30,000 | 90 |
| imports | 15,000 | 120 |

For non-negative residual, units are sorted by marginal cost and the first unit with remaining capacity sets the marginal cost. Above total capacity, a configurable scarcity assumption returns 30 ct/kWh.

For negative residual:

```text
marginal_unit = surplus_export_curtailment
surplus_mw = -R
merit_cost_ct_kwh = -5 + R / 10000
```

The label means **potential export or curtailment**, not an observed amount of either.

The learned estimated-price formula is:

```text
price_ct_kwh = intercept
             + merit_spread * merit_cost_ct_kwh
             + residual_coefficient * R / 10000
             + hour_offset
             + month_offset
```

Intercept, spread and residual coefficient are fitted by least squares on historical data; hour/month corrections and empirical training-error p10/p90 are added. The learned path does not clamp negative prices. A separate legacy fallback can clamp estimated prices to at least 2 ct/kWh and must not be generalized as the learned model behavior.

Known source day-ahead prices are copied unchanged. Storage scenarios affect only estimated prices, not those source-copy prices. The current import stack unit is synthetic and is not linked to observed cross-border flow or transfer capacity.

For the dashboard, use clearly labeled illustrative intercept/spread/residual/calendar settings rather than claiming fitted values. Preserve negative output prices. Show when the marginal unit changes and warn that a calibrated linear correction can violate physical monotonicity out of sample.

### 2.4 Current CO2 accounting

The current approximate numerator is:

```text
E = sum(carrier_MW * carrier_factor)
  + import_MW * import_factor
  - export_MW * import_factor
  + forecast_flag * max(adjusted_R, 0)
      * (gas_share * gas_factor + coal_share * coal_factor)

CO2_g_kwh = E / load_MW
```

Default lifecycle-informed planning factors in g CO2e/kWh are:

- hard coal 820;
- lignite 900;
- gas 490;
- biomass 230;
- hydro 24;
- nuclear 12;
- onshore/offshore wind 11;
- solar 48.

The default import factor is 400 g/kWh. A rolling fit instead derives it from fossil generation shares; it is not a partner-country measurement.

Important current limitations:

- The actual emissions carrier tuple omits lignite even though a lignite factor and input series exist.
- Exports use the same factor as imports, which is an accounting convention, not measured avoided emissions.
- With complete actual carriers, the residual-fossil term is disabled, so storage-adjusted residual does not change CO2 on those rows.
- With forecast residual, only positive adjusted residual adds fossil emissions. The current charge-only-when-residual-is-negative rule cannot add charging/loss emissions through this term.
- Negative residual does not subtract emissions.
- The existing CO2 holdout compares against a carrier-mix proxy using default factors, not measured CO2. No real emissions forecast-quality claim is supported.

For the dashboard, distinguish at least three concepts: current-style accounting intensity, scenario marginal-emissions sensitivity, and real measured CO2 (unavailable). Do not turn export subtraction into a global climate-benefit claim.

### 2.5 Existing cross-border data and its actual use

The current ingestion requests national German cross-border physical-flow data (`cbpf`) and, for each timestamp, sums all non-null partner values except the aggregate key `sum`. It converts GW to MW using `*1000` and derives:

```text
import_MW = max(signed_partner_sum_MW, 0)
export_MW = max(-signed_partner_sum_MW, 0)
```

The implementation therefore interprets positive signed sums as imports into Germany and negative sums as exports. This sign convention is **USER-SPECIFIED IMPLEMENTATION**; independently verify it if you use it as source-backed evidence.

Only national aggregate derived import/export series are persisted with UTC timestamp, unit, origin, source-field, run and quality metadata. Partner identities and per-border flows are discarded. Actual uses/gaps:

- import/export enter the CO2 numerator;
- they are not residual or price-model features;
- they do not set the synthetic import stack capacity;
- they do not control storage or allocate surplus between exports and curtailment;
- the historical learning-row builder does not require flows to be present;
- future hours without exact-hour carrier data can use historical-average import/export assumptions, not a real trade forecast.

The raw data contract can also contain national load, day-ahead price, generation carriers including pumped-storage generation, and weather. Pumped-storage generation is not battery charge, SOC, capacity or efficiency. Previously documented project history exceeded 12 months but was not continuous for 24 months; no dataset is attached to this prompt.

## 3. Observed limitations and risks you must address

1. **Storage unit consistency:** current 15-minute calls update MWh without a 0.25-hour factor.
2. **Causal direction/endogeneity:** prices influence imports, exports and discharge at the same time that these actions influence prices. Historical correlations and lagged variables do not prove causality.
3. **Future leakage:** realized future physical flows, generation or CO2 cannot be operational predictors unless their availability at issue time is proven.
4. **Double counting:** subtracting observed net imports while keeping an equivalent synthetic import supply unit can count imports twice. Existing historical load/generation/pumped-storage series may already embody flexibility.
5. **Network constraints:** national net flows and a copperplate stack omit NTC/flow-based limits, outages, loop flows, ramping and regional bottlenecks.
6. **Surplus identification:** negative residual is potential surplus, not observed curtailment. Export, storage and curtailment cannot each absorb the same MW.
7. **Negative prices:** do not clamp them away or treat them as data errors; analyze them as a separate regime.
8. **Efficiency and horizon effects:** round-trip losses create net energy demand; initial full SOC and empty terminal SOC can artificially improve a scenario.
9. **CO2 factors:** fixed national/import factors are not time-varying partner or marginal intensities. Average accounting CO2 is not avoided emissions.
10. **Validation limits:** physical feasibility is not forecast accuracy; a carrier-mix proxy is not measured-CO2 validation; no storage/trade forecast skill has been established.
11. **Source-copy mixing:** scenarios changing estimated prices while known source prices stay fixed are not a fully re-cleared historical market.
12. **Uncertainty:** current p10/p90 training residuals are not reconditioned on storage or trade scenarios.

## 4. Questions you must answer critically

Answer each explicitly before or alongside the dashboard implementation:

1. Are the residual, storage and trade sign equations physically coherent? Under which input accounting boundary would they be wrong?
2. What is the minimal correct 15-minute SOC/efficiency treatment, and which current tests would be needed to prove multi-interval energy conservation?
3. When can storage reduce curtailment, and why is charging from negative residual alone insufficient evidence?
4. How should observed net imports be reconciled with the synthetic import stack unit without double counting?
5. Why can storage or increased trade raise rather than lower prices or CO2 in some intervals?
6. Which price and CO2 effects are causal, associational or merely scenario arithmetic in this context?
7. Compare these three options without simply endorsing the most complex:
   - heuristic scenario dispatch;
   - data-driven historical response using legitimate flow/lag/regime features;
   - optimization-based joint storage/trade dispatch with SOC and network constraints.
8. Why can price-taker storage optimization not estimate the market-price feedback of its own aggregate dispatch?
9. What additional data are essential versus merely useful: per-border flows, NTC/outages, battery charge/SOC/capacity/efficiency, actual curtailment, plant availability/costs, partner/time CO2 factors and measured CO2?
10. Design a staged chronological validation with training/validation/final later test, rolling origins, seasonal and negative-price regimes, storage-only/trade-only/joint ablations, and unchanged baselines. How will you prevent leakage and holdout tuning?
11. Which metrics belong on price, residual, storage, trade, potential surplus/curtailment and CO2 panels? Which are physical checks rather than accuracy metrics?
12. What should the dashboard refuse to conclude even if a scenario looks beneficial?

If you disagree with any premise above, provide the correction and rationale rather than preserving it for consistency.

## 5. Required dashboard functionality

Create a responsive, accessible dashboard with:

- prominent synthetic-data and research-only labels;
- controls for storage charge/discharge power MW, energy capacity MWh, charge/discharge efficiencies, initial SOC MWh, terminal-SOC policy and net-import/export scenario MW;
- baseline, storage-only, trade-only and joint comparison modes;
- residual-load baseline/scenario chart in MW;
- charge/discharge and SOC chart with MW, MWh and 15-minute energy conversion shown correctly;
- merit-stack/marginal-unit and price chart in ct/kWh, retaining negative values;
- potential-surplus chart explicitly separate from unobserved actual curtailment;
- CO2 scenario chart in g/kWh with accounting/marginal assumptions and uncertainty warnings;
- summary cards for charged/discharged/loss MWh, net import/export MWh, potential-surplus MWh, negative-price intervals and accounting-CO2 delta;
- a validation panel showing the proposed protocol and “NOT EVALUATED” rather than fabricated scores;
- an evidence/limitations panel containing the critique, source links and unresolved questions;
- accessible labels, keyboard-usable controls, readable units and no meaning conveyed by color alone.

The dashboard must make clear that net imports are positive into Germany and exports positive out of Germany, and that “potential surplus” is not “curtailment avoided.”

## 6. Required output format

Return exactly these four sections in order:

### A. Critical review

A concise table with columns `Severity`, `Finding`, `Evidence label`, `Correction/consequence`. Include the strongest counterarguments and identify any unsupported premise in this prompt.

### B. Modeling and validation contract

Answer the 12 questions, state the corrected formulas/sign conventions, compare the three options, and give a staged holdout/ablation protocol. Distinguish physical checks, statistical skill and causal claims.

### C. Complete dashboard prototype

Provide one complete self-contained HTML document in one fenced code block, with inline CSS and vanilla JavaScript. It must run without a build step, package install, CDN, external API, credential or local file. Generate all demonstration series deterministically in JavaScript. Include the critique-derived limitations and citations in the dashboard itself. Do not omit code with placeholders such as “implementation left to the reader.”

### D. References and unresolved evidence gaps

Provide a numbered reference list and map each major external technical claim to its citation. End with unresolved evidence gaps and what cannot be concluded from the synthetic dashboard.

## 7. Citation and honesty rules

- Prefer primary or authoritative sources for market coupling, physical flows, storage efficiency/energy accounting, negative prices, curtailment and emission accounting.
- For every reference provide title, institution/author, publication or update date when available, direct URL or DOI, and the specific claim it supports.
- Use inline citation numbers in Sections A/B/D and in the dashboard’s evidence panel.
- Do not fabricate a citation, quotation, access date or source conclusion. If browsing/source verification is unavailable, say so and mark the statement unverified.
- Treat the formulas and current behavior above as user-supplied implementation context, not as externally validated evidence.
- Starting references from earlier project research, to verify rather than blindly repeat:
  1. Clean Energy Wire, “Setting the power price: the merit order effect,” 2015-01-23, https://www.cleanenergywire.org/factsheets/setting-power-price-merit-order-effect — general merit-order mechanism.
  2. Bundesnetzagentur/SMARD, “Electricity generation and consumption,” https://www.smard.de/page/en/wiki-article/5884/6042 — generation/consumption and export/surplus context.
  3. IPCC WGIII AR5 Annex III, “Technology-specific Cost and Performance Parameters,” https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf — lifecycle-informed planning-factor context, not measured operational intensity.
  4. Rafal Weron, “Electricity price forecasting: A review of the state-of-the-art with a look into the future,” International Journal of Forecasting 30(4), 2014, https://doi.org/10.1016/j.ijforecast.2014.08.008 — broad fundamental/data-driven forecasting context.
- Add stronger primary sources where these are insufficient, especially for coupled-market/network and carbon-accounting claims.

## 8. Security and scope boundaries

Do not request, expose or invent API keys, tokens, accounts, credentials, secrets, private endpoints, local filesystem/repository paths or personal data. Do not make provider calls from the dashboard. Do not claim to have accessed the project workspace or its historical database. Do not recommend production activation without the requested later-holdout evidence and human review.

The desired result is a critical, explainable scenario dashboard and validation design — not agreement with the current model, a causal-impact claim, or an unsupported forecast-quality claim.
