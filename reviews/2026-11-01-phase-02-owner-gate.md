# Phase-02 Owner gate worksheet — smart-energy-forecast

- **Phase / scope:** Phase 02 solution concept, all ten substantive SC 3.x sections, the complete evaluated-options/rejected-alternatives record, all 30 requirement-coverage rows and the eight open OQs.
- **Status:** CLOSED — Owner gate **PASS** on 2026-11-01, with no conditions or actions. Closure is recorded in CHG-008; this is not evidence of implementation or deployment.
- **Independent formal review:** [2026-11-01-phase-02-concept-review.md](2026-11-01-phase-02-concept-review.md) — **PASS, 0 findings**.
- **Native model-route deviation:** the original plan called for external review. The review handoff records that Gemini prepayment credits were unavailable on 2026-11-01 and that the Owner authorized the native-independent fallback. The completed review is independent native formal review, **not external or model-diverse review**. The external failure was not independently reproduced in the review unit.

Only the Owner enters content/item verdicts, OQ choices, confirmations, the final four-criteria content assessments and the final gate verdict. The Facilitator has pre-filled formal evidence only. Source recommendations and proposals are not Owner choices.

## 1. Pre-filled FORMAL checklist

| Formal criterion | Formal result | Independent evidence |
|---|---|---|
| **Complete** | **PASS** | All 30 baselined requirements have substantive concept dispositions: **29/29 R1/R2 + binding, unscheduled REQ-023 = 30/30**. Ten SC sections, evaluated/rejected alternatives and all eight open OQs are present. Every open OQ is assigned to Phase 02 or Phase 02/R2. |
| **Unambiguous** | **PASS** | Accepted DEC-003/DEC-010..013 are distinguished from source recommendations and rejected alternatives. Recommendation-only current scope is explicit; active start/stop is rejected for current scope. Raspberry Pi `raspberrypi.local` is a target only. Provider/library/API mechanisms and source performance values remain open or unverified where required. |
| **Testable** | **PASS** | The concept retains measurable grids, values and verification boundaries, including 672 intervals, distinct price bases, 0.34 EUR/kWh default, 15-minute scheduling, performance candidates, module start/stop/restart and authorised/unauthorised/disabled API cases. Open thresholds and mechanisms carry OQ markers; later measurement is assigned and no pass is claimed. |
| **Owned + traceable** | **PASS** | **30 unique coverage rows and 42 valid SC references**. `TRACEABILITY.md` has 30 non-empty Solution cells and zero concept-to-matrix mismatches. Build reports `covered 30` and `uncovered: none`; the graph contains 42 `covers` edges. |

**Review boundary:** substantive coverage means concept treatment only. There is **no implementation, deployment, external-data capability, requirement-validation, performance or working-frontend claim**. Open OQs do not make the concept formally incomplete because each is visible, linked and assigned.

### Build, orphan, diff and parser evidence

The independent review records `python tools/build_index.py` exiting 0:

```text
graph: 85 nodes | 337 edges (affects 200, amends 1, closes 16, covers 42, decides 44, in_release 29, links 5) | excerpts 73
IF 0 (pinned 0) | no integration test: none
REQ 30 | DEC 13 | OQ 19 | RISK 4 | CHG 7 | BKL 0 | covered 30 | allocated 0
uncovered (status open): none
```

`python tools/query_graph.py orphans` exited 0 with one known orphan:

```text
orphans: 1 node(s) without any edge
  change (1): CHG-004
```

CHG-004 was independently assessed as a truthful isolated mapping-only change node; it is not a new finding and needs no artificial graph relation. `git --no-pager diff --check` exited 0 with no whitespace errors; its only output was LF-to-CRLF warnings for `CHANGELOG.md`, `DECISIONS.md` and `OPEN-QUESTIONS.md`. The review also records that `01-requirements/requirements.md` and `RELEASES.md` do not appear in the tracked diff.

```text
COVERAGE_ROWS=30 UNIQUE_REQ=30 SC_REFERENCES=42 MISSING=[] DEFERRAL_ROWS=[]
TRACEABILITY_REQ_ROWS=30 SOLUTION_NONEMPTY=30 TRACE_MISMATCH=[]
REGISTER_OPEN_OQS=['OQ-004', 'OQ-005', 'OQ-006', 'OQ-007', 'OQ-008', 'OQ-013', 'OQ-015', 'OQ-019']
CONCEPT_CARRIED_OQS=['OQ-004', 'OQ-005', 'OQ-006', 'OQ-007', 'OQ-008', 'OQ-013', 'OQ-015', 'OQ-019']
MATCH=True
CURRENT_ACTIVE_CONTROL_REJECTED=True RECOMMENDATION_ONLY=True DEPLOYMENT_TARGET_ONLY=True
DISPOSITION_ROWS=66 UNIQUE_SOURCE_KEYS=66 DUPLICATE_KEYS=[]
TRANSLATION_KEY_VALUE_CHECKS=21 MISSING=[]
```

The independent substance review reports **30/30 requirement dispositions PASS**, all 42 references inspected, and no nominal or circular coverage.

## 2. Complete evaluated-options and rejected-alternatives record

The following source section is inlined in full. Rejected active-control source material is also preserved in full in SC 3.1 and SC 3.4 below.

The detailed source alternatives and trade-offs are preserved in SC 3.2, SC 3.3, SC 3.4 and SC 3.8. The record below evaluates their current status; it does not create new decisions. No stale source DEC label is imported as a current project decision.

