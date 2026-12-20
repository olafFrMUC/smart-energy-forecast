# Handoff: smart-energy-forecast - owner-directed MVP/follow-up release scope

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Author/Registrar session `0aeca273-4f3f-4f7c-bd80-240c34cd7ee3`; DEC-002, R1 10 REQ, R2 18 REQ, REQ-019/023 unscheduled under OQ-018.
- Independent same-reviewer formal review PASS with no findings (`reviews/2026-11-01-phase-01-release-scope-review.md`). Owner-gate worksheet refreshed with release mapping and seventh phase-01 OQ-018 choice.
- Actual author S (<1 h), review ~3 min, gate refresh S; server EUR 0; token billing unavailable. Owner release-scope/OQ/item/final verdicts and commit/baseline remain pending.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, current `RELEASES.md`, and the owner-added forecast module/API handoff. Follow `workshop/skills/review-gates/README.md` for decision recording.
- Binding OWNER decision, 2026-11-01 (German): "die Kosten- und CO2-Vorachau inkl. API als MVP-release einplanen. Die Integration des Fahrzeugs mit Ladeplanung kann dann als Folge-Releas umgesetzt werden."
- The owner has decided the release sequence. The owner has NOT decided whether a graphical forecast UI or the full local/cloud portability requirement belongs to the MVP; keep that as an explicit OQ, not an agent choice.

## Task
1. Record accepted DEC-002 for the owner-directed sequence: electricity-cost/CO2 forecast including the separate forecast module/API is the MVP; vehicle integration with charging planning is a follow-up release. Include context, genuine alternatives/trade-offs, the owner's decision, consequences and links. Do not claim gate/baseline approval.
2. Replace the template release placeholders in `RELEASES.md` with an ordered, ID-only plan:
   - R1 MVP owner-mandated core: REQ-004, REQ-029, REQ-030.
   - Add the direct enabling forecast chain as explicitly marked dependency mapping for owner-gate review: REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-028. These are supporting existing requirements, not new product scope.
   - R2 follow-up: existing vehicle-integration, learned driver profile, charging-planning/override and associated vehicle/history UI requirements (expected REQ-008..REQ-018, REQ-020..REQ-022, REQ-024..REQ-027 as applicable). Do not include REQ-019 automatically; it is the forecast UI subject to OQ-018. Do not split combined REQs silently.
   - Leave any cross-cutting requirement not selected for MVP and not inherently vehicle/charging scope explicitly unscheduled rather than forcing it into R2.
   - Replace the template's "all MUST = MVP" language: release membership is explicit and a MUST priority does not itself mean MVP.
   - No dates. Entries reference REQ IDs and do not restate requirement text.
3. Add phase-01 OQ-018 for the remaining MVP boundary, with owner-decidable options and trade-offs:
   - A API-only forecast MVP (no REQ-019 UI; REQ-023 full portability not committed);
   - B forecast API + graphical forecast view (adds REQ-019; REQ-023 not committed);
   - C forecast API + graphical forecast view + full local/cloud portability (adds REQ-019 and REQ-023).
   Recommendation may be B only if clearly labelled a proposal; no option is pre-selected. State what happens to unselected REQ-019/REQ-023 (explicitly unscheduled, not silently deleted or forced into vehicle R2). Link affected REQ/RISK IDs.
4. Update CHG-002 with DEC-002/release scope/OQ-018 and actual counts/affected IDs; update STATE counts and next action to independent release-scope review before the refreshed owner gate. Rebuild INDEX/TRACEABILITY/graph and run `python tools/build_index.py`, `python tools/query_graph.py orphans`, and `git diff --check`.

Done criterion: DEC-002 faithfully records the owner's sequence; R1 contains the mandated forecast/API core and explicit enabling dependencies, R2 contains vehicle/charging follow-up scope, no vehicle/charging REQ is assigned to MVP; OQ-018 keeps UI/full-portability open; MUST/MVP conflict is removed; all entries are ID-only with no dates; CHG/STATE/counts/generated files are consistent; required checks exit 0; no final owner gate/commit/baseline.

**Artifact impact:** updates: `DECISIONS.md`, `RELEASES.md`, `OPEN-QUESTIONS.md`, `CHANGELOG.md`, `STATE.md`; generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`. No requirement text, implementation, deployed behaviour or BEH row changes.

Abort condition: at most 3 targeted attempts per REQ release mapping/OQ/tool check. If a mapping is genuinely ambiguous, leave it explicitly unscheduled or under OQ-018 and report it; do not invent scope or loop.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 2-3 (estimate).
- Server cost: EUR 0.
- Uncertainty: combined UI/history requirements and cross-cutting portability require careful non-silent release mapping.
- Model class: standard.

## Your role(s)
- Author/File-Holder for recording the owner-directed release scope; Registrar for CHG/STATE/generated consistency.
- Independent phase-01 Reviewer verifies the release mapping afterward; reviewer != author.
- Owner retains OQ-018, all REQ verdicts and final gate verdict.

## Write-scope (only these files)
- `apps/smart-energy-forecast/DECISIONS.md`
- `apps/smart-energy-forecast/RELEASES.md`
- `apps/smart-energy-forecast/OPEN-QUESTIONS.md`
- `apps/smart-energy-forecast/CHANGELOG.md`
- `apps/smart-energy-forecast/STATE.md`
- Generated `INDEX.md`, `TRACEABILITY.md`, `graph.json` via build only
- Everything else read-only, including requirements, gate worksheet, prior reviews, handoffs, tools, source material and product code.

## Rules
- Project documents English; report German. Evidence and one-editor rules apply.
- No commits, pushes, tags, deployment, release implementation or baseline/gate decision.
- Do not edit prior review/verification/gate records in this unit.
- Report actual vs estimate, DEC/R1/R2/OQ IDs, exact REQ mappings, validation evidence and remaining owner choice. Coordinator updates handoffs/WORKLOG.
