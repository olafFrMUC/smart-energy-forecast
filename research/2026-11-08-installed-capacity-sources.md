# BKL-030 installed-capacity source research

- **Research/access date:** 2026-11-08
- **Role:** Researcher; no Owner source/provider decision
- **Scope:** German timestamped installed solar, onshore-wind and offshore-wind capacity for a possible later time-varying `capacity_mw` input
- **Result:** a conditional offline national Energy-Charts evaluation is the lowest-complexity follow-up; immediate production integration is **no-go** on current evidence. MaStR is the primary-registry/regional follow-up candidate, while SMARD lacks a verified capacity-specific machine contract in this bounded review.

## Boundary and method

Exactly three targeted official-document/endpoint attempts were made per candidate, including failed attempts. No registry/export payload, account, credential, token request, paid call, provider contact or unbounded query was used. The 3,202,675 KB MaStR XML export was deliberately **not** downloaded. Observed facts are labelled **E**; recommendations and consequences are labelled **I**. Unknown means not established within the allowed attempts, not absent from the source.

The existing model was inspected locally without modification. `capacity_mw` scales and caps physical-form solar output, but for wind it is only a hard cap; fitted wind scale and monthly weights are learned separately (`src/backend/app/calibration.py:10-11`, `:77-95`, `:103-130`). Thus replacing `capacity_mw` alone would not create a generally capacity-responsive wind forecast.

## Compact comparison

| Dimension | Bundesnetzagentur MaStR | Bundesnetzagentur SMARD | Fraunhofer ISE Energy-Charts |
|---|---|---|---|
| Timestamped capacity semantics | **E:** the web service identifies object versions by `LetzteAenderung`; list delta functions return objects changed or created since a supplied date [M1]. The full download is a current public-data snapshot, normally refreshed around 05:00, with dated snapshots also offered [M3]. **Unknown:** a pre-aggregated installed-capacity time series and exact commissioning/decommission/status/AC/DC semantics were not verified. | **E:** “Installierte Erzeugungsleistung” is a market-data category [S1]. **Unknown:** timestamp reference, stock-versus-flow meaning and capacity-specific response schema were not exposed by the three static official pages. | **E:** `/v2/installed_power` returns cumulative installed power by period, or net installation/decommission when requested. Timestamps label the reporting year/month and values represent the end of that period [E1]. The observed monthly response declares `resolution=P1M`, `timestamp_reference=period_end`, per-series units and `generated_at` [E2]. |
| Solar / onshore / offshore | **E:** the API documentation includes wind-unit objects and a federal-state catalogue [M1]. **Unknown:** exact public export fields and filters needed to aggregate all three requested national categories, especially solar AC/DC and offshore classification. Do not infer a working aggregate from registry purpose alone. | **Unknown:** the installed-capacity category was confirmed, but separate solar/onshore/offshore series were not established by the bounded documents. The separate map/master-data discussion is not evidence for this category's carrier coverage. | **E:** observed `wind_onshore`, `wind_offshore`, `solar_dc` and `solar_ac` series, each in GW [E2]. AC and DC must not be summed or selected implicitly for the model. |
| Regional granularity | **E:** `Bundesland` is a static API catalogue [M1]. The documented NUTS-II `Region` belongs to a **market actor**, not proven unit location. **Unknown:** actual unit-location completeness and a validated regional aggregation, including offshore. | **E:** SMARD has a German market-area map and plant master data; units above 100 MW can have feed-in time series [S1/S3]. **Unknown:** regional installed-capacity aggregates for the requested category; the map must not be substituted for them. | **E:** the endpoint accepts `country`; monthly is Germany-only [E1]. The observed response is `country=de`, with no regional parameter or regional series [E2]. National only in this contract. |
| History and temporal resolution | **E:** current daily snapshots and dated full exports are visible quarterly from 2023-04-01 through 2026-10-01 plus the previous-day export [M3]. This is snapshot history, not a proven daily capacity series. | **E:** downloads can cover up to two years per file [S1]. **Unknown:** native capacity resolution, earliest available capacity period and whether multiple exports are needed for longer history. | **E:** yearly generally and monthly for Germany [E1]. One bounded monthly response contained records from 2002-01 through 2026-11, with nulls where a series is unavailable [E2]. This single response is not a completeness or stability audit. |
| Publication lag / current-period caution | **E:** the download page says normally 05:00 at the then-current data state; the displayed previous-day export was updated 2026-11-08 00:00 [M3]. **Unknown:** correction latency and per-object reporting delay. | **E:** source data are automatically obtained from ENTSO-E, checked and processed before publication [S1]. **Unknown:** capacity-specific update cadence and lag. | **E:** at response generation 2026-11-08 17:51:29+01:00, `available_until` was 2026-11-01 and `last_update_unix_seconds` converted to 2026-11-05T10:37:56Z [E2]. **I:** because November had not ended, the current-month row must be treated as unfinalized despite generic `period_end` metadata; this observation is not a measured monthly publication lag. |
| Historical revisions / point-in-time reconstruction | **E:** object `LetzteAenderung`, delta retrieval and dated snapshots exist [M1/M3]. **I:** archived snapshots can support comparisons at their snapshot dates. **Unknown:** whether effective-dated historical capacity and later corrections can be reconstructed without a separately managed snapshot history; `LetzteAenderung` is not commissioning time. | **Unknown:** revision policy, historical version access and as-of reconstruction. Data-quality checks and supplier dialogue [S1/S2] do not prove revision availability. | **E:** responses expose generation/update/availability metadata [E1/E2]. **Unknown:** revision policy, prior published values and point-in-time snapshots. A current historical series alone cannot prevent revised-history leakage in backtests. |
| Licence / attribution | **E:** “Datenlizenz Deutschland – Namensnennung – Version 2.0” is shown for every listed full export [M3]. The separate terms link was not opened because the attempt budget was exhausted. | **E:** market visualisation and downloaded market data are CC BY 4.0; attribution is `Bundesnetzagentur | SMARD.de` [S2]. The ongoing wholesale-price licensing review must not be generalized to installed capacity. | **E:** unless otherwise stated, API data are CC BY 4.0 with attribution to Energy-Charts.info [E1]; the observed response repeats that licence [E2]. Upstream capacity provenance was not established by the readable evidence. |
| API/download, rate, account and cost | **E:** public production SOAP/WSDL; every function except local-time requires authentication. Unit/actor retrieval also requires a registered technical web-service user assigned to a market actor. Registered users have 100,000 calls/day; the page exempts grid-operator users from that daily quota [M1]. The full XML download page is publicly readable and no account was used [M3]. **Unknown:** any fee terms and a selective anonymous aggregate API. | **E:** downloads are explicitly free [S1/S2]; an optional account saves graphics [S1]. **Unknown:** a supported capacity API, response contract and rate limits. No unsupported private chart endpoint was probed. | **E:** the bounded public JSON request succeeded without credentials. Default limit is 2 requests/minute per IP and endpoint, burst 4, dynamically reducible; HTTP 429 supplies `Retry-After`, and caching is requested [E1]. Higher/commercial limits require contact; their price is unknown. No universal free-availability guarantee is inferred. |
| Operational complexity and bounded suitability | **I:** high: approximately 3.2 GB current XML, snapshot parsing/storage, unit filtering and aggregation, or SOAP registration plus object-level delta handling. Suitable for a separate primary-registry/regional validation, not the minimal first experiment. No full export was fetched. | **I:** manual bounded downloads are plausible, but automated time-varying integration is no-go until the capacity contract is verified. | **I:** low transport complexity for national monthly JSON and explicit units/rate limits. Conditional offline candidate only; national scope, solar semantics, current-month finality and revision history remain blockers to production activation. |

