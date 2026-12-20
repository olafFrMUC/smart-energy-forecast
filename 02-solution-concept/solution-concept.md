# Solution Concept - Smart Energy Forecast

Status: Phase 02 Owner-gated PASS on 2026-11-01. Independent formal review passed with 0 findings; the mandatory Owner content gate passed with no conditions. This is not evidence of implementation, deployment, provider access or external-data capability.

## 1. Scope, decision baseline and migration record

This concept restructures the transferred source material against the baselined requirements. R1 contains 11 requirements, R2 contains 18 requirements, and REQ-023 is explicitly unscheduled but remains binding architecture input for Phases 02 and 04. Accepted DEC-003 and DEC-010..016 are current Owner decisions. Source recommendations, technology names, roadmap phases and active-charging capabilities are not current decisions merely because they appear in the preserved text.

All 19 OQs are resolved after the phase-02 Owner decisions. Follow-up verification and explicitly deferred post-MVP defaults do not reopen those register entries. Active start/stop source material is rejected for current scope under DEC-003/M-005 and is retained only as a future change-controlled possibility.

### 1.1 Format-forced adaptations

| Target | Source material | One-line adaptation reason |
|---|---|---|
| Sections 1 and 2 | Initial unresolved target-format marker and source recommendations | Replaced the target-format marker with the required evaluated-options record and separated accepted decisions from source proposals. |
| SC 3.1 | Source architecture section 1 and source document metadata | Renumbered and grouped architecture material into the required SC 3.x structure; source prose and diagram content are preserved. |
| SC 3.2 | Source data-source evaluation 4.1/4.2 and ingestion section 2.1 | Grouped source selection and ingestion into one substantive SC 3.x data-flow section without rewriting the source recommendations. |
| SC 3.3 | Source forecasting section 2.2 | Renumbered the forecasting and continuous-learning material into SC 3.x and added only baseline decision/open-question context. |
| SC 3.4 | Source vehicle-data evaluation 4.3 | Renumbered the vehicle connector options, marked their open selection and rejected active start/stop for current scope while preserving the source alternative. |
| SC 3.5 | Source vehicle profiling subsection 2.3.1 | Renumbered the profiling material and attached the existing open profile-acceptance question. |
| SC 3.6 | Source optimizer subsection 2.3.2 | Renumbered the optimizer material and attached baseline scheduling, recommendation-only and open weighting/safety constraints. |
| SC 3.7 | Source UI section 3 | Renumbered the three views and attached comparison, revision and open-client acceptance context. |
| SC 3.8 | Source technology stack 4 and roadmap 5 | Renumbered both as source proposals and distinguished them from accepted current stack/deployment decisions and releases. |
| SC 3.9 and SC 3.10 | No corresponding transferred source sections | Added baseline-derived concept substance for the independent forecast/API, extension, protection and outage requirements absent from the source. |
| Section 4 | No requirements-coverage table in the transferred source | Added the required parser-conformant two-column table with one disposition for every R1/R2 requirement plus explicit REQ-023. |

## 2. Evaluated options record

The detailed source alternatives and trade-offs are preserved in SC 3.2, SC 3.3, SC 3.4 and SC 3.8. The record below evaluates their current status; it does not create new decisions. No stale source DEC label is imported as a current project decision.

