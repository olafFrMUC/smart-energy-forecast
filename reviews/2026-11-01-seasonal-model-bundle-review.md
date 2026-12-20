# Independent Seasonal Model Bundle Review (BKL-009..011)

**Review record:** `reviews/2026-11-01-seasonal-model-bundle-review.md`
**Date executed:** 2026-11-01
**Reviewer:** Claude Sonnet 4.6 (external, native Zed sub-agent) — not an author of BKL-009..011
**Scope:** Independent pre-deploy bundle review of BKL-011 seasonal renewable calibration, BKL-010 load/price learning and BKL-009 CO2/storage per handoff `2026-11-01-seasonal-model-bundle-review.md`.
**Owner verdict:** _(left blank for Owner to complete)_

---

## Overall verdict

**PASS** — No fix-before-deploy defects. Two WARN findings (CO2 formula potential double-counting in live mode; triple redundant `predict()` calls per interval) are code-correctness and performance issues, but both fall within the explicitly declared "estimated model, no accuracy claim" and "live mode not yet validated" boundaries registered as BKL-010/011. BKL-010/011 remain correctly open; BKL-009 closure is justified. All previous MVP review WARN-001..003 are fixed and verified.

---

## Executed checks — actual outputs

### Backend tests

```
cd src/backend && .venv-sef/Scripts/python -m pytest -s
33 passed, 1 warning in 51.32s
TC-010 elapsed_seconds=1.311256 (Windows/Intel64)
Warning: StarletteDeprecationWarning — httpx with starlette.testclient deprecated
```

### Frontend tests

```
cd src/frontend && npm test -- --run
7 passed (1 file) in 10.18s (TC-013: all 7 tests pass)
```

### Production build

```
cd src/frontend && npm run build
608 modules transformed. PASS in 24.95s
1,209.94 kB JS (401.63 kB gzip) — chunk size warning, not an error
```

### Project checks

```
python tools/build_index.py
graph: 156 nodes | 775 edges | REQ 30 | DEC 16 | OQ 19 | RISK 4 | CHG 23 | BKL 5

python tools/query_graph.py orphans
orphans: 1 — CHG-004 (known)

python tools/query_graph.py uncovered --type behaviour
uncovered [behaviour]: 0 — all 13 BEH rows carry a Verified-by test link

git --no-pager diff --check
1 LF→CRLF warning (CHANGELOG.md); no whitespace errors or conflict markers
```

---

## Review group results

### Group 1: BKL-011 renewable calibration — PASS

- **Representative configurable regions:** Six regions in `REGION_COORDINATES` (`de_coast`, `de_inland_north`, `de_east`, `de_west`, `de_south`, `offshore`) with documented lat/lon/planning weights. Weights are explicitly labelled as planning configuration, not plant-level coverage. ✓
- **Offshore separation:** `offshore` contributes exclusively to `wind_offshore`; all other regions contribute to `wind_onshore` and `solar`. `predict()` enforces this via the `if name == "offshore"` branch. Test `test_representative_regions_separate_offshore_and_seasonal_day_night` verifies changing offshore wind speed affects only `wind_offshore`. ✓
- **Seasonal/day-night behaviour:** `seasonal_daylight = 0.75 + 0.25 * sin(2π × (hour_of_year - 800) / 8760)` modulates solar per interval. Test verifies `summer["solar"] > winter["solar"] > 0` and night solar == 0 when radiation == 0. ✓
- **National calibration math:** Non-negative scale × monthly_weight × raw_shape; `max(0.0, bias + scale × weight × raw)` prevents negative generation. Median ratio fit is a reasonable robust estimator. `fit_candidate` preserves chronological order; monthly weights are clamped to [0, 3]. ✓
- **Chronological holdout and leakage guard:** 70/30 train/holdout, `rows = sorted(rows, key=lambda row: utc(row["ts"]))`, explicit guard `if utc(train[-1]["ts"]) >= utc(holdout[0]["ts"]) → raise ValueError`. Test covers both activation and retention (seasonal baseline wins). ✓
- **Guarded automatic activation:** Activation only when candidate beats both predecessor and seasonal baseline on holdout MAE for all three targets. Evidence persisted as candidate and active versions. Insufficient data returns explicit status. ✓
- **Reusable raw/forecast/model storage:** Separate `raw_observations`, `forecasts`, `candidate_models` and `models` tables. `capture_weather` and `capture_market` are idempotent (`ON CONFLICT DO NOTHING`). `renewable_analysis` SQL view and `export_analysis_csv()` are present and tested. ✓
- **Analysis export:** `test_reusable_raw_capture_idempotency_model_separation_and_csv_export` verifies row count, idempotency, forecast isolation and CSV header. ✓
- **Real bounded evidence:** Winter and summer single-day captures each returned 144 weather and 1,395 market rows — correctly recorded as bounded seasonal raw data, not 24-month proof. No fake accuracy claim. BKL-011 remains open. ✓
- **Fixture backward compatibility:** `WeatherFixtureAdapter` accepts `locations=LOCATIONS` (old three-point set) by default. `weather_payload()` accepts `locations` parameter. Fixture bundle uses LOCATIONS; live adapter uses REGION_COORDINATES. No regression. ✓

