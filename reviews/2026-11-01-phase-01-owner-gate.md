# Phase-01 owner gate worksheet — smart-energy-forecast

- **Phase / scope:** Phase 01 requirements, all 30 REQ items, the seven OQs assigned to Phase 01, and the DEC-002 release scope.
- **Status:** CLOSED — Owner content review and final gate **PASS** on 2026-11-01. Requirements are approved and baselined; the separate baseline-tag approval remains pending.
- **Original independent formal review:** [2026-11-01-phase-01-requirements-review.md](2026-11-01-phase-01-requirements-review.md)
- **Independent PASS verification:** [2026-11-01-phase-01-requirements-review-verification.md](2026-11-01-phase-01-requirements-review-verification.md)
- **Owner-addition independent formal review (PASS):** [2026-11-01-phase-01-forecast-module-api-review.md](2026-11-01-phase-01-forecast-module-api-review.md)
- **Release-scope independent formal review (PASS):** [2026-11-01-phase-01-release-scope-review.md](2026-11-01-phase-01-release-scope-review.md)

The Owner fields below record the binding verdicts and choices issued on 2026-11-01. The Facilitator pre-filled the formal evidence before that review. Recommendations quoted in the OQ blocks remain the original proposals from `OPEN-QUESTIONS.md`; the dated addendum records the custom decision details and final counts.

## 1. Pre-filled FORMAL checklist

| Formal criterion | Formal result | Evidence from the independent formal reviews and PASS verification |
|---|---|---|
| **Complete** | **FORMALLY SATISFIED** | Final register counts: **30 REQ / 19 OQ / 4 RISK / 9 DEC / 0 BKL**. Seven OQs are resolved; the 12 open OQs are assigned to Phase 02, with OQ-015 also carried into R2. The original completeness findings F-05 and F-07 were incorporated and independently verified fixed. The owner-added forecast module/API and the accepted DEC-002 release sequence each have independent formal PASS with no findings. Every requirement is mapped exactly once across R1 (11), R2 (18) or explicitly unscheduled treatment (1); DEC-009 records the resolved MVP UI/portability boundary. |
| **Unambiguous** | **FORMALLY SATISFIED** | F-03 and F-10 are verified fixed. The deferral criterion preserves the departure target and all REQ-014 constraints; REQ-008 names exactly the four displayed vehicle fields. The addition review found REQ-029/REQ-030 faithful to the two separate owner intents, with explicit module/API boundaries and no findings. The glossary defines the Forecast API domain term. |
| **Testable** | **FORMALLY SATISFIED** | Every REQ has an acceptance criterion with conditions and a pass/fail line. F-01, F-02, F-06 and F-09 are verified fixed. The addition review confirms decidable REQ-029 isolation/start/stop/restart checks and REQ-030 external-client, content, access/denial and non-disclosure checks. Criteria dependent on an undecided OQ cannot be reported passed prematurely. |
| **Owned + traceable** | **FORMALLY SATISFIED** | **14/14 original Gemini source mappings** remain intact (10 FR + 4 NFR), mapping the prior REQ-001..028 set. Owner-added REQ-029/030 have separate exact owner provenance. DEC-002 is accepted owner scope sequencing; final R1/R2/unscheduled membership covers all 30 REQ IDs without omissions or overlaps, with 29 `in_release` edges and none only for REQ-023. OQ-017 is resolved by DEC-008 and OQ-019 is assigned to Phase 02; OQ-018 is resolved by DEC-009. `TRACEABILITY.md` contains all 30 REQ rows. Every OQ has a resolve-by phase; the mandatory Owner content review and gate verdict are complete. |

### Formal mechanical evidence

The independent release-scope PASS review records `python tools/build_index.py` exiting 0 with:

```text
graph: 58 nodes | 90 edges (affects 54, closes 2, decides 5, in_release 28, links 1) | excerpts 56
IF 0 (pinned 0) | no integration test: none
REQ 30 | DEC 2 | OQ 18 | RISK 4 | CHG 2 | BKL 0 | covered 0 | allocated 0
```

It also records `python tools/query_graph.py orphans` exiting 0 with **0 orphan nodes**. Its independent parser confirms sequential REQ-001..REQ-030, priorities 28 MUST / 2 SHOULD, 14 preserved Gemini source rows mapping the prior 28 REQs, exact owner provenance, 18 open OQs, 30 traceability rows, exact R1/R2/unscheduled membership with no missing IDs or overlaps, and a 58-node/90-edge graph including 28 `in_release` edges.

**Downstream coverage:** `covered 0 | allocated 0` and the open downstream REQ rows are expected in Phase 01. Downstream REQ coverage is to be produced from the Phase-02 coverage table, not invented for this gate. The formal carry-forward action A-01 below covers that work.

### Incorporation verification

The original review incorporation remains **10/10 findings VERIFIED-FIXED; 0 partial; 0 open; 0 new formal findings.** The independent owner-addition review and the independent DEC-002/R1/R2/unscheduled release-scope review are each **PASS with 0 findings**. These formal results are not Owner content approval, a phase-gate verdict or approval to baseline.

## 2. Requirement content review — all 30 complete items

For every item, the Owner issued the binding verdict **PASS** on 2026-11-01; all 30 fields are complete. Requirement and acceptance text in this section is the exact pre-decision review snapshot; the binding targeted criterion updates are recorded in `01-requirements/requirements.md` and the addendum below.

