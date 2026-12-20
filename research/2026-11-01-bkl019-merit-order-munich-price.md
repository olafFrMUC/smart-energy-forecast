# BKL-019 — residual merit order and Munich retail price formation

Research/implementation date: 2026-11-05 (handoff dated 2026-11-01). Public requests were bounded; no paid calls, backfill, deployment or neural-model claim.

## 1. Sources and conclusions

### Residual dispatch, marginal pricing and negative prices

- Clean Energy Wire, **“Setting the power price: the merit order effect”**, 2015-01-23, https://www.cleanenergywire.org/factsheets/setting-power-price-merit-order-effect (retrieved 2026-11-05): generators are ordered by running cost; demand/supply intersection sets the common clearing price; low-running-cost renewables push conventional units out of the money. This supports an explainable residual-load/marginal-unit approximation, not a claim that the simplified app reproduces the real auction.
- Bundesnetzagentur/SMARD, **“Electricity generation and consumption”** wiki page, https://www.smard.de/page/en/wiki-article/5884/6042 (retrieved 2026-11-05): conventional generation flexibly bridges the gap between renewable generation and demand; exports can coexist with surplus renewable feed-in. This supports residual dispatch and honest export/surplus treatment.
- Existing Energy-Charts history, read locally without a new request: **743 negative hourly observations**, minimum **−250.32 EUR/MWh**, among 14,647 prices with 8,566 distinct values. Negative actual prices are therefore evidence, not an error to clamp away. Curtailment bids, must-run/ramping constraints and cross-border auction coupling are not identified by this dataset; the model labels them as limitations/assumptions.

### Explicit mechanism versus implicit ML

Rafał Weron, **“Electricity price forecasting: A review of the state-of-the-art with a look into the future”**, International Journal of Forecasting 30(4), 2014, DOI https://doi.org/10.1016/j.ijforecast.2014.08.008, is the bounded public review reference for the distinction between fundamental and data-driven price models. The DOI page yielded no extractable text in this environment, so no detailed quotation is attributed to it. The implementation conclusion is structural: an ML/neural model can approximate merit-order outcomes only implicitly when relevant generation, load, fuel/carbon, availability, calendar and cross-border features plus representative data exist. It cannot guarantee a marginal unit, monotonic stack, physical dispatch or negative-price mechanism out of sample.

The app itself contains **no neural network and no ML framework dependency**. Its existing model is an explicit least-squares residual/calendar model. The new candidate makes the stack explicit and calibrates only its spread and residual/calendar corrections; it is not presented as neural learning.

### German consumer price formation and Munich/your-city

- UStG §10(1), https://www.gesetze-im-internet.de/ustg_1980/__10.html (current text retrieved 2026-11-05): VAT is based on consideration excluding VAT. UStG §12(1), https://www.gesetze-im-internet.de/ustg_1980/__12.html: standard rate **19% of the tax base**. VAT is consequently multiplicative on the configured relevant net subtotal, not a fixed gross add-on.
- StromStG §3, https://www.gesetze-im-internet.de/stromstg/__3.html (current text retrieved 2026-11-05): standard electricity tax **20.50 EUR/MWh = 2.05 ct/kWh**, a net tax component before VAT where the standard rate applies. Reductions/exemptions and supplier treatment are not inferred.
- SWM Infrastruktur, **“Netzzugang Strom”**, https://www.swm-infrastruktur.de/strom/netzzugang/ (retrieved 2026-11-05): identifies the Munich network-access framework and links to grid-fee documents. Two deeper guessed fee URLs returned 404; no verified current your-city working-price decomposition was obtained. Therefore **no exact current Munich grid/levy total or official tariff is asserted**. Network charges, levies and supplier/procurement items remain separately configurable, source/year-specific inputs. Fixed monthly base charges, metering fees and supplier-specific products are outside this per-kWh model.

Two guessed Tibber public page URLs returned 404; the Owner-supplied screenshot remains the reference, not a verified public tariff page.

## 2. Explainable residual merit-order candidate

`residual = load − wind_onshore − wind_offshore − solar − biomass − hydro` (MW), then the storage-adjusted residual uses the same stack. Renewable output is deducted once. The configured stack contains all requested carriers; wind/solar/hydro/biomass have zero residual-stack capacity to avoid double dispatch. Nuclear capacity defaults to zero for post-2023 Germany but remains configurable.