| Option area | Alternatives and trade-offs retained from the source | Evaluation and current disposition |
|---|---|---|
| Weather outlook | Open-Meteo is the source top recommendation for direct model/variable access; Bright Sky/DWD is the source backup/reference with open-data advantages. | Source selection and claimed capabilities remain unverified under OQ-007. The ingestion contract in SC 3.2 is binding input; no provider is selected here. |
| Market, grid and carbon data | Energy-Charts is the source top recommendation; SMARD offers official history and 15-minute/hourly data; ENTSO-E offers European primary data; GSI/Electricity Maps offer alternative carbon perspectives. Costs, registration and regional coverage differ as recorded in SC 3.2. | OQ-007 remains open. DEC-007 requires the full source-available German generation mix and documented import/export limitations; no source capability is assumed. |
| Vehicle access | Direct VW libraries avoid subscription cost and expose telemetry but carry unofficial-API/authentication risks; TRONITY provides a documented aggregator API and history at subscription cost; manual entry avoids live dependency but requires driver input. | OQ-008 remains open. The common `VehicleConnector` and manual fallback are retained as concept direction; active start/stop is not current scope under DEC-003. |
| Forecasting and optimization libraries | LightGBM/XGBoost are source candidates for resource-efficient tabular forecasting; TFT/N-BEATS are alternatives. SciPy/PuLP are source solver candidates. | DEC-010 accepts Python/FastAPI, not a specific forecasting or solver library. Libraries remain behind replaceable interfaces pending focused spikes; OQ-004 keeps quality-gate details open. |
| Persistence | The source names TimescaleDB/PostgreSQL, InfluxDB and SQLite. Server time-series databases offer scaling/features; SQLite minimizes local operating effort but requires dialect, migration and portability verification. | DEC-011 accepts SQLite first behind a tested persistence abstraction, with a later PostgreSQL/TimescaleDB profile. The preserved alternatives are not equally supported from the outset. |
| Web interface | The source proposes a responsive PWA and names React/Next.js or Vue 3 with TailwindCSS/ECharts. | DEC-012 accepts React + Vite + TypeScript + Apache ECharts. Other source stack combinations are not current commitments; OQ-013 leaves reference clients open. |
| Local/cloud packaging | The source proposes one modular containerized product for local or cloud operation rather than separate implementations. | DEC-013 accepts common images with Compose/local and cloud profiles and configuration-only differences. Raspberry Pi `raspberrypi.local` is the first target only; no deployment is claimed. REQ-023 remains binding. |
| Charging scope | The source describes recommendations and also mentions optional active charging and direct start/stop capability. Active control increases automation but needs verified permissions and failure handling. | DEC-003/M-005 accepts recommendation-only current scope and rejects active start/stop for that scope. The source alternative and its trade-offs remain visible solely for possible future change-controlled work. |
| Charging weighting and deferral | The source defines cost, CO2 and balanced presets and illustrates deferral to a later window with a safety minimum. | OQ-015 keeps three-preset versus continuous weighting open; OQ-006 keeps the safety minimum open. The current concept does not choose either. |
| Forecast API access | The baseline requires controlled external access; a fixed API-key set is only one possible mechanism. | DEC-008 supplies the controlled-access policy; OQ-019 keeps the concrete mechanism open. SC 3.9 defines the boundary without selecting that mechanism. |

### Owner review of the ten evaluated-decision groups

For each group, enter `OK` | `CHANGE` | `REMOVE` | `QUESTION`. All Owner fields are intentionally empty.

#### Evaluated-decision group — Weather outlook

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Market, grid and carbon data

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Vehicle access

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Forecasting and optimization libraries

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Persistence

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Web interface

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Local/cloud packaging

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Charging scope

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Charging weighting and deferral

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 

#### Evaluated-decision group — Forecast API access

Formal note: Independent formal review PASS; alternatives and trade-offs are retained and the record creates no new decision.

Owner verdict: OK

Owner comment: 


## 3. Full solution concept — all ten SC sections

Each SC section below is inlined in full from `solution-concept.md`. Enter `OK` | `CHANGE` | `REMOVE` | `QUESTION` for every section.

### 3.1 System architecture, module boundaries and portable deployment

The chosen concept is one containerized product with a modular architecture for Compose/local and cloud profiles. Under DEC-013, both profiles use the same container images and differ only by configuration. The local Raspberry Pi at `raspberrypi.local` is the first deployment target, not a completed deployment. This is the concrete architecture treatment of binding, unscheduled REQ-023; portability still requires later verification on the selected environments.

The forecasting engine, charging optimizer, vehicle connector and user interface are separate module boundaries. The forecast module has the independently exercisable operating and data boundary specified in SC 3.9. Vehicle and wallbox additions use documented extension points without replacing forecasting or optimization logic (SC 3.10). Python/FastAPI is the accepted backend baseline under DEC-010; forecasting and solver libraries sit behind explicit interfaces pending focused spikes, so no specific library is selected now.

**Source document:** Software and Architecture Concept: Smart EV Charging & Energy Forecaster  
**Date:** 25\. October 2026  
**Project:** Self-learning forecasting and charging optimization system (electricity price, CO₂ & VW ID.3)

The system is designed as a **modular, containerized microservice/module architecture**. This allows it to run without code changes either locally (e.g. on a Raspberry Pi, home server or NAS via Docker Compose) or in a cloud environment (e.g. AWS, Google Cloud, Hetzner).

\+-----------------------------------------------------------------------------------+

\|                              EXTERNAL DATA SOURCES                                 \|

\|  \[Open-Meteo / DWD\]      \[SMARD / Energy-Charts / ENTSO-E\]     \[VW API / TRONITY\] \|

\|  (7-day weather: PV/wind) (load, generation, price, CO2)      (VW ID.3 telemetry) \|

\+-----------+-----------------------------+-------------------------------+---------+

            \|                             \|                               \|

            v                             v                               v

\+-----------------------------------------------------------------------------------+

\|                        1\. DATA INGESTION & ETL LAYER                              \|

\|  \- Asynchronous schedulers (APScheduler / Celery)                                 \|

\|  \- Data normalization (UTC time zones, 15-min / 1h grid, imputation)             \|

\+-----------------------------------------+-----------------------------------------+

                                          \|

                                          v

\+-----------------------------------------------------------------------------------+

\|                        2\. PERSISTENCE LAYER (DATABASE)                            \|

\|  \- TimescaleDB (PostgreSQL) or InfluxDB for time series (history & forecasts)    \|

\|  \- Model Registry (MLflow / local storage for trained ML models)                 \|

\+-------------------+-------------------------------------------+-------------------+

                    \|                                           \|

                    v                                           v

\+---------------------------------------+   \+---------------------------------------+

\|  3\. SELF-LEARNING FORECASTING ENGINE  \|   \|  4\. EV PROFILER & SMART OPTIMIZER     \|

\|  \- Feature Engineering (calendar,     \|   \|  \- Driving/consumption analysis (ID.3) \|

\|    residual load estimation, lags)    \|   \|  \- LP/MILP optimizer (cost vs. CO2)  \|

\|  \- ML models: LightGBM / XGBoost      \|   \|  \- Generation of concrete charging windows \|

\|  \- Auto-retraining & drift detection  \|   \|  \- Optional: active charging control \|

\+-------------------+-------------------+   \+-------------------+-------------------+

                    \|                                           \|

                    \+---------------------+---------------------+

                                          \|

                                          v

