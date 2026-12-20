# Open Questions Register

Cross-cutting register of everything not yet decided - next to RISKS.md and DECISIONS.md,
because open questions rarely stay inside one phase.

**Rule: no open question without a place where it gets answered.** "Resolve by" names the
phase or release; a question may stay open at a gate, but never unassigned.
Answered questions stay in the table with their answer - they are not deleted.

Status: `open` | `resolved`. Mark the critical path: what blocks the next release.

| ID | Question | Resolve by | Affects | Status |
|----|----------|------------|---------|--------|
| OQ-001 | Does the product only recommend charging or actively start and stop it? | Phase 01 | REQ-021, REQ-027 | resolved |
| OQ-002 | Which electricity-price basis must the forecast and savings views use? | Phase 01 | REQ-004, REQ-017, REQ-020 | resolved |
| OQ-003 | Is hourly forecasting sufficient, or is a 15-minute product required? | Phase 01 | REQ-004, REQ-014, REQ-019, REQ-028 | resolved |
| OQ-004 | Which forecast-quality targets, target-specific or aggregated validation gate and validation weighting are required? | Phase 02 | REQ-004, REQ-006, REQ-007 | resolved |
| OQ-005 | How are mobility and consumption profile quality and defaults accepted? | Phase 02 | REQ-012, REQ-013 | resolved |
| OQ-006 | What safety minimum applies when charging is deferred? | Phase 02 | REQ-016 | resolved |
| OQ-007 | Which external weather, generation, market and carbon data sources should phase 02 design around? | Phase 02 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-027, REQ-028, RISK-002 | resolved |
| OQ-008 | Which VW ID.3 access option is primary? | Phase 02 | REQ-008, REQ-009, REQ-010, REQ-011, RISK-001 | resolved |
| OQ-009 | Should the proposed backend, forecasting and solver stack be adopted? | Phase 02 | REQ-004, REQ-006, REQ-014, REQ-015, REQ-016, REQ-028 | resolved |
| OQ-010 | Which persistence option should phase 02 specify? | Phase 02 | REQ-002, REQ-003, REQ-006, REQ-009, REQ-020 | resolved |
| OQ-011 | Which web-interface implementation option should phase 02 specify? | Phase 02 | REQ-018, REQ-019, REQ-020, REQ-021, REQ-022 | resolved |
| OQ-012 | Which deployment environments and packaging are committed? | Phase 02 | REQ-005, REQ-023 | resolved |
| OQ-013 | Which desktop and smartphone clients are the UI acceptance reference? | Phase 02 | REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022 | resolved |
| OQ-014 | What must happen when the requested target cannot be reached by departure? | Phase 01 | REQ-014, REQ-016, REQ-027 | resolved |
| OQ-015 | Should charging weighting offer only the three source presets or continuous intermediate weighting? | Phase 02 / R2 | REQ-015 | resolved |
| OQ-016 | Which electricity-generation carriers are required in historical and current data? | Phase 01 | REQ-002, REQ-003 | resolved |
| OQ-017 | Which access and sharing policy should the forecast API support: controlled access, public unauthenticated access, or configurable support for both? | Phase 01 | REQ-023, REQ-025, REQ-026, REQ-030, RISK-004 | resolved |
| OQ-018 | Does the forecast/API MVP remain API-only, add the graphical forecast view, or also commit to full local/cloud portability? | Phase 01 | REQ-004, REQ-019, REQ-023, REQ-028, REQ-030, RISK-002, RISK-004 | resolved |
| OQ-019 | Which concrete mechanism should implement controlled access to the forecast API? | Phase 02 | REQ-030, RISK-004 | resolved |

## Decision proposals and option context

These are the original owner-decidable proposals, not themselves decisions. Accepted answers
are recorded below and in DECISIONS.md. Source-named technologies and API capabilities remain
unverified until the relevant research and phase-02 design work.

### OQ-001 - Charging control scope
- **A - Recommendations only:** the driver performs charging actions; lowest integration and safety burden, but no automated control.
- **B - Active control:** the system can start and stop charging; greater convenience, but requires verified permissions, failure handling and a supported control path.
- **C - Phased:** start with A and consider B only after the recommendation path is accepted; preserves the source intent without committing control scope now.
- **Proposal:** C, with immediate-charging recommendations in the first increment.

### OQ-002 - Electricity-price basis
- **A - Exchange price only:** forecast EPEX SPOT day-ahead prices; simplest comparison, but not the driver’s final tariff.
- **B - Dynamic end-customer tariff:** add configurable tariff components to the exchange price; closer to driver cost, but requires tariff definitions and complete input data.
- **C - Both views:** retain exchange and end-customer prices separately; transparent, but more data and UI work.
- **Proposal:** C, so savings cannot confuse market-price and tariff-price baselines.