| Unit | Residual capacity MW | Assumed marginal EUR/MWh | Treatment |
|---|---:|---:|---|
| wind / solar / hydro / biomass | 0 each | 0 | already deducted; no double counting |
| nuclear | 0 | 10 | configurable legacy/non-DE assumption, inactive for DE |
| lignite | 18,000 | 25 | illustrative variable-cost order |
| coal | 20,000 | 45 | illustrative variable-cost order |
| gas | 30,000 | 90 | illustrative variable-cost order |
| imports | 15,000 | 120 | finite proxy, not physical flow telemetry |

Capacities/costs are transparent development assumptions, **not current plant bids, fuel prices or availability**. Negative residual selects `surplus_export_curtailment`, with base `−5 + residual/10000 ct/kWh`; it denotes potential export or curtailment, not proof of either. Residual above domestic plus import capacity selects a configurable **30 ct/kWh scarcity assumption**. There is no output clamp.

Chronological training fits ordinary least squares:

`exchange_ct_kwh = intercept + merit_spread × marginal_cost_ct_kwh + residual_coefficient × residual/10000 + hour_offset + month_offset`.

Empirical residual p10/p90 come from training errors including calendar corrections. The guard requires nonconstant, not-all-zero holdout predictions; load must not worsen against predecessor/baseline and merit price MAE must not worsen against predecessor, a freshly fitted linear candidate or the hour baseline. Otherwise the previous model remains active.

## 3. One bounded existing-history evaluation

Command: `python -u -m app.history_analysis var/history-2024-2026.db` (2026-11-05). Existing data only: 943,753 raw rows, 2024-11-01 through 2025-12-09, 14,647 learning examples; chronological train **10,252**, later holdout **4,395**. Candidate `merit-order-20261105T214420Z` was saved, **not activated**. The active predecessor remains `load-price-20261103T221454Z`.

Full-holdout MAE:

| Target | Merit candidate | Previous | Fresh linear | Simple baseline |
|---|---:|---:|---:|---:|
| Load MW | 4,878.688959 | **3,188.805579** | same load model | 4,878.688959 |
| Price ct/kWh | **2.384084** | 2.652522 | 2.385806 | 3.431333 |

Price MAE by supported trailing horizon (ct/kWh):

| Hours | Merit | Previous | Fresh linear | Hour baseline |
|---|---:|---:|---:|---:|
| 24 | **1.013384** | 1.633188 | 1.013478 | 2.819411 |
| 48 | **0.964200** | 1.171171 | 0.966586 | 2.783213 |
| 72 | 1.125257 | **0.998017** | 1.127404 | 2.410561 |
| 168 | 1.334324 | 1.516391 | **1.334012** | 3.562148 |

Although full-holdout price MAE improves slightly over fresh linear and predecessor, the controlling load guard fails, so the previous model is retained. This is not a merit-order accuracy claim. Candidate predictions vary from **−5.594019 to 21.486864 ct/kWh**, pass the nonconstant/nonzero guard and retain negative values. The 24-month target is still not met.

## 4. Munich net + VAT calibration

Implemented formula for every interval:

- `net_energy = exchange + supplier_procurement_net`
- `net_subtotal = net_energy + fixed_grid_levies_taxes_net`
- `VAT = net_subtotal × 0.19`
- `gross_retail = net_subtotal + VAT`.

The screenshot supplies **44.27 total = Strom 25.63 + taxes/levies 18.64**, with app exchange **12.724313 ct/kWh**. It does not independently prove the official net split. The default is therefore explicitly labelled a **configurable gross-block calibration**, treating both displayed blocks as gross:

- supplier/procurement net: `25.63/1.19 − 12.724313 = 8.813502126050 ct/kWh`;
- fixed net block: `18.64/1.19 = 15.663865546218 ct/kWh`;
- net energy: **21.537815126050**; net subtotal: **37.201680672269**;
- VAT: **7.068319327731**; gross total: **44.27 ct/kWh**.

This replaces CHG-018's fixed additive gross block. The statutory 2.05 ct/kWh standard electricity tax is a research reference only and is not silently substituted into the screenshot aggregate. API metadata and every retail point expose exchange, supplier/procurement net, net energy, fixed net, net subtotal, VAT rate/amount and gross retail. Recommendations still select contiguous cheapest **gross retail** intervals; all 672 intervals and source_copy/48-hour bias behavior remain intact.