\+-----------------------------------------------------------------------------------+

\|                        5\. BACKEND API & WEB-APP (FRONTEND)                        \|

\|  \- Backend: Python FastAPI (REST \+ WebSockets)                                    \|

\|  \- Frontend: Responsive Web-App / PWA (React / Vue.js \+ ECharts)                  \|

\|  \- Views: 7-day forecast, charging recommendation, ID.3 status, historical analysis \|

\+-----------------------------------------------------------------------------------+

**Rejected source proposal for current scope (DEC-003/M-005):** The preserved source diagram and vehicle option include active charging control. That alternative remains visible with its automation benefit and permission/failure-handling costs, but is excluded from the chosen concept. Any future active-control scope requires explicit Owner change control and supporting requirements (historical OQ-001 context).

All current schedules, overrides and outage fallbacks produce recommendations only; they do not actively start or stop a vehicle or wallbox.

Formal note: PASS; portable module boundaries and binding REQ-023/REQ-029 treatment are present. Raspberry Pi is target-only and active control is rejected for current scope.

Owner verdict: OK

Owner comment: 

### 3.2 Data sources, ingestion and history

The ingestion contract separates provider choice from required product data. Weather ingestion supplies the owner-defined German reference locations with radiation, wind, temperature and cloud-cover inputs for a 168-hour outlook. Market/grid ingestion builds at least the required 24-month hourly history and then maintains current load, the full source-available German generation carrier set, imports/exports only where source-supported with limitations documented, exchange prices and CO2 intensity. UTC timestamps, source units, exact-source-copy labels and explicitly derived 15-minute values are retained. The proposed 3-6-hour weather, hourly market and 13:15 day-ahead schedules come from the source; cached-data outage handling is specified in SC 3.10.

<UNRESOLVED: Provider selection, external 15-minute capability, conversion rules, generation/import/export availability, usage terms and claimed source fields remain unverified under OQ-007; no source is selected or declared capable here.>

The following freely available data sources are suitable for a reliable 7-day forecast in Germany/Europe:

#### Weather data (influence on solar and wind power generation)

1. **Open-Meteo API (`api.open-meteo.com`) – *TOP RECOMMENDATION***  
   * **Cost:** Free for non-commercial use (open source, no API key required).  
   * **Horizon:** Up to 7–16 days at hourly resolution.  
   * **Special feature:** Provides direct access to the high-precision **DWD ICON-D2 / ICON-EU** models. It supplies exactly the variables that are critical for energy forecasts: `shortwave_radiation`, `direct_normal_irradiance`, `global_tilted_irradiance` (for photovoltaics), as well as `wind_speed_100m` / `wind_speed_120m` (the exact hub height of modern wind turbines) and `temperature_2m` (relevant for heating load and electric-vehicle battery consumption).  
2. **Bright Sky API (`api.brightsky.dev`) / German Weather Service (DWD Open Data)**  
   * **Cost:** 100 % free & open data.  
   * **Advantage:** Very clean JSON REST API as a wrapper around the official DWD MOSMIX forecasts (10-day horizon). Excellent as a backup or reference for German locations.

#### Electricity market, grid load and CO₂ data

1. **Energy-Charts API (Fraunhofer ISE – `api.energy-charts.info`) – *TOP RECOMMENDATION***  
   * **Cost:** Free for research and private use, openly accessible without registration.  
   * **Data:** Provides historical and current data on net electricity generation by energy carrier (`/public_power`), day-ahead exchange electricity prices (`/price`), grid load, and the calculated **share of renewable energy and CO₂ intensity** (`/ren_share_forecast`, `/co2_intensity`).  
2. **SMARD API (Bundesnetzagentur – `smard.de`)**  
   * **Cost:** Free (Open Data licence CC BY 4.0).  
   * **Data:** Official German market data for realized generation, forecast generation (wind onshore/offshore, PV), total grid load (history & forecast) and wholesale prices at 15-minute and hourly resolution. Ideal for initially training the machine-learning model over several past years.  
3. **ENTSO-E Transparency Platform (`transparency.entsoe.eu`)**  
   * **Cost:** Free after registration (API token by email/account).  
   * **Data:** The European primary source for load forecasts (Day-Ahead & Week-Ahead Total Load Forecast), generation forecasts and market prices.  
4. **GrünStromIndex (GSI – `corrently.io`) & Electricity Maps API**  
   * **Cost:** GSI can be queried free of charge for German postal codes; Electricity Maps offers a "Free Tier" API for non-commercial purposes.  
   * **Data:** Regional CO₂ intensity taking grid congestion (GSI) or European electricity imports/exports into account.

* **Initial backfill:** On the first system start, a script loads historical data for the last 24–36 months from **SMARD** and **Energy-Charts** (load, wind/PV feed-in, exchange electricity price, CO₂ intensity), as well as historical weather data from **Open-Meteo**. This gives the algorithm a solid foundation immediately, without first having to collect its own data for months.  
* **Ongoing operation (cron jobs):**  
  * *Weather update (every 3–6 hours):* Retrieves the 7-day forecast for representative coordinates in Germany (e.g. northern Germany/coast for the wind focus, southern/central Germany for the PV focus, and the local place of residence).  
  * *Market & grid data (hourly \+ daily at 13:15):* Retrieves the current realized load, CO₂ intensity and official EPEX SPOT day-ahead prices for the following day.  
  * *Vehicle polling (dynamic):* Queries the VW ID.3 via `CarConnectivity` or `TRONITY` every 15 minutes (or every 5 minutes during active charging; throttled in sleep mode to protect the 12V battery).

Formal note: PASS; ingestion/history substance is present. Provider capabilities and selection remain unverified under OQ-007.

Owner verdict: OK

Owner comment: 

### 3.3 Seven-day forecasting and continuous learning

The forecast product uses the accepted 15-minute grid from DEC-005: 672 consecutive intervals for the seven-day horizon. It keeps German exchange price, configurable end-customer price and CO2 intensity distinct under DEC-004, with an initial end-customer default of 0.34 EUR/kWh. Published day-ahead values are preserved exactly at source resolution; derived intervals and predicted values are identified. Wind and solar outlooks use the same complete grid and retain source-copy/derived-value labels. The complete forecast run is proposed to finish in less than 10 seconds on the REQ-005 reference environment, subject to later measurement rather than a performance claim.