### OQ-003 - Forecast time resolution
- **A - Hourly:** deliver the 168-hour candidate directly; consistent with most source detail, but cannot represent quarter-hour tariff changes.
- **B - Fifteen minutes where supported:** finer schedules, but source coverage and conversion rules must first be verified.
- **C - Hourly first, fifteen minutes later:** keeps the initial criterion decidable without excluding the source alternative.
- **Proposal:** C; a later variant must not be claimed until source capability is verified.

### OQ-004 - Forecast-quality acceptance
- **A - Absolute targets:** the owner sets MAE and RMSE pass lines for electricity price, grid demand and CO₂ intensity at each 24 h, 48 h, 72 h and 168 h horizon; strong quality gate, but no such thresholds exist in the source.
- **B - Relative gate only:** retain all 24 target-and-horizon metrics and apply the proposed 2% predecessor gate; simple, but can preserve a consistently weak model.
- **C - Reference comparison:** compare against an owner-approved reference forecast and set the required uplift before model implementation; meaningful, but requires a separate validation asset.
- **Controlling-gate option 1 - Target-specific:** aggregate horizons only by the selected weighting and apply the predecessor gate separately to electricity price, grid demand and CO₂ intensity; every target must pass, so no target can compensate for another.
- **Controlling-gate option 2 - Cross-target aggregate:** define one validation MAE using an owner-approved normalisation and weighting across all three targets; simpler activation control, but can hide a target-specific regression and must not be an undocumented average of unlike units.
- **Proposal:** B with controlling-gate option 1 for initial learning behaviour, then C before any quality claim or release acceptance.

### OQ-005 - Mobility and consumption profile acceptance
- **A - Synthetic source vectors:** set tolerances around the illustrative summer/winter points; repeatable, but those points are not verified ID.3 performance data.
- **B - Owner-history evaluation:** assess learned profiles against the driver’s own retained history; representative, but needs enough consented data and a holdout protocol.
- **C - Presence plus explicit defaults initially:** require complete profiles and owner-visible fallback defaults now, and defer numeric quality acceptance until B is feasible; avoids false precision.
- **Proposal:** C initially, followed by B; the owner must still supply or approve the default values.

### OQ-006 - Smart-deferral safety minimum
- **A - Learned weekday need:** use the mobility profile; adaptive, but inherits profile uncertainty.
- **B - Driver-set reserve:** use an explicit reserve selected by the driver; transparent, but needs manual maintenance.
- **C - Disable deferral:** omit the optional week-ahead shifting behaviour; safest and simplest, but loses the source candidate’s saving opportunity.
- **Proposal:** B first, with A only after OQ-005 has a passing quality criterion.

### OQ-007 - External data-source selection
- **A - Open-Meteo plus Energy-Charts:** source-preferred candidates; potentially simple access, but fields, history, licences and limits are not yet verified.
- **B - Bright Sky or DWD plus SMARD:** source alternatives centred on German public data; potentially authoritative, but integration and required-field coverage need verification.
- **C - Mixed or additional sources:** consider ENTSO-E, GrünStromIndex or Electricity Maps where they fill verified gaps; broader coverage, but more dependencies and possible registration or cost constraints.
- **Proposal:** verify A and B against every REQ-001..004 and REQ-028 field before selecting; use C only for a demonstrated gap.

### OQ-008 - Vehicle access
- **A - Direct CarConnectivity or WeConnect path:** no aggregator subscription in the source, but relies on unofficial access with authentication, availability and rate-limit risk.
- **B - TRONITY:** documented commercial option in the source, but subscription, account and privacy prerequisites apply.
- **C - Both behind a common boundary, plus manual input:** greatest flexibility and fallback coverage, but highest implementation and test effort.
- **Proposal:** A plus the manual fallback first, while retaining B as the response if direct access fails verification.

### OQ-009 - Backend, forecasting and solver stack
- **A - Source candidate:** Python 3.12+, FastAPI, LightGBM and SciPy or PuLP; coherent with the prework, but not selected by evidence or owner decision.
- **B - Technology-neutral phase-02 comparison:** derive options from requirements and reference environments; avoids premature lock-in, but adds design work.
- **C - Owner-preferred alternative:** use another stack if the owner names one; may fit existing skills or systems, but compatibility must be reassessed.
- **Proposal:** B, with A as one candidate rather than an accepted DEC.

