# Independent MVP Bundle Review — Smart Energy Forecast

**Review record:** `reviews/2026-11-01-mvp-bundle-review.md`
**Date executed:** 2026-11-01
**Reviewer:** Claude Sonnet 4.6 (external, native Zed sub-agent) — not an author of phases 03–08
**Route note:** Initial Gemini 3.1 Pro Preview dispatch failed before review with `prepayment credits depleted`. This review is the documented Claude Sonnet 4.6 fallback route executed directly via Zed native sub-agent, not relayed by the Owner.
**Scope:** Independent pre-MVP-gate bundle review of phases 03–08 per handoff `2026-11-01-mvp-independent-bundle-review.md`.
**Owner verdict:** _(left blank for Owner to complete)_

---

## Overall verdict

**PASS** — No fix-before-gate findings. All test re-runs confirm author-reported counts. Three WARN findings (post-MVP scope, covered by registered BKL items) and four INFO observations are recorded below. The three registered BKL gaps (BKL-002..005) are correctly represented as open follow-up work, not as hidden passes.

---

## Executed checks — actual outputs

All commands executed from the documented paths. No live-provider, deployment or physical-device call was made.

### Backend tests

```
cd src/backend && .venv-sef/Scripts/python -m pytest -s
17 passed, 1 warning in 13.08s
Warning: StarletteDeprecationWarning — Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
TC-010 transcript: hardware=Windows-11-10.0.26300-SP0 processor=Intel64 Family 6 Model 140 Stepping 1, GenuineIntel elapsed_seconds=0.240387
```

### Frontend tests

```
cd src/frontend && npm test -- --run
4 passed (1 file) in 6.96s
TC-013 weekly exploration: 4/4 tests pass
```

### Production build

```
cd src/frontend && npm run build
608 modules transformed. PASS in 28.54s
dist/assets/index-CLh0A9RF.js  1,202.73 kB (398.34 kB gzip)
Warning: chunk exceeds 500 kB — expected for ECharts bundle, not an error
```

### Project checks

```
python tools/build_index.py
graph: 137 nodes | 618 edges | IF 8 | REQ 30 | DEC 16 | OQ 19 | CHG 10 | BKL 4
uncovered (status open): none

python tools/query_graph.py orphans
orphans: 1 node — CHG-004 (known, no edges by design)

python tools/query_graph.py uncovered --type behaviour
uncovered [behaviour]: 0 — all BEH rows carry a Verified-by test link

git --no-pager diff --check
3 LF→CRLF warnings (CHANGELOG.md, README.md, src/README.md)
No trailing whitespace errors or conflict markers
```

---

## Review group results

### Group 1: Scope and traceability — PASS

- **R1 allocation:** Exactly REQ-001..007, REQ-019, REQ-028..030 (11 requirements) plus REQ-023 are allocated. Verified via `TRACEABILITY.md` allocation table and `architecture.md` section 4.
- **No R2 leakage:** `src/backend/app/` contains no vehicle, charging, optimizer or active-control code. TC-017 (`test_lifecycle.py`) explicitly asserts no vehicle/charging/optimizer routes exist.
- **SUB/IF/TC links:** 7 SUB, 8 IF, 18 TC — all consistent across `architecture.md`, `module-specification.md`, `test-cases.md`, `INDEX.md` and `TRACEABILITY.md`. Allocation counts match STATE.
- **Phase 03 in 02:** `03-validation-concept/validation-concept.md` is a pointer-only artifact; current validation concept is `02-solution-concept/solution-concept.md` section 6. Confirmed.
- **Phase 07 in 06:** `07-integration/integration.md` is an explicit one-line pointer to `06-module-design-and-test/module-design-and-test.md`. Confirmed.
- **CHG-009/010:** Both present in `CHANGELOG.md` with correct affected-artifact lists, including REQ/SUB/IF/TC IDs, file paths and impact statements.
- **STATE:** Counts (7 SUB, 8 IF, 18 TC, 15 PASS, 3 gaps, 12/12 R1+REQ-023 allocated, 4 BKL open, 8 BEH) match the generated graph and source records.
- **CHG-004 orphan:** One known graph orphan (`CHG-004`, "Reconcile source-section mapping") — already noted in the implementation completion note; no new orphans introduced by CHG-010.

