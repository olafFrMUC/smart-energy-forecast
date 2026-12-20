# Handoff: BKL-033 battery storage and cross-border electricity-trade analysis

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested analysis plus a
  paste-ready chat prompt for an EXTERNAL Gemini dashboard on 2026-11-08.
- Existing code already has zero-default StorageScenario adjustments to residual
  load/price/CO2 (scenarios, not telemetry) and an explainable residual merit-
  order stack including imports/exports. Energy-Charts supplies physical cross-
  border flows (cbpf). Analyze actual code/data before recommending anything.
- Preserve BKL-023 diagnostics and completed BKL-030/032 research. No model/
  scheduler/provider implementation or production change in this unit.

## Task
1. Analyze the influence of battery storage and cross-border electricity trade
   on residual load, merit-order price formation, renewable surplus/curtailment
   and CO2. Distinguish physical effects from the current model assumptions.
2. Document current support and gaps: scenario parameters/efficiency/initial
   charge, dispatch strategy, imports/exports/capacity/marginal costs, actual
   cbpf use, country/flow direction and double-counting risks. Identify what can
   be modeled with existing persisted data versus what needs additional sources.
3. Compare lean modeling options and validation: heuristic scenario dispatch,
   data-driven historical response, and optimization-based joint storage/trade
   dispatch. Include causal direction/endogeneity risks, negative prices,
   charging efficiency, network constraints, CO2 import factors and holdout
   design. Recommend a staged path without making an Owner decision.
4. Write `research/2026-11-08-battery-cross-border-analysis.md` and a SELF-
   CONTAINED paste-ready `research/2026-11-08-gemini-battery-cross-border-prompt.md`
   for use OUTSIDE the workspace. The prompt must include product goal, current
   model formulas/assumptions, existing data, observed limitations, explicit
   questions, requested output format/citations and no secrets/local-only paths.
   Ask Gemini to critique rather than simply agree, and distinguish evidence
   from speculation. Do not call Gemini in this unit.
5. Close BKL-033 with CHG-062 after independent review; next-free BKL-034.
   No BEH because research only. Any implementation is a later Owner BKL.

Done criterion: technically correct influence/options analysis and a self-
contained external research prompt, independent review PASS, graph 0 uncovered
BEH/only CHG-004. No unsupported claims of actual storage/trade forecast skill.

**Artifact impact:** new research record + external Gemini prompt and BKL/CHG/
STATE only. No product behavior, model, provider or scheduler changes.

Abort condition: <=3 targeted code/documentation checks per open question then
mark unknown. No provider bulk, accounts, Gemini call, background agent,
commit/push/deploy.

## Estimate
- Duration: S/small M (<2 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: EUR 0; external Gemini use is Owner-controlled and not run here.
- Uncertainty: existing scenario/flow semantics and data limitations.
- Model class: standard Researcher; independent standard/strong review.

## Roles and write-scope
- Researcher/Registrar first; independent Reviewer second.
- Write only the two research documents, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated registers, this handoff,
  `reviews/2026-11-08-bkl033-review.md` (Reviewer only), WORKLOG.
- No backend/frontend/tools/provider changes.

## Closing
- Report current vs proposed modeling, key caveats, Gemini prompt path and
  commit draft `Analyze battery and cross-border modeling`.

## Researcher/Registrar checkpoint (2026-11-08)
- Research is complete in
  `research/2026-11-08-battery-cross-border-analysis.md`; the self-contained
  external prompt is
  `research/2026-11-08-gemini-battery-cross-border-prompt.md`. Both are based
  on targeted actual code/test inspection and prior bounded research. The
  local history directory was empty, so no new empirical metric is claimed.
- Current support/gaps, physical versus model effects, three options and a
  staged chronological ablation/holdout path are documented. Key findings are
  the missing 15-minute SOC time conversion, heuristic-only storage dispatch,
  synthetic rather than cbpf-linked merit-order imports, national net-flow
  aggregation, potential-surplus/actual-curtailment separation, endogeneity,
  double-counting and unvalidated import/CO2 assumptions.
- CHG-062 and open BKL-033 are registered; next-free BKL-034, BEH-023
  unchanged. No Gemini/provider call, product/model/scheduler/provider/BEH
  change, external agent/background job, commit/push or deployment. BKL-023
  diagnostics and BKL-030/032 research are preserved.
- Five register-tooling tests PASS; graph 204/1,243 has 0 uncovered BEH and
  only known CHG-004 orphan. `git diff --check` PASS with only the existing
  LF/CRLF advisory. Product suites were not rerun because no product changed.
- **Independent Reviewer next:** write only
  `reviews/2026-11-08-bkl033-review.md`. Do not close BKL-033 before an actual
  independent PASS. After PASS, Registrar removes BKL-033, records final
  graph/tooling evidence and closes this handoff under CHG-062. Commit draft:
  `Analyze battery and cross-border modeling`.

## Final Registrar closure (2026-11-08)
- **CLOSED under CHG-062.** Independent review `5eb7ee20` is PASS with no
  actionable findings in `reviews/2026-11-08-bkl033-review.md`. PASS covers
  only the research, staged recommendation and external prompt, not an Owner
  modeling decision, implementation approval or forecast-skill claim.
- BKL-033 is removed from BACKLOG. At that closure checkpoint, open items
  were exactly BKL-002 (blocked) and BKL-003/005/023 (open), next-free was
  BKL-034, and no follow-up ID had yet been created. BEH-023/all 22 BEH rows
  remained unchanged.
- Five register-tooling tests PASS; final graph 203/1,230 has 0 uncovered BEH
  and only known CHG-004 orphan. `git diff --check` PASS with only the
  existing LF/CRLF advisory. Product suites were not rerun because no product
  changed. No Gemini/provider call, product/model/scheduler/provider change,
  external agent/background job, commit/push or deployment. BKL-023 diagnostics
  and BKL-030/032 research remain preserved. Commit draft:
  `Analyze battery and cross-border modeling`.

## Follow-up registration (2026-11-08)
- **BKL-034 OPEN, P1, bug/follow-up, coordinator.** Scope is a fail-first
  StorageScenario quarter-hour SOC energy-balance/unit regression, then the
  minimal MW-to-MWh correction before any further storage dispatch modeling.
  Links: REQ-004, REQ-006..007, REQ-028, TC-008 and existing BEH-013.
- Registration only: no implementation, product behavior change or BEH row
  addition/change. The next-free marker advances from BKL-034 to BKL-035; no
  other new item or ID is created.
- Open items are now exactly BKL-002 (blocked) and BKL-003/005/023/034 (open).
  Five register-tooling tests PASS; final graph 204/1,235 has 0 uncovered BEH
  and only known CHG-004 orphan. `git diff --check` PASS with only the
  existing LF/CRLF advisory. No Gemini/provider call, commit/push or deployment.