### OQ-010 - Persistence
- **A - PostgreSQL with TimescaleDB:** source candidate for time-series workloads; more operational resource and administration overhead.
- **B - SQLite:** source lightweight candidate; simple local operation, but suitability for concurrent ingestion and longer history must be checked.
- **C - Both deployment profiles:** supports different environments, but increases design, migration and test scope.
- **Proposal:** B for the local MVP only if phase-02 workload checks pass; do not pre-commit to C.

### OQ-011 - Web-interface implementation
- **A - Vue 3, Vite, Tailwind CSS and ECharts:** source option; integrated candidate, but no project evidence yet supports the choice.
- **B - React, Vite or Next.js, Tailwind CSS and ECharts:** source alternative with a different ecosystem and deployment trade-offs.
- **C - Another responsive web approach:** allows a better requirements fit, but requires explicit comparison and may drop the proposed PWA packaging.
- **Proposal:** compare A and B in phase 02 against the selected client and deployment requirements; neither is accepted here.

### OQ-012 - Deployment and packaging
- **A - Docker Compose locally and in cloud:** direct source candidate; one packaging path, but ARM64, resource use and cloud operation need validation.
- **B - Local first:** accept local deployment before committing a cloud package; smaller initial scope, but delays the full NFR-01 intent.
- **C - Alternative packaging after comparison:** permits a simpler owner workflow, but discards the proposed common command unless equivalence is demonstrated.
- **Proposal:** A as the candidate to test on x86_64 and ARM64, with B only as an explicit owner scope reduction.

### OQ-013 - UI reference clients
- **A - Owner’s actual desktop and smartphone:** directly representative, but requires the owner to name devices and browsers.
- **B - Fixed device and browser matrix:** repeatable broader coverage, but adds test scope and requires owner-approved targets.
- **C - Owner devices plus a small fixed matrix:** combines relevance and repeatability at the highest test effort of these options.
- **Proposal:** A for the initial content scope, then B before broader release claims.

### OQ-014 - Infeasible charging target
- **A - Warn and show the earliest achievable plan:** makes the shortfall explicit and preserves constraints, but does not meet the requested target.
- **B - Offer immediate charging:** maximises available charging time, but can increase cost or CO₂ and still cannot guarantee the target.
- **C - Combine A and B:** show the shortfall and offer immediate charging; clearest recovery path, with slightly more UI behaviour.
- **Proposal:** C; no requirement should claim a guaranteed target when time, power or vehicle availability makes it physically infeasible.

### OQ-015 - Cost/carbon weighting scope
- **A - Three presets:** retain cost-only, CO₂-only and the fixed balanced choice; matches primary FR-07 and keeps UI and acceptance scope small, but deliberately omits the detailed source's other intermediate weightings.
- **B - Continuous intermediate weighting:** retain the presets and support every α from 0 through 1; preserves the detailed source behaviour, but adds UI and test scope and requires an owner-approved normalisation of cost and CO₂ before they can be combined.
- **C - Phased:** accept the three presets first and add continuous weighting only after its normalisation and acceptance vectors are approved; reduces initial scope but leaves the detailed source behaviour for a later increment.
- **Proposal:** A for the primary-source scope unless the owner explicitly wants B or C; no intermediate-weighting claim is accepted before that choice and, for B or C, the normalisation decision.

### OQ-016 - Generation-carrier coverage
- **A - Full source-available carrier set:** collect historical and current generation separately for every carrier exposed by the selected OQ-007 source; preserves primary FR-02 and supports analysis of the complete available generation mix, but requires broader source verification, storage and gap handling.
- **B - Wind and solar only:** retain the detailed candidate's two series and the inputs needed by REQ-028; reduces acquisition and test scope but deliberately drops other carriers from primary FR-02 and limits generation-mix analysis and the carrier inputs available to price and carbon forecasting.
- **C - Owner-named reduced set:** require wind and solar plus explicitly named additional carriers; balances coverage and effort, but unlisted carriers and their forecasting/analysis benefits are excluded.
- **Proposal:** A, subject to OQ-007 source-capability verification; B or C is an explicit owner scope reduction, and none permits an empty or unavailable required set to pass.

