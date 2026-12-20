# Handoff: BKL-026 restore active models after runtime restart

## Project & entry
- CRITICAL production correction in `apps/smart-energy-forecast`; Owner rejected
  the current chart as grossly wrong on 2026-11-07. Stop unrelated units.
- Verified live after Compose restart: health falls back to
  `national-seasonal-v1/configured_unverified` and
  `load-price-configured-v1/configured_unverified`; load chart is constant.
  Prior deployment had active `merit-order-20261106T220000Z`.
- Direct code evidence: `LiveForecastRuntime.__init__` restores the persisted
  forecast but defaults `LoadPriceModel.recent_load=50000`; it does NOT load
  `active_load_price_model`, active renewable model or `active_mix_model` from
  the existing repository. Current get() only replaces models on new activation,
  so a retained guarded candidate does not repair the runtime default.
- Current HEAD da43c5c, Pi product 20ac58b, CI green. M-006 small root fix,
  but real restart/data invariants are mandatory; no cosmetic chart patch.

## Task
1. On runtime initialization, restore every available persisted ACTIVE model
   before any refresh:
   - renewable via repository.get_active_model()/model_from_dict;
   - load/price via `active_load_price_model`/model_from_evidence;
   - CO2 mix via `active_mix_model`/model_from_evidence.
   Respect explicitly injected models for tests; use defaults only when no
   active persisted model exists. Do not retrain or force activation.
2. Preserve guarded recalibration: a retained candidate must leave the restored
   active object in use. Stale-last-good and later current recovery must retain
   the same active versions and nonconstant load behavior across restart.
3. Add fail-first regressions that seed active models, recreate runtime against
   the same repository, and prove restored versions plus nonconstant load and
   preserved renewable/CO2 models. Cover both immediate restored-stale response
   and successful refresh, and a retained recalibration path. Assert health
   metadata no longer falls back to configured_unverified when active evidence
   exists. Do not simply assert a particular hardcoded production version.
4. Add lightweight data-level plausibility checks suitable for CI fixtures:
   nonconstant learned load, correct active model metadata, and existing stack
   identity. These must exercise actual runtime/forecast generation, not only
   mocked ECharts options. No fake visual/physical-browser claim.
5. Update BEH-012/014/015 as applicable and add BEH-020 for restart restoration
   of active models/nonconstant learned load; increment BEH marker to BEH-021
   in the same edit. Register BKL-026 and increment marker to BKL-027 in the
   same edit. Record next CHG and honest previous-review/test-gap explanation.

Done criterion: root-cause regressions fail on old behavior and pass on fix;
full backend/frontend/build PASS; independent review includes actual runtime
restart evidence (not config-only); graph/register checks PASS. After Owner
push/deploy, verify on Pi active restored model metadata and nonconstant load
from actual JSON; no accuracy or physical-browser claim.

**Artifact impact:** updates runtime model restoration, restart/live tests and
health/forecast behavior; new BEH-020 and affected existing BEH rows; German
help if needed; BKL/CHG/STATE. No CI/UI color/stacking redesign.

Abort condition: <=3 targeted attempts per failing test/tooling step, then STOP
with evidence. No live provider calls needed for implementation; post-deploy
verification <=3 bounded requests. No bulk backfill, forced activation or
unrelated refactoring.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: existing Pi/GitHub CI only.
- Uncertainty: legacy active-evidence shape; use existing deserializers/tests.
- Model class: standard Author; independent strong review of restart semantics.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second.
- Write only `src/backend/app/runtime.py`, focused backend tests,
  `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated registers,
  focused German docs if needed, this handoff,
  `reviews/2026-11-07-bkl026-review.md` (Reviewer only), WORKLOG at close.
- No frontend/model-formula/CI changes, deployment/commit/push without Owner go.

## Closing
- Report root cause, fail-first/pass evidence, exact tests/graph, actual effort
  and commit draft. Reviewer must explicitly address why previous restart test
  missed active-model restoration and verify the new test closes that gap.

## Author/Registrar outcome
- Root fix: `LiveForecastRuntime.__init__` now restores all three persisted
  ACTIVE models through existing deserializers before refresh; explicit
  injections take precedence and retained recalibration keeps restored objects.
- Fail-first before product edit: `.venv-sef/Scripts/python.exe -m pytest
  tests/test_live_runtime.py -k bkl026 -q` => `FF.`; both restoration tests
  failed on default renewable metadata, injection-precedence control passed.
- PASS: full backend 54 tests (1 known StarletteDeprecationWarning), unchanged
  frontend 13 tests, production build (existing chunk-size warning only).
- Graph/register PASS: 190 nodes/1,106 edges, 0 uncovered BEH, only known
  CHG-004 orphan, open BKL-002/003/005/023/026. Next CHG-051; markers
  BKL-027/BEH-021. CHG-050/STATE/WORKLOG record the CHG-029 test gap.
- Actual effort S (<1 h); token use not measured; server EUR 0. No live calls,
  UI/model-formula/CI edits, deployment, commit or push. Independent strong
  review and Owner-gated Pi JSON verification remain open.
- Commit draft: `Restore active models after runtime restart`.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY; BKL-026 OPEN FOR PI CLOSE.** Independent strong review
  PASS, including exact `FF.` fail-first on old code, focused 3 and full 54
  backend PASS. Root cause and prior CHG-029 test-gap verified. Commit/push,
  green CI and actual Pi nonconstant-load/model verification are required next.

## Deployment/Pi close (2026-11-07, CHG-051)
- **BKL-026 CLOSED.** Clean Pi HEAD e8397072ffe135dff14d7162f0ed1e41306769f6;
  backend healthy, frontend HTTP 200 text/html, src/.env mode 600 and
  src_sef-data present. CI 42406138493 completed SUCCESS in 52s, all ci steps
  green on the same full SHA.
- Actual `/health`: ready; load-price `merit-order-20261106T220000Z`/`active`.
  Renewable remains `national-seasonal-v1`/`configured_unverified`; CO2 remains
  `mix-factors-v1`/`configured_estimated`; storage scenario `none`.
- Actual current `/api/v1/forecast`, issued 2026-11-07T19:00:00Z: 672 load
  points, 168 unique values, min 38,519.028125 MW at 2026-11-08T02:00:00Z,
  max 64,296.786441 MW at 2026-11-12T10:00:00Z. Samples (UTC/MW):
  2026-11-07 19:15/51,386.7875; 20:15/49,104.073438; 21:15/47,471.501563;
  22:15/45,001.520312; 2026-11-08 01:15/39,108.771642; 07:15/43,338.26;
  19:15/50,996.973333; 2026-11-09 19:15/60,192.127586;
  2026-11-11 19:15/60,177.021311; 2026-11-14 19:00/51,386.7875.
- Across all 672 points, residual-load+biomass+hydro+wind+solar=load has max
  absolute error 0.00000100000761449337 MW; zero points exceed 0.000003 MW.
- Graph/register PASS: 190 nodes/1,106 edges, 0 uncovered BEH, only known
  CHG-004 orphan, open BKL-002/003/005/023.
- Next-free BKL-027/BEH-021 unchanged; next CHG-052. No product-code/new-ID
  change, forced activation/retraining, commit/push, accuracy, visual or
  physical-browser claim.
