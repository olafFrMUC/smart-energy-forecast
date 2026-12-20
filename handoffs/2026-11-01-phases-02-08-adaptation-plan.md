# Handoff: smart-energy-forecast - phases 02-08 adaptation plan (from the consistency review)

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Researcher/Planner session `6ed039fd-09c6-42e3-8203-308ea1f517af`; plan `research/2026-11-01-phases-02-08-adaptation-plan.md`.
- Verified four sections, 12/12 findings triaged (a=7/b=2/c=3), all 28 omissions +14 duplicates dispositioned, 24 units across phases 02-08, and 5 open Owner selections. No fixes/content decisions/register edits/commits.
- Actual duration not verifiable; server EUR 0; token billing unavailable (estimate M/~EUR 2-4). Owner decision batch D-01.1..D-01.4 + D-02 is now the execution gate.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, then this handoff. Targeted greps.
- Input (the binding basis): the independent consistency review record
  `reviews/2026-11-01-transfer-consistency-review.md` and the transfer's
  mapping table. Do NOT re-run the transfer or re-review from scratch -
  you CONSOLIDATE findings into a plan.

## Prerequisites (verify, do not assume)
- The transfer of phases 02-08 is complete AND the independent
  consistency review (Gemini, external) is delivered, with per-phase
  verdicts and a findings list.
- Phase 01 is owner-GATED (30 REQ baselined, DEC-003..009 accepted).
  Adaptations must conform to it; changing a gated requirement is an
  owner decision, never a plan default.

## Task
Produce `research/2026-11-01-phases-02-08-adaptation-plan.md` - the
owner-decidable adaptation plan for the transferred phases, in four
sections:

1. **Triage of the review findings** into exactly three buckets:
   - (a) **Mechanical fixes** (format, naming, mapping, register
     conformity) - can be executed without owner content decisions.
     Group them per phase into small units with done criteria.
   - (b) **Content decisions** (scope, thresholds, technology choices,
     requirement changes) - each becomes an OPTION PROPOSAL with 2-3
     options, a recommendation, and the trade-off. Never decide these
     in the plan; they go to the owner (batch into the decision agenda).
   - (c) **Deferred / out-of-scope** - items that legitimately belong to
     a later phase or are not needed; justify each in one line.

2. **Per-phase execution plan** (02..08): the ordered unit list, each
   with: goal, the mechanical done criterion, estimate (S/M/L), model
   class (standard for builds, mechanical for migrations, external for
   reviews), write-scope, and the `Artifact impact:` line. Sequence
   register-touching units (one-editor rule). Every unit that changes
   observable behaviour notes its BEH-row duty.

3. **Owner decision batch:** the (b) items formatted for the decision
   agenda (`decision-meetings/agenda.md` if the project has one, else
   as a section in the plan), each with options + recommendation +
   trade-off. Keep them few and management-ready.

4. **Residual risk + open questions:** what the transfer/review could
   NOT verify (e.g. code never executed, Gemini claims without source),
   each as an OQ or a named verification step in a later unit. Honest
   gaps, not reassurances.

Done criterion: the plan file exists with all four sections; every
review finding is triaged exactly once (a/b/c); every (a) item has a
done criterion + estimate + model class; every (b) item has options +
recommendation; no content decision is taken by the plan itself;
`python tools/build_index.py` runs clean after any register touch.

**Artifact impact:** updates: `research/2026-11-01-phases-02-08-adaptation-plan.md`
(new), optionally `decision-meetings/agenda.md`; no product/register
changes in this planning unit (execution follows the owner's go).

Abort condition: <=3 targeted attempts to resolve a finding's triage
bucket; if a finding cannot be triaged confidently, place it in (b) as
an owner question with the uncertainty named - do not guess.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 2-4 (estimate, order of magnitude).
- Server cost: EUR 0.
- Uncertainty: number of (b) content decisions the review surfaced.
- Model class: **standard (Kimi K3.1-pro).** Consolidation and planning
  with mechanical done criteria; the content judgement was the external
  reviewer's job, the decisions are the owner's.

## Your role(s)
- Author of the adaptation plan (Researcher/Planner hat).
- No Reviewer role (the review is done), no execution of fixes, no
  owner content decisions.

## Write-scope (only these files)
- `apps/smart-energy-forecast/research/2026-11-01-phases-02-08-adaptation-plan.md`
- `apps/smart-energy-forecast/decision-meetings/agenda.md` (only if it
  already exists; otherwise keep the batch inside the plan)
Everything else read-only.

## Rules
- Evidence rule: triage cites the review finding IDs; no new claims
  without a file/command basis.
- Options, not decisions, for content; the owner decides.
- Plan English; report to the steering chat in German.
- No commits, pushes, or execution of the plan in this unit.
- At close: report the (a)/(b)/(c) counts, the per-phase unit list, the
  owner decision batch, and a commit-message draft for the plan.