### OQ-017 - Forecast API access and sharing
- **A - Controlled access:** only owner-authorised external consumers can retrieve forecasts; supports sharing with selected others and limits anonymous abuse, but requires access administration and does not itself provide public unauthenticated access.
- **B - Public unauthenticated access:** any external client can retrieve forecasts without credentials; simplest public sharing, but increases exposure to abuse, availability and operating-cost impacts and makes strict non-disclosure controls especially important.
- **C - Configurable controlled and public modes:** the owner can select controlled or public unauthenticated sharing and can disable sharing; matches both parts of the owner's "others or public" intent and supports different deployments, but adds implementation, configuration and per-mode test effort.
- **Original proposal:** C was a candidate because it matched the owner's stated intent. The Owner instead selected controlled access on 2026-11-01; see DEC-008. REQ-030's disabled-sharing and non-disclosure behaviour and RISK-004 remain mandatory before external exposure.

### OQ-018 - Forecast MVP UI and portability boundary
- **A - API-only forecast MVP:** keep REQ-019 out of R1 and do not commit REQ-023; smallest MVP and no graphical-view or full-portability validation effort, but external consumers retrieve forecasts only through the API and full local/cloud portability remains uncommitted.
- **B - Forecast API plus graphical forecast view:** add REQ-019 to R1 but do not commit REQ-023; provides graphical exploration alongside the API, but adds UI implementation and reference-client acceptance scope while full local/cloud portability remains uncommitted.
- **C - Forecast API, graphical forecast view and full local/cloud portability:** add REQ-019 and REQ-023 to R1; provides the broadest forecast MVP, but adds both UI scope and clean-installation/startup/journey validation across every selected environment.
- **Original phase-01 choice context:** under A, REQ-019 and REQ-023 would remain explicitly unscheduled; under B, REQ-023 remains explicitly unscheduled. The Owner selected B on 2026-11-01; see DEC-009. No unselected requirement is deleted or forced into the vehicle/charging R2. RISK-002 and RISK-004 remain subject to their existing mitigations.

### OQ-019 - Controlled-access mechanism
- **A - Fixed set of API keys:** one candidate for owner-authorised clients; relatively simple to administer, but key issuance, storage, rotation, revocation and per-client abuse controls require design.
- **B - Alternative controlled authentication and authorisation:** evaluate another mechanism that admits only owner-authorised clients; may provide stronger identity or lifecycle management, but can add operational and integration complexity.
- **Original status:** OPEN for Phase 02 before closure; the access policy was already resolved as controlled access under OQ-017/DEC-008. The selected mechanism is recorded below.

## Answers to the resolved questions

### OQ-004 - Forecast-quality acceptance
Resolved on 2026-11-01 by **DEC-014 / M-006**: use lightweight, measurement-based exploration of feasible forecast quality. There is no hard MVP quality target or heavy release gate. The former absolute, relative, reference-parity, target-weighting and numerical threshold candidates are not binding gates; later measurements may inform a separate change-controlled quality decision.

### OQ-005 - Mobility and consumption profile acceptance
Resolved on 2026-11-01 by the Owner, option **C with an explicit qualification**: follow the presence-plus-explicit-defaults direction, initially requiring complete profiles and owner-visible fallbacks while numeric quality acceptance later uses owner history. Concrete mobility/consumption defaults and their acceptance are deferred until after MVP; no default values are selected now.

### OQ-006 - Smart-deferral safety minimum
Resolved on 2026-11-01 by the Owner, option **B**: use a **driver-set reserve** before deferring non-essential charging. Its value remains driver configuration, not an invented product default, and it does not relax the requested departure target.

### OQ-007 - External data-source selection
Resolved on 2026-11-01 by **DEC-015 / M-007** and **DEC-016 / M-008**: use Open-Meteo plus Energy-Charts, model 168-hour wind/solar MW internally, label derived values, use Energy-Charts prices and derive signed `cbpf` physical-flow imports/exports. Evaluate Electricity Maps only for current/historical CO2 data; the entire 168-hour CO2 forecast is internal. Energy-Charts v2 has no verified CO2-intensity endpoint. Provider capabilities, access, rights, terms and data availability remain subject to bounded verification and are not claimed as available.

### OQ-008 - Vehicle access
Resolved on 2026-11-01 by the Owner, option **A with B fallback**: use direct `CarConnectivity`/WeConnect first, TRONITY as fallback, and retain manual input. Unofficial direct-access authentication, field/history availability, rate limits and account risks under RISK-001 remain subject to verification; active start/stop remains outside current scope under DEC-003.

### OQ-013 - UI reference clients
Resolved on 2026-11-01 by the Owner, option **A**: the acceptance reference is browser-based PC on **Windows and Linux**, and an **Android smartphone**. The Owner supplied no device models, browser names or browser versions; none are added.

### OQ-015 - Cost/carbon weighting scope
Resolved on 2026-11-01 by the Owner, option **A**: expose exactly the three presets—cost-only, CO2-only and fixed balanced. Continuous intermediate weighting is not current scope and remains preserved only as a rejected alternative for possible future change control.

