# BKL-035 frozen offline storage/trade sensitivity record

## Scope and interpretation

This is a deterministic **scenario-sensitivity** run on existing persisted inputs and models. It is not a forecast-skill evaluation, a causal-effect estimate, a production activation or a tuning run. CO2 is the existing assumption-led carrier-mix proxy, not measured grid intensity. Potential surplus is `max(-R_scenario, 0)` integrated over 15-minute intervals; it is not observed curtailment or a realized export allocation.

The incremental trade assumption is not total physical flow. It has no NTC, partner-country, loop-flow, network-constraint, schedule or measured-emissions semantics. No actual future `cbpf` feature was added. The implementation's synthetic 15,000 MW import stack remains unchanged. The frozen persisted ACTIVE price model is `linear_residual_calendar` and does not dispatch that stack in this run.

## Frozen inputs and versions

- Reproduction command from the project root: `src/backend/.venv-sef/Scripts/python scripts/storage_trade_sensitivity.py`.
- Script: `scripts/storage_trade_sensitivity.py`; constants were fixed before the single reported run. No provider call, fitting, candidate selection, activation or database write occurred. SQLite was opened with `mode=ro`.
- Existing database: `src/backend/var/history-2024-2026.db`, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`.
- Raw store: 943,753 rows, 2024-11-01T00:00:00+00:00 through 2025-12-09T23:00:00+00:00. This is not a continuous 24-month proof.
- Frozen issue/cutoff: **2025-12-02T00:00:00+00:00**. Every scenario uses the same 672 intervals of 0.25 h through 2025-12-09T00:00:00+00:00.
- Market input: 1,843 existing rows from 2025-12-01T00:00:00+00:00 through the cutoff, including the cutoff. **Zero post-cutoff market rows** were read; therefore no realized future `cbpf` enters the run.
- Weather input: 1,026 existing samples across the six configured regions, from 2025-12-01T23:00:00+00:00 through 2025-12-09T01:00:00+00:00. The record does not establish point-in-time forecast provenance and is not used for accuracy claims.
- Renewable model: persisted ACTIVE `national-seasonal-v1`, status `configured_unverified`; evidence SHA256 `944dd319052a60871c1ce62b78be6d27eeabf1da4fb4008e3102202a389e0d33`.
- Load/price model: persisted ACTIVE `load-price-20261103T221454Z`, `linear_residual_calendar`, deserialized status `active`; evidence SHA256 `1278d8583e7493a7ce0d2f7062108c6e93387ae1ce38519836a230bd3f882f88`.
- CO2 model: unchanged configured `mix-factors-v1`, status `configured_estimated`, gas/coal shares 0.8/0.2 and import factor 400. No persisted active mix configuration exists in this database; no new mix was fitted.

## Frozen scenarios and formulas

For every interval, including the bias anchor:

`R_scenario = R_after_storage - F`

Storage always acts first on the unchanged baseline residual and retains its existing quarter-hour SOC accounting. Estimated prices receive `R_scenario`; the CO2 numerator additionally receives `F * current_import_factor`. Load, the CO2 denominator and `source_copy` prices are unchanged.

| Scenario | Storage | Incremental net-import F |
|---|---|---:|
| baseline | none | 0 MW |
| storage_only | 2,000 MW / 8,000 MWh, initial SOC 4,000 MWh, round-trip efficiency 0.9 | 0 MW |
| trade_import_2000 | none | +2,000 MW |
| trade_export_2000 | none | -2,000 MW |
| joint_import_2000 | same as storage_only | +2,000 MW |
| joint_export_2000 | same as storage_only | -2,000 MW |

The +/-2,000 MW values are deliberately bounded sensitivity inputs, each 13.333333% of the unchanged synthetic import-stack capacity. They are not inferred from data and are not transfer-capacity claims. No terminal-SOC constraint, dispatch optimization or storage/trade scheduler was introduced.

## Residual and potential-surplus deltas

All deltas are scenario minus baseline. Values are rounded here to six decimals; the script prints full computed values.

| Scenario | Residual mean MW | Delta residual MWh | Potential surplus MWh | Delta potential surplus MWh |
|---|---:|---:|---:|---:|
| baseline | 26,255.276986 | 0.000000 | 138,162.865277 | 0.000000 |
| storage_only | 26,238.901886 | -2,751.016938 | 127,725.702739 | -10,437.162538 |
| trade_import_2000 | 24,255.276986 | -336,000.000000 | 156,502.898149 | +18,340.032871 |
| trade_export_2000 | 28,255.276986 | +336,000.000000 | 121,658.443166 | -16,504.422111 |
| joint_import_2000 | 24,238.901886 | -338,751.016938 | 148,311.976524 | +10,149.111247 |
| joint_export_2000 | 28,238.901886 | +333,248.983062 | 112,583.080757 | -25,579.784520 |

The constant trade sensitivities produce the required exact residual-energy changes `+/-2,000 MW * 168 h = +/-336,000 MWh` before display rounding. Joint residual energy is additive because trade is applied after storage and does not alter the storage SOC trajectory.

## Estimated-price and CO2-proxy deltas

Each run has 669 estimated prices and three `source_copy` prices. Price deltas below apply only to estimated prices.

| Scenario | Delta mean estimated price ct/kWh | Minimum delta | Maximum delta | Load-weighted CO2 proxy g/kWh | Delta CO2 proxy g/kWh |
|---|---:|---:|---:|---:|---:|
| baseline | 0.000000 | 0.000000 | 0.000000 | 276.302635 | 0.000000 |
| storage_only | +0.099094 | -0.736359 | +0.736359 | 275.585062 | -0.717573 |
| trade_import_2000 | -0.634511 | -0.736359 | -0.015341 | 272.171079 | -4.131557 |
| trade_export_2000 | +0.634511 | +0.015340 | +0.736359 | 280.534068 | +4.231433 |
| joint_import_2000 | -0.535417 | -1.472717 | +0.667325 | 271.575724 | -4.726911 |
| joint_export_2000 | +0.733605 | 0.000000 | +1.472717 | 279.890591 | +3.587956 |

The price model, bias anchor and interval-specific residual response can produce non-uniform and mixed-sign scenario deltas. These are outputs of the frozen heuristic/model combination, not evidence of a monotonic market response or a causal price effect. CO2 deltas likewise describe only the configured proxy numerator and unchanged load denominator, including the explicit incremental import-factor term and changed residual-fossil allocation.

## Invariants and limits

- Maximum absolute load delta for every scenario: **0 MW**.
- Maximum absolute `source_copy` price delta for every scenario: **0 ct/kWh**.
- Residual direction and storage-before-trade composition are covered by fail-first backend regressions in `src/backend/tests/test_co2.py`.
- No model was selected because of these results. There is no accuracy, forecast-skill, measured-CO2, realized-flow, curtailment, NTC, partner, network or causal-effect conclusion.
