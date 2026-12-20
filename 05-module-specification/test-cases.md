# Test Cases

## 1. TC allocation

Current TC-001..018 are new bindings derived from Phase 04. Numeric equality with a transferred source row is not a legacy mapping.

| TC-### | REQ-### | SUB-### | IF-### |
|--------|---------|---------|--------|
| TC-001 | REQ-001 | SUB-001 | IF-001 |
| TC-002 | REQ-002 | SUB-001 | IF-002 |
| TC-003 | REQ-002 | SUB-001 | IF-003 |
| TC-004 | REQ-002 | SUB-002 | IF-004 |
| TC-005 | REQ-003 | SUB-001 | IF-002 |
| TC-006 | REQ-003 | SUB-001 | IF-003 |
| TC-007 | REQ-003 | SUB-002 | IF-004 |
| TC-008 | REQ-004 | SUB-003 | IF-005 |
| TC-009 | REQ-004 | SUB-005 | IF-006 |
| TC-010 | REQ-005 | SUB-003 | IF-005 |
| TC-011 | REQ-006 | SUB-004 | IF-004 |
| TC-012 | REQ-007 | SUB-004 | IF-004 |
| TC-013 | REQ-019 | SUB-006 | IF-006 |
| TC-014 | REQ-023 | SUB-007 | IF-008 |
| TC-015 | REQ-028 | SUB-003 | IF-005 |
| TC-016 | REQ-029 | SUB-003 | IF-005 |
| TC-017 | REQ-029 | SUB-005 | IF-005 |
| TC-018 | REQ-030 | SUB-005 | IF-007 |

## 2. TC register

| TC-### | Sub-requirement and stimulus | Decidable expected evidence |
|--------|------------------------------|-----------------------------|
| TC-001 | Weather fixture for all three German locations, refresh clock and 1–3 h gaps | Each location has 168 unique consecutive UTC hours with all four fields/units; refresh is 3–6 h; only 1–3 h gaps are linearly interpolated and labelled `derived`; larger gaps/outages are reported. |
| TC-002 | Initial Energy-Charts history fixture with all source-available carriers and `cbpf` flows | Every required series has at least 17,520 unique consecutive hourly values; carriers are non-empty and complete; supported import/export labels/signs are correct; EUR/MWh to ct/kWh equals 0.1 times source; unsupported flow has a verified limitation and no fabricated substitute. |
| TC-003 | Initial carbon fixture and labelled derived-development input; no live provider assumption | Required carbon history is complete and exact for the selected fixture; derived rows are visibly labelled; Electricity Maps access/rights are not asserted, and empty live history fails rather than passing on zero rows. |
| TC-004 | Commit the same complete history batch twice and induce one incomplete batch | Stored row counts/timestamps equal the source without duplicates, units/origins survive, duplicate commit is idempotent and the incomplete batch is not marked complete. |
| TC-005 | Hourly market/grid update and 13:15 next-day price fixture, including a missing required carrier | New values occur once with exact source values/units; all 00:00–24:00 next-day prices are present; missing required carrier fails and unsupported flow follows the documented-limitation path. |
| TC-006 | Hourly current-carbon fixture plus unavailable-provider case | Valid current carbon is timestamped and stored exactly once; outage returns typed status without fabricated live data, and fixture/derived origin remains visible. |
| TC-007 | Read/replay persisted hourly updates and duplicate delivery | Each expected update is retrievable once with unchanged UTC timestamp, unit and source value; replay creates no duplicate and empty required reads remain explicit. |
| TC-008 | Forecast fixture with published day-ahead prices, initial and changed retail configuration | Each price/CO2 series has exactly 672 consecutive 15-minute UTC values; source-copy/derived/predicted labels and applicable p10/p90 are correct; exchange/retail bases stay distinct; initial 34 ct/kWh and changed components calculate exactly. |
| TC-009 | Request the generated fixture through the UI read API | IF-006 returns all three complete price/CO2 series and wind/solar/window data with IF-005 timestamps, units and horizon; missing forecast yields typed 404/503, never a partial success. |
| TC-010 | One full 168-hour run on a recorded Raspberry Pi 4/5 or 2-vCPU cloud VM | Wall-clock transcript identifies hardware and is below 10 s while TC-008/015 completeness checks pass; any slower/missing output fails. |
| TC-011 | Daily evaluation/retraining fixture containing observations inside and outside the recent 90 days | Exactly 24 persisted MAE/RMSE metrics cover three targets and four horizons; retraining completes and minimum recent-90-day sample weight is strictly greater than maximum older weight. |
| TC-012 | Old/new models on identical validation data with an explicit test quality policy | Any controlling value above the test policy retains the previous active model; all values at/below it permit atomic replacement; active model version and validation evidence are retained without claiming a universal MVP target. |
| TC-013 | Complete forecast/window fixture on accepted PC and Android browser references | All 672 values in every series and all windows are displayed; interval selection shows exact underlying values; exchange/retail/band/CO2/wind/solar are distinguishable; controls work with no overlap or horizontal page scroll. |
| TC-014 | Clean x86_64, ARM64 Pi and selected-cloud installations from identical image digests | Recorded install/startup logs show no code changes and ready health in all three; the complete forecast generation, UI exploration and controlled API retrieval baseline journey passes in each environment; any missing environment/journey remains failed or explicitly deferred, not passed. |
| TC-015 | Internal wind/solar model with known weather and any external source-resolution fixture | Both series contain exactly 672 unique consecutive 15-minute UTC MW values; external copies are exact, model/interval derivations are labelled and no gaps are padded silently. |
| TC-016 | Supply known input directly through IF-005 while UI, optimizer and vehicle connector are absent | Expected three price/CO2 series and required horizon/timestamps/units match the fixture with no gaps; no absent component starts. |
| TC-017 | Documented service start, stop and restart with only forecast components running | Lifecycle transcript proves each transition and fixture response after restart; process inventory shows no UI, optimizer or vehicle connector. |
| TC-018 | External documented client with valid, invalid, revoked and disabled-access keys plus abuse-limit case | Valid key retrieves exact complete three-series fixture; invalid/revoked/disabled/over-limit calls receive specified 401/403/429; OpenAPI alone suffices for retrieval; all bodies/logs exclude credentials and private vehicle payloads. |

## 3. Legacy source-row dispositions

These are source history only. Current TC allocations above do not inherit legacy IDs or numeric REQ meanings.

| Legacy source row | Disposition |
|-------------------|-------------|
| TC-001 weather | Intent superseded by new current weather design; no legacy binding. |
| TC-002 backfill/price | Intent split across current ingestion/persistence design; no legacy binding. |
| TC-003 two-stage forecast | Forecast/performance intents designed independently; source stack and result are unverified. |
| TC-004 backtest/safety gate | Learning and activation intents retained; old numeric gate is not binding. |
| TC-005 vehicle connector | R2 vehicle scope; no current allocation or test. |
| TC-006 vehicle profiling | R2 mobility/consumption scope; no current allocation or test. |
| TC-007 optimizer | R2 charging optimization; no current allocation or test. |
| TC-008 dashboard/history UI | Only R1 forecast exploration is current; vehicle/history views remain R2. |
| TC-009 boost/target override | R2 charging behaviour and recommendation-only boundary; no active control. |
| TC-010 compose/outage | Common-image portability is current; outage/vehicle fallback remains R2. |
