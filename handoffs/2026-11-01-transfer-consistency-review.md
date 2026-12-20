# Handoff: smart-energy-forecast - phases 02-08 transfer consistency review (independent)

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md` first, then `INDEX.md`, then this handoff. Targeted
  greps, never full register reads.
- Method: `workshop/skills/review-gates/README.md`,
  `workshop/skills/consistency-sweep/README.md`. This is an INDEPENDENT
  review (Reviewer != Author) of the mechanical transfer, NOT the owner
  content review and NOT a phase gate verdict.

## Prerequisites (verify, do not assume)
- The mechanical transfer of phases 02-08 (Gemini workproducts ->
  workshop structure) is COMPLETE. Read its mapping table
  (`handoffs/2026-11-01-phases-02-08-content-migration.md` completion note / mapping table) and the
  produced artifacts in `02-solution-concept/`, `03-validation-concept/`,
  `04-architecture/`, `05-module-specification/`,
  `06-module-design-and-test/`, `07-integration/`, `08-system-validation/`.
- Source material (read-only): `geminiPrework/01..07_*.md` and
  `geminiPrework/smart-ev-forecaster/` (raw code tree).
- Phase 01 is owner-GATED (PASS 2026-11-01, 30 REQ baselined). The
  transfer must CONFORM to it, not restate it.

## Task
Independent consistency review of the transfer, in three passes:

1. **Source coverage (both directions, mechanical):** every source
   section of Gemini docs 02-07 is mapped exactly once in the transfer's
   mapping table; nothing the transfer produced is invented
   (B->A: every artifact section traces to a source section). List
   unmapped source sections and invented artifact content separately.

2. **Format conformity to the workshop + the gated phase 01:**
   - 02 solution-concept: coverage table rows map REQ-### -> SC 3.x;
     every gated REQ with an R1/R2 assignment is covered or explicitly
     deferred (no silent drops; REQ-023 binding input is honoured).
   - 04 architecture: IF-###/SUB-### registers + allocation table parse
     cleanly (`python tools/build_index.py` runs); no technology
     decisions presented as accepted that phase 01 left open
     (DEC-003..009 are accepted - everything else stays OQ).
   - 05 module-spec + TC allocation: every TC row binds REQ/SUB
     correctly; the two-column requirement discipline is not violated
     downstream.
   - 06 code: the transferred code tree is normalized (no .docx, no
     filenames with spaces/brackets); test files present; NO claim
     that code works without a run.
   - 07/08: integration/validation artifacts reference real seams,
     not aspirational ones.

3. **Defects-as-findings, not fixes:** for every inconsistency record
   a finding with ID, severity (fix-before-verdict / should-fix /
   minor), exact location, why it matters, and a suggested fix. Do NOT
   patch the artifacts.

Done criterion: a written review record
`reviews/2026-11-01-transfer-consistency-review.md` with per-phase
verdicts (PASS / NEEDS-FIXES), the coverage evidence (counts both
directions), the findings list, and the exact command outputs
(build_index, query_graph orphans). No reviewed file edited.

**Artifact impact:** updates: `reviews/2026-11-01-transfer-consistency-review.md`
only (+ generated files refreshed by the required build command). No
register/code/BEH changes in Reviewer scope.

Abort condition: <=3 targeted attempts per named check (a source
section, a command, a file). If still unverifiable, STOP and record the
precise gap as a finding with partial evidence - do not reformulate or
fix the transfer yourself.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 3-6 (estimate, order of magnitude).
- Server cost: EUR 0.
- Uncertainty: number of phases needing deep source-vs-artifact
  comparison; code-tree size in phase 06.
- Model class: **standard (independent native sub-agent fallback).**
  Originally external Gemini 3.1 Pro was mandatory for model diversity.
  On 2026-11-01 the Owner attempted that route, but Gemini returned
  `Request Failed: Your prepayment credits are depleted`. The Owner then
  explicitly instructed the Coordinator to start a sub-agent. This is a
  documented model-diversity deviation, not an external review claim.

## Your role(s)
- Independent Reviewer only. No Author/Registrar/Owner-content role.
- The owner performs content review and gate verdicts separately, after
  the adaptation plan.

## Write-scope (only these files)
- `apps/smart-energy-forecast/reviews/2026-11-01-transfer-consistency-review.md`
- Generated `INDEX.md`, `TRACEABILITY.md`, `graph.json` only through
  `python tools/build_index.py`.
Everything else is read-only (registers, handoffs, source material,
tools, product code, workshop steering files).

## Rules
- Evidence rule: every claim with a file/command output; "not
  verifiable" is a legitimate finding.
- Reviewer != Author; the review record stays untouched after writing.
- Review record English; report to the steering chat in German.
- No commits, pushes, tags, baseline/gate verdicts, or content decisions.
- At close: report verdicts, finding counts/severities, command
  evidence, actual vs estimate, and the deferred items that feed the
  adaptation-plan unit.