| Option area | Alternatives and trade-offs retained from the source | Evaluation and current disposition |
|---|---|---|
| Weather outlook | Open-Meteo is the source top recommendation for direct model/variable access; Bright Sky/DWD is the source backup/reference with open-data advantages. | DEC-015 selects Open-Meteo and internal 168-hour wind/solar MW modelling. Bright Sky/DWD remains a rejected current alternative; claimed capabilities still require bounded verification. |
| Market, grid and carbon data | Energy-Charts is the source top recommendation; SMARD offers official history and 15-minute/hourly data; ENTSO-E offers European primary data; GSI/Electricity Maps offer alternative carbon perspectives. Costs, registration and regional coverage differ as recorded in SC 3.2. | DEC-015 selects Energy-Charts prices and `cbpf` physical-flow semantics for derived imports/exports. DEC-016 limits Electricity Maps evaluation to current/history and keeps all 168-hour CO2 forecasting internal. Energy-Charts v2 has no verified CO2-intensity endpoint. Provider access, rights and capabilities are not assumed. |
| Vehicle access | Direct VW libraries avoid subscription cost and expose telemetry but carry unofficial-API/authentication risks; TRONITY provides a documented aggregator API and history at subscription cost; manual entry avoids live dependency but requires driver input. | OQ-008 selects direct CarConnectivity/WeConnect first, TRONITY fallback and retained manual input behind `VehicleConnector`. Verification risks remain; active start/stop is not current scope under DEC-003. |
| Forecasting and optimization libraries | LightGBM/XGBoost are source candidates for resource-efficient tabular forecasting; TFT/N-BEATS are alternatives. SciPy/PuLP are source solver candidates. | DEC-010 accepts Python/FastAPI, not a specific forecasting or solver library. Libraries remain behind replaceable interfaces pending focused spikes. DEC-014 resolves OQ-004 as lightweight measurement-based exploration with no hard MVP quality target or heavy release gate. |
| Persistence | The source names TimescaleDB/PostgreSQL, InfluxDB and SQLite. Server time-series databases offer scaling/features; SQLite minimizes local operating effort but requires dialect, migration and portability verification. | DEC-011 accepts SQLite first behind a tested persistence abstraction, with a later PostgreSQL/TimescaleDB profile. The preserved alternatives are not equally supported from the outset. |
| Web interface | The source proposes a responsive PWA and names React/Next.js or Vue 3 with TailwindCSS/ECharts. | DEC-012 accepts React + Vite + TypeScript + Apache ECharts. Other source stack combinations are not current commitments. OQ-013 sets browser-based PC on Windows and Linux plus Android smartphone as the acceptance reference, without invented models or browser versions. |
| Local/cloud packaging | The source proposes one modular containerized product for local or cloud operation rather than separate implementations. | DEC-013 accepts common images with Compose/local and cloud profiles and configuration-only differences. Raspberry Pi `raspberrypi.local` is the first target only; no deployment is claimed. REQ-023 remains binding. |
| Charging scope | The source describes recommendations and also mentions optional active charging and direct start/stop capability. Active control increases automation but needs verified permissions and failure handling. | DEC-003/M-005 accepts recommendation-only current scope and rejects active start/stop for that scope. The source alternative and its trade-offs remain visible solely for possible future change-controlled work. |
| Charging weighting and deferral | The source defines cost, CO2 and balanced presets and illustrates deferral to a later window with a safety minimum. | OQ-015 selects exactly three presets and rejects continuous intermediate weighting for current scope. OQ-006 selects a driver-set reserve; no numerical default is invented. |
| Forecast API access | The baseline requires controlled external access; a fixed API-key set is one possible mechanism. | DEC-008 supplies the controlled-access policy and OQ-019 selects fixed API keys for the selected remote and local-direct handling. Key lifecycle and abuse controls remain later design work. |

## 3. The concept, end to end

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

### 3.2 Data sources, ingestion and history

The ingestion contract separates provider choice from required product data. Weather ingestion supplies the owner-defined German reference locations with radiation, wind, temperature and cloud-cover inputs for a 168-hour outlook. Market/grid ingestion builds at least the required 24-month hourly history and then maintains current load, the full source-available German generation carrier set, imports/exports only where source-supported with limitations documented, exchange prices and CO2 intensity. UTC timestamps, source units, exact-source-copy labels and explicitly derived 15-minute values are retained. The proposed 3-6-hour weather, hourly market and 13:15 day-ahead schedules come from the source; cached-data outage handling is specified in SC 3.10.