### REQ-001

Priority: MUST

Requirement: The system obtains the weather outlook the owner needs to anticipate renewable electricity generation in Germany.

Acceptance criterion: For each owner-defined German reference location (northern wind, southern solar and local site), obtain 168 consecutive hourly values in UTC for shortwave radiation or global tilted irradiance (W/m²), wind speed at 100 m (m/s or km/h), temperature at 2 m (°C) and cloud cover (%). The proposed refresh interval is 3–6 h. Pass when every field and timestamp is present without duplicates and the refresh schedule stays within that interval; for test gaps of 1–3 h, missing values are linearly interpolated; during a source outage, use cached data as checked by REQ-027.

Formal note: Independently reviewed as sound: source weather fields, 168-hour horizon, refresh, gap and outage conditions are explicit. Linked OQ-007 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-002

Priority: MUST

Requirement: The system collects historical electricity-market, grid and carbon data for the owner’s analyses and forecasts.

Acceptance criterion: On initial load, each series contains at least 17,520 consecutive hourly values (the source candidate for 24 months): grid load (MW), electricity generation (MW) separately for every carrier in the required set selected under OQ-016, day-ahead electricity price (€/MWh and ct/kWh) and CO₂ intensity (g CO₂eq/kWh). Pass only when that required carrier set is non-empty, every required carrier is available with the full history, there are no missing or duplicate hourly timestamps, and every €/MWh-to-ct/kWh conversion equals the source value multiplied by 0.1. An empty set or unavailable required carrier fails and requires OQ-007/OQ-016 source-and-scope review; until OQ-016 selects the set, carrier coverage remains open and must not be reported as passed.

Formal note: F-05 is verified fixed: the required carrier set must be non-empty and fully available; units and conversion were otherwise sound. Linked OQ-007 and OQ-010 (Phase 02), OQ-016 (Owner choice below).

Owner verdict: PASS

Owner comment:

### REQ-003

Priority: MUST

Requirement: The system keeps electricity-market, grid and carbon information current for the driver’s forecasts.

Acceptance criterion: At each hourly update, store new grid-load values, separate electricity-generation values for every carrier in the non-empty set required by REQ-002/OQ-016, and CO₂-intensity values with UTC timestamps; at the proposed daily 13:15 Europe/Berlin update, store the official next-day EPEX SPOT day-ahead prices for 00:00–24:00. Pass when each expected update is present once, has the units in REQ-002 and preserves the source values exactly. An unavailable required carrier fails and requires OQ-007/OQ-016 source-and-scope review rather than passing with a reduced or empty update.

Formal note: The current-versus-historical split was reviewed as sound, and the F-05 carrier-scope fix is verified. Linked OQ-007 and OQ-010 (Phase 02), OQ-016 (Owner choice below).

Owner verdict: PASS

Owner comment:

### REQ-004

Priority: MUST

Requirement: The driver receives an electricity-price and carbon-intensity outlook for the coming week.

Acceptance criterion: At issue time T, produce 168 consecutive hourly price values (ct/kWh) and CO₂-intensity values (g CO₂eq/kWh), from T+1 h through T+168 h, with no gaps. For published day-ahead hours (source expectation: about 12–36 h), copy official prices exactly; for later hours, provide predicted values with proposed 10th- and 90th-percentile bands. Pass only when coverage, units and exact-copy checks succeed; the price basis follows OQ-002 and any 15-minute variant follows OQ-003.

Formal note: Independently reviewed as sound: complete horizon, exact published-price branch and prediction bands are testable. Linked OQ-002 and OQ-003 (Owner choices below), OQ-004, OQ-007 and OQ-009 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-005

Priority: MUST

Requirement: The owner can obtain a complete weekly forecast without a long wait.

Acceptance criterion: On the selected source reference environment (Raspberry Pi 4/5 or a 2-vCPU cloud VM), measure wall-clock time for one complete 168-hour forecast run with the required price, CO₂ and interval outputs. Pass when that run finishes in less than 10 s and produces the complete REQ-004 output; record the actual hardware and elapsed time.

Formal note: Independently reviewed as sound: environment, workload, elapsed-time threshold and complete-output check are decidable; the numeric target remains a source candidate. Linked OQ-012 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-006

Priority: MUST

Requirement: The system learns from observed prices, grid demand and carbon intensity to keep the driver’s forecasts current.

Acceptance criterion: At the proposed daily 01:00 run, compare forecasts with observed values separately for electricity price (ct/kWh), grid demand (MW) and CO₂ intensity (g CO₂eq/kWh). For each target, calculate and retain MAE and RMSE for the 24 h, 48 h, 72 h and 168 h horizons: eight metrics per target and 24 in total. Retrain with a sliding window in which observations from the most recent 90 days receive greater sample weight than older observations. Pass when all 24 target-and-horizon metrics are retained, the retraining run completes, and recorded sample weights from a run containing both periods show that every recent-90-day observation has strictly greater weight than every older observation; absolute forecast-quality targets and aggregation follow OQ-004.

Formal note: F-01 is verified fixed: all three targets, 24 metrics and the recent-90-day weighting check are explicit. Linked OQ-004, OQ-009 and OQ-010 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-007

Priority: MUST

Requirement: The driver retains the existing forecast behaviour when a newly trained model does not meet the quality gate.