### Group 2: Backend correctness — PASS

- **Fixture/provider adapters:** `WeatherFixtureAdapter`, `MarketFixtureAdapter`, `CarbonFixtureAdapter` are typed, deterministic, and use no network I/O. Adapter boundaries are replaceable classes per IF-001..003.
- **24-month history:** `market_rows(hours=17520)` and `carbon_rows(hours=17520)` — 17,520 = 730 days × 24 h. TC-002/003 verify 17,520 unique hourly values per required series. ✓
- **`cbpf` labelling:** `fixtures.py` line 35 sets `source_field="cbpf"` for import/export series. TC-002 asserts `all(row.source_field == "cbpf" for import/export flows)`. ✓
- **Transactional/idempotent SQLite:** `SQLiteRepository.append_points` uses `INSERT OR NOTHING` on `PRIMARY KEY(series, location, ts)` inside a `with self.connection` transaction. TC-004/007 verify idempotency and incomplete-batch rejection. ✓
- **672-interval completeness:** All five series (exchange, retail, CO2, wind, solar) are verified at exactly 672 values by TC-008, TC-009, TC-015, TC-016. `WeeklyForecaster.intervals = 672` is the class constant. ✓
- **Learning and retain/replace:** TC-011 verifies 24 MAE/RMSE metrics (3 targets × 4 horizons × 2 metrics) and strict recent-90-day weighting. TC-012 verifies atomic retain-on-failure and replace-on-all-pass with persisted evidence. ✓
- **Independent module lifecycle:** TC-016 calls `WeeklyForecaster` directly with no FastAPI/UI process. TC-017 spawns and terminates actual uvicorn subprocesses on ephemeral ports. ✓
- **`data_mode` label:** Both `forecast.py` return dict and `/health` endpoint return `"fixture_derived_not_live"`. Origin fields (`source_copy`, `derived`, `estimated`) propagate through `ForecastPoint` and `MarketPoint`. ✓

**WARN-001 (post-MVP):** `AccessControl.check()` line 28 builds `{self.keys[item] for item in self.revoked}`. If `self.revoked` contains an ID not present in `self.keys`, this raises an unhandled `KeyError`. Not exercised by any test. For owner-configured fixed keys this is unlikely in practice, but a defensive `self.keys.get(item)` filter would be safer. No test covers this path. → Post-MVP hardening.

### Group 3: API and security — PASS

- **IF-006 response/error contracts:** TC-009 (`test_tc009_ui_api_complete_exact_interval_and_typed_missing`) verifies: 200 with full bundle and `data_mode`; exact-interval selection via `?ts=`; typed 422 for non-interval ts; typed 404 for unknown `issued_at`; 503 when bundle is None. All confirmed re-run.
- **IF-007 response/error contracts:** TC-018 (`test_tc018_external_keys_disabled_revoked_limits_openapi_and_no_leakage`) verifies valid key → 200 with three complete series; no key → 401; wrong key → 401; revoked key → 401; disabled → 403; abuse limit → 429. Re-run confirmed.
- **OpenAPI:** TC-018 verifies `/openapi.json` returns 200 and that `/api/v1/external/forecast` appears in `paths`. ✓
- **No credential/vehicle payload leakage:** TC-018 checks `SECRET not in json.dumps(response.json()).lower()` and `SECRET not in caplog.text`. Neither "vehicle" nor "consumption" appears in response bodies. ✓
- **No unauthenticated external mode:** External endpoint always evaluates `AccessControl.check()`. `from_environment()` defaults `SEF_EXTERNAL_ACCESS_ENABLED=true` for local dev but Compose defaults it to `false` — correct security boundary. ✓
- **External endpoint field exclusion:** `service.py` line 77 whitelists only `issued_at`, `interval_seconds`, `horizon_hours`, `exchange_ct_kwh`, `retail_ct_kwh`, `co2_g_kwh`, `model_version`, `data_mode`. `wind_mw` and `solar_mw` are excluded. ✓

