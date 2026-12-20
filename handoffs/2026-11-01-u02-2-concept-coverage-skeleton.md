# Handoff: smart-energy-forecast - U02.2 evaluated options and requirements-coverage skeleton

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Author/Registrar session `4a3c7f44-c027-41b9-a20b-c7536e8c9e85`; substantive SC 3.x sections and evaluated options, CHG-005/STATE.
- Coordinator independently verified 29/29 R1/R2 coverage, REQ-023=`SC 3.1/3.8`, total 30/30 covered, 83 nodes/251 edges, no new orphan (known isolated CHG-004 only).
- Actual duration/token billing unavailable; server EUR 0. U02.3 is ready; no DEC/OQ/REQ/RELEASES/code edits or commits.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, the current transferred `02-solution-concept/solution-concept.md`, adaptation plan U02.2, and targeted baseline requirements/RELEASES/DEC/OQ entries. U02.1 is independently PASS.
- Binding method: Content-migration pattern in `workshop/handoff-template.md` and `workshop/skills/testable-requirements/README.md` section 0b: preserve over rewrite, one-line reason for every format-forced adaptation, ~2-minute per-element time-box, 50% checkpoint.
- Accepted decision baseline: DEC-003 and DEC-010..013. Open OQ-004..008, OQ-013, OQ-015 and OQ-019 remain open. U02.3 will incorporate Owner verdicts into the final chosen concept; U02.2 only builds the evaluated-options/coverage proposal.

## Task
1. Restructure the transferred solution concept into substantive `SC 3.x` sections and an evaluated-options record. Preserve source text unless a binding workshop format rule requires adaptation; record a one-line reason per adapted row/section. Do not freely rewrite or "improve" source content.
2. Add `## 4. Requirements coverage` with a parser-conformant two-column table: `| REQ-### (or ranges) | SC 3.x |`. Cover all **29 R1/R2 requirements** with substantive concept sections; use an explicit baseline-consistent deferral only where genuinely appropriate. Treat **REQ-023 explicitly as binding architecture input** even though unscheduled. Every coverage reference must point to a section that actually addresses the requirement, not a nominal heading.
3. Preserve evaluated alternatives and trade-offs. Correct stale source DEC references as source references, not current decisions. Clearly distinguish accepted current decisions (DEC-003/DEC-010..013) from rejected/open source proposals. Do not modify DEC/OQ registers in this unit and do not silently close OQ-004..008/013/015/019.
4. Handle active-charging source material only as a marked conflict/proposal relative to DEC-003's recommendation-only scope; do not resolve or implement the conflict in U02.2. Accepted deployment choices may be referenced, including Raspberry Pi `raspberrypi.local` as first target, but do not claim deployment.
5. Record a **50% migration checkpoint** in the concept as an HTML comment after at least 15/29 R1/R2 requirements have coverage dispositions, including mapped/total and current UNRESOLVED marker count. Apply the ~2-minute time-box per source element; unresolved format/content fit becomes `<UNRESOLVED: ...>` with an existing OQ link, not an agent decision.
6. As Registrar, create CHG-005 with actual coverage/artifact impact, update STATE to U02.2 proposal complete pending Coordinator mechanical check, next U02.3, and rebuild INDEX/TRACEABILITY/graph. Run `python tools/build_index.py`, `python tools/query_graph.py orphans`, `git diff --check`, and a mechanical check that all 29 R1/R2 REQ IDs have valid SC 3.x coverage and REQ-023 is explicitly addressed. Report exact counts.

Done criterion: substantive SC 3.x sections and evaluated options exist; all 29 R1/R2 REQs have real coverage or explicit justified deferral; REQ-023 is binding/explicit; accepted vs open/rejected choices are not confused; active control is not presented as current scope; 50% checkpoint/adaptation reasons are recorded; CHG-005/STATE/generated files are consistent and checks green; no DEC/OQ/REQ/RELEASES/code edits, final chosen concept, gate or commit.

**Artifact impact:** updates: `02-solution-concept/solution-concept.md`, `CHANGELOG.md`, `STATE.md`; generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`. No product behaviour and no BEH row.

Abort condition: <=3 targeted attempts per source element/coverage mapping/command, then insert a precise marker or STOP with partial counts; do not invent coverage, rewrite freely or loop.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 3-5 (estimate).
- Server cost: EUR 0.
- Uncertainty: mapping 29 baseline requirements to legacy concept substance without inventing coverage.
- Model class: standard.

## Your role(s)
- Author/File-Holder for the concept proposal; Registrar for CHG/STATE/generated consistency.
- Independent phase-02 review occurs after U02.4; you do not issue a review/gate verdict.
- Owner decisions are already recorded; final incorporation is U02.3.

## Write-scope (only these files)
- `apps/smart-energy-forecast/02-solution-concept/solution-concept.md`
- `apps/smart-energy-forecast/CHANGELOG.md`
- `apps/smart-energy-forecast/STATE.md`
- Generated `INDEX.md`, `TRACEABILITY.md`, `graph.json` via build only
- Everything else read-only, including requirements, DECISIONS, OPEN-QUESTIONS, RELEASES, other phase artifacts, src, reviews, handoffs and tools.

## Rules
- Project documents English for new content; preserve source text for later U02.4 translation. Report German.
- Evidence and one-editor rules apply. No commits, pushes, tags, deployment, tests, final concept or gate decisions.
- Do not edit review originals or generated files by hand.
- Report actual vs estimate, 50% and final coverage counts, adaptation reasons, unresolved markers, exact command evidence and U02.3 readiness. Coordinator updates handoffs/WORKLOG.