Acceptance criterion: Evaluate old and new models on the same validation data using the horizon weighting and either the target-specific controls or the explicitly defined cross-target aggregation selected under OQ-004. The source candidate permits activation only when every controlling new validation MAE is no more than 1.02 times its corresponding old value; a target-specific gate has three separate controls for electricity price, grid demand and CO₂ intensity. Pass when any controlling value above that line prevents activation and the previous model remains available, and when a model with all controlling values at or below it can replace the previous one.

Formal note: F-01 is verified fixed: every controlling target-specific or explicitly aggregated MAE is decisive, and predecessor-retention branches are testable. Linked OQ-004 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-008

Priority: MUST

Requirement: The driver sees the VW ID.3’s current state of charge, remaining range, plug state and charging power in the system.

Acceptance criterion: For the vehicle access option selected under OQ-008, read current state of charge (%), remaining range (km), plug state and charging power (kW). Check both a recorded vehicle response and an authorised live response when available. Pass when every required field is imported and displayed with the same value and unit; a missing required field fails and requires an OQ-008 scope review rather than silent substitution.

Formal note: F-10 is verified fixed: statement and criterion now name the same four fields, and missing-field failure is explicit. Linked OQ-008 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-009

Priority: MUST

Requirement: The system collects the driver’s VW ID.3 trips and charging history for learning and analysis.

Acceptance criterion: Using the access option selected under OQ-008 and an agreed non-empty source-history fixture containing at least one known trip and at least one known charging event, import every trip and charging record exposed by that source for an agreed test period, preserving source timestamps, values and units. Pass only when both source categories are non-empty, imported trip and charging-event counts equal their source counts and are greater than zero, and every imported record matches its source record without duplication. Absent history capability or an unavailable category fails and requires an OQ-008 scope review rather than passing on zero counts.

Formal note: F-06 is verified fixed: non-empty trip and charging fixtures, exact record/count checks and capability-failure routing prevent a vacuous pass. Linked OQ-008 and OQ-010 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-010

Priority: MUST

Requirement: The system refreshes vehicle data without unnecessarily waking the VW ID.3 or draining its battery.

Acceptance criterion: For a state-transition test, the proposed next-poll intervals are 5 min while charging, 15 min while connected and online, and 60–120 min while asleep. Pass when each state receives the corresponding schedule and the asleep case causes no active vehicle wake-up or poll more often than every 60 min.

Formal note: Independently reviewed as sound: state-specific polling and asleep wake/poll limits are retained without choosing a connector. Linked OQ-008 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-011

Priority: MUST

Requirement: The driver can still plan charging without live vehicle access by entering the vehicle information themselves.

Acceptance criterion: With vehicle access disabled, enter current state of charge, target state of charge and departure time. Pass when the system accepts all three values and produces a schedule using exactly those inputs without attempting a vehicle request.

Formal note: Independently reviewed as sound: disabled-access condition, exact inputs and no-request check are explicit. Linked OQ-008 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-012

Priority: SHOULD

Requirement: The system learns how the driver’s VW ID.3 energy use changes with outdoor temperature.

Acceptance criterion: Fit energy consumption in kWh/100 km as a function of outdoor temperature from recorded trips. The source gives illustrative, unverified points of about 21 kWh/100 km at 0 °C and 15 kWh/100 km at 22 °C, but no tolerance. Pass only against the vectors, data set and tolerance selected under OQ-005; until then this criterion is open and must not be reported as passed.

Formal note: Independently reviewed as sound with an explicitly open, assigned acceptance decision; the criterion cannot pass before OQ-005. Linked OQ-005 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-013

Priority: SHOULD

Requirement: The system learns the driver’s usual departure times, home parking periods and daily energy needs for each weekday.

Acceptance criterion: With at least 14 days of history, produce a likely departure time, home parking period and daily state-of-charge need for each Monday–Sunday; with less history, use the configurable default selected under OQ-005. Pass when all seven weekday profiles are present, a deterministic recurring-history fixture reproduces its known pattern, and the insufficient-history path uses that selected default.

Formal note: Independently reviewed as sound: seven profiles, recurring fixture and insufficient-history default are separately testable. Linked OQ-005 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-014

Priority: MUST

Requirement: The driver receives a charging schedule that reaches their target before departure within the vehicle and charger limits.

Acceptance criterion: Test feasible scenarios using the source candidates of 58 kWh and 77 kWh battery capacity, an 80% default target state of charge, 0.90 charging efficiency and 11 kW maximum power. Pass for each scenario when the target is reached by departure, power never exceeds 11 kW, energy accounting applies the 0.90 efficiency and charging occurs only while the vehicle is available and plugged in; the infeasible-case behaviour follows OQ-014.

Formal note: Independently reviewed as sound individually; the F-03 interaction defect was fixed in REQ-016, which must satisfy every check here. Linked OQ-003 and OQ-009 (Phase 02), OQ-014 (Owner choice below).

Owner verdict: PASS

Owner comment:

### REQ-015

Priority: MUST

Requirement: The driver can choose how charging balances cost and carbon emissions.

