# System Validation — R1 MVP Smoke

## 1. Boundary and result

Executed on 2026-11-01 against the local deterministic fixture/derived implementation. **10 R1 requirements PASS the local fixture MVP smoke; REQ-019 is PARTIAL pending accepted physical-browser validation.** CHG-015 separately adds actual ARM64 Pi 5 live deployment and performance evidence. No live-CO2, physical-browser, x86_64/cloud or universal forecast-quality claim is included. Detailed commands and TC evidence are in Phase 06.

| REQ | Smoke result | Evidence and remaining boundary |
|---|---|---|
| REQ-001 | PASS (fixture) | TC-001: three locations, 168 UTC hours each, four fields, 1–3 h derivation and larger-gap error. Live Open-Meteo rights/capability: BKL-002. |
| REQ-002 | PASS (fixture) | TC-002..004: 24-month hourly market/carbon histories, all fixture carriers, labelled `cbpf`, idempotent SQLite. Live collection: BKL-002. |
| REQ-003 | PASS (fixture) | TC-005..007: current/next-day fixture updates, typed failures and replay without duplicates. Live schedules: BKL-002. |
| REQ-004 | PASS | TC-008/009: complete 672-interval exchange, configurable retail and internal CO2 outlook, UI read and origins/bands. |
| REQ-005 | PASS | TC-010/CHG-015: actual Raspberry Pi 5 Model B Rev 1.1, 4 CPU/8 GB, complete fixture_bundle 0.201597 s < 10 s; BKL-004 closed. |
| REQ-006 | PASS | TC-011: separate price/grid/CO2 MAE and RMSE at four horizons (24 metrics), recent-90-day weighting. |
| REQ-007 | PASS | TC-012: explicit test policy retains on controlling failure and atomically replaces when all controls pass; evidence persisted. |
| REQ-019 | PARTIAL | TC-013: four executed component tests prove 672-value series/windows/exact inspection and invalid states. Responsive physical Windows/Linux PC and Android browser journeys are not executed (BKL-003). |
| REQ-028 | PASS | TC-015: complete 672-interval internal wind-MW and solar-MW series, derived labels and unique UTC timestamps. |
| REQ-029 | PASS | TC-016/017: direct IF-005 use and actual forecast-only service start/stop/restart; no UI/vehicle/optimizer components. |
| REQ-030 | PASS | TC-018: OpenAPI, exact complete three-series response, invalid/revoked/disabled/limit 401/403/429 and no credential/vehicle payload leakage. |

## 2. Architecture-binding REQ-023 (not an R1 pass)

**PARTIAL (TC-014).** CHG-015 proves clean `92ca459` deployment on Raspberry Pi 5 ARM64 with linux/arm64 images, healthy/up services and LAN live forecast/UI/controlled-denial journeys. Identical-digest clean x86_64 and selected-cloud journeys remain unexecuted in BKL-005; Pi evidence does not prove those environments.

## 3. Open validation work

- BKL-002 (blocked): CHG-014 adds tested live Open-Meteo/Energy-Charts runtime and refresh evidence. Owner Electricity Maps token/ML/ETL/external-use rights and complete continuous 24-month live-history proof remain unresolved; CO2 is explicitly derived/estimated, not live.
- BKL-003: accepted physical PC/Android UI journeys.
- BKL-004: CLOSED by CHG-015; Pi 5 fixture_bundle 0.201597 s < 10 s.
- BKL-005: identical-digest x86_64/cloud journeys remain; ARM64 Pi 5 PASS.

## 4. Actual live-runtime smoke

On 2026-11-01, a local `SEF_DATA_MODE=live` uvicorn process returned `/health` ready and `/api/v1/forecast` with `live_weather_market_derived_co2`, `refresh_status=current`, and exactly 672 values in each of the five required series. `issued_at` was `2026-11-01T22:00:00Z`; both source limitations remained visible. The first attempt found and fixed naive Open-Meteo UTC timestamp handling; the second passed and the process was terminated and awaited. This proves the local live weather/market runtime only, not live CO2, full history or physical-browser behavior. CHG-015 subsequently adds actual Pi 5 ARM64 deployment evidence.