**Selected source direction (DEC-015/DEC-016):** Open-Meteo supplies weather input and Energy-Charts supplies prices and market/grid data; the 168-hour wind/solar MW and CO2 outlooks are internal model outputs. Signed imports/exports use separate, labelled `cbpf` physical-flow series, and derived values remain identified. Electricity Maps is evaluated only for current/historical CO2 observations. Energy-Charts v2 has no verified CO2-intensity endpoint. External 15-minute capability, history, usage terms, access and claimed fields remain subject to bounded verification; Electricity Maps access, rights and data are not yet available or assured.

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

### 3.3 Seven-day forecasting and continuous learning

The forecast product uses the accepted 15-minute grid from DEC-005: 672 consecutive intervals for the seven-day horizon. It keeps German exchange price, configurable end-customer price and CO2 intensity distinct under DEC-004, with an initial end-customer default of 0.34 EUR/kWh. Published day-ahead values are preserved exactly at source resolution; derived intervals and predicted values are identified. Wind and solar outlooks use the same complete grid and retain source-copy/derived-value labels. The complete forecast run is proposed to finish in less than 10 seconds on the REQ-005 reference environment, subject to later measurement rather than a performance claim.

The learning loop retains separate price, grid-demand and CO2 error metrics at 24/48/72/168-hour horizons and retrains with greater weight on the latest 90 days. Under DEC-014, these measurements support lightweight exploration of feasible quality, with no hard MVP quality target or heavy release gate. The source's better-or-equal statement and former numerical/weighting candidates below are measurement candidates only, not binding activation or release gates. REQ-007 still requires existing forecast behaviour to be retained whenever a newly trained model does not meet the applicable quality gate.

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

### 3.4 Vehicle connection, telemetry and manual fallback

The `VehicleConnector` boundary keeps direct-VW and aggregator options replaceable and provides the extension seam for additional vehicles in SC 3.10. OQ-008 selects direct CarConnectivity/WeConnect first, TRONITY as fallback and manual input throughout. The concept imports state of charge, remaining range, plug state and charging power, plus source-exposed trips and charging history with their original timestamps, values and units. Missing required fields or history categories trigger source/scope review rather than silent substitution.

Polling follows the source state-dependent proposal: 5 minutes while charging, 15 minutes while connected/online and 60-120 minutes while asleep, with no active wake-up in the asleep case. With vehicle access disabled, the driver enters current state of charge, target state of charge and departure time; scheduling uses exactly those values and makes no vehicle request. Credential and local-data protections are specified in SC 3.10.

Direct access remains unofficial and its authentication, fields, history, rate limits and account effects require verification. Failure of that verification activates the TRONITY fallback rather than silently weakening required telemetry or history; manual fallback remains available.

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

The source recommendation above is qualified by OQ-008's direct-first/TRONITY-fallback order. Its active start/stop capability is a rejected source proposal for current scope under DEC-003/M-005, as recorded in SC 3.1; it may only return through future change-controlled work.

### 3.5 Mobility and consumption profiles

With at least 14 days of history, the concept derives likely departure times, home parking periods and daily state-of-charge needs for each weekday. OQ-005 selects the C direction: complete profiles and owner-visible fallback defaults initially, with numeric quality evaluation against owner history when feasible. The Owner explicitly deferred concrete mobility/consumption defaults and their acceptance until after MVP, so no default values are selected here. Temperature-dependent consumption is learned from recorded trips; the source's numerical points remain illustrative and unverified, not acceptance evidence.

From the trips recorded via the VW API or TRONITY, the system learns:

* **Specific consumption as a function of weather:** In winter at \$0,^\\circ\\text{C}\$, an electric car such as the ID.3 requires significantly more energy due to interior and battery heating (e.g. \$21\\text{ kWh/100 km}\$) than in summer at \$22,^\\circ\\text{C}\$ (e.g. \$15\\text{ kWh/100 km}\$). Linear/polynomial regression learns the personal consumption curve \$V(T\_{außen})\$.  
* **Weekday mobility patterns:** The system uses statistical methods (kernel density estimation / histograms for each weekday) to identify when the vehicle is typically driven in the morning and how much SoC is consumed on a Tuesday compared with a Saturday.

