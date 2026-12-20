# Module Design, Test and Integration — MVP

## 1. Implemented boundaries

The current fixture-backed MVP implements all seven SUB boundaries under `src/`: typed Open-Meteo/Energy-Charts/carbon fixture adapters and replaceable adapter classes (SUB-001), transactional/idempotent SQLite (SUB-002), an independently callable 672-interval forecaster (SUB-003), 24 metrics plus explicit retain/replace policy (SUB-004), FastAPI UI/external APIs and lifecycle (SUB-005), React/Vite/TypeScript/ECharts exploration (SUB-006), and common backend/frontend OCI images with configuration-only local/cloud profiles (SUB-007). R2 vehicle, optimizer and active-charging code is absent.

All data is deterministic recorded/derived development data. `data_mode=fixture_derived_not_live`, source/origin fields and `cbpf` import/export labels are retained. No provider call, live Electricity Maps response, deployment or quality promise is made.

## 2. Executed evidence

Environment: Windows 11 10.0.26300, Python 3.12.10, Node 20.18.0/npm 10.8.2. Dependencies were installed from package registries into ignored `.venv-sef`/`node_modules`.

- Backend: `cd src/backend && .venv-sef/Scripts/python -m pytest -s` → **17 passed, 1 warning in 10.18 s**. Warning: Starlette `TestClient`/`httpx` deprecation.
- Frontend: `cd src/frontend && npm test -- --run` → **4 passed in 12.40 s** (one file).
- Production build: `cd src/frontend && npm run build` → **PASS in 18.39 s**, 608 modules; output JS 1,202.73 kB (398.34 kB gzip). Vite warns that a chunk exceeds 500 kB.
- TC-010 transcript from final backend run: `hardware=Windows-11-10.0.26300-SP0 processor=Intel64 Family 6 Model 140 Stepping 1, GenuineIntel elapsed_seconds=0.188116`. This is local evidence only, not the specified Pi/2-vCPU reference.
- TC-017 uses an actual `uvicorn` subprocess on an ephemeral localhost port, stops it, restarts it and retrieves the fixture forecast. The application route inventory contains no UI, vehicle, charging or optimizer endpoints.
- `docker --version` → `docker: command not found`; no container build/run was possible.

## 3. TC-001..018 result record

| TC | Result | Executed current evidence / boundary |
|---|---|---|
| TC-001 | PASS | `test_ingestion_persistence.py::test_tc001_weather_complete_interpolation_refresh_and_large_gap`: 504 samples, three locations, 3-hour derivation, larger-gap failure. |
| TC-002 | PASS | `...::test_tc002_full_24_month_history_carriers_cbpf_and_conversion`: 17,520 hours per required series, carriers, flows and conversion. |
| TC-003 | PASS | `...::test_tc003_carbon_history_fixture_labels_and_empty_failure`: 17,520 fixture hours, derived labels, empty failure. |
| TC-004 | PASS | `...::test_tc004_transactional_idempotent_history_and_incomplete_rejection`. |
| TC-005 | PASS | `...::test_tc005_hourly_next_day_prices_and_missing_carrier`. |
| TC-006 | PASS | `...::test_tc006_current_carbon_once_and_typed_outage`; fixture outage only. |
| TC-007 | PASS | `...::test_tc007_replay_persisted_updates_and_explicit_empty_read`. |
| TC-008 | PASS | `test_forecast_learning.py::test_tc008_complete_prices_co2_origins_bands_and_retail_config`. |
| TC-009 | PASS | `test_api.py::test_tc009_ui_api_complete_exact_interval_and_typed_missing`. |
| TC-010 | PASS | CHG-015: actual Raspberry Pi 5 Model B Rev 1.1, 4 CPU/8 GB, fixture_bundle 0.201597 s < 10 s; BKL-004 closed. |
| TC-011 | PASS | `...::test_tc011_exact_24_metrics_and_recent_weighting`: exactly 24 metrics and strict recent-weight ordering. |
| TC-012 | PASS | `...::test_tc012_explicit_policy_retain_replace_and_evidence`; test policy only, no universal target. |
| TC-013 | DEVICE GAP | Four Vitest/jsdom tests passed for all 672 values, distinguishable series, exact inspection, empty windows and incomplete rejection. No physical PC/Android browser layout validation; BKL-003. |
| TC-014 | PARTIAL / ENV GAP | CHG-015: ARM64 Pi 5 linux/arm64 images, healthy/up services and LAN forecast/UI/controlled-denial journeys PASS; identical-digest x86_64/cloud journeys remain BKL-005. |
| TC-015 | PASS | `test_forecast_learning.py::test_tc015_complete_wind_solar_and_derivation_labels`. |
| TC-016 | PASS | `...::test_tc016_forecast_module_is_independent_and_complete`. |
| TC-017 | PASS | `test_lifecycle.py::test_tc017_actual_service_start_stop_restart_forecast_only`. |
| TC-018 | PASS | `test_api.py::test_tc018_external_keys_disabled_revoked_limits_openapi_and_no_leakage`. |

Totals: **16 PASS, TC-013 physical-browser gap, TC-014 partial with x86_64/cloud gap**. Phase 07 integration is included here; `07-integration/integration.md` is only a pointer.

## 4. BKL-002 live integration update (CHG-014)

Targeted public live evidence is recorded in `research/2026-11-01-bkl002-live-provider-verification.md`: three Open-Meteo responses proved 168 hours and required units at all locations; bounded Energy-Charts power/cbpf/next-day-price responses proved PT15M envelopes and units. Electricity Maps was not called because no token is configured.