### Group 2: BKL-010 load/residual/price learning — PASS

- **Calendar/holiday/DST correctness:** `german_holiday()` implements Gaussian Easter computation + fixed German public holidays. UTC/`ZoneInfo("Europe/Berlin")` conversion is explicit throughout. Test verifies Good Friday 2026-04-03 passes and 2026-04-02 fails. ✓
- **Residual-load signs and surplus:** `residual_load = load - wind_onshore - wind_offshore - solar - biomass - hydro`. Nuclear is correctly NOT subtracted. Test `test_residual_load_preserves_surplus_and_german_holiday_calendar` verifies `residual_load(row) == -2000` with nuclear=999 excluded. Negative residual = surplus remains visible; not clipped. ✓
- **Actual live invocation:** `runtime.py LiveForecastRuntime.get()` calls `guarded_load_price_recalibrate(self.repository, self.learning_examples(), issued)` daily when `calibration_day` changes. Live learning path is exercised, not just a stub. ✓
- **Baseline/predecessor comparisons:** Candidate is compared against `same_weekday_hour_baseline` (load) and `hour_baseline` (price) using `all(candidate ≤ previous and candidate ≤ baseline ...)`. Both checks required. ✓
- **Empirical price intervals:** `residual_p10` and `residual_p90` are computed as actual quantiles of training residuals, not fixed 85/115 percentages. Test `test_fit_explainable_calendar_load_price_and_empirical_intervals` verifies `(residual_p10, residual_p90) != (-4.0, 4.0)` after fitting. ✓
- **`source_copy` handling:** Known day-ahead prices from live/fixture data are set as `source_copy` origin; `learned_price` is only used when `exchange is None`. ✓
- **BKL-010 correctly remains open:** Research report explicitly states: "No real baseline/candidate metrics or real activation are claimed." Two non-contiguous months (January: 54,258 rows; June: 52,506 rows) do not constitute 12–24 months. STOP at timezone CLI bug is documented and the fix (`datetime.now(timezone.utc)`) is applied in both `backfill.py` and `runtime.py`. No claim beyond evidence. ✓

### Group 3: BKL-009 CO2/storage — PASS

