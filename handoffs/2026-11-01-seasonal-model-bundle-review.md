# Handoff: independent seasonal model bundle review (BKL-009..011)

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED PASS.** Independent Claude Reviewer session `da72d2d3-49ea-41a9-8c87-357cf659a125`; 0 fix-before-deploy findings, WARN-001/002 registered as BKL-012/013 and fixed by Author, same-Reviewer targeted verification PASS.
- Reviewer independently reproduced 33 then 35 backend tests, 7 frontend tests and production build; `reviews/2026-11-01-seasonal-model-bundle-review.md` and warn-fix verification are preserved.
- Actual M-scale review, server EUR 0, token unavailable. No fixes by Reviewer, commit or deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, the three model handoffs/research reports, current backend/
  frontend and full working diff. Reviewer != model Author. Do not trust
  completion claims without code/test inspection.

## Task
Perform the ONE independent review of the seasonal renewable/load/price/CO2/
storage model bundle before any Pi deployment. Findings only, no fixes.

Review groups:
1. **BKL-011 renewable calibration:** representative configurable regions,
  offshore separation, seasonal/day-night behaviour, national calibration math,
  chronological holdout and guarded automatic activation, reusable raw/forecast/
  model storage and analysis export. Check for leakage, negative generation,
  fake accuracy or unsafe activation.
2. **BKL-010 load/residual/price learning:** calendar/holiday/DST correctness,
  residual-load signs/surplus, actual live invocation of daily learning,
  baseline/predecessor comparisons, empirical price intervals and source_copy
  handling. Verify BKL-010 remains open because long real history/real metrics
  are absent; no automatic-improvement claim beyond evidence.
3. **BKL-009 CO2/storage:** old 20 floor is gone from active path; emission math
  and units/load denominator, imports/exports/surplus/zero-load handling,
  documented configurable factors, rolling allocation and guarded activation.
  Storage must be separate from generation with default zero, valid capacity/
  power/efficiency effects and scenario-adjusted price/CO2, no fake telemetry.
4. **Integration and observable honesty:** actual LiveForecastRuntime uses the
  new models and persistence correctly, fixture/live distinctions and metadata
  remain truthful, BEH-011..013 point to real executed tests, German guide/help
  matches code. Detect runtime bugs that unit fixtures may miss.
5. **Evidence/registers:** research accurately reports bounded captures/STOPs,
  BKL-009 closed only if justified, BKL-010/011 open with precise gaps,
  CHG-021..023/STATE/BACKLOG/next-free IDs/generated graph current. No deploy
  or unsupported live-quality claim.

Run at minimum using existing local environments:
- `.venv-sef/Scripts/python -m pytest -s` from `src/backend`
- `npm test -- --run` and `npm run build` from `src/frontend`
- `python tools/build_index.py`, `python tools/query_graph.py orphans`,
  `python tools/query_graph.py uncovered --type behaviour`,
  `git --no-pager diff --check` from project root.

Done criterion: review record with overall PASS or NEEDS-FIXES, numbered
findings with severity/exact evidence, all five groups, actual test/build/check
results, and blank Owner verdict. PASS only with no fix-before-deploy defect.
Keep BKL-010/011 evidence gaps open; do not demand a hard quality target.

**Artifact impact:** `new: independent seasonal model review only`; no product/
behaviour change and no BEH row.

Abort condition: no external provider calls or bulk backfill. If local tooling
fails after <=3 targeted attempts, record the gap and continue other checks;
no loops. No fixes/deploy/commits.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 2-4 estimate.
- Server cost: EUR 0.
- Uncertainty: breadth of model/integration code.
- Model class: external independent review, Claude Sonnet 4.6 via native Zed
  sub-agent, not Owner relay.

## Your role(s)
Independent Reviewer only. You are not the Author of BKL-009..011. Coordinator
controls fixes. Write only `reviews/2026-11-01-seasonal-model-bundle-review.md`.

## Rules
- Evidence over reports; inspect code and tests directly.
- Distinguish real defects from long-history/evidence gaps already registered.
- No new content decisions, heavy gate or scope growth. Review English; closing
  report German with actual cost/duration evidence.

## Closing report
Return verdict, finding IDs/severity, test/build counts, material gaps and
review path. No commit/deploy.
