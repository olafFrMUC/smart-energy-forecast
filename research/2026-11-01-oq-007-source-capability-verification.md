# OQ-007 external source capability verification

- Date and official-source access date: 2026-11-01
- Role: Researcher only; this report does not select a source or change requirements.
- Scope: option A (Open-Meteo + Energy-Charts) and option B (Bright Sky/DWD + SMARD), against REQ-001..004/027/028 and DEC-005/DEC-007.
- Method: official documentation and small API samples only. No credentials, paid calls, bulk downloads, whole-list timestamp downloads, or Gemini prose used as evidence.

## Verification marks and limits

- **✓** documented capability confirmed, with an observed sample where stated.
- **~** partial, derived, boundary-only, or not sufficient to prove the complete required series.
- **‽** required capability absent from the current official contract or unverified after bounded attempts.

A sample at two dates is not proof of 17,520 complete hourly values. A signed cross-border value is not treated as two natively separate import/export series. Provider-side interpolation is distinguished from native 15-minute data. REQ-027's cached/safe charging behaviour is a product responsibility and cannot be supplied by an external API alone.

## Capability matrix

The 20 rows are the counting unit for the summary below. "168-hour generation forecast" means direct national wind/solar MW, not a forecast that the product could model from weather inputs.

| # | Required capability / REQ | A: Open-Meteo + Energy-Charts | B: Bright Sky/DWD + SMARD |
|---|---|---|---|
| 1 | Hourly radiation, 2 m temperature, cloud cover, 100 m wind / REQ-001 | **~** E1/E2/Q1/Q2: hourly fields and 100 m wind observed; radiation and units documented. | **~** E3/Q3: temperature, cloud and hourly solar irradiation observed, but wind is 10 m, not 100 m. Solar energy/interval needs conversion to W/m². |
| 2 | Native 15-minute weather fields / DEC-005 | **~** E1/Q1: native ICON-D2 15-minute shortwave radiation; temperature and cloud cover are returned but documented as interpolated from hourly. 100 m wind is not in the native 15-minute table. | **‽** E3/Q3: `/weather` is explicitly hourly; no 15-minute forecast endpoint in the OpenAPI contract. |
| 3 | 168-hour weather horizon / REQ-001 | **✓** E1/Q1: documented default seven days; observed 168 hourly and 672 quarter-hour timestamps. | **✓** E3/Q3: observed forecast source `last_record` 2026-11-11T22:00Z, beyond seven days from query date. |
| 4 | Historical/current German grid load / REQ-002/003 | **✓** E2/Q4/Q5: `load` in MW at 15-minute resolution at both 2024-11-01 and 2026-10-31 boundaries. | **~** E4: realized and forecast electricity consumption is an official category; API contract, units and complete series not verified. |
| 5 | Full source-available German generation carriers / DEC-007 | **✓** E2/Q4/Q5: one response exposes 16 generation-related carriers plus load and other derived series. | **~** E4: realized generation category documented, but no bounded official carrier enumeration or API response was available. |
| 6 | Separate imports and exports where supported / REQ-002/003 | **~** E2/Q6/Q7: `/cbet` and `/cbpf` provide per-border signed values; positive=import, negative=export. Separate series can be derived, not claimed native. | **~** E4: commercial cross-border trade and physical flow categories documented; sign, separate-series and API details unverified. |
| 7 | Day-ahead price and current 15-minute price / REQ-002..004 | **✓** E2/Q8: DE-LU EUR/MWh, PT15M; official day-ahead endpoint and early-afternoon next-day behaviour documented. Historical prices may be hourly (Q9). | **~** E4: wholesale-price category documented, but native resolution/API contract not verified. |
| 8 | Current CO₂ intensity in g CO₂eq/kWh / REQ-003/004 | **‽** E2: current v2 OpenAPI has no CO₂-intensity endpoint; renewable share is not CO₂ intensity. | **‽** E4's complete category list contains no CO₂-intensity category. |
| 9 | Wind/solar outlook weather inputs / REQ-001/028 | **✓** E1: shortwave/GTI and hourly wind available; native/interpolated status must be retained. | **~** E3/Q3: solar, temperature and cloud available, but only 10 m wind; 100 m extrapolation would be a model assumption. |
| 10 | Direct national wind/solar MW outlook for 168 h / REQ-028 | **‽** E2/Q10: `week-ahead` exists in schema, but both bounded solar requests returned `404 no content available`. No 168-hour direct source series verified. | **‽** E4: forecast generation category exists, but horizon and API contract not verified. |
| 11 | 15-minute market/grid data / DEC-005 | **✓** E2/Q4/Q6/Q8: observed PT15M load, generation, cross-border trade and current price. | **‽** no official technical response or resolution documentation verified within the bounded attempts. |
| 12 | 24-month load/generation history / REQ-002 | **~** Q4/Q5 proves 15-minute values at both boundaries, not all 17,520 hourly values or every carrier continuously. | **~** E4 documents exports up to two years per file, but complete hourly carrier series and API access remain unverified. |
| 13 | 24-month import/export history / REQ-002 | **~** Q6/Q7 proves signed 15-minute values at both boundaries, not complete history or separate native series. | **~** E4 supports a two-year export window, but category-specific continuity/API was not verified. |
| 14 | 24-month day-ahead price history / REQ-002 | **~** Q8/Q9 proves values at both boundaries; 2024 sample is hourly, current sample PT15M. Completeness not proven. | **~** E4 supports two-year exports; complete hourly price history and resolution transition not verified. |
| 15 | 24-month CO₂ history / REQ-002 | **‽** no official CO₂ endpoint in E2. | **‽** no CO₂ category in E4. |
| 16 | UTC timestamps and units / REQ-001..004/028 | **✓** E1/E2 and Q1/Q4/Q6/Q8: Open-Meteo UTC request/units; Energy-Charts v2 explicit timezone, interval-start timestamps, resolution and units. | **~** E3/Q3 gives ISO-8601 UTC and SI units for Bright Sky; SMARD technical timestamp/unit contract unverified. |
| 17 | Update cadence / REQ-001/003 | **~** E1: DWD ICON every 3 h and metadata API documented; E2: day-ahead early afternoon and rate-limit/caching guidance, but no complete per-series cadence. | **‽** no complete official per-series cadence/API contract verified. |
| 18 | Outage/fallback behaviour / REQ-027 | **~** Open-Meteo gives no availability warranty; Energy-Charts documents `substitute` only for renewable-share endpoints, not CO₂. Product cache/safe schedule still required. | **~** Bright Sky documents per-parameter fallback source IDs; product cache/safe schedule still required. |
| 19 | Licence/reuse terms | **~** E5: Open-Meteo CC BY 4.0 non-commercial free tier; E2: Energy-Charts CC BY 4.0 and DE-LU price CC BY 4.0. | **~** E3/E6: DWD CC BY 4.0; E7: SMARD generally CC BY 4.0 but currently says wholesale prices should not be reused until further notice. |
| 20 | Registration/rate/cost constraints | **~** E5: no key for non-commercial Open-Meteo; 600/min, 5,000/h, 10,000/day. E2: public Energy-Charts endpoint/IP limits (default 2/min, burst 4; price 2/min/burst 2), dynamic limits and 429/`Retry-After`. | **~** E3: Bright Sky free for all purposes without key, but no numeric public rate limit stated. E4/E7: SMARD free data; no supported public API rate/registration contract verified. |

