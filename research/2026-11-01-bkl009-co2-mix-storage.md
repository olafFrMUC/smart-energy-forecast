# BKL-009 generation-mix CO2 and storage scenarios

## Factors and evidence

Public reference: IPCC WGIII AR5 Annex III, *Technology-specific Cost and Performance Parameters*, https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf (third targeted retrieval succeeded after two access failures). Configurable operational planning proxies, in g CO2e/kWh, are coal 820, lignite 900, gas 490, biomass 230, hydro 24, nuclear 12, onshore/offshore wind 11 and solar 48. These are lifecycle-informed planning values, **not measured operational or country-specific intensity**. Import uses an explicit estimated configurable default of 400 and rolling fossil-intensity updates; no import-country measurement is implied.

## Active model

`CO2 = (sum carrier_MW × factor + import_MW × import_factor − export_MW × import_factor + positive_forecast_residual × rolling_fossil_factor) / load`. Missing required carriers and non-positive load raise typed errors. Negative residual/surplus remains visible. The old `max(20, 420 − wind/150 − solar/120)` formula and artificial floor are removed from every fixture/live forecast path.

Rolling recent dispatch derives gas/coal shares and import factor assumptions. Daily guarded candidates compare on later holdout against the previous version using an explicitly labelled carrier-mix proxy, not measured CO2 validation. Worse or insufficient candidates retain the previous active model.

## Storage and price interaction

Storage is separate from generation: configurable capacity, power, round-trip efficiency and initial state of charge. Default zero means no hidden battery. Surplus charges within power/capacity and positive residual discharges within power/state; adjusted residual feeds the BKL-010 price model and mix CO2. Scenario values are reusable deterministic inputs/results, not telemetry, optimization or shock/price guarantees.

Tests cover known mixes, imports/exports, zero load/missing data, changed fossil shares, no artificial floor, charge/discharge/efficiency and guarded rolling activation. Backend result: 33 passed, one deprecation warning in 44.55 s.

## Bounded evaluation and remaining limits

No re-evaluation was run: the earlier January/June captures used in-memory databases and are not available for local reuse. Repeating them would create a new bulk backfill, which this unit forbids. Therefore no real-history CO2 metric is claimed. BKL-010/011 remain open for their long-history evidence. Factors, import allocation, fossil residual and storage scenarios remain uncertain; no live CO2 or accuracy claim is made.
