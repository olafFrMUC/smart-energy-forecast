# Handoff: smart-energy-forecast - phase-01 requirements review fixes

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: separate Fix Author/Registrar session `e75e1a67-7f7e-408a-ad8e-7070c13ff966`; all F-01..F-10 incorporated, adding REQ-028 and OQ-015/OQ-016.
- Same independent Reviewer verified 10/10 VERIFIED-FIXED, PASS, 0 new findings (`reviews/2026-11-01-phase-01-requirements-review-verification.md`).
- Actual ~6 min plus ~3 min verification; server EUR 0; token billing unavailable. Owner scope choices/content gate and commit remain pending.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, then the original independent review `reviews/2026-11-01-phase-01-requirements-review.md` and the takeover handoff. The review is an original record: DO NOT edit it.
- Binding method remains `workshop/skills/testable-requirements/README.md` and `workshop/skills/review-gates/README.md`.

## Task
Incorporate all ten findings F-01..F-10 into the actual draft artifacts. You are a new File-Holder, not the Reviewer and not the original Author. Use the review's suggested fixes as binding direction while preserving plain-language statements and technology neutrality.

Minimum required resolution:
1. **F-01:** define MAE/RMSE target variables and horizon-specific counts unambiguously; make REQ-007's controlling target-specific/aggregation gate and OQ-004 options consistent; add an observable pass check for the recent-90-day weighting.
2. **F-02:** replace subjective UI usability with objective layout/readability/interaction checks on OQ-013 clients.
3. **F-03:** require the complete deferred schedule to satisfy departure/availability constraints and REQ-014. Do not silently permit target relaxation; if needed, prepare an owner option rather than deciding it.
4. **F-04:** resolve the source-fidelity gap between three user presets and continuous intermediate weighting. Either retain technology-neutral intermediate-weight acceptance (including normalization decision) or add an assigned owner scope OQ with explicit three-preset reduction, options and consequences. Do not silently choose.
5. **F-05:** make historical/current generation-by-carrier coverage match the primary FR-02 intent, or add an owner scope OQ with full-vs-reduced carrier options and forecast consequences. Ensure criteria cannot pass on an empty/unavailable required carrier set.
6. **F-06:** require an agreed non-empty vehicle-history fixture with both known trip and charging events; absent source history capability fails and routes to OQ-008 scope review.
7. **F-07:** supply the dangling wind/solar generation-outlook capability through a technology-neutral new or extended REQ linked to REQ-019/OQ-007, and update source coverage/CHG/STATE/counts. Do not prescribe a model or architecture.
8. **F-08:** apply objective responsive-client checks to REQ-017 and REQ-020 and include them in OQ-013's affected IDs, unless an explicit owner scope OQ says otherwise.
9. **F-09:** align REQ-025 statement and criterion, preferably by narrowing to the primary source's storage/log disclosure scope; do not broaden security scope or prescribe algorithms without owner direction.
10. **F-10:** narrow the REQ-008 statement to the source-grounded SoC/range/plug/charging-power status, or define and test the intended driving field through OQ-008. Do not leave statement/test breadth mismatched.

As Registrar, update CHG-002's change/counts/affected IDs/impact to describe the review-fix state accurately, update STATE counts/next action to same-reviewer verification, and rebuild generated files. Run `python tools/build_index.py`, `python tools/query_graph.py orphans`, and `git diff --check`. Keep requirements DRAFT and unbaselined. Do not add a gate verdict.

Done criterion: every F-01..F-10 has a concrete artifact change or an explicit owner-decidable OQ where scope is genuinely open; no finding is silently dismissed; all cross-references, source coverage, CHG/STATE counts and generated files are current; required checks exit 0; no commit. Return a finding-by-finding incorporation table for the same Reviewer's verification.

**Artifact impact:** updates: `01-requirements/requirements.md`, `OPEN-QUESTIONS.md`, `CHANGELOG.md`, `STATE.md`; generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`. `RISKS.md`, `GLOSSARY.md`, and `BACKLOG.md` may change ONLY if directly required by a named finding. No implementation/deployed behaviour and no BEH row.

Abort condition: at most 3 targeted attempts per finding or tool check. If a finding needs unavailable owner content and cannot be converted into a clear option proposal, STOP that fix and report it; do not invent a decision or loop. Partial completion with exact remaining findings is valid evidence.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 2-4 (estimate, order of magnitude).
- Server cost: EUR 0.
- Uncertainty: F-04/F-05/F-07 may add OQs/REQ and downstream source/register updates.
- Model class: standard.

## Your role(s)
- Fix Author/File-Holder for the named draft/register files; Registrar for CHG/STATE/generated consistency.
- Independent Reviewer session `cd5005e5-d413-4c54-acd6-dc022526123a` will verify every finding afterward; you do not review your own fixes.
- Owner retains scope decisions, mandatory content review, and gate verdict.

## Write-scope (only these files)
- `apps/smart-energy-forecast/01-requirements/requirements.md`
- `apps/smart-energy-forecast/OPEN-QUESTIONS.md`
- `apps/smart-energy-forecast/CHANGELOG.md`
- `apps/smart-energy-forecast/STATE.md`
- Conditional only for a named finding: `RISKS.md`, `GLOSSARY.md`, `BACKLOG.md`
- Generated `INDEX.md`, `TRACEABILITY.md`, `graph.json` via the build tool only
- Everything else is read-only, especially the original review record, handoffs, DECISIONS.md, tools, source material, and product code.

## Rules
- Project documents English; report German. Evidence rule and one-editor rule apply.
- No commits, pushes, tags, gate/baseline claims, or owner decisions.
- Do not edit the original review or generated files by hand.
- Report actual vs estimate, finding-by-finding changes, new REQ/OQ IDs/counts, validation output, and remaining owner options. Coordinator updates handoffs and WORKLOG.