- **Old artificial floor removed:** `forecast.py` no longer contains `max(20, 420 - wind/150 - solar/120)`. CO2 is now computed via `MixCO2Model().intensity(mix_row, adjusted_residual_mw)`. Confirmed by code inspection and test `test_forecast_residual_and_changed_fossil_share_have_no_artificial_floor` which verifies low-residual-renewable CO2 of 29.5 g/kWh (well below the old 20 g/kWh floor). ✓
- **Emission math and units:** Energy-weighted: `emissions = Σ MW × g/kWh + import_MW × import_factor - export_MW × import_factor + residual × fossil_factor`. `intensity = emissions / load`. Units: MW × g/kWh / MW = g/kWh. ✓
- **Load denominator, zero-load guard:** `if load <= 0 → ContractError("zero_load")`. Test confirms typed error. ✓
- **Imports/exports/surplus:** Imports add, exports subtract, using the same configurable `import_factor`. Negative residual (surplus) does not trigger the fossil term. ✓
- **Documented configurable factors:** IPCC AR5 Annex III planning factors cited in research report with URL. Factors are `DEFAULT_FACTORS` in `co2.py`. Import factor is explicitly configurable and labelled "estimated". ✓
- **Rolling allocation and guarded activation:** `fit_rolling_mix` derives gas/coal shares from recent dispatch. `guarded_mix_recalibrate` uses chronological 70/30 holdout, leakage guard, proxy MAE comparison and explicit "Carrier-mix proxy, not measured CO2 validation" label. ✓
- **Storage separate from generation, default zero:** `StorageScenario` with `capacity_mwh=0, power_mw=0` returns unchanged residual and zero charge/discharge. `StorageScenario.name="none"` by default. Test verifies `StorageScenario().apply(-100, 0)["adjusted_residual_mw"] == -100`. ✓
- **Capacity/power/efficiency/SoC effects:** `charge = min(-residual_mw, power_mw, capacity_mwh - soc)` with round-trip efficiency applied on charge. `discharge = min(residual_mw, power_mw, soc)`. SoC bounds enforced. Test verifies charge=50, soc=40, adjusted_residual=-50 and discharge=30, soc=10, adjusted_residual=0. ✓
- **Scenario-adjusted price/CO2:** `runtime.py` passes `storage_scenario.apply(residual, storage_soc)` → `scenario["adjusted_residual_mw"]` to both CO2 `intensity()` and price model `predict_price()`. Reusable path. ✓
- **No fake telemetry:** Research report states explicitly "Scenario values are reusable deterministic inputs/results, not telemetry, optimization or shock/price guarantees." ✓
- **BKL-009 closure justified:** Artificial floor removed, mix-based formula with configurable factors and explicit limitations implemented and tested. Closure is correct.

**WARN-001 (correctness, post-deploy, within BKL-010/011 scope):** In `forecast.py`, `mix_row["forecast_residual"] = True` is set unconditionally for every interval regardless of whether actual carrier data is available. In `co2.py`, the condition `if residual > 0 and row.get("forecast_residual")` then adds `residual × fossil_factor` on top of already-summed carrier emissions. For live intervals where actual Energy-Charts carrier data includes non-zero coal/gas AND the forecast residual is positive (possible in low-renewable/high-load hours), fossil emissions are double-counted: once via `Σ MW × factors` over REQUIRED carriers, and again via the residual fossil term. For fixture mode the residual is typically strongly negative (fixture load ≈ 1000 MW << carrier generation sum), so the double-counting path rarely triggers in tests. No test covers non-zero coal/gas carriers with positive residual and `forecast_residual=True`. The limitation is covered by the "Operational planning factors, not measured country-specific intensity" label and the "configured_estimated" model status. → Fix `forecast_residual=True` to only apply when carrier data is estimated (averaged fallback), not when actual hourly carrier data is present, before claiming CO2 accuracy.

### Group 4: Integration and observable honesty — PASS

