# Handoff: MVP implementation, integration and R1 smoke

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED WITH REGISTERED GAPS.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; 17 backend + 4 frontend tests and frontend production build passed. TC evidence: 15 PASS/3 environment gaps; R1 smoke: 10 local PASS + REQ-019 PARTIAL.
- BEH-001..008 and BKL-002..005 verified; CHG-010/STATE current, behaviour-uncovered 0, only known CHG-004 orphan. Live/physical/ARM64/cloud evidence is explicitly not claimed.
- Artifact impact verified including implementation, integration/R1 smoke and registers. Actual about 1 h (M), server EUR 0, token actual unavailable (estimate ~EUR 4-8). No commit/push/tag/deploy.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, `04-architecture/architecture.md`,
  `05-module-specification/module-specification.md` and `test-cases.md`.
  The binding efficiency variant is in
  `handoffs/2026-11-01-sef-coordinator-term2.md`. Existing `src/` is
  transferred, unverified source material, not a working-product claim.

## Task
Implement and execute ONE lean MVP bundle for the 11 R1 requirements plus
architecture-binding REQ-023. Reuse useful transferred code only after tests;
replace/normalize it where that is faster. Keep R2 vehicle/charging functions
out of the MVP path. No new product/content decisions.

### Implementation (phase 06, with phase 07 integration included)

Implement the seven designed SUB boundaries with the least complexity that
satisfies the current IF/TC contracts:

- Typed fixture-backed Open-Meteo, Energy-Charts and carbon adapters with
  replaceable live-adapter boundaries, UTC/source units, gap/error handling,
  full-carrier and labelled `cbpf` import/export treatment. Do NOT call live
  providers in this unit. Fixture/derived values must be visibly labelled;
  never represent them as live Electricity Maps data.
- SQLite persistence abstraction with transactional idempotent writes and at
  least 24-month fixture-history coverage.
- Independent forecast module producing complete 672-interval 168-hour
  exchange, configurable retail, internal CO2, wind-MW and solar-MW series,
  origins/uncertainty where designed and recommendation-only window labels.
- Lightweight observed-versus-forecast metrics/retraining and explicit
  retain/replace policy; no universal hard MVP quality target.
- FastAPI UI read and controlled external endpoints with fixed API keys,
  disabled/revoked/invalid/abuse-limit cases, OpenAPI and no credential/private
  vehicle payload leakage.
- React/Vite/TypeScript/ECharts weekly exploration with distinguishable series,
  windows and exact-interval inspection, responsive PC/Android browser layout.
- Common container/runtime configuration for local/cloud profiles; no
  environment-specific product implementation. Normalize transferred filename
  hygiene and ignore generated dependencies/build outputs.

### Execute integration and MVP smoke (phases 07+08)

- Turn `06-module-design-and-test/module-design-and-test.md` into the compact
  current design/test/integration record, including actual TC-001..018 results
  and commands. Make `07-integration/integration.md` a short pointer to it;
  do not maintain a separate integration artifact.
- Write `08-system-validation/system-validation.md` as the actual MVP smoke
  against each of the 11 R1 REQs, with PASS/gap/deferred evidence and explicit
  fixture/live/environment boundaries. REQ-023 portability evidence must be
  truthful: local tests do not prove ARM64/cloud deployment.
- Run the current backend test suite, frontend tests and production build, plus
  feasible API/lifecycle/performance/container checks. Do not claim a test that
  was not executed. Record exact commands, counts and hardware for performance.
- Add/update BEH rows for every observable UI/API behaviour with honest links
  to executed current tests. Take IDs from the next-free marker and increment
  atomically. Run `python tools/query_graph.py uncovered --type behaviour`.
- Register genuinely open follow-up work in BACKLOG using next-free IDs. At
  minimum, live provider access/rights/capability verification and unexecuted
  physical-device/ARM64/cloud validations must not hide only in prose.
- Add CHG-010 with machine-readable affected IDs and refresh STATE/counts/next
  action. Rebuild INDEX/TRACEABILITY/graph.

Done criterion: working local fixture-backed MVP implementation; all 18 current
TCs have executed evidence or an explicit environment/live gap; all 11 R1 smoke
rows are truthful; backend/frontend tests and feasible builds actually run;
BEH links and BKL follow-ups current; CHG-010/STATE/generated files current;
build/orphans/behaviour/diff checks run. No claim of live provider access,
physical-device validation, ARM64/cloud deployment or universal forecast
quality without evidence.

**Artifact impact:** `updates: src current MVP implementation and tests;
06 current design/test/integration; 07 pointer; 08 R1 smoke; BEHAVIOUR for
observable UI/API; BACKLOG for remaining live/environment work`.

Abort condition: no live-provider or physical-device calls are required. For
package installation, container tooling or any named environment expectation,
use <=3 targeted attempts, then STOP that check and report the gap; do not
reformulate/loop. A truthful smoke with registered gaps is a completed unit,
not a reason to burn budget. Keep local test/build runs bounded.

## Estimate
- Duration: M (hours); prefer simple standard-library/fixture implementations.
- Token cost: ~EUR 4-8 estimate.
- Server cost: EUR 0; local dependency installation/test/build only.
- Uncertainty: transferred-code quality and local frontend/container tooling.
- Model class: standard.

## Your role(s)
Author/File-Holder for `src/` and phase06-08 records; Registrar for BEH/BACKLOG/
CHG/STATE/generated outputs. One editor for all write-scope files. Independent
review follows later as ONE bundle review before the MVP gate, not in this unit.

## Write-scope (only these files)
- `src/` (implementation, tests, fixtures, packaging; generated dependencies
  must stay ignored/uncommitted)
- `06-module-design-and-test/module-design-and-test.md`
- `07-integration/integration.md`
- `08-system-validation/system-validation.md`
- `BEHAVIOUR.md`, `BACKLOG.md`
- `CHANGELOG.md`, `STATE.md`, `README.md`, `.gitignore`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only: no requirements, releases, DEC/OQ, phase02-05
artifacts, reviews or other handoffs.

## Rules
- Evidence rule: code is unverified until the tests actually run. Do not call
  legacy tests current proof; bind current tests to TC/BEH IDs.
- Preserve recommendation-only scope, derived/source labels, fixed-key access,
  full 672-interval contract and provider limitations.
- No live-provider calls, deployments, commits, pushes, tags or independent
  review in this unit. Package-registry installation is allowed; keep it bounded.
- Run `python tools/build_index.py`, `python tools/query_graph.py orphans`,
  `python tools/query_graph.py uncovered --type behaviour`, and
  `git --no-pager diff --check`; report actual outputs and warnings truthfully.
- Project documents English; closing chat report German. Keep the report compact.

## Closing report
Return implementation summary, exact test/build counts and commands, TC/R1
pass-gap totals, BEH/BKL IDs, performance/environment evidence, check outputs,
artifact-impact confirmation, actual duration/token/server cost vs estimate.
No commit. Coordinator will inspect and dispatch the one independent MVP review.