The learning loop retains separate price, grid-demand and CO2 error metrics at 24/48/72/168-hour horizons and retrains with greater weight on the latest 90 days. A candidate model replaces the active model only after the OQ-004-selected validation gate; otherwise the existing behaviour remains available. The source's better-or-equal statement below is preserved as a candidate, not a resolution of OQ-004.

<UNRESOLVED: Absolute forecast-quality targets, target-specific versus aggregated gate controls and validation weighting remain open under OQ-004.>

Because the electricity price and CO₂ intensity in the German electricity grid depend strongly on **residual load** (*total grid load minus generation from wind and photovoltaics*), the system uses a **two-stage hybrid machine-learning pipeline**:

#### Stage A: Forecasting grid load & renewable generation (day 1 to day 7\)

1. **Load forecast (\$L\_{pred}\$):**  
   * *Features:* Historical load from the previous week (Lag-168h), previous day (Lag-24h), weekday, hour of the day (cyclically encoded using sine/cosine), nationwide holidays/bridge days (`python-holidays`), outdoor temperature (heating/cooling load).  
   * *Own load (optional):* If a local smart meter (or home battery/wallbox) is available, the individual household load is also forecast separately.  
2. **Renewable feed-in forecast (\$EE\_{pred} \= Wind\_{pred} \+ PV\_{pred}\$):**  
   * *Features:* Wind speed at 100m altitude (non-linear, because wind power \$\\propto v^3\$ up to rated power), global radiation (GTI/GHI), sun position/season and currently installed rated capacity in Germany (trend factor).  
3. **Calculation of forecast residual load (\$R\_{pred}\$):** \$\$R\_{pred}(t) \= L\_{pred}(t) \- (Wind\_{pred}(t) \+ PV\_{pred}(t))\$\$

#### Stage B: Forecasting electricity price (\$\\text{€/MWh}\$) and CO₂ intensity (\$\\text{g/kWh}\$)

* **Model architecture:** Gradient Boosted Decision Trees (**LightGBM** or **XGBoost**) or, alternatively, a lightweight **Temporal Fusion Transformer (TFT)** / **N-BEATS** network. LightGBM offers the major advantage of being extremely resource-efficient (it runs easily on a Raspberry Pi) and achieving excellent accuracy on tabular time-series data with external weather regressors.  
* **How the price forecast works:**  
  * For the next **12–36 hours** (as soon as available), the actual EPEX day-ahead prices are adopted as exact values.  
  * For **day 2 to day 7**, the LightGBM model predicts the wholesale price based on forecast residual load \$R\_{pred}(t)\$, the current price level over the last 7 days (which implicitly captures current gas and CO₂ certificate prices), and ramp effects (morning and evening peaks).  
  * *End-customer price conversion:* Configurable grid charges, taxes, levies and (if used) time-variable grid charges under § 14a EnWG are added to the exchange price.  
* **How the CO₂ forecast works:**  
  * High residual load means high use of fossil gas and coal-fired power plants (\$\\rightarrow\$ high CO₂ emissions of 500–750 g/kWh). Low or negative residual load means a wind/solar surplus (\$\\rightarrow\$ low CO₂ emissions of 50–150 g/kWh).

#### The “self-learning” mechanism (Continuous Learning Loop)

1. **Daily evaluation (backtesting):** Every night at 01:00, the system compares the forecasts produced over the past few days with the actual observed values for load, electricity price and CO₂ intensity.  
2. **Error weighting & retraining:** The model calculates the *Mean Absolute Error (MAE)* for each forecast horizon (24h, 48h, ..., 168h). The model is then retrained with the new data points incrementally or using a *sliding-window approach* (e.g. greater weight on the last 90 days to adapt automatically to seasonal transitions and changed market prices such as gas-price fluctuations).  
3. **Model release:** Only if the newly trained model delivers better or equivalent metrics on a validation split than the active model is it put into production.

Formal note: PASS; the 672-interval forecast and learning boundaries are retained. OQ-004 remains open and performance values are candidates for later measurement.

Owner verdict: OK

Owner comment: 

### 3.4 Vehicle connection, telemetry and manual fallback

The `VehicleConnector` boundary keeps direct-VW and aggregator options replaceable and provides the extension seam for additional vehicles in SC 3.10. For whichever option OQ-008 later selects, the concept imports state of charge, remaining range, plug state and charging power, plus source-exposed trips and charging history with their original timestamps, values and units. Missing required fields or history categories trigger source/scope review rather than silent substitution.

Polling follows the source state-dependent proposal: 5 minutes while charging, 15 minutes while connected/online and 60-120 minutes while asleep, with no active wake-up in the asleep case. With vehicle access disabled, the driver enters current state of charge, target state of charge and departure time; scheduling uses exactly those values and makes no vehicle request. Credential and local-data protections are specified in SC 3.10.

<UNRESOLVED: The primary VW ID.3 access option and its verified fields/history capabilities remain open under OQ-008.>

Two primary paths are available for connecting the VW ID.3, which should be encapsulated in the system through a common interface (`VehicleConnector`):

1. **Option A: Direct use of the VW interface (`CarConnectivity` / `WeConnect-python`)**  
   * **How it works:** Open-source Python libraries (by Till Steinbach) that emulate the official *Volkswagen WeConnect ID*\ app communication.  
   * **Advantages:** Completely free; provides real-time data on SoC, remaining range, charging power, target SoC and climate control, and also permits active control commands (starting/stopping charging).  
   * **Risks/obstacles:** Because this is not an official VW public API documented for end customers, VW occasionally changes authentication flows (OAuth2/Captcha) or restricts third-party queries (polls should be limited to no more than once every 10–15 minutes to avoid account bans or waking the 12V battery). In addition, since 2025/2026 VW has offered GDPR/Data Act-compliant data exports via the *VW Data Hub (EU Data Act Portal)*, but these are often too slow for real-time control.  
2. **Option B: TRONITY API (`api.tronity.tech` / `carconnectivity-connector-tronity`)**  
   * **How it works:** Commercial vehicle-data aggregator with an official REST API and webhook support.  
   * **Advantages:** Very stable, documented API (OAuth2 Client ID & Secret). It removes the complex maintenance of VW login mechanisms from the system itself. It already records trip logs and charging history in a structured form.  
   * **Disadvantages:** Requires a paid TRONITY subscription (unless one already exists) and requires the primary user to be signed in on the ID.3 with the privacy settings ("send location data") active.

**Recommendation for the concept:** Implement an abstracted vehicle interface that supports both the free `CarConnectivity (VW)`\ driver and the `TRONITY`\ REST connector, plus a manual fallback in the web app.