## 5. Deployed forecast help evidence (CHG-017)

The deployed application is clean `8e825c2` after fast-forward from `92ca459`; frontend rebuilt/up and backend healthy. LAN health/API remain live weather/market with all five 672-value series. The produced asset `index-B7gjPHu4.js` contains the German help heading and `Erzeugung (MW)`. No physical-browser validation is inferred; BKL-003 and all register counts remain unchanged.

## 6. Deployed Tibber reference evidence (CHG-019)

The deployed application is clean `1e72f8e` after fast-forward from `8e825c2`; backend healthy and frontend up. Live health/API retain derived CO2 and all five 672-value series. The first exchange/retail pair proves the exact 31.545687 ct/kWh configured offset; produced JS contains `18.64 Steuern`. This validates only the supplied configurable your-city reference deployment, not universal Tibber tariffs or physical-browser behavior.

## 7. Seasonal models on Raspberry Pi (CHG-030)

The actual clean `783341c` deployment has healthy backend/up frontend, ready/current live health and all five 672-value series. Calibration/load_price are configured_unverified, co2_guard insufficient_data and storage none. CO2 min/max is 11.248261/708.103239 without floor, retail offset 31.545687, and Pi 5 live generation is 2.982369 s <10 s. Named volume `src_sef-data` preserves one forecast across recreate; retry and persisted last-good restore work after BKL-014..016 fixes. These are deployment and availability results, not a Pi training activation, 24-month proof, Electricity Maps access or physical-browser sign-off.

## 8. Seasonal price history on Raspberry Pi (CHG-032)

Actual `045f41d` deployment has verified history import with backup before merge and SHA256 `869bfb433e8cc7d3b5296e693ca196ffdcc1bf724c765987b5e153bd149076be`: 949,553 raw rows, 7 candidate models and 1 preserved forecast. Active `load-price-20261104T060000Z` produces 605 estimated points with 241 unique values and no constant-8 (previously 601), min 0/max 19.832004; all five 672-value series remain. This closes BKL-017 without a price-quality guarantee; negative/zero-price behavior remains a limitation and 24-month/EM/physical-browser claims remain excluded.

## 9. Merit order and graph consistency on Raspberry Pi (CHG-037)

Actual `baf82a4` is healthy/up with seven 672-value series including load/residual-load and active `merit-order-20261105T220000Z`. Live wind_max is 34375.62414 instead of 383706 MW and residual_min/max is 4616.142857/51661.32499 instead of −326802 MW, proving the capacity fix on the deployed system. Current negative/clamped-zero count is zero. Two recommendation windows replace the misleading 19-hour block. Retail details include exchange, supplier, net_energy, fixed_net, subtotal, 19% VAT and gross. Independent review passed 42/8; final backend 44/frontend 8/build PASS. BKL-018/019 are closed; BKL-002/003/005 remain for history/EM rights, physical-browser and x86_64/cloud journeys. No accuracy, Electricity Maps, continuous 24-month or physical-browser claim is made.

## 10. Price anchor and Munich components on Raspberry Pi (CHG-040)

Actual `fc90e70` is healthy/up with merit order active. Source 22:45=27.326 and first estimate 23:00=21.166306 instead of about 6 prove the pre-loop anchor. Live retail components are exchange 24.725, supplier 2, fixed_net 13.856, net_subtotal 40.581, VAT 7.71039 and gross 48.29139. Zero-exchange add-on is 18.86864 and exchange-20 gross is 42.66864; the earlier chat values were 0.0012 too high. Retail-minus-exchange includes 19% VAT on exchange and is not constant. Final backend 45/frontend 8/build PASS. BKL-020 is closed; BKL-002/003/005 remain. No accuracy, Electricity Maps or physical-browser claim is made.
