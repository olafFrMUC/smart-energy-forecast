# Bounded CO2 provider verification

- Official-source access date: 2026-11-01
- Role: Researcher only. No provider is selected and no requirement, concept, code or register is changed.
- Scope: Electricity Maps as the primary candidate and GrunStromIndex (Corrently) as the only fallback investigated, against the carbon portions of REQ-002/003/004/028 and DEC-005.
- Method: bounded official documentation and one targeted unauthenticated API attempt per candidate. No registration, credential, paid call, bulk history download or whole-list fetch.

## Verification marks and counting

- **✓** the contract dimension is established by current official evidence; this does not imply fitness or acceptance.
- **~** partial, commercial/custom, documentation-only, derived or otherwise insufficient for the complete required series.
- **‽** absent from the evidenced contract or unverified after the bounded attempt.

The 13 matrix rows per provider are the counting unit. "Verified" below means a ✓ evidence mark, not requirement acceptance. A current-value claim requires an observed successful response; an authentication error is not such a response.

| # | Contract dimension | Electricity Maps | GrunStromIndex / Corrently |
|---|---|---|---|
| 1 | German geography / zone | **✓** E5 identifies `DE`, `country_name: Germany` and `zone_name: Germany`; E3 supports zone-based queries. | **~** F1/Q2 establishes German postcode-level locality, not a national `DE` zone. |
| 2 | Meaning of CO2eq intensity | **✓** E2: attributional, location- and consumption-based grid intensity using flow tracing, with selectable lifecycle or direct emission factors. | **‽** Q2 has `co2_avg` and `co2_g_standard` null and only `co2_g_oekostrom`; F1 calls the data g/kWh but does not establish grid-average CO2eq. |
| 3 | Units g CO2eq/kWh | **✓** E1 explicitly prices carbon intensity in `gCO2eq/kWh`. | **~** F1 documents CO2 emissions in g/kWh, but CO2eq and the required grid-average semantics are not established. |
| 4 | Current values | **~** E1/E3 documents real-time carbon intensity and `/latest`; Q1 returned HTTP 401, so no live German value was observed. | **~** Q2 returned a forecast beginning at the current hour, not a separately verified latest-observed value; grid-average fields were null. |
| 5 | Current-value cadence / native resolution | **~** E2 supports 5-minute, 15-minute and hourly delivery; E1 prices hourly granularity and offers finer resolution on request. Actual DE publication cadence was not observed. | **~** Q2 returned hourly timeframe boundaries. No official publication cadence was verified. |
| 6 | 24-month history | **~** E1 includes only three trailing months with real-time data, offers extended history as custom work, and E4 permits up to five annual CSV datasets free for limited carbon accounting. No complete 24-month DE series was verified. | **‽** F1/Q2 provides current/forecast functions; no 24-month GSI history contract was found in the bounded official sources. |
| 7 | 168-hour forecast | **‽** E2 states forecasts typically span up to 72 hours. | **‽** Q2 ran from 2026-11-01T17:00Z through 2026-11-05T22:00Z (102 hourly slots, about 101 hours), short of 168 hours. |
| 8 | Timestamp / UTC contract | **~** no successful response schema was available without a key; the official API documentation page was Cloudflare-blocked after bounded attempts. | **✓** Q2 supplies Unix seconds/milliseconds plus explicit interval start/end; the observed boundaries decode to UTC hourly intervals. |
| 9 | Licence / attribution | **✓** E4 establishes restricted free/personal/evaluation and commercial licences and attribution where external use is allowed. This is not an open-data licence and has important restrictions below. | **✓** Q2 declares `CC BY-NC-SA 4.0`; this verifies non-commercial/share-alike terms, not unrestricted product suitability. |
| 10 | Registration / API key | **✓** Q1 returned `Invalid auth-token`; E3 offers a test token in the Playground and E4 covers accounts/API tokens. | **~** F1 says all APIs use token authentication; Q2 still works anonymously but warns that tokenless use is deprecated. |
| 11 | Cost | **~** E1: real-time carbon intensity is EUR 6,000 per country/year; forecast and extended history are custom. A 14-day trial needs no payment details. E4 says prices exclude VAT. Total required-package cost is unknown. | **~** F2 offers a free test token but explicitly gives no production price/SLA commitment; no binding production cost was established. |
| 12 | Rate limits | **✓** E4 section 5 states a default of 150 API requests/minute, variable by agreement and changeable on notice. | **‽** F3 has qualitative fair-use limits only; no numeric public rate limit was verified. |
| 13 | Fallback availability | **‽** no provider-side carbon fallback was verified. GSI is not an equivalent established CO2eq fallback; product caching remains necessary. | **‽** no provider-side fallback or equivalence to Electricity Maps was verified; no SLA is offered by the public test path. |