## Interpretation for the Owner (not a selection)

1. **Lowest-complexity research follow-up:** if the Owner wants a national monthly experiment, authorize only an offline, versioned Energy-Charts snapshot evaluation. This is a recommendation for the next evidence-gathering step, not adoption as the production source of truth.
2. **Primary-registry or regional requirement:** if direct registry provenance or subnational allocation is mandatory, use a separate MaStR validation unit first. Its exact unit fields, status/effective-date semantics, solar AC/DC treatment, offshore geography and manageable extraction design must be established without downloading a whole registry during research.
3. **SMARD:** retain as official corroboration/manual-download evidence. Do not build an automated integration from the presently verified static pages.
4. **Defer is valid:** no candidate currently proves revision-safe, regionally allocated, immediately activatable capacity for all three targets. The evidence does support rejecting an unguarded production connection.

## Minimal guarded follow-up design (only after Owner authorization)

### Source-to-model contract

- Treat an immutable source snapshot as the input authority; do not overwrite the model's persisted previous capacity before evaluation.
- Convert Energy-Charts `wind_onshore` and `wind_offshore` GW to MW by exactly `value * 1000`. Reject missing, non-finite, negative or unit-mismatched values. Cumulative capacity may legitimately decrease, so do not impose monotonic growth.
- Keep `solar_dc` and `solar_ac` distinct. Require an explicit Owner/model semantics decision before mapping either to solar `capacity_mw`; never sum them. If authorized, compare alternatives offline rather than silently choosing one.
- Record the current model distinction: solar physical form uses capacity as multiplier and cap, whereas wind uses it only as cap. A later wind-scaling model change would require its own reviewed unit and cannot be claimed as a data-adapter result.
- For national monthly data, retain the existing six weather locations and their weights as **weather aggregation only**. Do not invent regional capacity shares or distribute national MW across those locations. Regional capacity requires different evidence.

### Effective dating and immutable snapshots