<!-- U02.2 50% migration checkpoint: 15/29 R1/R2 requirements have coverage dispositions (REQ-001..015); current UNRESOLVED marker count: 5. -->
<!-- U02.4 50% translation checkpoint: 5/10 SC sections translated; current UNRESOLVED marker count: 8. -->

### 3.6 Charging schedules, optimization and overrides

The optimizer produces a recommendation on a 15-minute schedule grid, using 672 intervals for a seven-day horizon. It accounts for current/target state of charge, departure, battery capacity, 0.90 charging-efficiency candidate, charger/vehicle power limits, charging losses and vehicle availability/plug state. A feasible schedule reaches the target before departure; an infeasible request displays a warning and never claims that the target is guaranteed or achieved (DEC-006).

The driver can change departure and target separately or together and receives a revised schedule from the latest inputs. The immediate override replaces the optimized recommendation with an immediate-charging recommendation, without active vehicle control under DEC-003. Both revised responses use the less-than-2-second source candidate for later measurement. If external services fail, the safe fallback in SC 3.10 applies without violating these constraints.

OQ-006 selects a **driver-set reserve** before non-essential charging is deferred; no numerical reserve default is invented, and the reserve does not authorize relaxing the requested departure target. OQ-015 selects exactly the **cost-only, CO2-only and fixed balanced** presets. Continuous intermediate weighting and its normalization are rejected for current scope and preserved only as a possible future change-controlled alternative.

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

### 3.7 Web interface, comparison and history

The accepted UI baseline is React + Vite + TypeScript + Apache ECharts under DEC-012; the transferred `App.tsx` remains unverified source material, and the source PWA/views remain concept input, not evidence of a working frontend. The dashboard combines current vehicle values with the next recommendation and cost/CO2/immediate modes. The schedule comparison shows start/end, expected cost, expected emissions and savings against an immediate-charging baseline for the same delivered energy and configured price basis. Departure and target controls invoke the revised recommendation described in SC 3.6.

The forecast view exposes the complete 15-minute price, CO2, wind and solar series and recommended windows, including exact values for a selected interval. History provides week/month/year selections, distinct exchange/end-customer prices, CO2, charging sessions, savings and forecast-versus-observed comparisons. All displayed totals and differences derive from the same persisted fixture/configuration rather than independent display calculations.

OQ-013 sets the UI acceptance reference to **browser-based PC on Windows and Linux, and Android smartphone**. Readability, operability and no-overlap/no-horizontal-page-scroll checks apply to that scope. No device models, browser names or browser versions were supplied or invented.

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

### 3.9 Independent forecast module and controlled external API

The price/CO2 forecasting capability is an independently operable software module, not merely a folder or naming convention. Its documented operating controls support start, stop and restart while the UI, charging optimizer and vehicle connector are not running. A documented input boundary accepts a known fixture; the output boundary returns the applicable complete exchange-price, end-customer-price and CO2 series with timestamps, horizon and units defined in SC 3.3. This separation allows the forecast module to run without the other three components and keeps it reusable in both deployment profiles.

A documented FastAPI boundary exposes those same forecast series to external consumers without exposing private vehicle movement/consumption payloads or credentials. Controlled access follows DEC-008: an authorised external client can retrieve the series, an unauthorised client is denied, and disabling external access denies retrieval. Success and denial responses contain no credentials or private vehicle payload. No unauthenticated-public mode is required. The API contract and access checks belong to later architecture/module specifications; this concept does not claim an implemented or deployed endpoint.

OQ-019 selects a **fixed set of API keys** for the selected remote and local-direct controlled-access handling. Key issuance, protected storage, rotation, revocation and per-client abuse controls remain later architecture/module-specification work; no unauthenticated-public mode is introduced.

