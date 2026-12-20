# Module Specification

## 1. Scope

These specifications implement the current Phase-04 architecture for the 11 R1 requirements and binding REQ-023. Each SUB has one owner and uses only its allocated IF contracts. No vehicle connector, charging optimizer, active control or R2 history module is specified.

## 2. Current SUB specifications

### SUB-001 - Source ingestion
- **Parents / contracts:** REQ-001..003; IF-001..003.
- **Behaviour:** poll weather on the configured 3–6 h schedule and market/grid/carbon hourly; obtain next-day prices at the configured 13:15 Europe/Berlin update. Backfill at least 17,520 consecutive hourly values per required history series. Validate all three weather locations and fields, the full source-available German generation carrier set, supported `cbpf` imports/exports and carbon observations. Normalize to UTC, retain source units/values and mark interpolation/derivation.
- **Failure/development:** interpolate only weather gaps of 1–3 h; expose incomplete refreshes rather than silently reducing required series. Persist only validated batches through SUB-002. Use recorded carbon fixtures or labelled derived development data while Electricity Maps access/rights remain unverified.

### SUB-002 - Time-series persistence
- **Parents / contracts:** REQ-002, REQ-003; IF-004.
- **Behaviour:** provide versioned SQLite migrations and transactional, idempotent repositories for observations, forecasts, configuration, metrics and active-model metadata. Preserve exact source values, origins, units and model versions; prevent duplicate timestamps within a series/location.
- **Failure/development:** reject incomplete batches as complete, return empty reads explicitly and fail startup on migration errors. Keep SQL behind IF-004 so later dialect and portability tests need no product rewrite.

### SUB-003 - Weekly forecast generation
- **Parents / contracts:** REQ-004, REQ-005, REQ-028, REQ-029; IF-005.
- **Behaviour:** from issued time T produce exactly 672 UTC intervals from T+15 min through T+10,080 min for exchange price, configurable retail price, internal CO2, wind MW and solar MW. Preserve published day-ahead values at source resolution, label converted/predicted values, provide applicable p10/p90 price bands and apply the initial 34 ct/kWh retail default plus changed configuration exactly. Derive forecast-view windows without active control or an R2 charging schedule.
- **Failure/performance:** return no complete bundle when required inputs/intervals are missing. Accept a known fixture through IF-005 without UI/vehicle/optimizer processes. A complete run must be measured below 10 s on the recorded Raspberry Pi 4/5 or 2-vCPU reference environment; no timing is claimed before measurement.

### SUB-004 - Forecast learning and activation
- **Parents / contracts:** REQ-006, REQ-007; IF-004 and the model side of IF-005.
- **Behaviour:** at the proposed daily 01:00 run retain MAE and RMSE separately for price, grid demand and CO2 at 24/48/72/168 h (24 metrics). Retrain with every observation in the most recent 90 days weighted strictly above every older observation. Compare old/new models on identical validation data using an explicit versioned quality policy; retain the active model on any controlling failure and atomically replace only when all controls pass.
- **Boundary:** metrics support DEC-014 exploration; no hard MVP quality target or heavy release gate is invented. Candidate thresholds are test-policy inputs, not universal product promises.

### SUB-005 - Forecast application service
- **Parents / contracts:** REQ-004, REQ-029, REQ-030; IF-005..007.
- **Behaviour:** expose documented start/stop/restart controls and compose IF-005 without starting UI, optimizer or vehicle components. Serve the complete bundle to IF-006 and only exchange/retail/CO2 forecasts to IF-007. Enforce fixed owner-configured API keys, disabled-access denial and configured per-key abuse limits; publish OpenAPI v1.
- **Failure/security:** never log keys or return them/private vehicle payloads in responses. Deny invalid, disabled and over-limit calls with the IF-007 status vocabulary; do not return partial forecasts as complete.

### SUB-006 - Forecast web UI
- **Parents / contracts:** REQ-019; IF-006.
- **Behaviour:** render all 672 intervals of distinct exchange/retail price (with applicable band), colour-coded CO2, wind and solar plus recommended windows. Selecting an interval displays its exact underlying values. Use React, Vite, TypeScript and ECharts; derive display values only from IF-006.
- **Acceptance/failure:** preserve readable, operable, non-overlapping layout without horizontal page scrolling on Windows/Linux PC and Android browser references. Show unavailable/invalid states rather than inventing missing data. An empty recommended-window list is displayable; incomplete required series are not accepted as a complete forecast.

### SUB-007 - Portable product packaging
- **Parents / contracts:** REQ-023; IF-008.
- **Behaviour:** build common OCI images and versioned Compose/local and cloud profiles, run migrations before readiness and supply secret/configuration references without code changes. Target clean x86_64, ARM64 Raspberry Pi 4/5 and selected-cloud installations using identical image digests.
- **Verification boundary:** verify startup and the baseline forecast, vehicle-status and charging-schedule journeys in each environment when those baselined journeys exist. This allocation does not pull those R2 implementations into the MVP; absence of a required portability journey remains failed/deferred evidence, not a pass.