- For every retrieval store the raw response or a lossless targeted extract, content hash, retrieval time, endpoint/parameters, schema version, licence, series units, `generated_at`, `available_until`, source update timestamp and reporting period.
- Never mutate an earlier snapshot when a value changes. Add a revision with a new retrieval/version identity and link its predecessor. Preserve both first-published and latest-revised views.
- Do not use a period-end value before that period has ended and its publication has actually been observed. Exclude the unfinalized current-month row from activation. A latest-revised historical backtest must be labelled as such and must not be presented as point-in-time performance.

### Missing, stale and revised data

- On missing target, null, invalid unit/schema, unavailable source or excessive staleness, retain the last validated capacity/model and expose an explicit stale-data limitation. With no validated candidate, retain the previous fixed capacity; never substitute zero or the current month merely because it is newest.
- Define maximum acceptable age before implementation; this research does not choose a threshold. Respect HTTP 429/`Retry-After` and cache rather than polling faster.
- A later revision creates a new candidate for future evaluation. It does not retroactively rewrite training inputs or activated evidence. Any deliberate revised-history study is separate from the operational point-in-time evaluation.

### Chronological guard against previous capacity

1. Freeze a training cutoff and a strictly later holdout. Use only source snapshots actually available by each applicable cutoff; exclude later revisions and period-end values not yet published.
2. Run the unchanged previous-capacity model as the control on identical weather/actual rows. Evaluate the capacity candidate with the same calibration protocol and no extra holdout tuning.
3. Preserve the existing per-target inclusive guards: later-holdout MAE must be `<=` both the previous model and the seasonal baseline. Activate targets independently; retain the complete previous calibration for every failed target and retain the entire previous version if all fail.
4. Test stale/missing/revised/current-month responses, nulls, GW-to-MW conversion, capacity decreases, restart restoration and no-lookahead behaviour before any production consideration.
5. Report the effect honestly: a wind result that changes only clipping is not evidence of general installed-capacity responsiveness.

## Explicit unknowns / follow-up gates

- **Energy-Charts:** upstream capacity provenance; solar AC/DC meaning relative to the model; current-month finality; normal publication cadence/lag; revision policy and as-of history; commercial pricing if higher limits are needed. The publishing-notes attempt returned no textual content, so it supplies no additional evidence.
- **MaStR:** exact public unit/export schema for all three categories, location completeness, commissioning/decommission and operating-status semantics, solar AC/DC, offshore classification, correction latency and fee/terms details beyond the displayed export licence. The guessed help URL failed with 404; no fourth attempt was made.
- **SMARD:** separate carrier coverage, capacity timestamps/resolution/history/lag, regional aggregates, revisions and supported automation/rate contract. Static download pages did not answer these questions.
- **Product:** the Owner must choose national versus regional scope, source/provenance acceptability, solar semantics and whether an offline experiment is justified. No provider/source decision is made here.

## Official evidence register

All URLs were accessed on **2026-11-08**. Three attempts per source maximum; no additional source request is authorized by this record.

### MaStR

- **M1 — official Webdienst help:** https://www.marktstammdatenregister.de/MaStRHilfe/subpages/webdienst.html . Version 26.2.189 page; production SOAP/WSDL, registration/key/market-actor requirement, 100,000-call daily quota for the stated user class, `LetzteAenderung`, delta lists, federal-state catalogue and market-actor NUTS-II caveat.
- **M2 — attempted download-help URL:** https://www.marktstammdatenregister.de/MaStRHilfe/subpages/datendownload.html . Returned HTTP 404; counted as an attempt and not used as evidence.
- **M3 — official Datendownload page:** https://www.marktstammdatenregister.de/MaStR/Datendownload . Daily/current and dated XML snapshots, normal update statement, archive dates/sizes and DL-DE-BY 2.0. No archive or export payload downloaded.

### SMARD

- **S1 — official Über SMARD:** https://www.smard.de/home/ueber-smard . Installed-generation category, ENTSO-E sourcing/checking, two-year export window, free downloads, optional graphics account and map/master-data boundary.
- **S2 — official Datennutzung:** https://www.smard.de/home/datennutzung . CC BY 4.0, exact attribution, adaptation/sharing rights, data-quality/liability statement and price-specific licensing caveat.
- **S3 — official Marktdaten download page:** https://www.smard.de/home/downloadcenter/download-marktdaten/ . Public download context and separate >=100 MW unit feed-in downloads; no capacity-specific schema or payload.

### Energy-Charts

- **E1 — official OpenAPI 3.1:** https://api.energy-charts.info/openapi.json . `/v2/installed_power` parameters and period-end semantics, monthly Germany support, units, response envelope, CC BY 4.0, rate limits and commercial-contact boundary.
- **E2 — bounded national monthly response:** https://api.energy-charts.info/v2/installed_power?country=de&time_step=monthly&installation_decommission=false . Observed series/units, 2002-01..2026-11 records, generation/availability/update metadata and licence. This is one compact aggregate time-series endpoint, not a unit registry.
- **E3 — official publishing-notes attempt:** https://energy-charts.info/publishing-notes.html . Fetch returned “no textual content found”; counted as an attempt and not used for provenance or terms claims.