### Evidence counts

| Provider | ✓ | ~ | ‽ | Total |
|---|---:|---:|---:|---:|
| Electricity Maps | 6 | 5 | 2 | 13 |
| GrunStromIndex | 2 | 6 | 5 | 13 |
| **Combined (not a score)** | **8** | **11** | **7** | **26** |

## Native, derived and unverified capabilities

### Electricity Maps

- **Provider-native/documented:** German zone configuration; real-time carbon intensity; consumption-based flow-traced intensity; direct or lifecycle emission-factor choices; hourly delivery; 5-/15-minute delivery as an offered capability; forecasts typically up to 72 hours.
- **Commercial/custom, not demonstrated here:** 5-/15-minute DE access, extended history beyond three months, forecast access and their final price.
- **Derived product work still required:** any 15-minute intervals not delivered natively by the subscribed endpoint; the remaining 96 hours beyond a 72-hour source forecast; the complete 168-hour product forecast. Such values must be labelled modelled/interpolated rather than provider-native.
- **Unverified:** successful current DE response, exact timestamp/null/estimated fields, actual DE cadence, complete 24-month history and any native 168-hour forecast.
- **Terms blocker to resolve, not work around:** E4 section 3 prohibits use of the data to train, fine-tune or validate ML models without prior written consent. This directly affects the planned learning/backtesting path. ETL/data-connector delivery to third parties and external unmodified/derived data also require the applicable rights/consent; REQ-030 must not be assumed covered.

### GrunStromIndex

- **Observed:** anonymous postcode forecast with hourly start/end boundaries and 102 slots over about 101 hours.
- **Not equivalent:** the only populated carbon field in the inspected first record was `co2_g_oekostrom=42`; `co2_avg` and `co2_g_standard` were null. A green-electricity field or GSI percentage cannot be substituted for German grid CO2eq intensity.
- **Derived/unverified:** all quarter-hour values would be derived; hours beyond the observed forecast require a product model. No 24-month history, national zone, numeric rate limit or production commitment was established.

## Requirement comparison

- **REQ-002 (24-month history):** neither candidate proves at least 17,520 consecutive hourly German CO2eq values. Electricity Maps has a documented path to custom extended history and annual CSV products, but their DE coverage/completeness and licence for this product remain to be tested and clarified. GSI has no evidenced 24-month contract.
- **REQ-003 (current updates):** Electricity Maps documents real-time data and `/latest`, but the key requirement prevented live verification. Its publication cadence and preliminary/refetch behaviour must be preserved rather than treating poll frequency as source cadence. GSI does not provide the required evidenced grid-average field.
- **REQ-004 (168-hour carbon outlook):** Electricity Maps' documented 72-hour typical maximum and GSI's observed roughly 101-hour response do not supply 168 hours. A product model must fill the remainder or the whole horizon. DEC-005 requires 672 UTC quarter-hour intervals; no native 15-minute/672-interval source series is verified. Source-native, interpolated and model-predicted values must remain separately labelled.
- **REQ-028 / DEC-007:** these concern wind/solar generation and the full generation mix, not a carbon-intensity feed. Neither carbon candidate closes the separate direct 168-hour national wind/solar MW gap, and neither changes the accepted full-mix requirement.
- **REQ-006/030 interaction:** Electricity Maps' ML-training/validation prohibition and external redistribution/ETL restrictions need explicit contractual resolution before its data can safely be assumed usable for the approved product architecture.

