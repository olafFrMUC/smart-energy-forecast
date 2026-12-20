# Handoff: BKL-032 investigation of recurring model recalibration app/agent

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested on 2026-11-08 an
  investigation (not installation) of an app or agent that regularly finds
  better/current model calibrations from new data.
- Existing code already performs on-demand hourly refresh with daily guarded
  renewable/load-price/CO2 recalibration, active-model persistence/restoration
  and per-target holdout guards. Analyze actual code first; do not propose an
  LLM/agent where deterministic existing mechanisms suffice.
- Preserve uncommitted BKL-023 diagnostics and BKL-030 research. No code/model/
  scheduler/provider changes. Research and options only.

## Task
1. Document the CURRENT calibration loop precisely: trigger/cadence, data
   capture, chronological train/holdout, per-target activation, persistence/
   restart, failure/stale behavior and observability. Identify actual gaps
   (e.g. traffic-dependent execution, in-memory day markers, scheduling/locks,
   metrics/alerting, capacity staleness) with code references.
2. Compare 2-3 lean alternatives for regular recalibration:
   A) keep existing on-demand loop with small scheduling/observability changes;
   B) deterministic in-app scheduled worker/job using the same guarded functions;
   C) separate external agent/service. Evaluate correctness, duplicate writes/
   locks, failure recovery, security, operations and token/server cost.
3. Recommend a target architecture and staged validation plan WITHOUT Owner
   decision: deterministic source-of-truth, idempotent runs, no parallel model
   writers, active-version evidence, alarm on repeated stale/error and rollback.
   Explicitly state whether an LLM agent adds value or only cost/risk.
4. Write `research/2026-11-08-recurring-recalibration-architecture.md`.
   Register/close BKL-032 with CHG-061 after independent review; next-free
   BKL-033. No BEH because this is investigation only. Any implementation must
   be a later Owner-approved BKL, not this unit.

Done criterion: current-loop evidence, meaningful option comparison, lean
recommended architecture and validation/rollback path, independent review PASS;
0 uncovered BEH/only CHG-004. No new scheduler/agent installed.

**Artifact impact:** new architecture research and BKL/CHG/STATE only. No BEH/
product/model/scheduler changes.

Abort condition: <=3 targeted code/tooling checks per open question then mark
unknown. No provider calls, external agents, background jobs, commit/push/deploy.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-3 including independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: current runtime concurrency/scheduling semantics.
- Model class: standard Researcher; independent standard review.

## Roles and write-scope
- Researcher/Registrar first; independent Reviewer second.
- Write only the research record, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`,
  generated registers, this handoff, `reviews/2026-11-08-bkl032-review.md`
  (Reviewer only), WORKLOG. No product files.

## Closing
- Report current gaps/options/recommendation and commit draft
  `Investigate recurring model recalibration`.

## Researcher/Registrar checkpoint (2026-11-08)
- Research is complete in
  `research/2026-11-08-recurring-recalibration-architecture.md`, based on
  static inspection of the actual runtime, guards, persistence, health and
  deployment configuration. No provider/external-agent call or background job.
- CHG-061 and open BKL-032 are registered; next-free BKL-033, BEH-023
  unchanged. No product/model/scheduler/provider/BEH change, commit/push or
  deployment. BKL-023 diagnostics and BKL-030 research are preserved.
- Recommendation: durable idempotent orchestration first, then one
  deterministic in-app scheduled writer with SQLite lease/fencing, run/active
  evidence, repeated stale/error alarms and rollback. No LLM in activation.
- Five register-tooling tests PASS; graph 203/1,228 has 0 uncovered BEH and
  only known CHG-004 orphan. `git diff --check` PASS with only the existing
  LF/CRLF advisory. Product suites were not rerun because no product changed.
- **Independent Reviewer next:** write only
  `reviews/2026-11-08-bkl032-review.md`. Do not close BKL-032 before an actual
  independent PASS. After PASS, Registrar removes BKL-032, records final
  graph/tooling evidence and closes this handoff under CHG-061. Commit draft:
  `Investigate recurring model recalibration`.

## Final Registrar closure (2026-11-08)
- **CLOSED under CHG-061.** Independent review `9827af05` is PASS with no
  actionable findings in `reviews/2026-11-08-bkl032-review.md`. PASS covers
  only the research and staged recommendation, not an Owner architecture or
  implementation decision.
- BKL-032 is removed from BACKLOG. Open items are exactly BKL-002 (blocked)
  and BKL-003/005/023 (open). Next-free BKL-033 remains unchanged and reserved
  for the battery/cross-border unit; BEH-023 and all 22 BEH rows are unchanged.
- Five register-tooling tests PASS; final graph 202/1,217 has 0 uncovered BEH
  and only known CHG-004 orphan. No product/model/scheduler/provider change,
  new ID, background job, commit or push. BKL-023 diagnostics and BKL-030
  research remain preserved. Commit draft:
  `Investigate recurring model recalibration`.
