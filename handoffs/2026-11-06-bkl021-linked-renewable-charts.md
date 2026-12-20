# Handoff: BKL-021 linked price/CO2 and renewable-stack charts

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved this scope on 2026-11-06.
- Read `STATE.md`, then `INDEX.md`, then targeted source reads only. M-006:
  experimental, low effort, no hard model-quality target or heavy gate.
- Current project HEAD is clean `85ec00b`; Pi deployment is explicitly outside
  this unit. Existing model already learns/uses mean biomass and hydro in the
  signed residual. Expose those values; do not redesign forecasting.

## Task
Implement the Owner-approved visualization as one small full-stack unit:

1. Add complete 672-point `biomass_mw` and `hydro_mw` (Laufwasser) forecast
   series from the existing model values, including origin metadata and exact-
   interval/API handling. Do not add pumped storage and do not change the price,
   CO2, renewable, residual or guarded-learning algorithms.
2. Preserve the model identity per interval:
   `residual_load + biomass + hydro + wind + solar = load` within rounding
   tolerance under the same storage scenario. Residual remains signed; never
   clamp surplus to zero for the chart.
3. Replace the single chart with two vertically arranged, linked ECharts grids:
   price/CO2 above; energy below. In the energy chart stack areas bottom-up as
   residual load, biomass, Laufwasser, wind, solar; keep load as a separate,
   unstacked line. Preserve recommendation windows, estimate boundary,
   uncertainty band, units, UTC labels and exact-interval inspection.
4. Couple both grids: identical timestamps/range, shared inside/slider zoom and
   linked axis pointer/cursor. One zoom action must apply to both diagrams.
5. Add Munich-representative night shading (light grey) between sunset and the
   next sunrise to both diagrams. Prefer daily sunrise/sunset fields on the
   existing Open-Meteo request for the Munich/de_south coordinates, not a new
   paid provider or extra bulk request. Return explicit night intervals in the
   forecast payload; handle crossing midnight and horizon edges. Missing solar
   times degrade to no shading, not forecast failure. Keep all timestamps UTC.
6. Update German help/user documentation and intentional frontend/backend test
   expectations. Cover stack order/identity, two linked grids/zoom/pointer,
   night intervals including cross-midnight, 672-point new series, exact values
   and absent-night fallback. No accuracy claim follows.

Register the approved work as BKL-021 using the current marker and increment
`Next free BKL id` to BKL-022 in the same edit. Add BEH-017 using its marker and
increment to BEH-018 in the same edit; update affected existing BEH rows and
keep honest test links. At successful local close delete BKL-021, record the
closing CHG and keep the next-free IDs unused/stable thereafter.

Done criterion: full backend and frontend suites plus frontend production build
PASS; `python tools/build_index.py` completed; `query_graph.py uncovered --type
behaviour` = 0 and only known CHG-004 orphan; STATE/CHANGELOG/INDEX current;
review record by an independent reviewer PASS or findings resolved/reverified.

**Artifact impact:** updates `BEHAVIOUR.md` BEH-001/002/010 as applicable; new
BEH-017 for linked price/CO2 and residual+biomass+hydro+wind+solar stacked
charts with synchronized zoom/cursor and night shading; updates backend
forecast/API, frontend chart/inspection/help, tests, German docs, BKL/CHG/STATE.

Abort condition: no live provider calls, deployment or bulk backfill. After <=3
targeted attempts at any test/build/tooling failure, STOP and report the exact
remaining gap rather than looping or broadening scope. A documented bounded gap
is a completed unit finding, not permission for unlimited retries.

## Estimate
- Duration: S (<1 h), possibly small M if Open-Meteo daily mapping is awkward.
- Token cost: ~EUR 2-5 estimate including independent review.
- Server cost: EUR 0; local mocked tests only.
- Uncertainty: ECharts multi-grid linking and night-period edge mapping.
- Model class: standard implementation; independent standard/strong review.