The source recommendation above remains an option under OQ-008. Its active start/stop capability is a rejected source proposal for current scope under DEC-003/M-005, as recorded in SC 3.1; it may only return through future change-controlled work.

Formal note: PASS; telemetry, history, polling and manual fallback are covered. OQ-008 remains open and recommendation-only scope is explicit.

Owner verdict: OK

Owner comment: 

### 3.5 Mobility and consumption profiles

With at least 14 days of history, the concept derives likely departure times, home parking periods and daily state-of-charge needs for each weekday. With insufficient history it uses the configurable default selected under OQ-005. Temperature-dependent consumption is learned from recorded trips; the source's numerical points remain illustrative and unverified, not acceptance evidence.

<UNRESOLVED: Mobility/consumption profile quality, insufficient-history defaults, data sets and acceptance tolerances remain open under OQ-005.>

From the trips recorded via the VW API or TRONITY, the system learns:

* **Specific consumption as a function of weather:** In winter at \$0,^\\circ\\text{C}\$, an electric car such as the ID.3 requires significantly more energy due to interior and battery heating (e.g. \$21\\text{ kWh/100 km}\$) than in summer at \$22,^\\circ\\text{C}\$ (e.g. \$15\\text{ kWh/100 km}\$). Linear/polynomial regression learns the personal consumption curve \$V(T\_{außen})\$.  
* **Weekday mobility patterns:** The system uses statistical methods (kernel density estimation / histograms for each weekday) to identify when the vehicle is typically driven in the morning and how much SoC is consumed on a Tuesday compared with a Saturday.

<!-- U02.2 50% migration checkpoint: 15/29 R1/R2 requirements have coverage dispositions (REQ-001..015); current UNRESOLVED marker count: 5. -->
<!-- U02.4 50% translation checkpoint: 5/10 SC sections translated; current UNRESOLVED marker count: 8. -->

Formal note: PASS; weekday and temperature-profile substance is retained. Source points are illustrative and OQ-005 acceptance remains open.

Owner verdict: OK

Owner comment: 

### 3.6 Charging schedules, optimization and overrides

The optimizer produces a recommendation on a 15-minute schedule grid, using 672 intervals for a seven-day horizon. It accounts for current/target state of charge, departure, battery capacity, 0.90 charging-efficiency candidate, charger/vehicle power limits, charging losses and vehicle availability/plug state. A feasible schedule reaches the target before departure; an infeasible request displays a warning and never claims that the target is guaranteed or achieved (DEC-006).

The driver can change departure and target separately or together and receives a revised schedule from the latest inputs. The immediate override replaces the optimized recommendation with an immediate-charging recommendation, without active vehicle control under DEC-003. Both revised responses use the less-than-2-second source candidate for later measurement. If external services fail, the safe fallback in SC 3.10 applies without violating these constraints.

<UNRESOLVED: The numerical safety minimum used before deferring non-essential charging remains open under OQ-006; it does not authorize relaxing the requested departure target.>

<UNRESOLVED: Whether charging weighting exposes only the three source presets or continuous intermediate values, including normalization, remains open under OQ-015.>

As soon as the ID.3 is connected (or in advance for the entire coming week as a recommendation), the system solves a **linear optimization problem** (using `SciPy` or `PuLP`):

* **Given parameters:**  
    
  * Current state of charge \$SoC\_{ist}\$ (e.g. \$25,%\$) and usable battery capacity \$C\_{bat}\$ (on the ID.3, depending on the model, \$58\\text{ kWh}\$ or \$77\\text{ kWh}\$).  
  * Desired target state of charge \$SoC\_{ziel}\$ (default: \$80,%\$ to protect the battery) by departure time \$t\_{abfahrt}\$.  
  * Required energy including charging losses (\$\\eta \\approx 0{,}90\$): \$\$E\_{bedarf} \= \\frac{(SoC\_{ziel} \- SoC\_{ist}) \\cdot C\_{bat}}{\\eta}\$\$  
  * Maximum wallbox charging power \$P\_{max}\$ (e.g. \$11\\text{ kW}\$).


* **Objective function (minimization over all time intervals \$t\$ until departure):** \$\$\\min \\sum\_{t=t\_{start}}^{t\_{abfahrt}} P\_{lade}(t) \\cdot \\Delta t \\cdot \\Big( \\alpha \\cdot \\hat{K}*{norm}(t) \+ (1 \- \\alpha) \\cdot \\hat{C}*{norm}(t) \\Big)\$\$  
    
  * \$\\hat{K}\_{norm}(t)\$: Normalized forecast electricity price at time \$t\$  
  * \$\\hat{C}\_{norm}(t)\$: Normalized forecast CO₂ intensity at time \$t\$  
  * \$\\alpha \\in \[0, 1\]\$: User setting:  
    * \$\\alpha \= 1{,}0 \\rightarrow\$ **100 % cost-optimized**  
    * \$\\alpha \= 0{,}0 \\rightarrow\$ **100 % CO₂-optimized**  
    * \$\\alpha \= 0{,}5 \\rightarrow\$ **Eco-Smart Balance**


* **Week-horizon recommendation (Smart Deferral):** If the user drives only a little during the week (e.g. \$15,%\$ SoC per day) and the 7-day forecast shows that a severe storm depression will bring extremely cheap and green electricity in 3 days, the system recommends: *"Today, charge only to the safety minimum (e.g. 40 %) – shift the main charge to 80 % on Thursday between 01:00 and 05:00 (saving: \~4,80 € / 6,2 kg CO₂)."*

Formal note: PASS; feasible recommendation-only scheduling and overrides are covered. OQ-006 and OQ-015 remain open; source numeric examples are not verified results.

Owner verdict: OK

Owner comment: 

### 3.7 Web interface, comparison and history

The accepted UI baseline is React + Vite + TypeScript + Apache ECharts under DEC-012; the transferred `App.tsx` remains unverified source material, and the source PWA/views remain concept input, not evidence of a working frontend. The dashboard combines current vehicle values with the next recommendation and cost/CO2/immediate modes. The schedule comparison shows start/end, expected cost, expected emissions and savings against an immediate-charging baseline for the same delivered energy and configured price basis. Departure and target controls invoke the revised recommendation described in SC 3.6.

The forecast view exposes the complete 15-minute price, CO2, wind and solar series and recommended windows, including exact values for a selected interval. History provides week/month/year selections, distinct exchange/end-customer prices, CO2, charging sessions, savings and forecast-versus-observed comparisons. All displayed totals and differences derive from the same persisted fixture/configuration rather than independent display calculations.

