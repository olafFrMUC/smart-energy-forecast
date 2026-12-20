# Handoff: smart-energy-forecast - phase-01 requirements takeover/adaptation

## Completion note (Coordinator, 2026-11-01)
- COMPLETED as DRAFT takeover: 28 REQ after review fixes, all 14 source FR/NFR mapped, 16 OQ, 3 RISK, 0 BKL.
- Independent review found 10 findings; separate fixer incorporated all and the same reviewer verified 10/10 fixed with PASS and no new findings.
- Formal review/verification records are in `reviews/`; owner content review/gate, commit and baseline remain pending.
- Actual: build/author M; review ~12 min; fixes ~6 min; verification ~3 min; server EUR 0; token billing unavailable.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, then this handoff. Use targeted reads for registers.
- Binding method: `workshop/skills/testable-requirements/README.md`, especially section 0 (plain-language statement, measurement machinery only in the acceptance criterion) and the three-part rule. Gate method: `workshop/skills/review-gates/README.md`.
- Authoritative source material (read-only): `geminiPrework/01_Anforderungen_und_Datenquellen_Smart_EV_Charging.md` and `geminiPrework/03_SW_Workshop_Phase01_Requirements_und_Register_Smart_EV.md`. Doc 02 may be consulted only to clarify source intent; it is not an approved architecture.

## Task
1. Replace the REQ-000 sentinel with a coherent DRAFT phase-01 requirements register adapted from Gemini FR-01..FR-10 and NFR-01..NFR-04 plus the more detailed candidate REQ-001..REQ-010 in source doc 03. Cover the source intent without wholesale copying. Split combined statements when needed for one unambiguous, testable requirement per row.
2. Apply the binding two-column discipline mechanically to every row:
   - Requirement: one plain-domain sentence saying WHAT the system does and for WHOM; no metrics, thresholds, fixtures, test jargon, SUB/IF IDs, or technology decisions.
   - Acceptance criterion: what is measured, under which conditions, and the exact pass/fail line. Include relevant units, vectors, sample sizes, fallback behaviour, and stability/quality criteria where the source supports them.
3. Preserve candidate numeric targets as proposed source content, not as verified facts. Do NOT invent missing thresholds, API capabilities, product scope, or architecture choices. Where a decidable criterion or source intent needs owner input, create an OQ with named options/trade-offs and a resolve-by phase; link the affected REQ. Directional criteria are allowed only where section 8 of the skill permits them and must name the comparison/baseline and when the threshold is set.
4. Keep solution choices out of requirements. Do not adopt Gemini's proposed DEC-001..DEC-004 (Python/FastAPI/LightGBM/database/connectors/frontend) as accepted decisions. Carry genuine open source choices into `OPEN-QUESTIONS.md` with owner-decidable options, due phase 02 unless they block the phase-01 requirement itself. Do not create architecture IF/SUB registers or phase-05 TC rows in this unit.
5. Add only source-grounded project risks to `RISKS.md` (for example unofficial vehicle API/access/rate limits or external data dependency where actually relevant), with mitigation and owner role. Add genuinely surfaced non-OQ follow-ups to `BACKLOG.md` using its next-free marker; do not import Gemini's generic phase plan as backlog noise. Define ambiguous domain terms in `GLOSSARY.md` where needed.
6. Include a compact source-coverage note in `01-requirements/requirements.md` mapping every source FR-01..FR-10 and NFR-01..NFR-04 to the adapted REQ IDs. This is takeover evidence, not approval evidence.
7. As Registrar, prepare CHG-002 with machine-readable affected IDs and artifact impact, update `STATE.md` to phase 01 in review with actual counts and next actions (independent review -> fixes -> mandatory owner content review/gate), and rebuild `INDEX.md`, `TRACEABILITY.md`, and `graph.json`. Run `python tools/build_index.py` and `python tools/query_graph.py orphans`; report exact output and remaining open content decisions. Do not mark the phase gated or baselined.

Done criterion: all 14 source FR/NFR items are accounted for in the adapted REQ register/source-coverage note; every REQ statement passes the plain-language/two-column rule; every acceptance criterion is decidable or explicitly tied to an assigned OQ with options rather than invented certainty; no source architecture proposal is silently accepted; OQ/RISK/BKL/GLOSSARY contain only justified entries; CHG-002/STATE/counts/generated files are consistent; both required commands exit 0; work remains uncommitted for independent review and owner content review.

**Artifact impact:** updates: `01-requirements/requirements.md` (complete draft register + source coverage), `OPEN-QUESTIONS.md`, `RISKS.md`, `GLOSSARY.md`, `STATE.md`, `CHANGELOG.md`; conditional `BACKLOG.md` only for genuine follow-ups; generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`. No implementation or deployed observable behaviour changes, so no BEH row in this phase-01 drafting unit.

Abort condition: for each named source expectation (any FR/NFR mapping, source candidate criterion, or required tool check), make at most 3 targeted attempts. If still unresolved, STOP and report the precise gap as an OQ/finding with partial evidence; do not invent content or enter an unbounded rewrite loop.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 3-6 (estimate, order of magnitude; actual billing unavailable).
- Server cost: EUR 0.
- Uncertainty: number of source requirements needing splitting and number of missing/ambiguous acceptance thresholds requiring OQs.
- Model class: standard.

## Your role(s)
- Author/File-Holder for the phase-01 draft artifacts listed in Write-scope.
- Registrar for CHG-002, STATE, generated files, counts, and register-currency check.
- Independent native review follows in a separate sub-agent (reviewer != author).
- Owner performs the mandatory phase-01 content review and gate verdict later; the Author does not pre-empt either.

## Write-scope (only these files)
- `apps/smart-energy-forecast/01-requirements/requirements.md`
- `apps/smart-energy-forecast/OPEN-QUESTIONS.md`
- `apps/smart-energy-forecast/RISKS.md`
- `apps/smart-energy-forecast/GLOSSARY.md`
- `apps/smart-energy-forecast/BACKLOG.md` (only if a genuine non-OQ follow-up surfaces)
- `apps/smart-energy-forecast/STATE.md`
- `apps/smart-energy-forecast/CHANGELOG.md`
- Generated `apps/smart-energy-forecast/INDEX.md`, `TRACEABILITY.md`, `graph.json` via `tools/build_index.py` only
- Everything else, including `geminiPrework/`, other handoffs, reviews, product code, DECISIONS.md, and workshop steering files, is read-only.

## Rules
- Follow `workshop/agent-roles.md`: evidence, one editor per file, reviewer != author.
- Project documents English; chat/report German.
- No commits, pushes, tags, gate verdicts, baseline labels, or product-code imports.
- Treat Gemini as unreviewed source material. Source claims about APIs, costs, model quality, or implementation are not evidence.
- Do not modify `tools/` or generated files by hand. Do not use `> nul` redirects.
- At close, report actual vs estimate, REQ/OQ/RISK/BKL counts, validation evidence, open owner decision proposals, and a commit-message draft. Coordinator maintains handoffs and `workshop/WORKLOG.md`.