### Coverage and gap counts

These are evidence marks, not acceptance scores and not source-selection scores.

| Option | ✓ | ~ | ‽ | Total rows |
|---|---:|---:|---:|---:|
| A | 7 | 10 | 3 | 20 |
| B | 1 | 13 | 6 | 20 |

Hard capability gaps are the `‽` rows. `~` rows require integration verification or explicit derivation and must not be silently upgraded to full coverage.

## Requirement-by-requirement result

- **REQ-001:** A has the required hourly fields and a 168-hour response, including observed `wind_speed_100m`; native 15-minute coverage is mixed. B has a sufficient horizon and hourly solar/temperature/cloud data but only 10 m wind and no 15-minute forecast.
- **REQ-002:** Neither option proves the full 24-month package. A has strong two-date load/carrier/price/cross-border evidence but no CO₂ source and no continuity proof. B has official categories and two-year export support but insufficient technical API/continuity evidence and no CO₂ source.
- **REQ-003:** A verifies current 15-minute load, full exposed carriers, signed cross-border flows and prices, but not CO₂. B documents categories, not enough of the actual update contract; CO₂ is absent.
- **REQ-004:** A verifies current native 15-minute DE-LU day-ahead prices; older prices can be hourly and later-than-published values must be forecast. CO₂ is missing. B verifies neither native 15-minute price nor CO₂. End-customer prices are configuration, not an external-source field.
- **REQ-027:** Both still require the product's cached forecast, safe default and immediate recommendation behaviour. No provider response demonstrates the complete requirement.
- **REQ-028:** A has good weather inputs and current 15-minute realized generation, but direct week-ahead national solar MW was unavailable in two attempts. B has forecast-generation categories but no verified horizon/API. Both therefore need product modelling and explicit source/derived labels for the 672 intervals; neither proves a direct native 672-interval national wind+solar MW feed.