<UNRESOLVED: Desktop and smartphone acceptance reference clients remain open under OQ-013; readability, operability and no-overlap/no-horizontal-page-scroll checks are not yet assigned to specific clients.>

The user interface is implemented as a **Progressive Web App (PWA)**. This makes it usable in a PC browser and allows it to be installed on a smartphone (iOS & Android) home screen like a native app.

#### View 1: Live dashboard & charging recommendation

* **Vehicle card (VW ID.3):** Current SoC (%), remaining range (km), status (*Connected / Charging / Disconnected*), next detected or configured departure.  
* **Mode selector:** Button toggle between **“Cost-Optimized (€)”**, **“CO₂-Optimized (🌱)”** and **“Charge Now (Boost)”**.  
* **Current charging recommendation:** Clear text and graphics box: *"Recommended charging window: Tomorrow 02:00 – 05:30 (Ø 18,4 ct/kWh \| 140 g CO₂/kWh)"*.

#### View 2: 7-day energy forecast

* **Interactive multi-axis chart:**  
  * Curve 1: Forecast electricity price (ct/kWh), including an uncertainty band (confidence interval for days 3–7).  
  * Curve 2: Forecast CO₂ emissions (g/kWh) with a colour-coded traffic-light background (green/yellow/red).  
  * Curve 3 (can be hidden): Weather drivers (expected wind and solar power generation).  
  * Highlighted green bars: The optimal charging windows for the coming week calculated by the algorithm.

#### View 3: Historical data & learning statistics

* **Charging log:** List and charts of all past charging sessions (kWh charged, average price, CO₂ footprint) compared with uncontrolled immediate charging (*"Your savings this month: 28,50 € and 42 kg CO₂"*).  
* **Historical market trend:** Review of actual electricity prices, grid load and weather data over freely selectable periods (week, month, year).  
* **AI accuracy monitor:** Comparison of *forecast vs. reality* (transparently shows how well the self-learning algorithm predicted the price and CO₂ value).

Formal note: PASS; dashboard, comparison, forecast and history views are covered. OQ-013 remains open and the transferred frontend is unverified.

Owner verdict: OK

Owner comment: 

### 3.8 Technology, persistence and source implementation sequence

DEC-010 accepts Python/FastAPI with forecasting and solver libraries behind explicit interfaces pending focused spikes. DEC-011 accepts SQLite first behind a tested persistence abstraction, with a later PostgreSQL/TimescaleDB profile and mandatory dialect, migration and local/cloud portability tests; REQ-023 portability verification remains mandatory. DEC-012 supplies the UI baseline and leaves the transferred `App.tsx` unverified; DEC-013 supplies common local/cloud images. These accepted decisions qualify the preserved source table below rather than adopting every named source technology.

The source roadmap is retained as historical implementation-sequence input, not as the current R1/R2 release plan. Actual R1/R2 membership and DEC-002 sequencing remain authoritative. The forecast-performance and revised-response candidates in SC 3.3, SC 3.6 and the baseline require later measurement on the selected reference environment; no timing is claimed as verified.

| Layer | Technology | Rationale |
| :---- | :---- | :---- |
| **Programming language** | **Python 3.12+** | Standard for data science and ML, with native libraries for VW (`CarConnectivity`) |
| **Backend framework** | **FastAPI** | Very fast, asynchronous processing, automatic OpenAPI/Swagger documentation |
| **Database** | **PostgreSQL \+ TimescaleDB** (or SQLite for a minimal setup) | Optimal for time-series data (weather, prices, charging curves) and relational configurations |
| **Machine Learning** | **LightGBM, Scikit-Learn, Pandas** | High forecast quality for time series with external weather features and low RAM/CPU requirements |
| **Optimizer** | **SciPy (`scipy.optimize`) / PuLP** | Mathematically exact calculation of the cheapest/greenest charging windows |
| **Frontend (App/Web)** | **React (Next.js) or Vue 3 \+ TailwindCSS \+ Apache ECharts** | Modern PWA, excellent interactive time-series graphs on desktop and smartphone |
| **Deployment** | **Docker & Docker Compose** | One-command installation (`docker compose up -d`) on both a local mini-PC/RasPi and in the cloud |

1. **Phase 1 (Data Foundation):** Set up the database and data fetchers for Open-Meteo, Energy-Charts/SMARD, and connect the VW ID.3 (test telemetry queries via WeConnect or TRONITY).  
2. **Phase 2 (ML forecast prototype):** Train the initial LightGBM model with 2 years of historical SMARD and weather data; implement the daily retraining pipeline.  
3. **Phase 3 (Smart Charging Optimizer):** Implement the optimization logic (cost vs. CO₂), taking the ID.3 consumption profile into account.  
4. **Phase 4 (Web app & history):** Build the frontend to display the 7-day curves, charging recommendations and historical analyses.

Formal note: PASS; accepted stack/persistence/deployment decisions qualify preserved source alternatives. Portability and timing require later evidence.

Owner verdict: OK

Owner comment: 

### 3.9 Independent forecast module and controlled external API

The price/CO2 forecasting capability is an independently operable software module, not merely a folder or naming convention. Its documented operating controls support start, stop and restart while the UI, charging optimizer and vehicle connector are not running. A documented input boundary accepts a known fixture; the output boundary returns the applicable complete exchange-price, end-customer-price and CO2 series with timestamps, horizon and units defined in SC 3.3. This separation allows the forecast module to run without the other three components and keeps it reusable in both deployment profiles.

A documented FastAPI boundary exposes those same forecast series to external consumers without exposing private vehicle movement/consumption payloads or credentials. Controlled access follows DEC-008: an authorised external client can retrieve the series, an unauthorised client is denied, and disabling external access denies retrieval. Success and denial responses contain no credentials or private vehicle payload. No unauthenticated-public mode is required. The API contract and access checks belong to later architecture/module specifications; this concept does not claim an implemented or deployed endpoint.

<UNRESOLVED: The concrete controlled-access mechanism remains open under OQ-019; fixed API keys are a candidate only and are not selected here.>

Formal note: PASS; independent module and controlled API boundaries are covered. OQ-019 remains open and no implemented or deployed endpoint is claimed.

Owner verdict: OK

Owner comment: 

### 3.10 Extensibility, credential/local-data protection and outages

