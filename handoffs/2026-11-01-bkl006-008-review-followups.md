# Handoff: close BKL-006..008 review follow-ups

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; AccessControl hardened, solar exclusion asserted, series-level markArea guarded by BEH-001 test.
- Actual 18 backend + 4 frontend tests and production build PASS at unit close; CHG-013 deleted BKL-006..008, next-free BKL-009 unchanged. Coordinator verified 140 nodes/636 edges, 4 remaining BKL, 0 uncovered BEH and only known CHG-004 orphan.
- Actual <1 h (S), server EUR 0, token actual unavailable (estimate ~EUR 1-2). No physical-browser claim, commit, push or deploy.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, BACKLOG and the three WARN findings in
  `reviews/2026-11-01-mvp-bundle-review.md`. Inspect only affected code/tests.

## Task
Close exactly BKL-006..008 without scope growth:

1. BKL-006: make `AccessControl.check()` tolerate unknown revoked key IDs
   without KeyError; add a regression test proving valid configured keys still
   follow normal enabled/disabled/rate-limit semantics.
2. BKL-007: add the missing assertion that the external three-series response
   excludes `solar_mw` as well as `wind_mw` and private/credential payloads.
3. BKL-008: move ECharts `markArea` from the root option into the appropriate
   price series so recommendation windows can render. Extend the existing
   BEH-001 verifying component test to assert the actual series-level markArea
   data; do not claim physical-browser verification (BKL-003 stays open).
4. Run the full current backend and frontend tests plus frontend production
   build. Delete closed BKL-006..008 rows, keep next-free BKL-009 unchanged,
   add CHG-013 with closed IDs, and update STATE counts/status/next actions.
   Refresh the stale root README current-status line to the actual Owner-gated,
   baselined MVP (`119aa2a`, `mvp-baseline`) and remaining gaps. Rebuild generated
   files.

Done criterion: all three defects fixed with tests; backend/frontend/build PASS;
BKL-006..008 deleted and referenced by CHG-013; BKL-002..005 remain; BEH-001
test link remains honest; STATE latest CHG-013 and 4 open BKL; graph/orphans/
behaviour/diff checks run. No physical-browser claim.

**Artifact impact:** `updates: src/backend/app/service.py AccessControl;
src/backend/tests TC-018 regressions; src/frontend/src/App.tsx series markArea;
src/frontend/src/App.test.tsx BEH-001 verification; BACKLOG/STATE/README`.

Abort condition: local code only. If local tooling fails after <=3 targeted
attempts, STOP that check and report the gap; no loops or external calls.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-2 estimate.
- Server cost: EUR 0.
- Uncertainty: low; existing test mocks may need a precise assertion.
- Model class: standard.

## Your role(s)
Author/File-Holder for code/tests/README; Registrar for BACKLOG/CHG/STATE/
generated files. No separate review loop; Coordinator checks actual evidence.

## Write-scope (only these files)
- `src/backend/app/service.py`
- `src/backend/tests/`
- `src/frontend/src/App.tsx`
- `src/frontend/src/App.test.tsx`
- `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, `README.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No commits/pushes/tags/deployments/provider calls.

## Closing report
Concise German: fixes, exact test/build counts, CHG/BKL/STATE evidence, checks,
actual duration/token/server cost vs estimate. No commit.
