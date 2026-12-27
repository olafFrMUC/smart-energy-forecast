# Architecture

## 1. Scope and boundaries

This is the current MVP architecture for REQ-001..007, REQ-019, REQ-028..030 and architecture-binding REQ-023. It supersedes the transferred SUB/IF fragments. R2 vehicle, charging, history and active-control modules are not designed here. Forecast-view charging windows are recommendation-only annotations, not charging control or an R2 optimizer.

Python/FastAPI, SQLite behind a persistence abstraction, React/Vite/TypeScript/ECharts and common OCI images follow DEC-010..013. Forecasting libraries remain replaceable. All timestamps are UTC; the product horizon is 672 consecutive 15-minute intervals. `source_copy`, `derived` and `estimated` origins are retained. Signed `cbpf` physical flow is converted into separate, labelled import/export series. Electricity Maps access, rights and capabilities are unverified: development uses recorded current/history fixtures and explicitly labelled derived carbon data, never a claim of live carbon access.

## 2. Submodule register

### SUB-001 - Source ingestion
Own scheduled acquisition, validation, UTC normalization and gap handling for weather, market/grid and carbon observations through replaceable provider adapters. It owns no persistence or forecasting.

### SUB-002 - Time-series persistence
Own SQLite migrations, transactional time-series/configuration storage and the repository abstraction used by ingestion, forecasting and learning. It owns no provider protocol or model logic.

### SUB-003 - Weekly forecast generation
Own the independently callable 168-hour wind/solar-MW, exchange/end-customer-price and entirely internal CO2 forecast, including origin labels, bands and forecast-view window annotations. It owns no training, HTTP authentication or UI.

### SUB-004 - Forecast learning and activation
Own observed-versus-forecast metrics, sliding-window retraining and explicit model-quality-policy evaluation with atomic retain/replace behaviour. It owns no source ingestion or serving.

### SUB-005 - Forecast application service
Own the independent FastAPI lifecycle, UI read endpoint and controlled external forecast endpoint. It composes SUB-003 but does not require the UI, a charging optimizer or a vehicle connector.

### SUB-006 - Forecast web UI
Own the React/ECharts weekly exploration view, exact-interval inspection, series/window display and responsive interaction on the accepted Windows/Linux PC and Android browser references. It owns no forecasting.

### SUB-007 - Portable product packaging
Own common image build/configuration, database migration startup and local/cloud runtime profiles for x86_64 and ARM64. Environment differences are configuration only; no environment-specific product implementation is permitted.

## 3. Interface register

Common scalar shapes are `datetime` (RFC 3339 UTC), `decimal`, `float`, `int`, `string`, `boolean` and arrays. `Origin = source_copy | derived | estimated`. Contract errors use `{code:string, message:string, details:object}`; no error includes credentials. Empty, partial and error semantics below are normative.

### IF-001 - Open-Meteo weather adapter
- **Parties/version:** SUB-001 to a replaceable Open-Meteo adapter; weather contract `v1`.
- **Request/response:** `WeatherRequest{locations:Location[], hours:168}` to `WeatherSample[]{location_id, ts:datetime, radiation_wm2:float, wind_100m_ms:float, temperature_2m_c:float, cloud_cover_pct:float, origin:Origin}`.
- **Error/empty/partial:** `provider_unavailable` and `schema_error` are typed errors. An empty required series fails the refresh. Complete locations remain usable when another location fails; missing required locations are reported. Gaps of 1–3 h are linearly interpolated and labelled `derived`; larger gaps are not silently filled.

### IF-002 - Energy-Charts market/grid adapter (with SMARD.de fallback)
- **Parties/version:** SUB-001 to a replaceable Energy-Charts adapter, wrapped by `FallbackMarketAdapter` with token-free `SmardLiveAdapter` (SMARD.de / Bundesnetzagentur, CC BY 4.0) on `provider_unavailable`; market contract `v1`.
- **Request/response:** `MarketQuery{start:datetime, end:datetime, series:string[]}` to `MarketPoint[]{ts, series, carrier:string|null, value:decimal, unit:MW|EUR_MWH, source_field:string, origin:Origin}`. `series` covers load, each source-available German carrier, import, export and day-ahead price; import/export use labelled `cbpf` semantics. SMARD.de fallback converts quarter-hour `MWh/15min` energy values via `× 4.0` to `MW`, leaves `day_ahead_price` (`4169`) in `EUR_MWH`, omits unavailable cross-border `cbpf` / optional `nuclear`, skips lagging `solar` gaps without fabricating zeros, and adds an explicit fallback attribution in `source_limitations`.
- **Error/empty/partial:** `provider_unavailable`, `schema_error` and `missing_required_series` are typed. Empty required carrier sets fail. A partial update is marked failed and never substituted with fabricated values. Source-unsupported imports/exports require a recorded verified limitation; other missing required carriers fail. Fallback triggers strictly on `provider_unavailable`; `schema_error` is propagated.

### IF-003 - Carbon observation adapter
- **Parties/version:** SUB-001 to interchangeable Electricity Maps, recorded-fixture and derived-development adapters; carbon contract `v1`.
- **Request/response:** `CarbonQuery{start:datetime, end:datetime}` to `CarbonPoint[]{ts, co2_g_kwh:decimal, origin:Origin, source:string}`. Live mode is current/history only; fixture/derived modes are visibly labelled and never represented as Electricity Maps responses.
- **Error/empty/partial:** `access_unverified`, `provider_unavailable` and `schema_error` are typed. Empty history fails initial backfill; partial ranges return only validated points plus an incomplete status. Development continues through fixtures/derived data without asserting live access or rights.

