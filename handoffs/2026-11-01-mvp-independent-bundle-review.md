# Handoff: ONE independent MVP bundle review

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED: PASS.** Independent Claude Sonnet 4.6 Reviewer session `da72d2d3-49ea-41a9-8c87-357cf659a125`; 0 fix-before-gate findings, 3 post-MVP WARNs registered as BKL-006..008.
- Initial Gemini session/dispatch `36e23861-8174-40d2-a6b9-e6b75308a6c9` failed before review for depleted prepayment credits; it is not a review. Claude independently reproduced 17 backend + 4 frontend tests, production build and graph/BEH checks.
- Review record `reviews/2026-11-01-mvp-bundle-review.md`; Owner verdict remains for the separate MVP gate. Actual duration not measured, server EUR 0, token actual unavailable (estimate ~EUR 2-4). No fixes/commit/push/tag.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, current architecture/TC allocation, phase06/08
  evidence, BEH/BACKLOG and the implementation handoff
  `handoffs/2026-11-01-mvp-implementation-integration-smoke.md`. Inspect actual
  `src/` and the full working diff, not just completion claims.

## Task
Perform the single independent pre-MVP-gate bundle review of phases 03-08.
Reviewer != design/implementation Authors. Findings only; no fixes.

Review groups:
1. **Scope/traceability:** exactly 11 R1 REQs plus binding REQ-023; no R2
   implementation leakage; current SUB/IF/TC links valid; phase03 in02 and
   phase07 in06; CHG-009/010, STATE and generated graph current.
2. **Backend correctness:** fixture/provider adapters, 24-month history,
   `cbpf` labelling, transactional/idempotent SQLite, complete 672-interval
   exchange/retail/internal-CO2/wind/solar forecasts, learning and atomic
   retain/replace, independent module lifecycle. Look for real defects, not
   style preferences or demands for a hard quality target.
3. **API/security:** IF-006/007 response/error contracts, fixed-key
   valid/invalid/revoked/disabled/abuse-limit behaviour, OpenAPI usability,
   credential/private-data leakage, no unauthenticated external mode.
4. **UI/observable behaviour:** all five series/windows, exact interval,
   incomplete-data handling, responsive implementation and fixture/derived
   labels. Check that BEH-001..008 each name an existing executed test that
   actually guards the claimed observable behaviour.
5. **Evidence honesty:** rerun feasible current tests/builds and compare their
   actual results with TC/R1 claims. Fixture success must not be represented as
   live-provider, physical-browser, ARM64/cloud or universal-quality evidence.
   BKL-002..005 must cover remaining live/environment work.
6. **MVP fitness under Owner directive:** experimental/low effort/no hard
   quality target. Identify fix-before-gate defects separately from optional
   post-MVP improvements; do not invent a heavy release gate.

Run at minimum from documented paths, using the existing local environment:
- backend: `.venv-sef/Scripts/python -m pytest -s` from `src/backend`
- frontend: `npm test -- --run` and `npm run build` from `src/frontend`
- project: `python tools/build_index.py`, `python tools/query_graph.py orphans`,
  `python tools/query_graph.py uncovered --type behaviour`, and
  `git --no-pager diff --check`.

Done criterion: one review record with overall PASS or NEEDS-FIXES, numbered
findings with exact file/section evidence and severity, explicit results for
all six groups, actual test/build/check outputs, and an Owner-verdict field
left blank. PASS only with no fix-before-gate finding. Do not require live or
physical environment evidence that the Owner deliberately left as BKL gaps.

**Artifact impact:** `new: independent MVP bundle review record only`; no
product/design/behaviour change and no BEH row.

Abort condition: no live-provider, deployment or physical-device calls. If a
local dependency/tool cannot be exercised after <=3 targeted attempts, record
the exact gap and continue other checks; do not loop/reformulate. A review with
an explicit unexecuted-check finding is complete.

## Estimate
- Duration: M (hours), bounded bundle review.
- Token cost: ~EUR 2-4 estimate.
- Server cost: EUR 0.
- Uncertainty: local tool availability and breadth of code inspection.
- Model class: external review class. Initial Gemini 3.1 Pro Preview dispatch
  failed before review with `prepayment credits depleted`; no review was
  performed. Fallback is Claude Sonnet 4.6 via native Zed sub-agent (not Owner
  relay); record the actual route and failure honestly.

## Your role(s)
Independent Reviewer only. You are not an Author of phase03-08 design/code.
Coordinator controls fixes. No self-review.

## Write-scope (only this file)
- `reviews/2026-11-01-mvp-bundle-review.md`

Generated outputs may refresh only through the required build. Everything else
read-only. No fixes, commits, pushes, tags, deployments or Owner gate verdict.

## Rules
- Inspect implementation and tests directly; evidence over reports.
- Preserve original artifacts/reviews. No new content decisions or scope growth.
- Review record English; closing report German, concise.
- Report actual duration/token/server cost vs estimate; do not invent billing.

## Closing report
Return verdict, finding IDs/severity, test/build counts, material evidence or
gaps, exact review-record path, and actual cost evidence. No commit.