Acceptance criterion: On one finite set of feasible schedules, evaluate the source vectors α=1 for cost, α=0 for CO₂ and α=0.5 for a balanced choice. The three-preset portion passes when α=1 selects a schedule with minimum cost, α=0 selects one with minimum CO₂, and α=0.5 selects a compromise whose cost and CO₂ each lie between those of the two extreme schedules when such a compromise exists. OQ-015 decides whether the scope stops at those presets or also supports continuous intermediate weighting; if continuous weighting is selected, use the owner-approved cost/CO₂ normalisation and at least one additional α strictly between 0 and 1 other than 0.5, and pass only when the selected schedule minimises the resulting weighted objective on the fixture. No intermediate-weighting capability may be reported as passed before that scope and normalisation are decided.

Formal note: F-04 is verified fixed: immediately testable presets are separate from the undecided continuous-weighting scope and normalisation. Linked OQ-009 (Phase 02), OQ-015 (Owner choice below).

Owner verdict: PASS

Owner comment:

### REQ-016

Priority: MUST

Requirement: The driver is offered the option to delay non-essential charging when a later window offers a worthwhile cost or carbon saving.

Acceptance criterion: Use a seven-day forecast and vehicle-availability fixture containing a window 2–5 days later and before departure whose cost or CO₂ saving is greater than 15% against charging in the current window, with the vehicle available and plugged in throughout every proposed charging period. Pass when the system proposes charging only to the safety minimum selected under OQ-006 now and moving the remaining charge to that later window, and the complete deferred schedule satisfies every REQ-014 check, including the requested target by departure, power limit, charging efficiency and availability constraints; at exactly 15% or below, no deferral proposal is triggered by this rule. OQ-006 does not authorise target relaxation, and an infeasible target follows OQ-014.

Formal note: F-03 is verified fixed: deferral must precede departure, preserve availability and pass every REQ-014 check; OQ-006 cannot relax the target. Linked OQ-006 and OQ-009 (Phase 02), OQ-014 (Owner choice below).

Owner verdict: PASS

Owner comment:

### REQ-017

Priority: MUST

Requirement: The driver can compare a proposed schedule’s timing, expected cost, carbon emissions and saving with immediate charging.

Acceptance criterion: For the same delivered energy and forecast inputs, display schedule start and end times, expected cost (€), expected emissions (g CO₂) and savings against an uncontrolled immediate-charging baseline. Pass when all fields are present, cost and CO₂ savings each equal the corresponding immediate-baseline value minus the proposed-schedule value, and on every OQ-013 reference client every value is readable without overlap or horizontal page scrolling and every comparison control is operable.

Formal note: F-08 is verified fixed: objective checks now apply on every OQ-013 reference client; baseline arithmetic and units were already decidable. Linked OQ-002 (Owner choice below), OQ-013 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-018

Priority: MUST

Requirement: The driver can see the vehicle’s current state and the next charging recommendation on desktop and smartphone.

Acceptance criterion: On the reference clients selected under OQ-013, display state of charge, remaining range, plug state, cost/CO₂/immediate mode selection and the next charging recommendation. Pass when every element is readable and operable without overlap or horizontal page scrolling and the values match REQ-008 and the current schedule.

Formal note: Independently reviewed as sound: objective client, layout, operation and value checks are explicit. Linked OQ-011 and OQ-013 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-019

Priority: MUST

Requirement: The driver can explore the weekly price and carbon forecasts together with renewable generation and recommended charging windows.

Acceptance criterion: Using the complete REQ-004 and REQ-028 data sets, display price with its interval band, CO₂ intensity with colour coding, wind and solar forecasts, and marked optimal charging windows. Pass when all series and windows are present, selecting an individual time shows its exact underlying values, and on every OQ-013 reference client all values are readable without overlap or horizontal page scrolling and every time-selection control is operable.

Formal note: F-02 and F-07 are verified fixed: usability is observable and REQ-028 supplies the previously dangling generation outlook. Linked OQ-003 (Owner choice below), OQ-011 and OQ-013 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-020

Priority: MUST

Requirement: The driver can review past prices, carbon intensity, charging sessions, savings and forecast accuracy.

Acceptance criterion: For a known historical fixture, provide week, month and year views of market prices and CO₂ intensity, completed charging sessions, savings in € and kg CO₂ against immediate charging, and forecast-versus-observed comparisons. Pass when every view is available, displayed event counts, totals, savings and differences exactly match calculations from that fixture, and on every OQ-013 reference client every value is readable without overlap or horizontal page scrolling and every week/month/year selection control is operable.

Formal note: F-08 is verified fixed: responsive reference-client checks now cover the history view; fixture-based calculations were already exact. Linked OQ-002 (Owner choice below), OQ-010, OQ-011 and OQ-013 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-021

Priority: MUST

Requirement: The driver can override an optimized schedule and request immediate charging.

Acceptance criterion: On the REQ-005 reference environment, activate immediate charging from an existing optimized schedule. Pass when the action produces the recommendation-only or active-control result selected under OQ-001 and the revised response is produced in less than 2 s (source candidate).

Formal note: Independently reviewed as sound: the OQ-001 scope branch and source-candidate latency are explicit. Linked OQ-001 (Owner choice below), OQ-011 and OQ-013 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-022

Priority: MUST

Requirement: The driver can change the departure time and target charge and receive a revised charging schedule.

Acceptance criterion: On the REQ-005 reference environment, change target state of charge and departure time separately and together. Pass when each action returns a revised schedule in less than 2 s (source candidate), the new schedule uses the latest inputs and satisfies REQ-014, and no earlier target or departure value remains in effect.