### IF-004 - Persistence repository
- **Parties/version:** SUB-002 to SUB-001, SUB-003 and SUB-004; repository contract `v1`.
- **Request/response:** typed `append_points`, `replace_forecast`, `load_range`, `load_config`, `save_metrics` and `get/set_active_model` operations. Keys include series/location, UTC timestamp and model version; values retain IF-001..003/IF-005 units and origins. Writes are transactional and idempotent.
- **Error/empty/partial:** `integrity_error`, `migration_error` and `unavailable` are typed. Reads with no rows return `[]`; required-history callers treat that as failure. Partial batches do not commit as complete. Duplicate keys do not create duplicate observations. SQLite is initial; later dialects must satisfy the same contract.

### IF-005 - Independent forecast module boundary
- **Parties/version:** SUB-005 to SUB-003; forecast contract `v1`, also used by SUB-004 for model evaluation.
- **Request/response:** `ForecastInput{issued_at, weather:WeatherSample[], history:MarketPoint[], carbon:CarbonPoint[], config:PriceConfig, model_version:string}` to `ForecastBundle{issued_at, interval_seconds:900, exchange_ct_kwh:ForecastPoint[672], retail_ct_kwh:ForecastPoint[672], co2_g_kwh:ForecastPoint[672], wind_mw:ForecastPoint[672], solar_mw:ForecastPoint[672], recommended_windows:Window[], model_version:string}`. Every point has UTC `ts`, numeric `value`, `origin`; price predictions may carry `p10`/`p90`. Windows contain UTC `start`/`end` and are recommendations only.
- **Error/empty/partial:** `insufficient_input` and `model_error` are typed. No empty or partial bundle is presented as complete; missing required 15-minute intervals fail. Known published prices remain exact at source resolution, while converted/predicted values are labelled.

### IF-006 - UI forecast read API
- **Parties/version:** SUB-006 to SUB-005; HTTP JSON `/api/v1/forecast`, UI contract `v1`.
- **Request/response:** `GET` with optional RFC 3339 `issued_at` returns the complete IF-005 `ForecastBundle`; an optional `ts` selects its exact interval without changing stored values.
- **Error/empty/partial:** `404 forecast_not_found`, `422 invalid_interval` and `503 forecast_unavailable` carry the common error shape. No cached/partial response is labelled current or complete. An empty `recommended_windows` array is valid; empty required series are not.

### IF-007 - Controlled external forecast API
- **Parties/version:** authorised external clients to SUB-005; HTTP JSON `/api/v1/external/forecast`, external contract `v1`, OpenAPI-documented.
- **Request/response:** fixed owner-configured API key in `X-API-Key`; success is `200` with `issued_at`, horizon and the three complete IF-005 exchange/retail/CO2 series including timestamps, units and origins. Keys are referenced through secret configuration, never logged; the fixed set supports explicit revocation/rotation and per-key abuse limits. No public-unauthenticated mode exists.
- **Error/empty/partial:** `401` for absent/invalid keys, `403` when external access is disabled, `429` for configured abuse-limit rejection and `503 forecast_unavailable`. Empty/partial forecasts are not returned as success. Success and denial bodies contain neither credentials nor vehicle movement/consumption payloads.

### IF-008 - Portable runtime profile
- **Parties/version:** owner/deployment tooling to SUB-007; OCI image and runtime profile contract `v1`.
- **Request/response:** one versioned image set plus `RuntimeConfig{profile:local|cloud, database_url, secret_refs, external_access_enabled}`; health/migration status is `starting|ready|failed`. The same image digests run on x86_64, ARM64 Raspberry Pi 4/5 and the selected cloud environment.
- **Error/empty/partial:** invalid/missing required configuration yields `failed` with a typed startup error; failed migrations prevent readiness. Empty optional configuration uses only documented defaults. Partial environment support is reported, never hidden by environment-specific code or a different product image.

## 4. Requirement allocation

| REQ-### | SUB-### | IF-### |
|---------|---------|--------|
| REQ-001 | SUB-001 | IF-001 |
| REQ-002 | SUB-001 | IF-002 |
| REQ-002 | SUB-001 | IF-003 |
| REQ-002 | SUB-002 | IF-004 |
| REQ-003 | SUB-001 | IF-002 |
| REQ-003 | SUB-001 | IF-003 |
| REQ-003 | SUB-002 | IF-004 |
| REQ-004 | SUB-003 | IF-005 |
| REQ-004 | SUB-005 | IF-006 |
| REQ-005 | SUB-003 | IF-005 |
| REQ-006 | SUB-004 | IF-004 |
| REQ-007 | SUB-004 | IF-004 |
| REQ-019 | SUB-006 | IF-006 |
| REQ-023 | SUB-007 | IF-008 |
| REQ-028 | SUB-003 | IF-005 |
| REQ-029 | SUB-003 | IF-005 |
| REQ-029 | SUB-005 | IF-005 |
| REQ-030 | SUB-005 | IF-007 |

> **Diagram:** The maintained Mermaid overview lives in `README.md` under *Architecture & Stack*; CI verifies that its `SUB-###` and `IF-###` IDs match this document.
