# Handoff: efficient MVP design bundle, phases 03-05

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED.** Author/Registrar session `1badca7c-3a15-4a99-ad9b-fe2b1a00be9c`; 7 SUB, 8 IF, 18 allocations and 18 current TCs cover 11 R1 REQs plus REQ-023; ten legacy dispositions retained.
- Coordinator mechanically verified CHG-009/STATE and the build; only known CHG-004 orphan. A targeted same-Author follow-up removed accidental R2 journey wording from TC-014; no independent review per Owner bundle directive.
- Artifact impact verified; documentation-only, no BEH. Actual about 1 h (M), server EUR 0, token actual unavailable (estimate ~EUR 2-4). No commit/push/tag.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, then the binding coordinator handoff
  `handoffs/2026-11-01-sef-coordinator-term2.md`. Use targeted reads/graph
  queries. Read the transferred phase artifacts and adaptation-plan sections
  2.3-2.5 only as input; the Owner's efficiency variant below supersedes their
  per-phase review/gate and all-30-REQ implementation scope.

## Task
Create ONE lean, implementation-ready design bundle for the 11 R1 requirements
(REQ-001..007, REQ-019, REQ-028..030) plus architecture-binding REQ-023.
Do not expand into R2 vehicle/charging work. Use accepted DEC-001..016 and the
phase-01/02 baselines; make no new product/content decisions.

1. **Phase 03 inside 02:** add a concise current validation-concept section to
   `02-solution-concept/solution-concept.md`. Define the later MVP smoke and
   decidable evidence for each of the 11 R1 REQs, REQ-023 portability treatment,
   and explicit dispositions for the ten legacy TCs as source history only.
   Make `03-validation-concept/validation-concept.md` a short non-authoritative
   pointer to that section; do not maintain a second validation concept.
2. **Phase 04:** replace transferred architecture fragments with a compact
   current architecture: single-responsibility SUB modules, typed IF contracts,
   data shapes/units/error/empty/partial cases/versioning, provider adapters,
   internal 168-hour wind/solar/CO2 modelling, SQLite persistence, React UI,
   independent FastAPI forecast module with fixed-key controlled access, and
   common local/cloud images. Keep Electricity Maps access/rights unverified
   and provide an explicit fixture/derived-data development path without
   pretending live carbon access.
3. **Phase 05:** specify each current SUB and create
   `05-module-specification/test-cases.md` as the TC allocation derived from
   Phase 04. Every allocated sub-requirement has at least one decidable TC;
   every referenced REQ/SUB/IF exists. Preserve all ten legacy TC dispositions
   without reusing legacy IDs as current bindings.
4. Use the exact allocation header `| REQ-### | SUB-### | IF-### |` with IDs
   only. Allocate the 11 R1 REQs and REQ-023; do not manufacture R2 design just
   to satisfy the superseded all-30 plan. Start new SUB/IF/TC IDs at 001 and
   keep them unique/stable.
5. Add CHG-009 with machine-readable affected IDs. Update STATE from completed
   phase-02 baseline approval to active MVP execution. Rebuild generated files.

Done criterion: phase-03 validation section in 02; one pointer-only 03 artifact;
current 04 architecture and 05 module/test specifications; all 11 R1 REQs plus
REQ-023 allocated to existing SUB/IF IDs with decidable TC coverage; ten legacy
TC dispositions; no R2 implementation expansion; CHG-009/STATE current;
`python tools/build_index.py`, `python tools/query_graph.py orphans` and
`git --no-pager diff --check` pass, with nonzero IF/allocation/TC counts and no
unknown-ID warnings. This is documentation/design only: no application tests
or implementation claims.

**Artifact impact:** `updates: 02-solution-concept validation section;
03-validation-concept pointer; 04-architecture current SUB/IF/allocation;
05-module-specification current SUB and derived TC allocation`. No BEH row:
no observable behaviour is implemented by this design unit.

Abort condition: all required inputs are local. If a named artifact/ID cannot
be resolved after <=3 targeted local checks, STOP and report the gap; do not
search/reformulate indefinitely. No external provider calls.

## Estimate
- Duration: M (hours), keep the bundle lean.
- Token cost: ~EUR 2-4 estimate.
- Server cost: EUR 0.
- Uncertainty: parser-sensitive allocation/TC formats; use README examples and
  the build rather than prose deliberation.
- Model class: standard.

## Your role(s)
Author for phases 03-05; Registrar for CHG/STATE/generated outputs. One editor
for all write-scope files. No independent review in this unit: the Owner has
explicitly bundled independent review before the shared MVP gate.

## Write-scope (only these files)
- `02-solution-concept/solution-concept.md`
- `03-validation-concept/validation-concept.md`
- `04-architecture/architecture.md`
- `05-module-specification/module-specification.md`
- `05-module-specification/test-cases.md`
- `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only: no requirements, releases, DEC/OQ, BEH/BACKLOG,
product code, reviews or other handoffs.

## Rules
- The efficiency variant is binding: no phase-03/04/05 gate/review/baseline and
  no separate phase-07 artifact.
- Preserve baselined scope, recommendation-only boundary, `cbpf` semantics,
  derived-data labels, controlled API access and unverified provider/code
  limitations. No active vehicle control or R2 implementation.
- Prefer compact tables/contracts over essays. Preserve useful source substance
  but do not copy obsolete stacks, legacy requirement meanings or fake results.
- Run required checks from project root; report actual outputs and any known
  orphan truthfully. No commits/pushes/tags/deployments/external calls.
- Project documents English; closing chat report German.

## Closing report
Return concise German: artifacts/ID counts, R1+REQ-023 allocation and TC
coverage evidence, legacy dispositions, exact check outputs, artifact-impact
confirmation, deferred items, actual duration/token/server cost vs estimate.
No commit. Coordinator will mechanically check and dispatch implementation.