Formal note: Independently reviewed as sound: separate/combined changes, latest-input behavior, REQ-014 compliance and latency are testable. Linked OQ-011 and OQ-013 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-023

Priority: MUST

Requirement: The owner can run the same product on a local device or in a cloud environment without a separate implementation.

Acceptance criterion: From clean installations, use the same documented package selected under OQ-012 on x86_64, ARM64 Raspberry Pi 4/5 and the selected cloud environment, without manual code changes. The source proposes `docker compose up -d`, but that command is not an accepted decision. Pass when installation and startup succeed in every selected environment and the same forecast, vehicle-status and charging-schedule journeys work in each.

Formal note: Independently reviewed as sound: same-package/no-code-change and repeated-journey checks leave deployment and packaging undecided. Linked OQ-012 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-024

Priority: MUST

Requirement: The owner can add other vehicles or wallboxes without replacing the existing forecasting and charging functions.

Acceptance criterion: Demonstrate one additional vehicle or wallbox through the system’s documented extension point, using a representative source-supported case such as OCPP or evcc without preselecting that protocol. Pass when the addition requires no change to forecasting or optimization logic and all existing vehicle and charging regression checks still pass.

Formal note: Independently reviewed as sound and technology-neutral: extension effort and existing-function regression are decidable without an adapter/protocol decision. No linked OQ.

Owner verdict: PASS

Owner comment:

### REQ-025

Priority: MUST

Requirement: The vehicle owner’s access credentials are protected against disclosure in persistent storage and application logs.

Acceptance criterion: Inspect persisted credential material and all application logs during sign-in, normal polling and an induced authentication failure. Pass when no credential or token appears in plaintext in logs or persistent storage and the stored representation is encrypted at rest; this check does not prescribe an encryption product or algorithm.

Formal note: F-09 is verified fixed: the statement now matches the precise persistent-storage and application-log test scope. No linked OQ.

Owner verdict: PASS

Owner comment:

### REQ-026

Priority: MUST

Requirement: In local operation, the driver’s movement and consumption data stay on the local system.

Acceptance criterion: Capture outbound traffic while running forecast generation, dashboard, history and charging-plan journeys with local deployment. Pass when no trip, location, movement or vehicle-consumption payload is transmitted to weather, market, cloud or other external services; receiving the driver’s own records from the selected vehicle service is not an outbound disclosure.

Formal note: Independently reviewed as sound: local journeys, outbound capture and the vehicle-service inbound exception are explicit. No linked OQ.

Owner verdict: PASS

Owner comment:

### REQ-027

Priority: MUST

Requirement: The driver can continue to charge when an external weather, market or vehicle service is temporarily unavailable.

Acceptance criterion: With a last valid forecast cached, inject an outage separately for each external weather, market or vehicle service. Pass when every case continues with cached forecasts or the proposed safe default night-charging schedule, immediate charging remains available under the OQ-001 scope, and no outage silently creates a schedule that violates REQ-014; if the requested target is infeasible, apply OQ-014.

Formal note: Independently reviewed as sound: separate outages, cached/fallback behavior and the REQ-014 safety constraint are testable. Linked OQ-007 (Phase 02), OQ-001 and OQ-014 (Owner choices below).

Owner verdict: PASS

Owner comment:

### REQ-028

Priority: MUST

Requirement: The driver receives a wind and solar electricity-generation outlook for the coming week.

Acceptance criterion: At issue time T, produce 168 consecutive hourly values in UTC from T+1 h through T+168 h for wind generation (MW) and solar generation (MW), using the sources selected under OQ-007 and the REQ-001 weather outlook. Preserve source values exactly where an external generation forecast is used and identify estimated values where they are derived. Pass when both series are complete without gaps or duplicate timestamps and every value displayed by REQ-019 equals the corresponding outlook value; any 15-minute variant follows OQ-003.

Formal note: Added to resolve F-07 and independently verified: complete wind/solar series, source-copy/derived-value rules and REQ-019 consistency are explicit. Linked OQ-003 (Owner choice below), OQ-007 and OQ-009 (Phase 02).

Owner verdict: PASS

Owner comment:

### REQ-029

Priority: MUST

Requirement: The owner can run electricity-price and CO₂-intensity forecasting as a separate software module without running the user interface, charging optimizer or vehicle connector.

Acceptance criterion: With the user interface, charging optimizer and vehicle connector not running, start and stop the forecast module using its documented operating controls, then start it again and supply a known input fixture through its documented module boundary. Pass when the module completes this start/stop/restart cycle without starting any of those three components and returns the fixture’s expected applicable REQ-004 output: both forecast series with the required values, timestamps, horizon and units, with no gaps. A folder or naming convention without this independently exercisable boundary fails.

Formal note: The independent owner-addition review is PASS with no findings: separate-module fidelity, observable isolation, start/stop/restart behavior and fixture-output checks are decidable without prescribing implementation technology. No linked OQ.

Owner verdict: PASS

Owner comment:

### REQ-030

Priority: MUST

Requirement: External consumers can retrieve the electricity-price and CO₂-intensity forecasts through a documented API that the owner can make available to selected others or publicly.