**Vehicle and wallbox extension.** The documented `VehicleConnector` seam and a corresponding wallbox/charger extension point accept an additional representative source-supported device without changing forecasting or optimization logic. The concept does not preselect OCPP, evcc or another protocol. Existing vehicle/charging regression checks remain the later evidence that an extension did not replace existing functions.

**Credential protection.** Vehicle credentials and tokens are stored only in an encrypted-at-rest representation and are redacted from application logs during sign-in, normal polling and authentication failure. No encryption product or algorithm is selected in this concept. API success/denial responses follow the same no-credential rule in SC 3.9.

**Local data boundary.** In local operation, trip, location, movement and vehicle-consumption payloads are not transmitted to weather, market, cloud or other external services. Receiving the driver's own records from the selected vehicle service is inbound retrieval, not outbound disclosure. Forecast generation, dashboard, history and charging-plan journeys all use this boundary.

**External-service outage fallback.** Each weather, market or vehicle outage is handled independently. The product uses the last valid cached forecast or the proposed safe-default night-charging schedule, keeps an immediate-charging recommendation available under DEC-003 and never silently creates a schedule that violates SC 3.6 constraints. If the requested target is infeasible, it displays the warning rather than claiming achievement. Manual vehicle input in SC 3.4 remains available when live vehicle access is disabled or unavailable.

Formal note: PASS; extension, credential/local-data and outage boundaries are covered without selecting protocols/algorithms or claiming validation.

Owner verdict: OK

Owner comment: 


## 4. Eight open OQ decision blocks

For each OQ, the current register assignment is shown. Enter an option letter or `DEFER`; a DEFER choice requires a target phase/release. No option or deferral is selected here.

### OQ-004 — Forecast-quality acceptance

Question: Which forecast-quality targets, target-specific or aggregated validation gate and validation weighting are required?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-004, REQ-006, REQ-007

- **A - Absolute targets:** the owner sets MAE and RMSE pass lines for electricity price, grid demand and CO₂ intensity at each 24 h, 48 h, 72 h and 168 h horizon; strong quality gate, but no such thresholds exist in the source.
- **B - Relative gate only:** retain all 24 target-and-horizon metrics and apply the proposed 2% predecessor gate; simple, but can preserve a consistently weak model.
- **C - Reference comparison:** compare against an owner-approved reference forecast and set the required uplift before model implementation; meaningful, but requires a separate validation asset.
- **Controlling-gate option 1 - Target-specific:** aggregate horizons only by the selected weighting and apply the predecessor gate separately to electricity price, grid demand and CO₂ intensity; every target must pass, so no target can compensate for another.
- **Controlling-gate option 2 - Cross-target aggregate:** define one validation MAE using an owner-approved normalisation and weighting across all three targets; simpler activation control, but can hide a target-specific regression and must not be an undocumented average of unlike units.
- **Proposal:** B with controlling-gate option 1 for initial learning behaviour, then C before any quality claim or release acceptance.

Owner choice: M-006 — measurement-based exploration; no hard MVP quality target or heavy release gate

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: The later M-006 verdict supersedes the generic letter options; former numerical thresholds and gate weightings are non-binding measurement candidates.

### OQ-005 — Mobility and consumption profile acceptance

Question: How are mobility and consumption profile quality and defaults accepted?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-012, REQ-013

- **A - Synthetic source vectors:** set tolerances around the illustrative summer/winter points; repeatable, but those points are not verified ID.3 performance data.
- **B - Owner-history evaluation:** assess learned profiles against the driver’s own retained history; representative, but needs enough consented data and a holdout protocol.
- **C - Presence plus explicit defaults initially:** require complete profiles and owner-visible fallback defaults now, and defer numeric quality acceptance until B is feasible; avoids false precision.
- **Proposal:** C initially, followed by B; the owner must still supply or approve the default values.

Owner choice: C

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: C direction accepted, but concrete mobility/consumption defaults and their acceptance are deferred until after MVP; no defaults are supplied or invented.

### OQ-006 — Smart-deferral safety minimum

Question: What safety minimum applies when charging is deferred?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-016

- **A - Learned weekday need:** use the mobility profile; adaptive, but inherits profile uncertainty.
- **B - Driver-set reserve:** use an explicit reserve selected by the driver; transparent, but needs manual maintenance.
- **C - Disable deferral:** omit the optional week-ahead shifting behaviour; safest and simplest, but loses the source candidate’s saving opportunity.
- **Proposal:** B first, with A only after OQ-005 has a passing quality criterion.

Owner choice: B

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: Driver-set reserve; no numerical default is invented.

### OQ-007 — External data-source selection

Question: Which external weather, generation, market and carbon data sources should phase 02 design around?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-001, REQ-002, REQ-003, REQ-004, REQ-027, REQ-028, RISK-002

- **A - Open-Meteo plus Energy-Charts:** source-preferred candidates; potentially simple access, but fields, history, licences and limits are not yet verified.
- **B - Bright Sky or DWD plus SMARD:** source alternatives centred on German public data; potentially authoritative, but integration and required-field coverage need verification.
- **C - Mixed or additional sources:** consider ENTSO-E, GrünStromIndex or Electricity Maps where they fill verified gaps; broader coverage, but more dependencies and possible registration or cost constraints.
- **Proposal:** verify A and B against every REQ-001..004 and REQ-028 field before selecting; use C only for a demonstrated gap.

Owner choice: M-007/M-008 — Open-Meteo + Energy-Charts + targeted CO2 provider; Electricity Maps current/history only

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: Internal 168-hour wind/solar MW and CO2 forecasts; labelled derived values; Energy-Charts prices; `cbpf` physical flow. Energy-Charts v2 has no verified CO2-intensity endpoint. Electricity Maps access, rights and data are not claimed available; bounded provider verification remains.

### OQ-008 — Vehicle access

Question: Which VW ID.3 access option is primary?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-008, REQ-009, REQ-010, REQ-011, RISK-001

- **A - Direct CarConnectivity or WeConnect path:** no aggregator subscription in the source, but relies on unofficial access with authentication, availability and rate-limit risk.
- **B - TRONITY:** documented commercial option in the source, but subscription, account and privacy prerequisites apply.
- **C - Both behind a common boundary, plus manual input:** greatest flexibility and fallback coverage, but highest implementation and test effort.
- **Proposal:** A plus the manual fallback first, while retaining B as the response if direct access fails verification.

Owner choice: A with B fallback

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: Direct CarConnectivity/WeConnect first, TRONITY fallback, manual fallback retained.