## Provider/integration options for the Owner (no selection)

| Option | Integration shape | Benefits | Trade-offs / preconditions |
|---|---|---|---|
| 1: Electricity Maps evaluation, then hybrid forecast if contracted | Owner-authorized 14-day test; source values up to the verified subscribed horizon, product model for the remaining horizon | Best-established German zone, CO2eq methodology and units; real-time plus up-to-72-hour forecast path | Key/registration, real-time list price EUR 6,000/country/year excluding VAT plus unknown forecast/history cost; ML/external-use consent and 24-month coverage must be resolved. |
| 2: Electricity Maps only for observations/history; fully internal 168-hour forecast | Use `/latest` and an authorized history product as model inputs; do not depend on a provider carbon forecast | Avoids the 72-hour ceiling as an external dependency; preserves one carbon semantics for training and observations | Still needs key, extended-history proof, cadence tests and ML/external-use rights; all 672 forecast intervals are product-predicted/derived. |
| 3: DEFER provider selection / seek another source | Do not integrate either candidate now | Appropriate if unrestricted/no-cost use or a native 168-hour external feed is mandatory | Carbon gap remains open. GSI is only a possible separate regional renewable signal, not a verified substitute; a further candidate requires a new bounded authorization. |

**Research recommendation for the next step only:** if commercial terms are potentially acceptable, evaluate Electricity Maps under option 1 or 2 after the Owner supplies a test token and obtains the required rights clarifications. The evidence does not support selecting GSI as the required CO2eq provider or treating it as an equivalent fallback. Otherwise DEFER; no production provider recommendation is made.

## Exact remaining integration checks and Owner actions

1. **Owner registration/key action:** if option 1 or 2 is to proceed, the Owner creates the Electricity Maps 14-day test account/token and stores it as a secret. Do not place it in research files or URLs. No registration was performed here.
2. **Owner contract action:** before production or model training, obtain written confirmation covering (a) ML training/fine-tuning/validation, (b) internal ETL and persistence of 24 months of observations, (c) external authorized forecast consumers under REQ-030, (d) derived versus unmodified values and attribution, and (e) retention after trial/termination.
3. **Owner commercial action:** request one quote for DE lifecycle CO2eq with required history, forecast and 15-minute granularity. The public real-time-only price is not a verified total cost. Decide whether paid/custom access is authorized; none was used here.
4. **Current contract test with the token:** call `GET https://api.electricitymap.org/v3/carbon-intensity/latest?zone=DE` with the authentication header. Assert successful DE identity, numeric gCO2eq/kWh, lifecycle-versus-direct field/parameter, UTC timestamp, source/estimation markers and observed age. Repeat only at the planned update interval to measure actual cadence.
5. **Forecast contract test:** call the documented `/v3/carbon-intensity/forecast?zone=DE` with the same semantics. Record first/last timestamps, interval count, native resolution, nulls and estimation flags. Do not infer 168 hours from the endpoint name; verify the actual maximum and label the product-modelled remainder.
6. **Granularity test:** compare hourly and any trial-enabled 15-minute response for the same small window. Only matching, provider-delivered quarter-hour values may be called native; interpolation or model output must be labelled derived.
7. **History boundary tests:** make small, bounded requests around 2024-11-01 and 2026-10-31 using the authorized history endpoint/product. Confirm units, zone, UTC, emission-factor type and availability before any later separately authorized backfill. Then prove all 17,520 required hourly values, including DST/null/duplicate checks; no bulk download was performed in this research.
8. **Terms/rate operational checks:** archive the applicable contract/version, default or contracted request limit, 429 behaviour and attribution text. Test caching/backoff without deliberately exceeding limits.
9. **Fallback checks:** keep carbon-provider outage handling in the product cache and REQ-027 path. Do not switch silently to GSI percentages or `co2_g_oekostrom`; any alternative must independently pass the same CO2eq contract checks.