### 3.10 Extensibility, credential/local-data protection and outages

**Vehicle and wallbox extension.** The documented `VehicleConnector` seam and a corresponding wallbox/charger extension point accept an additional representative source-supported device without changing forecasting or optimization logic. The concept does not preselect OCPP, evcc or another protocol. Existing vehicle/charging regression checks remain the later evidence that an extension did not replace existing functions.

**Credential protection.** Vehicle credentials and tokens are stored only in an encrypted-at-rest representation and are redacted from application logs during sign-in, normal polling and authentication failure. No encryption product or algorithm is selected in this concept. API success/denial responses follow the same no-credential rule in SC 3.9.

**Local data boundary.** In local operation, trip, location, movement and vehicle-consumption payloads are not transmitted to weather, market, cloud or other external services. Receiving the driver's own records from the selected vehicle service is inbound retrieval, not outbound disclosure. Forecast generation, dashboard, history and charging-plan journeys all use this boundary.

**External-service outage fallback.** Each weather, market or vehicle outage is handled independently. The product uses the last valid cached forecast or the proposed safe-default night-charging schedule, keeps an immediate-charging recommendation available under DEC-003 and never silently creates a schedule that violates SC 3.6 constraints. If the requested target is infeasible, it displays the warning rather than claiming achievement. Manual vehicle input in SC 3.4 remains available when live vehicle access is disabled or unavailable.

## 4. Requirements coverage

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

## 5. Resolved open questions and closure

- OQ-004: resolved by DEC-014 as lightweight measurement-based quality exploration, without a hard MVP quality target or heavy release gate.
- OQ-005: resolved in the C direction; concrete mobility/consumption defaults and their acceptance are deferred until after MVP.
- OQ-006: resolved as a driver-set reserve.
- OQ-007: resolved by DEC-015/DEC-016 as Open-Meteo + Energy-Charts, Electricity Maps current/history only, internal 168-hour wind/solar MW and CO2 forecasts, and `cbpf` physical flow; provider verification limitations remain.
- OQ-008: resolved as direct CarConnectivity/WeConnect first, TRONITY fallback and retained manual fallback.
- OQ-013: resolved as browser-based PC on Windows and Linux plus Android smartphone.
- OQ-015: resolved as exactly three charging-weighting presets.
- OQ-019: resolved as fixed API keys for the selected remote and local-direct controlled-access handling.

All 19 OQs are resolved. Active start/stop is not an open point in the chosen concept: it is rejected for current scope under DEC-003/M-005 and preserved above only as a future change-controlled alternative.

Final U02.4 translation count: 10/10 SC sections translated; the 50% checkpoint is recorded at 5/10 sections. Final coverage count: 29/29 R1/R2 requirements mapped, 0 deferred, 0 uncovered; REQ-023 explicitly mapped as binding architecture input, for 30/30 total dispositions. After phase-02 Owner closure, the current UNRESOLVED marker count is 0. U02.5 independent formal review is complete with PASS, and the phase-02 Owner gate is PASS with no conditions.

## 6. MVP validation concept (Phase 03)

### 6.1 Method and evidence boundary

The later Phase-08 MVP smoke covers only the 11 R1 requirements. Module tests use recorded fixtures first; live provider access is never a prerequisite for claiming fixture success. Each smoke run records the build/image identity, fixture/version, UTC interval, actual output and pass/fail against the applicable baseline criterion. Derived values remain labelled. Provider access, rights and capabilities, especially Electricity Maps current/history access, remain unverified until separately evidenced. No application result is claimed by this design.

### 6.2 R1 smoke and REQ-023 treatment