Acceptance criterion: Use an external client outside the REQ-029 forecast module and a known forecast fixture to retrieve both series solely by following the API documentation. Pass only when (1) the responses contain the fixture’s expected REQ-004 values, timestamps, horizon and units for both series; (2) every sharing mode selected under OQ-017 behaves as documented: controlled access permits an authorised client and denies an unauthorised client, while public unauthenticated access permits retrieval without credentials; (3) when the owner disables sharing, an external client is denied retrieval of both series in every selected mode; and (4) success and denial responses contain no credentials and no private vehicle movement or consumption payload. Until OQ-017 selects the mode or modes, the controlled/public part remains unverified; this criterion neither selects a policy nor claims a deployed public service.

Formal note: The independent owner-addition review is PASS with no findings: external-client/content checks, per-mode access and disabled-sharing behavior, and non-disclosure are explicit; no access policy or deployment is pre-decided. Linked OQ-017 (Phase 02) and RISK-004.

Owner verdict: PASS

Owner comment:

## 3. Phase-01 OQ decisions — seven complete decision blocks

The listed proposals remain the register's original recommendations. The Owner choice fields record the binding 2026-11-01 outcomes; OQ-015 remains deferred/open without an A/B/C choice.

### OQ-001 — Charging control scope

Question: Does the product only recommend charging or actively start and stop it?

Resolve by: Phase 01

Affected REQ IDs: REQ-021, REQ-027

- **A - Recommendations only:** the driver performs charging actions; lowest integration and safety burden, but no automated control.
- **B - Active control:** the system can start and stop charging; greater convenience, but requires verified permissions, failure handling and a supported control path.
- **C - Phased:** start with A and consider B only after the recommendation path is accepted; preserves the source intent without committing control scope now.
- **Proposal:** C, with immediate-charging recommendations in the first increment.

Owner choice: Recommendations only now; active start/stop may be part of a future release.

Owner comment:

### OQ-002 — Electricity-price basis

Question: Which electricity-price basis must the forecast and savings views use?

Resolve by: Phase 01

Affected REQ IDs: REQ-004, REQ-017, REQ-020

- **A - Exchange price only:** forecast EPEX SPOT day-ahead prices; simplest comparison, but not the driver’s final tariff.
- **B - Dynamic end-customer tariff:** add configurable tariff components to the exchange price; closer to driver cost, but requires tariff definitions and complete input data.
- **C - Both views:** retain exchange and end-customer prices separately; transparent, but more data and UI work.
- **Proposal:** C, so savings cannot confuse market-price and tariff-price baselines.

Owner choice: German exchange electricity price AND end-customer price, kept distinct. Price components and the electricity-price basis are configurable in a config file; the initial price is 0.34 EUR/kWh (34 ct/kWh).

Owner comment:

### OQ-003 — Forecast time resolution

Question: Is hourly forecasting sufficient, or is a 15-minute product required?

Resolve by: Phase 01

Affected REQ IDs: REQ-004, REQ-014, REQ-019, REQ-028

- **A - Hourly:** deliver the 168-hour candidate directly; consistent with most source detail, but cannot represent quarter-hour tariff changes.
- **B - Fifteen minutes where supported:** finer schedules, but source coverage and conversion rules must first be verified.
- **C - Hourly first, fifteen minutes later:** keeps the initial criterion decidable without excluding the source alternative.
- **Proposal:** C; a later variant must not be claimed until source capability is verified.

Owner choice: 15-minute product forecast resolution, not hourly-first. External 15-minute source capability remains subject to OQ-007 verification and must not be claimed prematurely.

Owner comment:

### OQ-014 — Infeasible charging target

Question: What must happen when the requested target cannot be reached by departure?

Resolve by: Phase 01

Affected REQ IDs: REQ-014, REQ-016, REQ-027

- **A - Warn and show the earliest achievable plan:** makes the shortfall explicit and preserves constraints, but does not meet the requested target.
- **B - Offer immediate charging:** maximises available charging time, but can increase cost or CO₂ and still cannot guarantee the target.
- **C - Combine A and B:** show the shortfall and offer immediate charging; clearest recovery path, with slightly more UI behaviour.
- **Proposal:** C; no requirement should claim a guaranteed target when time, power or vehicle availability makes it physically infeasible.

Owner choice: Display a warning when the target is infeasible. No additional earliest-plan or immediate-charging offer was selected; no infeasible target is guaranteed.

Owner comment:

### OQ-015 — Cost/carbon weighting scope

Question: Should charging weighting offer only the three source presets or continuous intermediate weighting?

Resolve by: Phase 01

Affected REQ IDs: REQ-015

- **A - Three presets:** retain cost-only, CO₂-only and the fixed balanced choice; matches primary FR-07 and keeps UI and acceptance scope small, but deliberately omits the detailed source's other intermediate weightings.
- **B - Continuous intermediate weighting:** retain the presets and support every α from 0 through 1; preserves the detailed source behaviour, but adds UI and test scope and requires an owner-approved normalisation of cost and CO₂ before they can be combined.
- **C - Phased:** accept the three presets first and add continuous weighting only after its normalisation and acceptance vectors are approved; reduces initial scope but leaves the detailed source behaviour for a later increment.
- **Proposal:** A for the primary-source scope unless the owner explicitly wants B or C; no intermediate-weighting claim is accepted before that choice and, for B or C, the normalisation decision.

Owner choice: DEFERRED / OPEN to Phase 02 / R2. No A/B/C choice; preset-only versus continuous weighting remains undecided.

Owner comment:

### OQ-016 — Generation-carrier coverage

Question: Which electricity-generation carriers are required in historical and current data?

Resolve by: Phase 01

Affected REQ IDs: REQ-002, REQ-003

- **A - Full source-available carrier set:** collect historical and current generation separately for every carrier exposed by the selected OQ-007 source; preserves primary FR-02 and supports analysis of the complete available generation mix, but requires broader source verification, storage and gap handling.
- **B - Wind and solar only:** retain the detailed candidate's two series and the inputs needed by REQ-028; reduces acquisition and test scope but deliberately drops other carriers from primary FR-02 and limits generation-mix analysis and the carrier inputs available to price and carbon forecasting.
- **C - Owner-named reduced set:** require wind and solar plus explicitly named additional carriers; balances coverage and effort, but unlisted carriers and their forecasting/analysis benefits are excluded.
- **Proposal:** A, subject to OQ-007 source-capability verification; B or C is an explicit owner scope reduction, and none permits an empty or unavailable required set to pass.

Owner choice: A — full source-available German generation mix, including imports/exports where possible and source-supported. OQ-007 must verify availability; genuine source limitations must be documented and no availability or data fabricated.

Owner comment:

### OQ-018 — Forecast MVP UI and portability boundary

Question: Does the forecast/API MVP remain API-only, add the graphical forecast view, or also commit to full local/cloud portability?

Resolve by: Phase 01

Affected REQ IDs: REQ-004, REQ-019, REQ-023, REQ-028, REQ-030, RISK-002, RISK-004

- **A - API-only forecast MVP:** keep REQ-019 out of R1 and do not commit REQ-023; smallest MVP and no graphical-view or full-portability validation effort, but external consumers retrieve forecasts only through the API and full local/cloud portability remains uncommitted.
- **B - Forecast API plus graphical forecast view:** add REQ-019 to R1 but do not commit REQ-023; provides graphical exploration alongside the API, but adds UI implementation and reference-client acceptance scope while full local/cloud portability remains uncommitted.
- **C - Forecast API, graphical forecast view and full local/cloud portability:** add REQ-019 and REQ-023 to R1; provides the broadest forecast MVP, but adds both UI scope and clean-installation/startup/journey validation across every selected environment.
- **Owner choice required in phase 01:** no option is selected. Under A, REQ-019 and REQ-023 remain explicitly unscheduled; under B, REQ-023 remains explicitly unscheduled. No unselected requirement is deleted or forced into the vehicle/charging R2. RISK-002 and RISK-004 remain subject to their existing mitigations under every option.

Owner choice: B — REQ-019 joins the MVP. REQ-023 remains outside automatic MVP membership and explicitly unscheduled, but full local/cloud portability is binding architecture input for Phases 02 and 04.

Owner comment:

## 4. Release-scope review — DEC-002 and exact membership

The accepted sequence below is quoted from DEC-002 for Owner content review. The independent release-scope review is PASS with no findings; the Owner release-scope verdict is recorded below. DEC-009 subsequently resolves OQ-018 without rewriting the original sequence decision.

### DEC-002 — Sequence forecast/API MVP before vehicle and charging follow-up

Status: accepted (owner decision, 2026-11-01)

Context: the owner has added the separate electricity-cost/CO₂ forecast module and external/shareable API and has now chosen their delivery priority relative to vehicle integration and charging planning. The forecast UI and full local/cloud portability remain outside this sequence decision and are handled by OQ-018.

Options considered: A - forecast/API MVP first, then vehicle/charging follow-up: delivers the owner's forecast/API priority with a smaller first release and defers vehicle integration and charging complexity; B - one combined release: avoids an intermediate release boundary but makes the first release substantially broader and delays forecast/API availability until vehicle/charging scope is also ready; C - vehicle/charging first, forecast/API later: prioritises integrated charging but delays the owner's requested forecast/API capability.

Decision: option A. The owner decided: "die Kosten- und CO2-Vorachau inkl. API als MVP-release einplanen. Die Integration des Fahrzeugs mit Ladeplanung kann dann als Folge-Releas umgesetzt werden." R1 therefore contains the mandated REQ-004/REQ-029/REQ-030 core plus explicitly identified existing forecast-enabling dependencies for owner-gate review; R2 contains the vehicle-integration, learned-profile and charging follow-up scope. No vehicle/charging requirement is moved into the MVP.

Consequences: release membership is explicit and MUST priority alone does not imply MVP membership. Under DEC-009/OQ-018=B, REQ-019 joins R1; REQ-023 stays explicitly unscheduled and is binding architecture input for Phases 02 and 04. OQ-017 is resolved as controlled access by DEC-008, its concrete mechanism is open under OQ-019, and RISK-004 remains relevant to external exposure. This scope-sequence decision does not itself implement a release or create a baseline tag.

### Exact release membership

Release membership is explicit. A MUST priority does not itself mean MVP membership. No release dates are set.

**R1 - MVP — Status: planned**

- Owner-mandated core scope: REQ-004, REQ-029, REQ-030.
- Enabling forecast dependency scope: REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-028.
- Owner-approved graphical forecast scope: REQ-019.
- Exact R1 membership (11): REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-019, REQ-028, REQ-029, REQ-030.
- The dependencies are existing supporting requirements mapped for owner-gate review, not new product scope.

**R2 - Vehicle integration and charging follow-up — Status: planned**