### OQ-019 - Controlled-access mechanism
Resolved on 2026-11-01 by the Owner, option **A**: use a **fixed set of API keys** for the selected remote and local-direct controlled-access handling. Key issuance, protected storage, rotation, revocation and per-client abuse controls remain later design work under DEC-008 and RISK-004.

### OQ-009 - Backend, forecasting and solver stack
Resolved on 2026-11-01 by **DEC-010**, option **B**: adopt **Python/FastAPI now** and keep forecasting and solver libraries behind explicit interfaces pending focused spikes. No specific forecasting or solver library is selected yet, and the interfaces must preserve replaceability without rewriting the product.

### OQ-010 - Persistence
Resolved on 2026-11-01 by **DEC-011**, option **A**: use **SQLite first behind a tested persistence abstraction**, with a later **PostgreSQL/TimescaleDB profile**. REQ-023 portability verification remains mandatory; dialect, migration and local/cloud tests must demonstrate portability rather than relying on the abstraction as a promise.

### OQ-011 - Web-interface implementation
Resolved on 2026-11-01 by **DEC-012**, option **A**: use **React + Vite + TypeScript + Apache ECharts** for the graphical forecast view. The transferred `App.tsx` remains unverified source material and must undergo normal module and UI verification, including desktop and smartphone acceptance.

### OQ-012 - Deployment and packaging
Resolved on 2026-11-01 by **DEC-013**, option **A**: provide **one containerized product with Compose/local and cloud profiles using the same images and configuration-only differences**. The first deployment target is the local Raspberry Pi at **`raspberrypi.local`**; REQ-023 remains binding architecture input. This records the target and packaging decision, not a completed deployment.

### OQ-001 - Charging control scope
Resolved on 2026-11-01 by **DEC-003**: the product only recommends charging now, and the driver performs charging actions. Active start/stop control may be part of a future release but is not accepted current scope; REQ-021 and REQ-027 therefore retain immediate-charging recommendations rather than requiring active vehicle control.

### OQ-002 - Electricity-price basis
Resolved on 2026-11-01 by **DEC-004**: forecasts and savings views must keep the German exchange electricity price and the end-customer price distinct and provide both. Price components and the electricity-price basis are configurable in a config file, with an initial price of **0.34 EUR/kWh (34 ct/kWh)**; REQ-004, REQ-017 and REQ-020 use that configured basis without conflating market and tariff prices.

### OQ-003 - Forecast time resolution
Resolved on 2026-11-01 by **DEC-005**: the product forecast resolution is **15 minutes**, not hourly-first. A seven-day horizon therefore contains 672 quarter-hour intervals in REQ-004, REQ-014, REQ-019 and REQ-028; external 15-minute data capability is not presumed and must be verified under OQ-007, with derived values identified honestly.

### OQ-014 - Infeasible charging target
Resolved on 2026-11-01 by **DEC-006**: when the requested target cannot be reached by departure, the system displays a warning. No additional earliest-achievable-plan or immediate-charging offer was selected, and no requirement may claim a guaranteed infeasible target; feasible schedules still have to satisfy all vehicle, charger and availability constraints.

### OQ-016 - Generation-carrier coverage
Resolved on 2026-11-01 by **DEC-007**: historical and current data must cover the full source-available German generation mix, including imports/exports where possible and source-supported. Required generation carriers remain mandatory; OQ-007 must verify availability and document genuine source limitations, and unavailable import/export data must not be fabricated.

### OQ-017 - Forecast API access and sharing
Resolved on 2026-11-01 by **DEC-008**: external forecast API access is **controlled**, limited to owner-authorised consumers; unauthenticated-public access is not required, and disabled-access denial and private-data protections remain binding. The concrete fixed-API-key mechanism was subsequently selected under **OQ-019** during phase-02 closure.

### OQ-018 - Forecast MVP UI and portability boundary
Resolved on 2026-11-01 by **DEC-009**, option **B**: REQ-019's graphical forecast view joins the R1 MVP, while REQ-023 stays explicitly unscheduled and outside automatic MVP membership. Full local/cloud portability under REQ-023 is nevertheless binding architecture input for Phases 02 and 04.

## Critical path

Phases 01 and 02 are gated PASS, and all 19 OQs are resolved. Phase 03 can proceed from the
accepted decision baseline. Provider access/rights/capability verification, concrete post-MVP
mobility/consumption defaults and their acceptance, and detailed implementation controls remain
follow-up work rather than open register questions; they do not authorize unverified claims.