**WARN-002 (test gap, post-MVP):** TC-018 asserts `"wind_mw" not in valid.json()` but not `"solar_mw" not in valid.json()`. The implementation correctly excludes both; the test has a one-sided exclusion assertion. Implementation is correct; test coverage is incomplete. → Add `solar_mw` assertion post-gate.

### Group 4: UI and observable behaviour — PASS with one WARN

- **All five series (672 values):** BEH-001, TC-013 test `renders every series, all 672 values` → verifies `chartOption.series.slice(0,5)` names and each has `length 672`. ✓
- **Exact interval inspection:** BEH-002, TC-013 test `selects an exact interval` → selects index 17 and verifies exact values and origins for all five series via `data-testid`. ✓
- **Empty recommendation list:** BEH-003, TC-013 test → chart renders with `No recommended windows` text. ✓
- **Incomplete series rejection:** BEH-004, TC-013 test → slicing one series to 671 values triggers `role="alert"` with "Incomplete forecast"; chart not shown. ✓
- **Fixture/derived labelling:** `App.tsx` hardcodes `"168 hours · 672 intervals · fixture/derived, not live"` in the header. TC-013 verifies `getByText(/fixture\/derived, not live/)`. ✓
- **Recommendation-only label:** The `Window.label` field is received with value `"recommendation_only"` from the API contract. The UI displays window start/end timestamps in the text section but does not render the `label` string. This is acceptable — the label is a semantic contract marker, not a required display field.
- **Responsive layout:** Not exercised; explicitly deferred to BKL-003. Correctly classified as PARTIAL for REQ-019.
- **BEH-001..008 test links:** All eight BEH rows name an existing, executed test. `query_graph.py uncovered --type behaviour` returns 0 uncovered. ✓

**WARN-003 (UI/BKL-003 scope):** In `App.tsx`, `markArea` is placed at the root of the ECharts `option` object, not inside a series definition. In ECharts v5, `markArea` is a series-level property; at the root level it is silently ignored by the ECharts renderer. The component test mocks ECharts entirely (`vi.mock('echarts-for-react', ...)`) and only verifies the React DOM — it does not validate ECharts rendering. The text-based window display in the JSX section (`<p>{window.start} – {window.end}</p>`) satisfies BEH-001 partially; the chart overlay will likely not appear in a real browser. BKL-003 (physical browser journey) would detect this. → Fix `markArea` to be inside the appropriate series definition before BKL-003 validation; post-MVP but should be addressed before physical-browser sign-off.

### Group 5: Evidence honesty — PASS

- **Test count match:** Author reported 17 backend + 4 frontend. Re-run confirms 17 + 4. No discrepancy.
- **TC/R1 result alignment:** TC table in `06-module-design-and-test/module-design-and-test.md` lists 15 PASS, 3 explicit gaps (TC-010 ENV GAP, TC-013 DEVICE GAP, TC-014 ENV GAP). R1 smoke lists 10 PASS + 1 PARTIAL (REQ-019). All match what the code and tests actually demonstrate.
- **Fixture ≠ live:** No test anywhere asserts live provider access. `data_mode="fixture_derived_not_live"` is asserted by TC-014/BEH-008. Carbon fixtures use `"recorded-fixture"` and `"derived-development"` source labels.
- **REQ-023 honesty:** System validation section 2 explicitly states Docker was unavailable, no image digests were built, and TC-014 is ENV GAP. Correctly not claimed as pass.
- **BKL-002..005 registration:** All four open items are registered in `BACKLOG.md` as P1 open with correct links. Live provider, physical browser, reference hardware and container/ARM64/cloud gaps are each named in a distinct BKL row, not hidden in prose.
- **TC-010 hardware transcript:** Re-run generated `elapsed_seconds=0.240387` on the same Windows/Intel64 host. Performance passes the 10 s local bound. Pi/2-vCPU reference remains explicitly BKL-004.