| REQ | Later smoke and decidable evidence |
|-----|------------------------------------|
| REQ-001 | Ingest the three-location weather fixture and exercise refresh/gap cases; evidence is 168 complete UTC hours per location with all fields/units, a 3–6 h schedule and only 1–3 h gaps labelled as linear derivations. |
| REQ-002 | Run initial market/grid/carbon backfill; evidence is at least 17,520 consecutive unique hours per required series, the complete non-empty source-available carrier set, supported labelled `cbpf` flows, exact price conversion and exact carbon fixture values or an explicit failed live-data path. |
| REQ-003 | Run hourly and 13:15 update fixtures; evidence is each expected value stored exactly once with source timestamps/units, complete next-day prices and no silently reduced carrier set or fabricated unsupported flow. |
| REQ-004 | Generate a weekly fixture with initial and changed price configuration; evidence is 672 consecutive 15-minute values for each of exchange price, retail price and CO2, exact source-copy/derived labels, applicable bands, distinct bases and exact 34 ct/kWh default/configuration calculations. |
| REQ-005 | Execute one complete weekly run on a recorded Raspberry Pi 4/5 or 2-vCPU cloud VM; evidence is a wall-clock transcript below 10 s together with complete REQ-004/REQ-028 output. |
| REQ-006 | Execute daily evaluation/retraining on old and recent observations; evidence is all 24 target/horizon MAE/RMSE values, a completed run and sample-weight records proving every recent-90-day observation outweighs every older one. |
| REQ-007 | Evaluate old/new models on identical validation data under an explicit test quality policy; evidence shows rejection/retention for any controlling failure, replacement only when all controls pass and the retained active model version. No universal hard MVP quality target is introduced. |
| REQ-019 | Explore the complete forecast fixture on accepted Windows/Linux PC and Android browsers; evidence covers every series/window, exact interval selection and readable, operable layouts without overlap or horizontal page scroll. |
| REQ-028 | Generate the internal wind/solar outlook; evidence is 672 unique consecutive UTC MW values per series with exact external copies where applicable and all estimated/derived intervals labelled. |
| REQ-029 | With UI, optimizer and vehicle connector absent, start/stop/restart forecasting and supply a known fixture; process and output evidence proves independent lifecycle and complete applicable REQ-004 series. |
| REQ-030 | Follow only OpenAPI documentation with authorised, unauthorised, revoked and disabled-access clients; evidence is exact three-series retrieval for authorised access, specified denial otherwise and no credentials/private vehicle payloads in responses or logs. |
| REQ-023 | Architecture-binding, explicitly unscheduled: not an R1 smoke pass. Later clean-install evidence must use identical image digests on x86_64, ARM64 Pi and selected cloud, then demonstrate the same baseline forecast, vehicle-status and charging-schedule journeys; missing environments/journeys remain deferred or failed, never implied passes. |

### 6.3 Legacy TC dispositions (source history only)

The transferred source used different requirement meanings and identifiers. Current TC-001..018 in Phase 05 are new Phase-04-derived bindings, not continuations or numeric mappings of these rows.

| Legacy source row | Disposition |
|-------------------|-------------|
| TC-001 weather | Weather intent retained in the new design; old ID/binding discarded. |
| TC-002 backfill/price | Intent split into current market ingestion and persistence evidence; no old binding. |
| TC-003 two-stage forecast | Forecast/performance intents retained independently; source stack and result unverified. |
| TC-004 backtest/safety gate | Learning/activation retained; old numeric gate is not binding under DEC-014. |
| TC-005 vehicle connector | R2 vehicle scope; excluded from current allocation and MVP smoke. |
| TC-006 vehicle profiling | R2 mobility/consumption scope; excluded from current allocation and MVP smoke. |
| TC-007 optimizer | R2 charging optimization; excluded from current allocation and MVP smoke. |
| TC-008 dashboard/history UI | Only R1 forecast exploration is current; vehicle/history views remain R2. |
| TC-009 boost/target override | R2 charging behaviour; recommendation-only boundary retained, no active control. |
| TC-010 compose/outage | Common-image portability retained; outage/vehicle fallback remains R2. |