## Demonstrated gaps and justified C scope

### Option A

1. **CO₂ current and 24-month history:** demonstrated gap. The current official Energy-Charts OpenAPI contains power, price, cross-border and renewable-share endpoints, not CO₂ intensity. A C carbon source is justified.
2. **Direct 168-hour national generation forecast:** two bounded `week-ahead` solar calls returned 404. This is a gap only if the Owner requires a direct external MW forecast rather than the already-required product model from weather inputs. If direct data is required, a separate C verification of ENTSO-E week-ahead generation forecasts is justified; no ENTSO-E capability is claimed here.
3. **Not hard gaps but verification constraints:** full 24-month continuity, per-series cadence and separate import/export series remain unproven. Signed `/cbet` or `/cbpf` values can be split into non-negative import and export series without fabricating values, if that derivation is accepted.

### Option B

1. **CO₂ current and history:** demonstrated gap; a C carbon source is justified.
2. **15-minute weather and 100 m wind:** Bright Sky's forecast endpoint is hourly and its wind is 10 m. Mixing in Open-Meteo is justified if these fields are mandatory; extrapolating 10 m to 100 m is not source verification.
3. **Direct 168-hour generation forecast and SMARD technical contract:** horizon, resolution, units, cadence and API response remain unverified. ENTSO-E is a justified C candidate only for the specific missing direct-generation/primary-grid fields, subject to registration, terms and actual-contract checks.
4. **SMARD wholesale-price reuse:** the official data-use page currently warns against reuse until further notice. The Owner must decide whether this is a blocker, whether to use Energy-Charts' separately stated DE-LU price licence, or to defer price-source selection.

### C candidates limited to demonstrated gaps

- **GrünStromIndex or Electricity Maps:** candidates only for CO₂ intensity/history. Their actual German coverage, historical depth, forecast horizon, units, registration, rates, licence and cost remain unverified and must be checked before use.
- **ENTSO-E Transparency Platform:** candidate only for direct week-ahead generation/grid data where a direct feed is required. Token registration and actual document type/horizon/resolution/history/terms remain unverified.
- **Open-Meteo as a mixed weather source for B:** addresses the observed Bright Sky 100 m-wind and 15-minute-field gaps, with A's native-versus-interpolated caveats.

No C source is needed merely to replace A's broad load/generation/carrier evidence or to manufacture CO₂ from renewable share.

## Source-selection options for the Owner (no recommendation/selection)

| Option | Composition | Benefits | Trade-offs / decisions still required |
|---|---|---|---|
| 1: A + targeted carbon C | Open-Meteo + Energy-Charts + one verified CO₂ provider | Strong observed 15-minute German grid/price/carrier coverage and simple weather/grid contracts | Additional carbon dependency and terms; 24-month continuity tests; signed-flow split; direct 168 h MW remains modelled unless separately sourced. |
| 2: B + targeted carbon C | Bright Sky/DWD + SMARD + one verified CO₂ provider | German public-source emphasis and official categories | Hourly-only/10 m weather, substantial SMARD API verification, wholesale-price reuse warning, no verified 168 h direct MW forecast. |
| 3: Mixed, gap-bounded C | Open-Meteo weather + Energy-Charts and/or SMARD grid/price + one verified CO₂ provider; ENTSO-E only if direct week-ahead MW is mandatory | Uses verified strengths and confines extra providers to demonstrated gaps | Most adapters and licence/rate/fallback cases; exact primary/fallback roles and derived 15-minute rules must be decided, not assumed. |

## Later integration verification steps