Recorded-payload tests cover live schema/UTC/unit/cbpf/next-day handling, caching, 13:15 route selection and last-good failure behavior. Actual configured source labels are covered in API/UI tests. A real `SEF_DATA_MODE=live` uvicorn smoke initially exposed naive Open-Meteo UTC timestamps; the minimal adapter fix and regression test were applied. Attempt 2 returned ready health and all five series with 672 values under `live_weather_market_derived_co2`; the process was stopped and awaited. Final commands/results: backend `pytest` **21 passed, 1 warning in 29.11 s**; frontend `npm test -- --run` **5 passed in 10.29 s**; `npm run build` **PASS, 608 modules in 20.94 s** with one chunk-size warning. BKL-002 remains blocked only on Electricity Maps token/rights and complete continuous 24-month live-history proof.

## 5. Raspberry Pi deployment and performance (CHG-015)

Coordinator evidence for clean commit/remote `92ca459`: official Docker 29.9.2 and Compose 5.7.0 on Debian 12 ARM64; Raspberry Pi 5 Model B Rev 1.1, 4 CPU/8 GB. Both images were built for linux/arm64; backend was healthy and frontend up. LAN `/health` returned ready and `live_weather_market_derived_co2`; LAN UI returned HTTP 200. The API returned all five series with 672 values, `current` refresh and 900-second intervals. Disabled external access with a valid key returned 403 without secret leakage. `fixture_bundle` completed in **0.201597 s**, closing BKL-004. Identical-digest x86_64/cloud journeys remain open in BKL-005.

## 6. Forecast help redeployment (CHG-017)

Coordinator evidence: Pi fast-forward `92ca459..8e825c2`, remote/HEAD clean; frontend rebuilt and up, backend still healthy. LAN health remains `live_weather_market_derived_co2`; all five API series contain 672 values. Produced `/usr/share/nginx/html/assets/index-B7gjPHu4.js` contains `Hilfe zur Wochenprognose` and `Erzeugung (MW)`. This verifies deployed asset content and LAN responses, not physical-browser behavior; BKL/BEH are unchanged.

## 7. Tibber retail deployment (CHG-019)

Coordinator evidence: fast-forward `8e825c2..1e72f8e`, clean remote/HEAD; backend rebuilt/healthy and frontend rebuilt/up. LAN health remains `live_weather_market_derived_co2`; all five series contain 672 values. The first API exchange/retail pair differs by exactly **31.545687 ct/kWh**, and produced `index-Dsr65T8y.js` contains `18.64 Steuern`. This is deployment/API/asset evidence, not a universal tariff or physical-browser claim.

## 8. Seasonal-model deployment (CHG-030)

Coordinator evidence for clean `783341c` (predecessors `91d9a8a`, `24383a0`, `f682587`): backend healthy, frontend up, live health ready/current, all five series with 672 values. Calibration/load_price are configured_unverified, co2_guard is insufficient_data, and storage is none. CO2 ranges from 11.248261 to 708.103239 without an artificial floor; retail offset is 31.545687 ct/kWh. Pi 5 live generation completed in **2.982369 s <10 s**. Named volume `src_sef-data` preserved one forecast across recreate. Deployment findings BKL-014 incomplete history, BKL-015 permanent initial failure and BKL-016 persisted last-good are fixed and closed; retry and restore work. No Pi training activation, continuous 24-month history, Electricity Maps or physical-browser claim is made.

## 9. Seasonal price-history activation (CHG-032)

Coordinator evidence for deployed `045f41d`: public history verified by SHA256 `869bfb433e8cc7d3b5296e693ca196ffdcc1bf724c765987b5e153bd149076be` was imported with backup before merge, resulting in 949,553 raw rows, 7 candidate models and 1 preserved Pi forecast. `load_price_version=load-price-20261104T060000Z`, status active. Estimated prices contain 605 points and 241 unique values, with zero constant-8 (previously 601), minimum 0 and maximum 19.832004; all five series have 672 values. BKL-017 is closed. Negative/zero-price behavior remains a model limitation, not an accuracy guarantee.

## 10. Merit order and graph consistency (CHG-037)

Independent BKL-018/019 review passed with 42 backend and 8 frontend tests before the capacity fix. Final verification passes **44 backend tests, 8 frontend tests and the production build**. Deployed `baf82a4` has healthy backend/up frontend and seven series of 672 values including load and residual-load. Active `merit-order-20261105T220000Z` is present. Wind max is 34375.62414 instead of 383706 MW; residual min/max is 4616.142857/51661.32499 instead of −326802 MW. Negative/clamped-zero count is zero, and two recommendation windows replace the misleading 19-hour block. Retail points contain exchange, supplier, net_energy, fixed_net, subtotal, 19% VAT and gross components. This is implementation/deployment consistency evidence, not forecast accuracy or physical-browser validation.

## 11. Price anchor and Munich components (CHG-040)

Actual `fc90e70` is healthy/up with merit order active. Source 22:45 is 27.326; the first 23:00 estimate is 21.166306 instead of about 6, proving the pre-loop anchor. Exact retail evidence is exchange 24.725 + supplier 2 + fixed_net 13.856 = net_subtotal 40.581, VAT 7.71039 and gross 48.29139. Zero-exchange add-on is 18.86864 and exchange-20 gross is 42.66864; the earlier chat values were 0.0012 too high. Retail-minus-exchange includes VAT on exchange and is not constant. Final backend 45/frontend 8/build PASS. BKL-020 is closed without an accuracy or physical-browser claim.