## Your role(s)
- First session: Author for product/tests/docs and Registrar for registers.
- Second session: independent Reviewer, reviewer != author; no self-review.
- Coordinator checks completion, artifact impact and register currency.

## Write-scope (only these files)
- `src/backend/app/**`, `src/backend/tests/**`
- `src/frontend/src/**`, frontend test/configuration files only if required
- `docs/BENUTZERHANDBUCH.md`, `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`
- this dated handoff's completion note; `reviews/2026-11-06-bkl021-review.md`
  (Reviewer only); `workshop/WORKLOG.md` at unit close
Everything else read-only. No `.env`, Pi files, provider credentials or deployment.

## Rules
- One editor per file at a time; no commits/pushes without Owner approval.
- Keep the change small and consistent with existing dependencies/patterns.
- Do not alter unrelated open BKL-002/003/005 or claim live/physical-browser/
  24-month/live-CO2 evidence. No pumped-storage forecasting in this unit.
- Reviewer: inspect the actual diff, run focused then full checks as useful,
  run `python tools/query_graph.py impact BEH-017`, and file the review record.
  Report only actionable findings with severity and evidence; no heavy gate.
- Closing report: changed files, exact test/build/graph results, actual versus
  estimate (duration/token if assessable/server), open gaps, commit draft.

## Author/Registrar completion (2026-11-06)
- Implemented CHG-041 locally; BKL-021 removed after backend 48, frontend 11 and production build PASS. Independent-review fixes added algebraic `stackStrategy: all` mixed-sign stacking with load-identity regression and trailing-sunset retention clipped to the forecast horizon with an eight-day missing-final-sunrise regression. BEH-017 registered, next-free markers BKL-022/BEH-018 unused.
- Added nine-series exact inspection/API, linked UTC grids/zoom/cursor, signed renewable stack and unstacked load, optional cross-midnight Munich night intervals, German help/guide and focused regressions.
- No live provider calls, deployment, commit/push, model-quality claim or pumped-storage addition. Final independent review is **PASS**, including re-verified HIGH-001/MEDIUM-001 and explicitly excluded LOW-001: `reviews/2026-11-06-bkl021-review.md`. The pre-existing untracked `graph.html` remains untouched/excluded.
- Actual effort: about 16 minutes Author/Registrar implementation and review-fix work plus independent review; review duration and token cost are not reliably assessable, server cost EUR 0. This remains within the S (<1 h) duration estimate; actual token spend cannot be compared precisely with the ~EUR 2-5 estimate.

## Coordinator completion (2026-11-06)
- **COMPLETED LOCALLY.** Done criteria met: independent final PASS, 48 backend
  + 11 frontend tests and production build reported PASS, graph 176 nodes/987
  edges, 0 uncovered BEH, only known CHG-004 orphan, CHG-041/STATE/INDEX current.
- Artifact impact verified: BEH-017 and updated BEH-001/002/010 have executed
  test links; nine-series API, linked signed stack and night behaviour exist.
  BKL-021 is deleted at close and BKL-022/BEH-018 remain next-free/unused.
- At local close, project commit/push approval and deployment evidence were still pending; the Owner subsequently approved both on 2026-11-06.

## Deployment completion (2026-11-06)
- CHG-042 records the Owner-approved deployment at commit `f56d361` (`Add linked renewable forecast charts`) in a clean GitHub clone. Backend is healthy, frontend up and HTTP 200 with built asset `index-BKlJnzLl.js`.
- `/health` is ready/current with active `merit-order-20261106T220000Z` and no stale-last-good limitation. Live forecast exposes `biomass_mw`, `hydro_mw` and `night_intervals` with nine `munich_night` entries.
- Named volume `src_sef-data` and `.env` are preserved. BKL-002/003/005 and next-free BKL-022/BEH-018 are unchanged. No physical-browser, accuracy, live-CO2 or continuous 24-month claim. Coordinator performs the approved project commit/push.