1. **Weather contract:** for all three owner locations, request 168 hourly and 672 quarter-hour intervals; assert UTC conversion, units, no duplicates/gaps and required fields. Record native versus interpolated values per field. Verify 100 m wind and do not substitute 80/120 m or 10 m silently.
2. **Generation forecast:** issue both wind types and solar for the complete 168-hour horizon; compare direct-source intervals, where present, with model-derived intervals. Two 404s are not proof of permanent unavailability; retest at integration time and capture `available_until` and forecast type.
3. **24-month backfill:** in controlled later backfills (not this research), assert at least 17,520 consecutive hourly values per required series, including every source-available generation carrier, all source-supported cross-border flows, prices and CO₂. Check duplicates, DST transitions, nulls and unit conversions.
4. **Carrier contract:** snapshot the accepted carrier IDs from the selected source and fail visibly on a newly empty/missing required carrier. Do not count `cross_border_electricity_trading`, load, residual load or renewable shares as generation carriers.
5. **Import/export:** preserve chosen semantics (`cbet` scheduled trade versus `cbpf` physical flow), sign convention and source units. If separate series are derived, use `import=max(value,0)` and `export=max(-value,0)` and label the derivation; verify GW-to-MW conversion.
6. **Price:** test complete next-day publication after the official publication window and the pre-publication 404 path. Preserve hourly history and current PT15M values at source resolution; verify EUR/MWh × 0.1 = ct/kWh and label later predicted values.
7. **CO₂:** verify the C provider's German zone, lifecycle versus direct-emissions meaning, g CO₂eq/kWh units, 24-month history, current cadence, 168-hour forecast support, licence, cost and registration before incorporating it.
8. **Updates/rates:** log `generated_at`, `available_from/until`, HTTP 429 and `Retry-After`; test caching and backoff. Confirm actual publication latency for each series rather than treating poll frequency as source cadence.
9. **Outages:** independently inject weather, market/grid, price and carbon outages and run REQ-027 with cached forecasts and safe defaults. Do not present Energy-Charts renewable-share `substitute` or Bright Sky parameter fallback as proof of product charging fallback.
10. **Terms at implementation time:** re-read Open-Meteo non-commercial limits, Energy-Charts per-response licences, DWD attribution and SMARD's wholesale-price notice; archive the applicable text/date and required attribution.

## Official evidence register

All URLs were accessed on 2026-11-01. Queries are complete and intentionally bounded.

- **E1 — Open-Meteo forecast documentation:** https://open-meteo.com/en/docs . Documents seven-day default/up-to-16-day forecasts, hourly and 15-minute variables, UTC/time units, native 15-minute table, interpolation of other hourly variables, and ICON update frequency. Q1 is the observed contract check; Q2 confirms 100 m wind despite its omission from the displayed hourly-variable list.
- **E2 — Energy-Charts OpenAPI 2.0:** https://api.energy-charts.info/openapi.json . Documents PT15M-capable self-describing envelopes, MW/GW/EUR-MWh, interval-start timestamps, `/public_power`, `/public_power_forecast`, `/price`, `/price_next_day`, `/cbet`, `/cbpf`, sign conventions, licence and dynamic per-IP/per-endpoint rate limits. No CO₂-intensity path exists in this current contract.
- **E3 — Bright Sky OpenAPI 2.2.12:** https://api.brightsky.dev/openapi.json and project terms https://brightsky.dev/ . Documents hourly `/weather`, ISO timestamps, SI units, historical coverage, free/no-key use, DWD terms, 10 m wind and per-parameter `fallback_source_ids`.
- **E4 — SMARD official overview:** https://www.smard.de/home/ueber-smard . Lists realized/forecast generation and consumption, wholesale prices, commercial trade and physical flow; documents automatic ENTSO-E sourcing and exports up to two years per file. The static official pages did not establish a supported API response contract.
- **E5 — Open-Meteo terms and updates:** https://open-meteo.com/en/terms and https://open-meteo.com/en/docs/model-updates . Non-commercial CC BY 4.0/rate limits/no key, availability disclaimer, and model metadata/cadence.
- **E6 — DWD legal notice:** https://www.dwd.de/EN/service/legal_notice/legal_notice.html . CC BY 4.0 with attribution for relevant open data.
- **E7 — SMARD data use:** https://www.smard.de/home/datennutzung and https://www.smard.de/home/downloadcenter/download-marktdaten/ . General CC BY 4.0 and the explicit current wholesale-price reuse warning.

### Exact sample queries and observed facts