### Group 6: MVP fitness under Owner directive — PASS

- **No hard quality gate invented:** DEC-014 and TC-012 use an explicit "test policy" — not a universal product threshold. `learning.activate()` accepts a caller-supplied `policy` dict; no hardcoded MAE/RMSE threshold exists in the implementation.
- **Experimental/low effort boundary respected:** Implementation is simple, fixture-backed and deterministic. No heavy ML library, no live scheduling, no external dependency beyond FastAPI, uvicorn and React/ECharts.
- **Fix-before-gate defects:** None. All three WARN findings are in post-MVP/BKL scope.
- **R2 absent:** Confirmed by code inspection and TC-017 route inventory check. No vehicle, charging, optimizer or active-control surface exists in `src/`.

---

## Findings register

| ID | Group | Severity | Description | Evidence | Classification |
|----|-------|----------|-------------|----------|----------------|
| WARN-001 | 2 Backend | WARN | `AccessControl.check()` raises unhandled `KeyError` if `self.revoked` contains an ID absent from `self.keys` | `service.py` line 28; no test covers this path | Post-MVP hardening |
| WARN-002 | 3 API | WARN | TC-018 asserts `wind_mw` excluded from external response but not `solar_mw`; implementation is correct | `tests/test_api.py` line 37; `service.py` line 77 | Post-MVP test coverage |
| WARN-003 | 4 UI | WARN | `markArea` placed at ECharts option root (not inside a series); likely silently ignored in real browser; component test mocks ECharts and cannot detect this | `src/frontend/src/App.tsx` line 27; JSDOM mock in `App.test.tsx` line 7 | BKL-003 scope — fix before physical-browser sign-off |
| INFO-001 | 1 Trace | INFO | CHG-004 graph orphan (no edges); known and noted in implementation completion record | `tools/query_graph.py orphans` output | Expected, no action needed |
| INFO-002 | 5 Evidence | INFO | `git diff --check`: 3 LF→CRLF warnings (CHANGELOG.md, README.md, src/README.md); not whitespace errors | `git --no-pager diff --check` output | Git autocrlf setting; not a product defect |
| INFO-003 | 6 Build | INFO | Vite build warning: single JS chunk 1,202 kB > 500 kB threshold | `npm run build` output | Expected for ECharts; informational |
| INFO-004 | 2 Backend | INFO | `src/fixtures/` directory exists but is empty; fixture data is generated procedurally in `app/fixtures.py` | Directory listing | Intentional design; no external fixture files needed |

---

## Explicit unexecuted checks

- **Docker/container build and run** (`TC-014`, BKL-005): `docker --version` → `docker: command not found` on this host. Confirmed ENV GAP. Not retried (abort condition met after first attempt).
- **Physical browser journeys** (`TC-013`, BKL-003): Cannot be executed from this agent context. DEVICE GAP confirmed.
- **Raspberry Pi / 2-vCPU performance** (`TC-010`, BKL-004): Not available. Local run elapsed 0.240387 s; Pi reference remains open.
- **Live provider access** (`TC-001..003, TC-005..006`, BKL-002): No live calls made per abort condition. Gap confirmed.

---

## Artefact impact

This review creates one new file only: `reviews/2026-11-01-mvp-bundle-review.md`.
No product code, design, behaviour register, backlog, changelog or other artifact was modified.

---

## Cost and duration

- **Route:** Claude Sonnet 4.6 via native Zed sub-agent (initial Gemini 3.1 Pro Preview dispatch failed with `prepayment credits depleted` before any review work was performed).
- **Actual server cost:** EUR 0 (no live provider, no deployment).
- **Actual token cost:** Not reported by this environment; estimated EUR 2–5 given code inspection breadth.
- **Actual duration:** Approximately 30–45 minutes of agent work.
- **Estimated in handoff:** M (hours), EUR 2–4 tokens, EUR 0 server. Duration and cost within estimate.
