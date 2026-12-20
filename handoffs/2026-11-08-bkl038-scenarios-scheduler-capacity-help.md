# Handoff: BKL-038 user handbook/help for new scenario, scheduler and capacity state

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner explicitly asked which of the
  previous explanations should enter `docs/BENUTZERHANDBUCH.md` and to update it
  together with the Hilfe page on 2026-11-08.
- Current reviewed units to document accurately: BKL-034 physical storage,
  BKL-035 incremental trade sensitivity + frozen benchmark, BKL-036 optional
  durable scheduler (DISABLED default), BKL-037 offline latest-revised capacity
  snapshot evaluation. Preserve all code/research; docs/help only.
- BKL-030 capacity research and BKL-037 evaluation are CLOSED. Do not describe
  BKL-030 as still open. Production capacity integration is still no-go.

## Task
1. Update German handbook and in-app Hilfe with concise user-relevant sections:
   - Storage default `none`, physically correct dt=0.25h, sqrt round-trip charge/
     discharge efficiency, SOC/power limits and initial-SOC horizon effect;
     scenarios are programmatic assumptions, not telemetry/optimization.
   - Trade default `none`: incremental F sensitivity `R_after_storage-F` and
     `F*import_factor` in CO2 numerator; actual cbpf is national aggregate for
     CO2 only, while price retains synthetic import stack; no future-flow/NTC/
     partner or causal claim. Distinguish this from actual trade forecasting.
   - Scheduler is DISABLED by default, not an LLM: persistent run ledger/idempotent
     input hash, per-family retry, SQLite lease/fencing single writer, optional
     configurable 01:00 Europe/Berlin worker with latest-due catch-up/no bulk and
     safe `/health` recalibration evidence. Enabling requires Owner config.
   - Capacity adaptation: Energy-Charts monthly `/v2/installed_power`, immutable
     offline latest-revised snapshots, current-month exclusion and solar DC/AC
     separated; wind only cap/no general capacity response. Production remains
     no-go pending point-in-time/revision and AC/DC semantics. MaStR is regional
     primary-registry follow-up, SMARD only corroboration at current evidence.
2. Include a SMALL honest influence example from the reviewed frozen benchmark:
   trade +2,000 MW mean price delta -0.634511 ct/kWh and CO2 proxy -4.131557
   g/kWh; storage-only +0.099094 ct/kWh and -0.717573 g/kWh. State exact scenario
   boundary (2,000 MW incremental sensitivity, frozen 2025-12-02 cutoff) and
   that these are scenario deltas, not accuracy/causal/measured-CO2 evidence.
   Optional capacity MAE: solar DC 2,496.265083 and AC 2,501.301171 vs fixed
   2,621.608508 MW; wind fails previous/baseline and changes only clipping.
3. Explain what NOT to infer: no percentage of real-world savings, no real SOC/
   curtailment/NTC/partner mix, no measured CO2 or guaranteed learning. Link to
   the three research records for detail rather than copying the full analysis.
4. Update BEH-009 observable help tests for storage/trade defaults, scheduler
   disabled/single-writer semantics and capacity no-go. No new BEH row. Register
   BKL-038->BKL-039 and CHG-067; close after independent review.

Done criterion: both user documents match current code/research and clearly
separate scenario sensitivity from forecasts; frontend tests/build PASS; graph
0 uncovered BEH/only CHG-004; independent review PASS.

**Artifact impact:** updates handbook/Hilfe and BEH-009 observable help content/
tests; BKL/CHG/STATE. No product/algorithm/provider behavior changes.

Abort condition: <=3 targeted attempts per test/build failure then STOP with
exact evidence. No provider calls, new model/scheduler activation, capacity
research, commit/push/deploy.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-2 including independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: avoiding stale BKL status and overlong one-line help edits.
- Model class: standard documentation; independent standard review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second.
- Write only `docs/BENUTZERHANDBUCH.md`, `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `BEHAVIOUR.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated registers, this handoff,
  `reviews/2026-11-08-bkl038-review.md` (Reviewer only), WORKLOG.
- No backend/model/tools/CI/provider changes.

## Closing
- Report included/excluded explanation choices, exact tests/graph and commit draft
  `Document scenarios scheduler and capacity evaluation`.

## Execution record (2026-11-09, Author/Registrar)
- Handbook and Hilfe now include the corrected storage/trade `none` defaults and
  formulas, actual-cbpf CO2-only versus synthetic-price-import boundary, the exact
  frozen 2025-12-02 trade/storage deltas, and explicit exclusions for real-saving
  percentages, real SOC/curtailment/NTC/partner mix, measured CO2, accuracy and
  causality. The storage-only assumptions are stated with the values.
- The scheduler section covers Owner-gated DISABLED, deterministic/no-LLM execution,
  persistent input-hash ledger/idempotency, per-family retry, SQLite lease/fencing
  single writer, configurable 01:00 Europe/Berlin latest-due catch-up without bulk,
  safe health evidence and no guaranteed learning.
- Capacity text marks BKL-030 and BKL-037 closed, covers immutable offline
  latest-revised monthly installed-power snapshots, current-month/period-end rules,
  separate solar AC/DC, cap-only wind, the reviewed descriptive solar MAEs and wind
  guard failures/clipping, and continued production NO-GO. MaStR/SMARD boundaries are
  retained. Only the storage/trade, scheduler and capacity research records are linked;
  Gemini prompts, raw hashes, full research tables and implementation detail are excluded.
- BEH-009 remains the only behaviour row and now asserts the defaults, exact deltas,
  scheduler disabled/idempotent/single-writer semantics and capacity no-go. Full
  frontend: 14/14 PASS. Production build: PASS with only the existing chunk-size
  advisory. Five register-tooling tests PASS. Generated graph: 211 nodes/1,296 edges,
  zero uncovered BEH and only known CHG-004 orphan; `git diff --check` PASS with only
  existing LF/CRLF advisories. Backlog: BKL-002 blocked and
  BKL-003/005/023/038 open; next-free BKL-039, BEH-025.
- BKL-038 remains OPEN for the independent Reviewer; do not close before PASS.
  No backend/tools/provider/model/scheduler activation/capacity research change,
  commit/push or deployment occurred. Commit draft remains
  `Document scenarios scheduler and capacity evaluation`.

## Final registrar closure (2026-11-09)
- Independent review `b68f1efc` is **PASS with no actionable findings**. The reviewer
  verifies the documentation against implementation/research and independently confirms
  36 focused backend tests, frontend 14, non-emitting TypeScript and five tooling tests.
- BKL-038 is **closed and removed** under CHG-067. Next-free BKL-039 and BEH-025 are
  unchanged. Open backlog is exactly BKL-002 (blocked) and BKL-003/005/023 (open).
- Final generated graph: 210 nodes/1,289 edges, zero uncovered BEH and only known
  CHG-004 orphan; five register-tooling tests PASS.
- This registrar closure makes no handbook/help/test/BEH content edit or new ID and
  no backend/tools/provider/model/scheduler/capacity change, commit/push or deployment.

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Frontend is HTTP 200 text/html on clean Pi 72a0d17. Built `index-Dyedcuir.js`
  contains once each `Standard ist DISABLED`, `BKL-030 ist abgeschlossen`,
  `Die Produktionsintegration bleibt NO-GO`, `Speicherstandard: none` and
  `Handelsstandard: none mit F = 0 MW`.
- This is deployed-asset evidence, not a physical-browser or accuracy claim. No
  content/product edit, new ID, deployment action, commit or push by this registrar.
