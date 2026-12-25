# Decision Records (ADR)

Structural decisions and why - separate from routine changes. Newest first.
Machine-readable marker per record (read by tools/build_index.py; keep under the heading):
`<!-- DEC-### | <status> | links: ID, ID ... -->`

    ## [DEC-###] YYYY-MM-DD - <title>
    <!-- DEC-### | <status> | links: ID, ID ... -->
    - Supersedes: DEC-###[, DEC-###]   (optional machine-readable relation line,
      parsed into graph supersedes edges; `- Amends:` analogue. Relation ids
      must ALSO appear in the links: list above.)
    - Status: proposed | accepted | superseded by DEC-###
    - Context: the problem forcing a choice
    - Options considered: A, B, C (trade-offs)
    - Decision: what was chosen
    - Consequences: implications, follow-ups, risks (link RISK-###)

---

## [DEC-017] 2026-12-25 - Keep token-free derived CO2 proxy as MVP standard
<!-- DEC-017 | accepted | links: DEC-016, REQ-002, REQ-003, REQ-004, REQ-028, RISK-002 -->
- Amends: DEC-016
- Status: accepted (owner decision Option A, 2026-12-25)
- Context: `BKL-002` remained blocked pending an Owner Electricity Maps API token, explicit ML/ETL/external-use/24-month-history rights, and proof of continuous 24-month live CO2 history. Requiring an external provider token conflicts with the zero-token self-hosting and open-source MVP posture while the 168-hour CO2 forecast is already derived from the modelled generation mix.
- Options considered: A - keep the token-free derived CO2 proxy (Energy-Charts generation mix + IPCC emission factors, explicitly labelled `derived_co2` with source limitations) as the intentional MVP/open-source standard without mandatory Electricity Maps tokens; B - require Electricity Maps tokens and rights to satisfy live-CO2 observation/history claims, creating onboarding friction and free-tier rights barriers for every self-hoster/open-source user.
- Decision: option A. Keep the token-free derived CO2 proxy (Energy-Charts generation mix + IPCC emission factors, labelled `derived_co2` with source limitations in UI/API) as the intentional MVP/open-source standard. Do not require an Electricity Maps token, and make no Electricity Maps live-CO2 or 24-month Electricity Maps history claim.
- Consequences: `BKL-002` is closed under `CHG-119`. On the 168-hour horizon, the outlook is always a forecast (expected mix x factors) rather than measured future CO2 intensity, and weather/residual-load uncertainty dominates (Pi `post_1220` live metrics: CO2 proxy MAE already down `-70.4%` to `38.4 g/kWh`, while wind MAE is `2,571 MW`, solar `835 MW`, residual load `1,949 MW`). Requiring an Electricity Maps token would force every self-hoster/open-source user to obtain their own account/token under restrictive free-tier ML/ETL/external-use/24-month-history rights. The live-CO2-history wording in `REQ-002`/`REQ-003` is intentionally superseded/scoped for this MVP by `DEC-017` (`requirements.md` is not silently edited). Optional future improvements (e.g., SMARD as a token-free market-data fallback against Energy-Charts outages, or optional user-supplied CO2 tokens) remain outside MVP and are not created as new BKL items here. `RISK-002` remains open for upstream availability and proxy/factor uncertainty.

## [DEC-014] 2026-11-01 - Explore forecast quality through lightweight measurement
<!-- DEC-014 | accepted | links: REQ-004, REQ-006, REQ-007, OQ-004, RISK-003 -->
- Status: accepted (owner decision M-006, 2026-11-01)
- Context: REQ-004, REQ-006 and REQ-007 need forecast evaluation and safe model replacement, but the candidate numerical thresholds and heavy activation controls are not supported by sufficient evidence for this experimental, low-effort project. OQ-004 therefore needs a proportionate resolution rather than an unjustified MVP quality promise.
- Options considered: A - hard absolute targets and release gates: strong control, but unsupported targets and high effort; B - predecessor-only relative gate: simple, but can preserve a weak model; C - reference-based gates and target/horizon controls: informative, but excessive as a binding MVP regime. The Owner's M-006 verdict supersedes these generic options with measurement-based exploration.
- Decision: use lightweight measurement to explore which forecast quality is feasible. Retain observed forecast-quality measurements as evidence, but set no hard MVP quality target and no heavy release gate.
- Consequences: former numerical thresholds, predecessor limits, reference-parity rules and weighting candidates are measurement candidates only, not binding acceptance or activation gates. Forecast errors and quality claims require later measurement; RISK-003 remains open. This resolves OQ-004 without weakening REQ-007's requirement to retain existing forecast behaviour when a newly trained model does not meet the applicable quality gate.

## [DEC-015] 2026-11-01 - Use Open-Meteo and Energy-Charts with bounded carbon-source verification
<!-- DEC-015 | accepted | links: REQ-001, REQ-002, REQ-003, REQ-004, REQ-027, REQ-028, OQ-007, RISK-002 -->
- Status: accepted (owner decision M-007, 2026-11-01)
- Context: the product needs a concrete source direction for weather, market and grid data without treating transferred source claims as verified capabilities. The carbon source and physical import/export semantics also require explicit choices.
- Options considered: A - Open-Meteo plus Energy-Charts with a targeted carbon provider: best verified coverage with limited added dependencies; B - Bright Sky/DWD plus SMARD with a carbon provider: retained alternative with additional technical and legal questions; C - mixed sources: broader possible coverage but the most adapter, licence and fallback effort.
- Decision: option A. Use Open-Meteo and Energy-Charts, model the 168-hour wind/solar MW outlook internally, label derived values, and use Energy-Charts for prices. Derive signed imports/exports into separate labelled series using `cbpf` physical flow, not `cbet`. Perform bounded verification of the targeted carbon provider; no broader external forecast dependency is required.
- Consequences: OQ-007 is resolved as a source direction, not as proof of access, rights, availability, history, field coverage or performance. DEC-007's full source-available German generation mix and honest limitation recording remain binding. RISK-002 remains open; rejected providers and source limitations remain visible in the concept.

## [DEC-016] 2026-11-01 - Evaluate Electricity Maps for current and historical carbon data only
<!-- DEC-016 | accepted | links: REQ-002, REQ-003, REQ-004, REQ-029, REQ-030, OQ-007, RISK-002 -->
- Status: accepted (owner decision M-008, 2026-11-01)
- Context: Energy-Charts v2 has no verified CO2-intensity endpoint, so a targeted carbon provider is needed for current and historical observations. The product nevertheless needs a complete internal 168-hour CO2 forecast and must not imply that commercial access or rights already exist.
- Options considered: A - Electricity Maps current/history plus external forecast extended internally: mixes external and internal forecast horizons; B - Electricity Maps current/history only with the entire 168-hour forecast internal: clear data ownership and forecast boundary, with provider rights/history still to verify; C - defer and seek another source: delays the data contract.
- Decision: option B. Evaluate Electricity Maps for current and historical data only; produce the entire 168-hour CO2 forecast internally.
- Consequences: Electricity Maps access, API token, usage rights, historical depth and data availability are not yet granted or verified. Commercial use, ML/ETL, REQ-030 external access and required retention remain bounded verification items. GrünStromIndex is not established as an equivalent fallback, and RISK-002 remains open.

## [DEC-010] 2026-11-01 - Adopt Python/FastAPI with replaceable forecasting and solver libraries
<!-- DEC-010 | accepted | links: REQ-004, REQ-006, REQ-014, REQ-015, REQ-016, REQ-028, OQ-009 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: phase 02 needs a concrete backend basis, but the transferred source does not establish that its forecasting and solver libraries are suitable. Fixing the entire stack now would create premature lock-in, while leaving everything open would prevent concrete architecture and build planning.
- Options considered: A - adopt the complete source stack (Python 3.12+, FastAPI, LightGBM/scikit-learn/Pandas and SciPy/PuLP): maximum source continuity, but early binding to unverified ML and solver libraries; B - adopt Python/FastAPI and keep ML/solver libraries replaceable: a concrete backend basis at the cost of explicit interfaces and focused feasibility spikes; C - leave the complete stack open: maximum choice, but no reliable basis for architecture or build planning.
- Decision: option B. Adopt Python/FastAPI now; keep forecasting and solver libraries behind explicit interfaces pending focused spikes.
- Consequences: backend architecture can use the Python/FastAPI baseline immediately. Forecasting and solver library selections remain open until their focused spikes, and the explicit interfaces must allow those components to be replaced without rewriting the product. This decision does not approve the transferred source as working or select a specific forecasting or solver library.

## [DEC-011] 2026-11-01 - Start with SQLite behind a tested persistence abstraction
<!-- DEC-011 | accepted | links: DEC-009, REQ-002, REQ-003, REQ-006, REQ-009, REQ-020, REQ-023, OQ-010 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: forecasts, historical market data and configuration need persistence that supports local-first operation without preventing the later cloud profile. The initial database choice affects resource use, operation, migrations and the effort required to verify REQ-023 portability.
- Options considered: A - SQLite first with PostgreSQL/TimescaleDB later: low local operational effort, but mandatory dialect, migration and portability testing; B - PostgreSQL/TimescaleDB everywhere from the start: one production-like stack, but higher local resource and operational overhead; C - support both databases equally immediately: maximum flexibility, but the highest schema, migration and test effort.
- Decision: option A. Use SQLite first behind a tested persistence abstraction, with a later PostgreSQL/TimescaleDB profile; REQ-023 portability verification remains mandatory.
- Consequences: the local baseline uses SQLite, while the persistence boundary must support the later server database without a separate product implementation. Dialect, migration and local/cloud portability tests are required; an abstraction alone is not evidence of portability. This does not make both database profiles equally supported from the outset.

## [DEC-012] 2026-11-01 - Build the forecast UI with React, Vite, TypeScript and ECharts
<!-- DEC-012 | accepted | links: REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, OQ-011 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: REQ-019 requires interactive forecast exploration on desktop and smartphone. The transferred `App.tsx` offers limited source continuity but is not evidence of quality, operability or acceptance, so the web-interface stack needs an explicit choice.
- Options considered: A - React + Vite + TypeScript + Apache ECharts: strong charting support and source continuity, but the existing code still requires review and testing; B - Vue 3 + Vite + TypeScript + Apache ECharts: also suitable, but less source continuity and more rebuilding; C - a lean server-rendered UI: a smaller frontend toolchain, but greater effort and risk for interactive forecast exploration.
- Decision: option A. Use React + Vite + TypeScript + Apache ECharts; the transferred `App.tsx` remains unverified source material.
- Consequences: phase 02 and the frontend module specifications have a concrete implementation baseline. The transferred component receives no quality or reuse exemption and must pass the normal module and UI acceptance work, including desktop and smartphone checks. This decision does not declare the existing frontend operational.

## [DEC-013] 2026-11-01 - Use common container images for local and cloud profiles
<!-- DEC-013 | accepted | links: DEC-009, REQ-005, REQ-023, OQ-012 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: REQ-023 requires the same product to run locally and in a cloud environment without separate implementations. Packaging must limit environment drift while accommodating the owner's first local deployment target.
- Options considered: A - the same container images with Compose/local and cloud profiles: reproducible deployment and strong REQ-023 alignment, but early build and environment-test effort; B - local-first packaging with a cloud package later: lower initial effort, but retrofit and drift risk while REQ-023 remains binding; C - separate native local and cloud implementations: environment-specific optimisation, but high divergence and substantial conflict with REQ-023.
- Decision: option A. Provide one containerized product with Compose/local and cloud profiles using the same images and configuration-only differences. The first deployment target is the local Raspberry Pi at `raspberrypi.local`; REQ-023 remains binding architecture input.
- Consequences: local and cloud operation must use the same product images and differ only through configuration, with portability demonstrated through verification. Build and environment tests must include the Raspberry Pi target's constraints. Recording the first deployment target does not claim that any deployment, cloud operation or integrated build has occurred.

## [DEC-009] 2026-11-01 - Add the forecast view to the MVP and keep portability architecture-binding
<!-- DEC-009 | accepted | links: DEC-002, REQ-019, REQ-023, OQ-018, R1, R2 -->
- Amends: DEC-002
- Status: accepted (owner decision, 2026-11-01)
- Context: DEC-002 sequences the forecast/API MVP before vehicle and charging follow-up but leaves the graphical forecast view and full local/cloud portability boundary to OQ-018. The owner must choose whether REQ-019 and REQ-023 enter R1 without silently making MUST priority equal MVP membership.
- Options considered: A - API-only MVP: smallest first release, but no graphical forecast exploration and no portability commitment; B - add REQ-019 to R1 while leaving REQ-023 unscheduled: provides the graphical view with additional UI acceptance effort but no automatic MVP portability membership; C - add both REQ-019 and REQ-023 to R1: broadest MVP, but also requires full cross-environment validation in the first release.
- Decision: option B. REQ-019 joins the R1 MVP. REQ-023 remains outside automatic MVP membership and explicitly unscheduled, but full local/cloud portability is binding architecture input for Phases 02 and 04.
- Consequences: R1 contains 11 requirements, R2 contains 18, and REQ-023 is the only explicitly unscheduled requirement. Phase-02 design and Phase-04 architecture work must preserve the same-product local/cloud portability constraint even though REQ-023 has no release assignment. DEC-002's original forecast/API-first sequence remains unchanged; only its release-membership consequences are amended.

## [DEC-008] 2026-11-01 - Require controlled access to the forecast API
<!-- DEC-008 | accepted | links: REQ-023, REQ-025, REQ-026, REQ-030, OQ-017, OQ-019, RISK-004 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: the forecast API can be exposed to external consumers, so OQ-017 must decide the access policy before the concrete authentication and authorisation mechanism is designed.
- Options considered: A - controlled access: only owner-authorised consumers can retrieve forecasts, limiting anonymous abuse but requiring access administration; B - public unauthenticated access: simplest sharing but greater abuse, availability and operating-cost exposure; C - configurable controlled and public modes: supports both policies but adds configuration, implementation and per-mode acceptance scope.
- Decision: controlled access. External retrieval is limited to owner-authorised consumers; unauthenticated-public access is not required. A fixed set of API keys is only a possible mechanism, not an accepted implementation decision.
- Consequences: REQ-030 requires authorised-client success, unauthorised-client denial, denial when access is disabled, and protection of credentials and private vehicle movement/consumption data. New OQ-019 is open for Phase 02 to select the concrete mechanism, with fixed API keys and other controlled-authentication options as candidates. RISK-004 remains open and applicable before external exposure.

## [DEC-007] 2026-11-01 - Require the full source-available German generation mix
<!-- DEC-007 | accepted | links: REQ-002, REQ-003, OQ-007, OQ-016, RISK-002 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: historical and current electricity data must define their generation-carrier coverage without narrowing the owner's desired German mix to wind and solar or fabricating unavailable exchange flows.
- Options considered: A - full source-available carrier set: supports analysis of the complete available German generation mix but requires broader source verification and storage; B - wind and solar only: reduces acquisition effort but drops other carriers and limits mix analysis; C - owner-named reduced set: balances effort and coverage but excludes unlisted carriers.
- Decision: option A. Require the full source-available German generation mix, including imports/exports where possible and source-supported. Availability must be verified under OQ-007 and genuine source limitations documented; no availability or data may be fabricated.
- Consequences: REQ-002 and REQ-003 keep every required generation carrier mandatory. Imports/exports are included when the selected source supports them; an unavailable import/export series requires a documented, verified source limitation rather than substituted or invented values. Source selection and capability verification remain open under OQ-007 and RISK-002.

## [DEC-006] 2026-11-01 - Warn when a charging target is infeasible
<!-- DEC-006 | accepted | links: REQ-014, REQ-016, REQ-027, OQ-014 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: time, power or vehicle-availability limits can make the requested charge target physically unreachable by departure; the product response must be explicit without promising an impossible result.
- Options considered: A - warn and show the earliest achievable plan: exposes the shortfall and offers a recovery plan but adds unselected planning behaviour; B - offer immediate charging: maximises available charging time but can increase cost or CO₂ and still cannot guarantee the target; C - combine A and B: provides both recovery behaviours with additional UI scope. The owner instead selected only the common warning behaviour.
- Decision: display a warning when the target is infeasible. No additional earliest-plan or immediate-charging offer was selected, and no infeasible target may be represented as guaranteed or achieved.
- Consequences: REQ-014 and its linked deferral/fallback criteria require a visible warning for an infeasible case. Feasible schedules must still meet the target and all power, efficiency, plug-state and availability constraints; deferral and outages cannot silently relax them.

## [DEC-005] 2026-11-01 - Set product forecast resolution to 15 minutes
<!-- DEC-005 | accepted | links: REQ-004, REQ-014, REQ-019, REQ-028, OQ-003, OQ-007 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: OQ-003 must choose the product time resolution for forecasts and charging schedules. Hourly output cannot represent quarter-hour tariff or schedule changes, while a 15-minute product requires source capability and conversion rules to be verified.
- Options considered: A - hourly: simplest match to the source candidate but too coarse for quarter-hour changes; B - 15-minute product resolution: finer forecasts and schedules, with greater output and source-verification requirements; C - hourly first and 15 minutes later: defers the finer product behaviour and was not selected.
- Decision: the product forecast resolution is 15 minutes, not hourly-first. A seven-day horizon contains 672 quarter-hour intervals.
- Consequences: REQ-004, REQ-014, REQ-019 and REQ-028 use the 15-minute product grid. Phase-02 OQ-007 must verify external source resolution and conversion/interpolation needs; no external 15-minute data availability is claimed before that verification, and estimated or derived values must be identified.

## [DEC-004] 2026-11-01 - Provide distinct exchange and configurable end-customer prices
<!-- DEC-004 | accepted | links: REQ-004, REQ-017, REQ-020, OQ-002 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: forecast, savings and history views need an explicit electricity-price basis. Exchange prices alone do not represent the driver's tariff, while an end-customer price alone would hide the underlying market series.
- Options considered: A - exchange price only: simplest but not the driver's final tariff; B - dynamic end-customer tariff only: closer to actual cost but loses a distinct market view and needs tariff inputs; C - both views: keeps the bases transparent at the cost of additional configuration, data and UI handling.
- Decision: provide both the German exchange electricity price and the end-customer price, kept distinct. Price components and the electricity-price basis are configurable in a config file; the initial price is 0.34 EUR/kWh (34 ct/kWh).
- Consequences: REQ-004 produces both bases at the required resolution, with configurable components and basis; REQ-017 savings and REQ-020 history use the selected basis and label the two bases distinctly. No fixed tariff-component formula or configuration technology is selected by this decision.

## [DEC-003] 2026-11-01 - Limit current charging scope to recommendations
<!-- DEC-003 | accepted | links: REQ-021, REQ-027, OQ-001 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: the product can either recommend charging actions or actively start and stop charging. Active control would require a supported control path, permissions and failure handling that are not part of the current accepted scope.
- Options considered: A - recommendations only: lowest integration and safety burden, but no automated control; B - active control: greater automation but requires verified control and failure handling; C - phased: recommendations now and possible active control later, preserving future scope without committing it now.
- Decision: only recommend charging now. Active start/stop may be part of a future release, but it is not accepted current scope.
- Consequences: REQ-021 and REQ-027 require immediate-charging recommendations rather than active vehicle control. Any future active-control scope requires a separate owner decision and supporting requirements; this DEC does not schedule it.

## [DEC-002] 2026-11-01 - Sequence forecast/API MVP before vehicle and charging follow-up
<!-- DEC-002 | accepted | links: REQ-004, REQ-019, REQ-023, REQ-029, REQ-030, OQ-017, OQ-018, RISK-004, R1, R2 -->
- Status: accepted (owner decision, 2026-11-01)
- Context: the owner has added the separate electricity-cost/CO₂ forecast module and external/shareable API and has now chosen their delivery priority relative to vehicle integration and charging planning. The forecast UI and full local/cloud portability remain outside this sequence decision and are handled by OQ-018.
- Options considered: A - forecast/API MVP first, then vehicle/charging follow-up: delivers the owner's forecast/API priority with a smaller first release and defers vehicle integration and charging complexity; B - one combined release: avoids an intermediate release boundary but makes the first release substantially broader and delays forecast/API availability until vehicle/charging scope is also ready; C - vehicle/charging first, forecast/API later: prioritises integrated charging but delays the owner's requested forecast/API capability.
- Decision: option A. The owner decided: "die Kosten- und CO2-Vorachau inkl. API als MVP-release einplanen. Die Integration des Fahrzeugs mit Ladeplanung kann dann als Folge-Releas umgesetzt werden." R1 therefore contains the mandated REQ-004/REQ-029/REQ-030 core plus explicitly identified existing forecast-enabling dependencies for owner-gate review; R2 contains the vehicle-integration, learned-profile and charging follow-up scope. No vehicle/charging requirement is moved into the MVP.
- Consequences: release membership is explicit and MUST priority alone does not imply MVP membership. Under DEC-009/OQ-018=B, REQ-019 joins R1; REQ-023 stays explicitly unscheduled and is binding architecture input for Phases 02 and 04. OQ-017 is resolved as controlled access by DEC-008, with its concrete mechanism open under OQ-019; RISK-004 remains relevant to external exposure. This accepted scope-sequence decision does not itself implement a release or create a baseline tag.

## [DEC-001] 2026-10-31 - Adopt V-model lifecycle
<!-- DEC-001 | accepted | links: -->
- Status: accepted
- Context: need a rigorous, traceable development process
- Options considered: ad-hoc; agile-only; V-model with review gates
- Decision: V-model with review gates and full traceability
- Consequences: phase discipline; upfront specification effort