## Official evidence register

All URLs were accessed on 2026-11-01. Queries are complete and intentionally bounded.

- **E1 — Electricity Maps pricing:** https://www.electricitymaps.com/pricing . Real-time carbon intensity units and EUR 6,000/country/year hourly price, custom forecast price, 14-day trial, custom finer granularity, three-month trailing history and custom extended history.
- **E2 — Electricity Maps methodology:** https://www.electricitymaps.com/methodology . Consumption/location-based flow tracing, lifecycle/direct factors, granularity, preliminary/estimated semantics and typical forecast horizon up to 72 hours.
- **E3 — Electricity Maps API product page:** https://www.electricitymaps.com/platform/api . Carbon-intensity signal, `/past`, `/past-range`, `/history`, `/latest`, `/forecast`, zone/datetime/granularity/emission-factor parameters and Playground test-token path.
- **E4 — Electricity Maps Terms of Service, last updated 2026-03-24:** https://www.electricitymaps.com/terms-of-service . Sections 2-5 and 11: permitted use, external/ML/ETL restrictions, attribution, trial deletion, account/token requirement, 150 requests/minute default and VAT treatment.
- **E5 — official Electricity Maps DE zone configuration:** https://raw.githubusercontent.com/electricitymaps/electricitymaps-contrib/master/config/zones/DE.yaml . `country: DE`, `country_name: Germany`, `zone_name: Germany`, timezone, sources and direct/lifecycle factors. This establishes zone identity/configuration, not a successful commercial API response.
- **Q1 — targeted Electricity Maps current query without credentials:** https://api.electricitymap.org/v3/carbon-intensity/latest?zone=DE . HTTP 401 `Invalid auth-token`, with instructions to provide an authentication header. Stopped; no live value or authenticated retry claimed.
- **F1 — official Corrently public API overview:** https://corrently.io/books/corrently-energy-apis/page/offentliche-corrently-apis . GSI hourly forecasts and g/kWh claim, postcode locality, CO2 Advisor/Meter 24-hour forecasts, and token authentication statement.
- **F2 — official Corrently developer journey, dated 2026-08-09:** https://corrently.io/books/corrently-energy-apis/page/developer-journey-corrently-energy-apis-testen-und-integrieren . Free test-token path and explicit absence of public production price/SLA/contract commitments.
- **F3 — official Corrently fair-use policy:** https://corrently.io/books/stromdao-gmbh/page/fair-use-policy . Qualitative fair-use and possible key requirements, no numeric public request quota, and no availability warranty.
- **Q2 — one bounded public GSI sample:** https://api.corrently.io/v2.0/gsi/prediction?zip=10115 . Returned Berlin postcode hourly forecast boundaries from 2026-11-01T17:00Z through 2026-11-05T22:00Z, `CC BY-NC-SA 4.0`, tokenless-use deprecation warning, and carbon fields as described above. No historical or second-endpoint attempts were made.

## Actual versus handoff estimate

| Dimension | Handoff estimate | Actual |
|---|---|---|
| Duration | M (hours) | One bounded research session; elapsed time was not instrumented, so no numeric duration is claimed. |
| Token cost | ~EUR 2-4 | Actual token charge is unavailable to the Researcher; no measured cost is claimed. |
| Server/provider cost | EUR 0 for public bounded endpoints | EUR 0; only public unauthenticated documents/samples were called. No registration, paid or bulk call. |
| Main uncertainty | Forecast/history access and key requirements | Confirmed Electricity Maps key requirement and 72-hour documented forecast limit; 24-month completeness, actual DE cadence/schema and final custom cost remain gaps. |
