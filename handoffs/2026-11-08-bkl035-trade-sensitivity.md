# Handoff: BKL-035 exogenous trade sensitivity with frozen A/B benchmark

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved heuristic storage/trade
  scenarios and influence evaluation on 2026-11-08. BKL-034 is locally complete.
- Current actual cbpf import/export affects CO2 only; residual/price uses a
  synthetic import stack. Future realized flows would be leakage. This unit adds
  an OPTIONAL incremental scenario, not a trade forecast or production default.
- Preserve uncommitted CHG-059..063. No scheduler/capacity/docs-general unit yet.

## Task
1. Add a small immutable `TradeScenario` (name and `net_import_delta_mw`, default
   0/`none`) injectable through ForecastInput. It represents an ADDITIONAL net-
   import sensitivity relative to the unchanged baseline, not actual total cbpf:
   `R_scenario = R_after_storage - F` for every interval including bias anchor.
   Positive F adds foreign supply; negative F adds export demand. Do not remove
   or alter the existing synthetic import block, which belongs to the baseline.
2. Keep default F=0 byte/behavior-identical. Apply the same scenario consistently
   to residual, estimated prices and CO2: add `F * current_import_factor` to the
   emissions numerator for incremental trade sensitivity. Keep source_copy prices
   and load denominator unchanged. Clearly document assumption-led CO2, no NTC,
   partner, loop-flow, network or measured-emissions semantics. No actual future
   cbpf feature and no claim of total physical flow or curtailment.
3. Add fail-first tests for positive/negative F, storage+trade composition, bias
   anchor, CO2 sign/default identity, source_copy preservation and residual/stack
   arithmetic. Do not change the storage fix. No public endpoint/UI is required.
4. Run a frozen offline A/B benchmark using existing persisted data/model only:
   baseline, storage-only, trade-only (+/- clearly bounded sensitivity values),
   and joint scenario. Report scenario deltas (residual/price/CO2 proxy and any
   potential-surplus metrics) without calling them forecast skill or causal
   effects. Save `research/2026-11-08-storage-trade-sensitivity.md` with exact
   scenario/data/model/version and results; no provider calls or tuning.
5. Add BEH-023 for optional trade scenario residual/CO2 behavior and default
   identity; increment BEH marker to BEH-024. Register BKL-035->BKL-036 and
   CHG-064. Close locally only after independent review.

Done criterion: default unchanged, deterministic formulas and fail-first tests,
frozen benchmark quantifies sensitivity honestly, full backend/frontend/build,
0 uncovered BEH/only CHG-004, independent review PASS. No production activation.

**Artifact impact:** new optional trade scenario and forecast/CO2 hooks/tests,
offline sensitivity record, BEH-023, BKL/CHG/STATE/docs/help scenario text.
No storage/scheduler/capacity/provider/UI-layout changes.

Abort condition: <=3 targeted attempts per test/data analysis then STOP with the
gap. No provider calls, bulk, future-flow predictors, NTC/optimization, new public
scenario API, commit/push/deploy.

## Estimate
- Duration: S/small M (<2 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: keeping incremental trade separate from actual cbpf/CO2 baseline.
- Model class: standard implementation/analysis; independent strong review.

## Roles and write-scope
- Author/Researcher/Registrar first; independent Reviewer second.
- Write only `src/backend/app/co2.py`, `forecast.py`, focused tests,
  offline analysis script/record, focused German help/docs, `BEHAVIOUR.md`,
  `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated registers, this handoff,
  `reviews/2026-11-08-bkl035-review.md` (Reviewer only), WORKLOG.
- No runtime scheduler/capacity/provider/public API changes.

## Closing
- Report formulas/default proof/benchmark and commit draft
  `Add exogenous trade sensitivity scenarios`.

## Author/Researcher/Registrar status (2026-11-08)

- REVIEW-READY; BKL-035 remains open for the independent Reviewer and is not locally closed.
- Five focused regressions failed first as `FFFFF`, then passed. Focused `test_co2` 20, full backend 75, full frontend 14, production build and five register-tooling tests PASS.
- Frozen offline record: `research/2026-11-08-storage-trade-sensitivity.md`; reproducible read-only script: `scripts/storage_trade_sensitivity.py`. No provider call, fitting, tuning or activation.
- Generated graph 207/1,259; zero uncovered BEH and only known CHG-004 orphan. Markers BKL-036/BEH-024, next CHG-065.
- Commit draft: `Add exogenous trade sensitivity scenarios`. No commit/push/deploy performed.

## BKL035-01 review follow-up (2026-11-09)

- Added `test_bkl035_forecast_residual_co2_uses_trade_adjusted_residual_and_import_term`; no production-code or BEH-023 text change. With zero renewables, 50,000 MW load and `forecast_residual=True`, positive residuals are 50,000/49,000/51,000 MW and expected intensities are 556.0/552.88/559.12 g/kWh for F=0/+1,000/-1,000.
- Real code before mutation: `6 passed, 15 deselected` for `tests/test_co2.py -k bkl035`.
- Exact review mutation: replace only the first CO2 argument in `intensity(mix_row, scenario_residual, trade_delta_mw=trade_delta_mw)` with `scenario["adjusted_residual_mw"]`, retaining the explicit trade term. Result: `..F...`, **1 failed, 5 passed, 15 deselected**; import case **564.0 instead of 552.88 g/kWh**.
- Restored real implementation unchanged: focused `test_co2` **21 PASS**, full backend **76 PASS** (one unrelated Starlette deprecation warning). BKL-035 remains open for same-reviewer verification; no commit/push.

## Final registrar closure (2026-11-09)

- Same-reviewer final PASS in `reviews/2026-11-08-bkl035-review.md` closes BKL035-01 with no actionable findings. Independent execution confirms the exact mutation result **1 failed, 5 passed, 15 deselected**, real BKL-035 selection **6 PASS**, focused `test_co2` **21 PASS** and full backend **76 PASS**.
- BKL-035 is closed and removed under CHG-064. Open backlog is exactly BKL-002 (blocked) and BKL-003/005/023 (open). Next-free BKL-036 remains reserved for scheduler work; BEH-024/next CHG-065 and all 23 BEH rows remain unchanged.
- Final generated graph: **206 nodes / 1,253 edges**, zero uncovered BEH and only known CHG-004 orphan. No product edit, new ID, commit/push or deployment by this closure.

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Deployed ForecastInput at clean 72a0d17 retains `TradeScenario(net_import_delta_mw=0.0,
  name='none')`; forecast has no public trade field and current stack identity holds.
- Built help contains `Handelsstandard: none mit F = 0 MW` once. This verifies the
  unchanged default only, not a live trade scenario or accuracy claim. No product edit,
  new ID, deployment action, commit or push by this registrar.