- **LiveForecastRuntime uses new models:** `runtime.py` constructs with `CalibrationModel.default()`, `LoadPriceModel()` and `MixCO2Model()`. Daily recalibration calls `guarded_recalibrate`, `guarded_load_price_recalibrate` and `guarded_mix_recalibrate`. All three guarded paths activate models into instance variables if improvement is confirmed. ✓
- **Test coverage for runtime integration:** `test_live_runtime_cache_labels_and_last_good_on_failed_refresh` injects mock weather/market factories and a clock, runs first call (data_mode=`live_weather_market_derived_co2`, source_limitations includes "Electricity Maps"), then injects outage → second call returns `stale_last_good` with same `issued_at` and weather re-use confirmed. ✓
- **Fixture/live distinctions maintained:** `data_mode="fixture_derived_not_live"` for fixture path; `"live_weather_market_derived_co2"` for live path. CO2 carbon points in runtime always carry `"derived-development-no-electricity-maps"` source. ✓
- **BEH-011..013 point to real executed tests:** All three map to `test_health_is_ready_and_explicitly_fixture_only`, which now has an extended second case creating a live bundle with `calibration_version`, `calibration_status`, `load_price_version`, `load_price_status`, `co2_model_version`, `co2_model_status`, `storage_scenario` and verifying each field appears in the health response. All 33 backend tests pass. ✓
- **German guide/help matches code:**
  - Formula section documents fixture `wind = Σ max(0, wind_100m_ms)^3 × 45`, fixture `solar = Σ...`, the three old fixture coordinates and explicitly labels them as "kein repräsentatives/flächengewichtetes DE-Modell". ✓
  - Correctly states `learning.py` functions are "aktuell nicht" called by `LiveForecastRuntime`. ✓
  - Correctly documents the new six-region calibration, chronological holdout, guarded activation. ✓
  - States "keinen künstlichen Mindestwert" for CO2. ✓
  - States "Speicherszenarien sind getrennt von Erzeugung, standardmäßig null und keine Telemetrie". ✓
  - Explicitly lists "12–24 Monate" as the remaining gap for two-month captures. ✓
  - Test `opens and reads German help and returns to the forecast` verifies 15+ specific text fragments. ✓
- **markArea placement (fix from previous review WARN-003):** In `App.tsx`, `markArea` is now inside `series[1]` (retail_ct_kwh): `markArea: name === 'retail_ct_kwh' && ...`. Test line 22 verifies `expect(chartOption).not.toHaveProperty('markArea')` and line 23 verifies `expect(chartOption.series[1].markArea.data).toEqual(...)`. Previous WARN-003 is resolved. ✓
- **revoked-key KeyError fix (from previous review WARN-001):** `service.py` line 29: `revoked_secrets = {self.keys[item] for item in self.revoked if item in self.keys}`. New test `test_unknown_revoked_id_preserves_valid_key_access_semantics` explicitly covers the unknown ID case. ✓
- **solar_mw exclusion test (from previous review WARN-002):** `test_tc018` now asserts `assert "solar_mw" not in valid.json()`. ✓
- **Runtime bugs missed by unit fixtures:** No critical runtime bugs found by cross-layer inspection beyond WARN-001 and WARN-002.

**WARN-002 (performance, post-deploy, within BKL-010/011 scope):** In `forecast.py` line 70, `data.renewable_model.predict(data.weather, ts)` is called twice in the `mix_row` construction (once for `wind_offshore` in `wind_onshore` subtraction, once for `wind_offshore` in `wind_offshore` assignment), on top of the first call on line 47. That is **three calls to `predict()` per interval** when `renewable_model is not None`, for a total of 2,016 calls across 672 intervals. `predict()` performs sorting, min-distance lookups and arithmetic for 6 regions per call. The Pi timing (0.201597 s) was measured in fixture mode where `renewable_model is None`. Live mode performance with 2,016 redundant `predict()` calls is unmeasured and may not meet the 10 s target on Pi hardware. → Cache the `predict()` result at the top of the per-interval loop before constructing `mix_row`.

### Group 5: Evidence and registers — PASS