### OQ-013 — UI reference clients

Question: Which desktop and smartphone clients are the UI acceptance reference?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022

- **A - Owner’s actual desktop and smartphone:** directly representative, but requires the owner to name devices and browsers.
- **B - Fixed device and browser matrix:** repeatable broader coverage, but adds test scope and requires owner-approved targets.
- **C - Owner devices plus a small fixed matrix:** combines relevance and repeatability at the highest test effort of these options.
- **Proposal:** A for the initial content scope, then B before broader release claims.

Owner choice: A

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: Browser-based PC on Windows and Linux, and Android smartphone. No device models, browser names or versions were supplied or invented.

### OQ-015 — Cost/carbon weighting scope

Question: Should charging weighting offer only the three source presets or continuous intermediate weighting?

Current resolve-by assignment: Phase 02 / R2

Affected IDs: REQ-015

- **A - Three presets:** retain cost-only, CO₂-only and the fixed balanced choice; matches primary FR-07 and keeps UI and acceptance scope small, but deliberately omits the detailed source's other intermediate weightings.
- **B - Continuous intermediate weighting:** retain the presets and support every α from 0 through 1; preserves the detailed source behaviour, but adds UI and test scope and requires an owner-approved normalisation of cost and CO₂ before they can be combined.
- **C - Phased:** accept the three presets first and add continuous weighting only after its normalisation and acceptance vectors are approved; reduces initial scope but leaves the detailed source behaviour for a later increment.
- **Proposal:** A for the primary-source scope unless the owner explicitly wants B or C; no intermediate-weighting claim is accepted before that choice and, for B or C, the normalisation decision.

Owner choice: A

Allowed choices: A | B | C | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: Three presets: cost-only, CO2-only and fixed balanced.

### OQ-019 — Controlled-access mechanism

Question: Which concrete mechanism should implement controlled access to the forecast API?

Current resolve-by assignment: Phase 02

Affected IDs: REQ-030, RISK-004

- **A - Fixed set of API keys:** one candidate for owner-authorised clients; relatively simple to administer, but key issuance, storage, rotation, revocation and per-client abuse controls require design.
- **B - Alternative controlled authentication and authorisation:** evaluate another mechanism that admits only owner-authorised clients; may provide stronger identity or lifecycle management, but can add operational and integration complexity.
- **Status:** OPEN for Phase 02. No mechanism is selected; the access policy itself is already resolved as controlled access under OQ-017/DEC-008.

Owner choice: A

Allowed choices: A | B | DEFER

Owner deferral target phase/release (required for DEFER): 

Owner comment: Fixed API keys for the selected remote and local-direct handling.


## 5. Complete requirements-coverage table — 30 rows

All 29 R1/R2 requirements have substantive concept dispositions below; none is deferred. REQ-023 is included separately as binding architecture input despite being explicitly unscheduled. A coverage reference records concept treatment only, not implementation, validation or release completion.

| REQ-### (or ranges) | SC 3.x |
|---|---|
| REQ-001 | SC 3.2 |
| REQ-002 | SC 3.2 |
| REQ-003 | SC 3.2 |
| REQ-004 | SC 3.3 |
| REQ-005 | SC 3.3, SC 3.8 |
| REQ-006 | SC 3.3 |
| REQ-007 | SC 3.3 |
| REQ-008 | SC 3.4, SC 3.7 |
| REQ-009 | SC 3.4 |
| REQ-010 | SC 3.4 |
| REQ-011 | SC 3.4, SC 3.10 |
| REQ-012 | SC 3.5 |
| REQ-013 | SC 3.5 |
| REQ-014 | SC 3.6 |
| REQ-015 | SC 3.6 |
| REQ-016 | SC 3.6 |
| REQ-017 | SC 3.7 |
| REQ-018 | SC 3.7 |
| REQ-019 | SC 3.7 |
| REQ-020 | SC 3.7 |
| REQ-021 | SC 3.6, SC 3.7 |
| REQ-022 | SC 3.6, SC 3.7 |
| REQ-023 | SC 3.1, SC 3.8 |
| REQ-024 | SC 3.4, SC 3.10 |
| REQ-025 | SC 3.10 |
| REQ-026 | SC 3.10 |
| REQ-027 | SC 3.2, SC 3.6, SC 3.10 |
| REQ-028 | SC 3.2, SC 3.3, SC 3.7 |
| REQ-029 | SC 3.1, SC 3.9 |
| REQ-030 | SC 3.9 |

Formal note: Independent substance review PASS for all 30 rows and all 42 references. These dispositions establish concept treatment, not implementation or requirement validation.

## 6. Separate Owner confirmations

Review each statement and enter the Owner confirmation. Every field is intentionally empty.

1. **Recommendation-only scope:** DEC-003/M-005 remains current; active start/stop is rejected for current scope and any future active-control work requires explicit Owner change control.

Owner confirmation — recommendation-only scope: confirmed

2. **Unchanged baselines:** the phase-01 `requirements.md` and `RELEASES.md` baselines and accepted DEC-003/DEC-010..013 remain unchanged by this concept review.

Owner confirmation — unchanged REQ/RELEASES baselines: confirmed

3. **Raspberry Pi target-only:** `raspberrypi.local` is the first deployment target, not evidence of a completed deployment.

Owner confirmation — Raspberry Pi target-only: confirmed

4. **Unverified candidates:** external source capabilities, source performance values and transferred frontend/code remain unverified; later measurement and validation are still required.

Owner confirmation — unverified source capabilities/performance candidates: confirmed

5. **Native review route:** the formal review used the Owner-authorized independent native fallback and was not external/model-diverse; the external failure was not independently reproduced.

Owner confirmation — native review-route deviation: confirmed

## 7. Final Owner content checklist and gate verdict

The Owner completes the four content assessments after reviewing all ten SC sections, all ten evaluated-decision groups, the complete coverage table and the eight OQ decision blocks. Formal PASS evidence does not replace these judgements.

- **Complete — Owner assessment:** PASS
- **Unambiguous — Owner assessment:** PASS
- **Testable — Owner assessment:** PASS
- **Owned + traceable — Owner assessment:** PASS

Owner gate verdict: PASS

Allowed gate verdicts: `PASS` | `PASS-WITH-ACTIONS` | `FAIL`

Owner conditions/actions: None.

The Owner decisions and PASS verdict are recorded in the closure registers under CHG-008. The phase-01 requirements and releases baselines remain unchanged; no tag, deployment or implementation claim is created.
