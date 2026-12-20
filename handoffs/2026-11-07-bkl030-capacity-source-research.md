# Handoff: BKL-030 register installed-capacity source research

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner directive 2026-11-07.
- Current physical model uses fixed planning capacities (onshore 70 GW,
  offshore 15 GW, solar 130 GW). Scale/monthly calibration can adapt indirectly,
  but `capacity_mw` is not learned or provider-updated. Owner wants capacity
  adaptation placed on the backlog, likely starting with data-source research.
- This is REGISTRATION ONLY, not execution of the research and not a capacity
  algorithm/provider decision. Keep separate from the following docs/help unit.

## Task
- Add BKL-030 using the current next-free marker and increment to BKL-031 in
  the same edit. Type research, priority P2, owner coordinator, status open.
- Scope: identify authoritative, timestamped installed-capacity data for German
  solar, onshore and offshore; evaluate regional granularity, publication lag,
  historical revisions, licence/API/access/cost and suitability as time-varying
  `capacity_mw` input with guarded holdout validation. Do not contact providers
  or select a source in this registration unit.
- Link existing relevant IDs only: REQ-001, REQ-002, REQ-004, REQ-006, REQ-028,
  RISK-002, TC-015. Do not create a BEH row: no observable behavior changes.
- Record CHG-056 and current STATE/register outputs. Keep BKL-027/029 closed,
  BKL-002 blocked and BKL-003/005/023 unchanged.

Done criterion: one slim open BKL-030 row exists, marker BKL-031, generated
INDEX/TRACEABILITY/graph current, 0 uncovered BEH, only known CHG-004 orphan,
independent reviewer confirms scope/IDs/no research claims.

**Artifact impact:** new open research backlog item BKL-030 plus CHG/STATE;
no BEH/product/provider/model change.

Abort condition: <=3 targeted tooling attempts then STOP with evidence. No
research execution, provider calls, docs/help edits, commit/push or deployment.

## Estimate
- Duration: S (<15 min).
- Token cost: ~EUR 0.5-1 including focused independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: none material; research itself is a later unit.
- Model class: mechanical registrar; independent standard review.

## Roles and write-scope
- Author/Registrar; separate independent Reviewer.
- Write only `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`,
  `TRACEABILITY.md`, `graph.json`, this handoff,
  `reviews/2026-11-07-bkl030-review.md` (Reviewer only), WORKLOG at close.
- No backend/frontend/docs/tools changes.

## Closing
- Report exact row/marker/graph and commit draft `Register capacity source research`.

## Coordinator completion (2026-11-07)
- **COMPLETED.** Independent review `822e049c` PASS. BKL-030 open as research,
  next-free BKL-031 at this unit close; no source/provider decision or BEH.