- **Q1 Open-Meteo seven-day sample:** https://api.open-meteo.com/v1/forecast?latitude=54.0&longitude=9.0&hourly=temperature_2m,cloud_cover,shortwave_radiation,wind_speed_120m&minutely_15=temperature_2m,cloud_cover,shortwave_radiation&forecast_hours=168&forecast_minutely_15=672&timezone=UTC&wind_speed_unit=ms . Returned 168 hourly and 672 15-minute timestamps (2026-11-01T17:00Z through 2026-11-08T16:00Z hourly; quarter-hour series through 17:00Z), UTC offset 0 and units. Documentation, not the payload alone, establishes which fields are interpolated.
- **Q2 Open-Meteo 100 m check:** https://api.open-meteo.com/v1/forecast?latitude=54.0&longitude=9.0&hourly=wind_speed_100m&forecast_hours=1&timezone=UTC . Returned `wind_speed_100m=13.5 km/h` at 2026-11-01T17:00.
- **Q3 Bright Sky three-hour forecast:** https://api.brightsky.dev/weather?lat=54.0&lon=9.0&date=2026-11-02T00:00:00Z&last_date=2026-11-02T02:00:00Z&units=si . Returned exactly hourly records, `wind_speed=3.6 m/s`, `solar`, temperature K, cloud %, UTC timestamps; source `last_record=2026-11-11T22:00:00+00:00`.
- **Q4 Energy-Charts current power window:** https://api.energy-charts.info/v2/public_power?country=de&start=2026-10-31T12:00Z&end=2026-10-31T12:15Z . PT15M/MW, two records; `load`, solar, onshore/offshore wind, biomass, lignite, hard coal, oil, coal-derived gas, fossil gas, geothermal, run-of-river, reservoir, pumped storage, waste and others, plus non-carrier derived series.
- **Q5 Energy-Charts old power window:** same endpoint with `start=2024-11-01T12:00Z&end=2024-11-01T12:15Z`: https://api.energy-charts.info/v2/public_power?country=de&start=2024-11-01T12:00Z&end=2024-11-01T12:15Z . Also PT15M/MW with the same exposed carrier set; boundary evidence only.
- **Q6 Current cross-border trade:** https://api.energy-charts.info/v2/cbet?country=de&start=2026-10-31T12:00Z&end=2026-10-31T12:15Z . PT15M/GW, 11 borders plus sum, `positive = import, negative = export`.
- **Q7 Old cross-border trade:** https://api.energy-charts.info/v2/cbet?country=de&start=2024-11-01T12:00Z&end=2024-11-01T12:15Z . PT15M/GW at the old boundary; continuity not established.
- **Q8 Current price:** https://api.energy-charts.info/v2/price?bzn=DE-LU&start=2026-10-31T12:00Z&end=2026-10-31T12:15Z . PT15M, EUR/MWh, values 223.61 and 229.19, CC BY 4.0 from Bundesnetzagentur | SMARD.de.
- **Q9 Old price:** https://api.energy-charts.info/v2/price?bzn=DE-LU&start=2024-11-01T12:00Z&end=2024-11-01T12:15Z . One hourly record, 34.9 EUR/MWh; resolution/interval null in the envelope.
- **Q10 Direct week-ahead generation attempts:** https://api.energy-charts.info/v2/public_power_forecast?country=de&production_type=solar&forecast_type=week-ahead&start=2026-11-01&end=2026-11-01 and https://api.energy-charts.info/v2/public_power_forecast?country=de&production_type=solar&forecast_type=week-ahead . Both returned HTTP 404 `no content available`; stopped after two targeted attempts.

## Owner decision block

1. Choose among A+C, B+C, mixed C, or DEFER after reviewing the demonstrated CO₂ and weather/generation gaps; this report selects nothing.
2. Confirm whether product-modelled national wind/solar MW over 168 h is acceptable, or whether a direct external week-ahead MW feed is mandatory (triggering ENTSO-E/C verification).
3. Confirm whether signed cross-border values may be split into labelled import/export series, and choose scheduled trade versus physical flow semantics.
4. Confirm whether interpolated/derived 15-minute weather and historical hourly prices are acceptable when labelled, as DEC-005/REQ-004/028 require, without treating them as native source measurements.
5. Resolve the SMARD wholesale-price reuse warning before choosing SMARD as the price provider.
6. Authorize later bounded C verification of one carbon provider and, only if required, ENTSO-E; no registration or paid/bulk call is implied by this report.
