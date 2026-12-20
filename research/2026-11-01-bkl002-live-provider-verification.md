# BKL-002 bounded live-provider verification

Date: 2026-11-01. Public, bounded requests only; no paid or bulk calls and no secrets. Fixture remains the deterministic default.

## Open-Meteo — verified live

Three requests, one per configured location, to `https://api.open-meteo.com/v1/forecast` with hourly `temperature_2m,cloud_cover,shortwave_radiation,wind_speed_100m`, `forecast_hours=168`, UTC and m/s.

- All three returned exactly 168 timestamps from `2026-11-01T21:00` through `2026-11-08T20:00`.
- Units observed: °C, %, W/m² and m/s. First de_north values: 9.2 °C, 100%, 0 W/m², 4.52 m/s; de_south 4.1/98/0/3.38; de_west 10.5/100/0/0.60.
- Prior official terms evidence: CC BY 4.0 non-commercial free tier, attribution and published rate limits. No availability warranty is inferred.

## Energy-Charts — verified bounded live

Three requests total, one per endpoint, using the previously documented v2 API:

1. `public_power?country=de&start=2026-10-31T12:00Z&end=2026-10-31T12:15Z`: two PT15M records, MW, `available_from=2026-10-31T13:00:00+01:00`, `available_until=13:15`; load and the source carrier fields were present.
2. `cbpf` for the same bounded window: PT15M, GW, per-border physical flow. The adapter derives import/export from signed values, excludes the `sum` field from aggregation and converts GW to MW.
3. `price_next_day?bzn=DE-LU`: PT15M, EUR/MWh, 2026-11-02 00:00–23:45 Europe/Berlin; first values 250.96, 245.99 and 240.00 EUR/MWh.

Prior bounded old-boundary responses establish values at 2024-11-01 and 2026-10-31, **not continuous 17,520-hour completeness**. That full 24-month history remains unverified. Public licence evidence is CC BY 4.0; actual rate limits and attribution remain applicable.

## Electricity Maps — STOP / blocked

The existing environment token check returned `not_configured`; no Electricity Maps request was made. Owner token and explicit rights for ML training/validation, ETL/persistence, external API use and 24-month history are absent. Live CO2 access, history and rights remain unverified. Live runtime therefore labels internal carbon `derived-development-no-electricity-maps` and the bundle `live_weather_market_derived_co2`.

## Runtime and test evidence

Replaceable Open-Meteo/Energy-Charts live adapters validate envelopes, UTC and units. On-demand refresh uses four-hour weather caching, hourly market/carbon refresh and `price_next_day` at/after 13:15 Europe/Berlin. Failed later refreshes return the last good bundle with `stale_last_good`; initial live failure is unavailable, not fabricated live data. Normal tests use recorded payloads and never call providers.

Final runs after the real-runtime fix: backend **21 passed, 1 warning in 29.11 s**; frontend **5 passed in 10.29 s**; production build PASS, 608 modules in 20.94 s with the known chunk-size warning.

## Actual local live-runtime smoke

Attempt 1 started `SEF_DATA_MODE=live` uvicorn and reached `/health`, but `/api/v1/forecast` returned 503. A targeted diagnostic found `schema_error: Timestamp must include a timezone`: Open-Meteo returns naive ISO timestamps even with `timezone=UTC`. The adapter now appends `Z` to those explicitly UTC responses; the recorded test uses naive timestamps to guard this path.

Attempt 2 started uvicorn on `127.0.0.1:8765`, retrieved both endpoints, and passed: health `ready`, `profile=local`, `data_mode=live_weather_market_derived_co2`, `refresh_status=current`, `issued_at=2026-11-01T22:00:00Z`; each of exchange/retail/CO2/wind/solar contained exactly **672** values. Health retained both CO2 and 24-month limitations. The process was terminated and waited for (`uvicorn_stopped`, Windows return code 1 on termination). No bulk request or secret was used.

## Remaining BKL-002 blocker

**blocked:** Owner Electricity Maps token/rights and proof of a complete continuous 24-month required live history remain unresolved. Weather/market live integration and refresh behavior are implemented; this does not close those carbon/history gaps.