- Exact R2 membership (18): REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-020, REQ-021, REQ-022, REQ-024, REQ-025, REQ-026, REQ-027.
- Combined requirements remain whole; no requirement is split between releases.

**Explicitly unscheduled (1)**

- REQ-023 — explicitly unscheduled; not forced into R2, but binding architecture input for Phases 02 and 04 under DEC-009.

Owner release-scope verdict: PASS

Owner release-scope comment: R1 contains 11 requirements, R2 contains 18, and only REQ-023 is explicitly unscheduled.

Owner release-scope comment:

## 5. Carried actions — Phase 02 only

The following twelve questions remain open and are explicitly assigned to Phase 02, with OQ-015 also carried into the vehicle/charging R2 follow-up. They remain visible for continuity; none is an Owner-imposed gate condition.

| ID | Question carried forward | Due | Affected IDs |
|---|---|---|---|
| OQ-004 | Which forecast-quality targets, target-specific or aggregated validation gate and validation weighting are required? | Phase 02 | REQ-004, REQ-006, REQ-007 |
| OQ-005 | How are mobility and consumption profile quality and defaults accepted? | Phase 02 | REQ-012, REQ-013 |
| OQ-006 | What safety minimum applies when charging is deferred? | Phase 02 | REQ-016 |
| OQ-007 | Which external weather, generation, market and carbon data sources should phase 02 design around? | Phase 02 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-027, REQ-028, RISK-002 |
| OQ-008 | Which VW ID.3 access option is primary? | Phase 02 | REQ-008, REQ-009, REQ-010, REQ-011, RISK-001 |
| OQ-009 | Should the proposed backend, forecasting and solver stack be adopted? | Phase 02 | REQ-004, REQ-006, REQ-014, REQ-015, REQ-016, REQ-028 |
| OQ-010 | Which persistence option should phase 02 specify? | Phase 02 | REQ-002, REQ-003, REQ-006, REQ-009, REQ-020 |
| OQ-011 | Which web-interface implementation option should phase 02 specify? | Phase 02 | REQ-018, REQ-019, REQ-020, REQ-021, REQ-022 |
| OQ-012 | Which deployment environments and packaging are committed? | Phase 02 | REQ-005, REQ-023 |
| OQ-013 | Which desktop and smartphone clients are the UI acceptance reference? | Phase 02 | REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022 |
| OQ-015 | Should charging weighting offer only the three source presets or continuous intermediate weighting? | Phase 02 / R2 | REQ-015 |
| OQ-019 | Which concrete mechanism should implement controlled access to the forecast API? | Phase 02 | REQ-030, RISK-004 |

**A-01 — Phase-02 downstream coverage (formal carry-forward):** populate the Phase-02 coverage table for all 30 requirements, regenerate the derived index/traceability/graph with `python tools/build_index.py`, and check `python tools/query_graph.py orphans`. Confirm that the Phase-01 `covered 0 | allocated 0` state is replaced by intentional downstream coverage and that no unexpected orphan appears. This is a Phase-02 work item, not an Owner content choice or a request to manufacture coverage now.

## 6. Final Owner content checklist and gate verdict

The Owner completed the four content assessments after reviewing all 30 requirement blocks, the Phase-01 OQ outcomes and the DEC-002 release scope. The formal evidence above did not replace these judgements.

- **Complete — Owner assessment:** PASS
- **Unambiguous — Owner assessment:** PASS
- **Testable — Owner assessment:** PASS
- **Owned + traceable — Owner assessment:** PASS

Owner gate verdict: PASS

Allowed gate verdicts: `PASS` | `PASS-WITH-ACTIONS` | `FAIL`

Owner conditions/actions: None. Carried work remains visible but is not an Owner-imposed gate condition.

The requirements are approved and baselined by this recorded Owner gate. A baseline git tag requires separate Owner approval and has not been created.

## 7. Owner-decision addendum — 2026-11-01

- **OQ-017 / DEC-008:** the access-policy question is resolved as **controlled access**. A fixed set of API keys is only one possible mechanism, not an accepted implementation decision. **OQ-019** is newly opened for Phase 02 to select the concrete controlled-access mechanism, with fixed API keys and other controlled-authentication options as candidates and no selection made.
- **Custom choices preserved:** OQ-001 selects recommendations now with active start/stop only as possible future-release scope; OQ-002 requires distinct German exchange and configurable end-customer prices, configurable components/basis and an initial 0.34 EUR/kWh default; OQ-003 requires 15-minute product resolution; OQ-014 requires only the infeasible-target warning; OQ-016 requires the full source-available German mix with conditional imports/exports; OQ-018=B adds REQ-019 to R1 while REQ-023 remains unscheduled but architecture-binding.
- **OQ-015 remains open/deferred:** no preset-only, continuous or phased option was selected.
- **Final gate:** all 30 REQ verdicts PASS; release scope PASS; Complete, Unambiguous, Testable, and Owned + traceable each PASS; final gate PASS.
- **Final counts:** 30 REQ; 9 DEC (DEC-003..DEC-009 accepted); 19 OQ with 7 resolved and 12 open; R1=11 REQ, R2=18 REQ, REQ-023 the only explicitly unscheduled requirement. A-01 and OQ-004..013/OQ-015/OQ-019 carry into Phase 02; REQ-023 is binding architecture input for Phases 02 and 04.