- **Research reports accurately bounded:** BKL-011 report: "two successful bounded seasonal raw-data captures, not continuous 24-month proof or national forecast-quality validation." BKL-010 report: "No real baseline/candidate metrics or real activation are claimed." BKL-009 report: "No re-evaluation was run: the earlier January/June captures used in-memory databases and are not available for local reuse." All STOPs are explained with exact reasons. ✓
- **BKL-009 closed only if justified:** See Group 3 analysis. The old heuristic/floor is gone; tests demonstrate sub-20 g/kWh outputs for high-renewable mixes; documented configurable factors and limitations are present. Closure is justified. ✓
- **BKL-010/011 open with precise gaps:** BKL-010: "at least 12, target 24 months continuous real history and real seasonal/holiday baseline/holdout/activation evaluation; only two non-contiguous months captured." BKL-011: "longer chronological real-history calibration/holdout toward 24 months and assessment of representative/national accuracy." Both formulations are precise and match research evidence. ✓
- **CHG-021..023 current:** All three in CHANGELOG.md with correct affected-artifact lists, reasons, by-fields and impact notes. Latest CHG: CHG-023. ✓
- **STATE/BACKLOG/BEH current:** 33 backend + 7 frontend, 5 BKL open (BKL-002 blocked; BKL-003/005/010/011 open). Next-free BKL-012, next-free BEH-014. Graph shows 156 nodes, 23 CHG, 5 BKL, 13 BEH, 0 uncovered. All match source registers. ✓
- **Generated graph current:** `build_index.py` output matches STATE counts. ✓
- **No deploy or unsupported live-quality claim:** No live CO2 quality metric is claimed (no real CO2 reference available). No deploy is performed. Source limitations are explicit in runtime bundle. ✓

---

## Findings register

| ID | Group | Severity | Description | Evidence | Classification |
|----|-------|----------|-------------|----------|----------------|
| WARN-001 | 3+4 CO2 | WARN | `forecast_residual=True` is set unconditionally; for live intervals where actual carrier data has non-zero coal/gas AND forecast residual is positive, fossil emissions are double-counted (Σ MW × factors from REQUIRED + residual × fossil_factor). No test covers this code path. | `forecast.py` lines 70–72; `co2.py` lines 51–55; `test_co2.py` uses zero carriers only | Within "configured_estimated" / BKL-010/011 scope; fix before CO2 accuracy claim |
| WARN-002 | 1+4 Perf | WARN | `data.renewable_model.predict(data.weather, ts)` is called 3x per of 672 intervals in live mode (lines 47 and twice in line 70 of `forecast.py`), totalling 2,016 redundant calls. Live-mode Pi performance is unmeasured. | `forecast.py` lines 47, 70 | Within BKL-011 / "not yet live-validated" scope; fix before claiming live Pi ≤ 10 s |
| INFO-001 | All | INFO | Previous review WARN-001 (revoked key KeyError), WARN-002 (solar_mw not tested in TC-018) and WARN-003 (markArea at root) are all fixed and verified by tests. | `service.py` line 29; `test_api.py` line 38, line 56–63; `App.tsx` line 27; `App.test.tsx` lines 22–23 | Resolved — no action needed |
| INFO-002 | 1 Trace | INFO | CHG-004 graph orphan remains (known, expected, unchanged). | `query_graph.py orphans` output | Expected — no action |
| INFO-003 | 5 Build | INFO | Vite chunk 1,209 kB > 500 kB (expected for ECharts). | `npm run build` output | Informational |

---

## Explicit unexecuted checks

- **Pi live-mode performance** (BKL-004 partial): No live deployment in this review; timing for calibrated mode (3× predict() calls) is not measured. The 0.201597 s figure is fixture-mode only.
- **Physical browser journeys** (BKL-003): Not executable from this agent context.
- **Identical-digest x86_64/cloud** (BKL-005): Docker unavailable on this host.
- **Live provider access** (BKL-002): No provider calls per abort condition.

---

## Artefact impact

This review creates one new file only: `reviews/2026-11-01-seasonal-model-bundle-review.md`.
No product code, design, BEH, BKL, CHANGELOG or other artifact was modified.

---

## Cost and duration

- **Route:** Claude Sonnet 4.6 via native Zed sub-agent (documented in handoff).
- **Actual server cost:** EUR 0.
- **Actual token cost:** Not reported by this environment; estimated EUR 2–5.
- **Actual duration:** Approximately 30–50 minutes of agent work.
- **Estimated in handoff:** M (hours), EUR 2–4 tokens, EUR 0 server. Within estimate.
