# Handoff: BKL-018 graph and price consistency

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, BKL-018 and `research/2026-11-01-forecast-graph-inconsistencies.md`.
  Owner approved this unit. Preserve active seasonal history/model and Tibber
  work until BKL-019's separate Munich price-formation research.

## Task
Fix the confirmed visualization/source/model inconsistencies without hiding them
with cosmetic smoothing.

1. **Recommendation windows:** group only contiguous cheap 15-minute intervals.
  Never shade the min-max span across unrelated cheap points. Return each real
  contiguous window separately and update markArea/tests/docs. The current
  23:00/23:15/23:30 + next-day17:45 example must produce two windows, not 19h.
2. **Source/estimate boundary:** mark the first estimated interval in the chart
  and explain it in German help. Implement a documented model-bias anchor using
  the latest actual day-ahead hour: actual minus model prediction, applied to
  estimated prices with a linear 48-hour decay, including p10/p90. Do not alter
  source_copy values. Test continuity/offset decay without forcing future values.
3. **Negative prices:** remove the artificial `max(0, value)` clamp from learned
  price predictions and quantile bands. Negative day-ahead/estimated prices are
  valid model outcomes when justified by surplus; keep empirical bands and
  estimated labels. No zero plateau. Document that negative prices can occur,
  but the model remains uncertain.
4. **Load visibility:** add derived `load_mw` and signed `residual_load_mw`
  series (including scenario-adjusted residual) to ForecastBundle/API/UI with
  the same 672 grid. Use the existing generation MW axis, clear labels and
  exact-interval origins. These expose the learned daily curve; no new axis.
5. **CO2 fallback:** when forecast_residual is used, do not add residual fossil
  emissions on top of averaged coal/gas already present. Separate non-fossil
  averages from residual fossil allocation and test that actual/averaged/
  missing-carrier paths count fossil exactly once or fail explicitly.
6. **Registers/docs:** add BEH-014 for contiguous windows + estimate boundary
  and BEH-015 for visible load/residual series with executed tests, next-free
  marker atomically. Update German guide/help for negative prices, bias anchor,
  load/residual and corrected windows. Add CHG-034 and update STATE/BACKLOG/
  generated files. Keep BKL-018 OPEN until Coordinator deploy-verifies the
  actual Pi graph data; do not close merely on unit tests.

Done criterion: two real windows in the regression case, marked estimate
boundary with tested 48h bias decay, negative values/quantiles preserved,
672-point load/residual in API/UI, no fossil double count, BEH-014/015 and
German docs; backend/frontend tests and production build PASS; CHG-034/STATE/
graph checks current. BKL-018 remains open for live verification.

**Artifact impact:** `updates: forecast recommendation grouping/bias anchor/
negative prices/load-residual API and CO2 fallback; frontend graph/help/tests;
BEH-014/015; BKL-018; CHG/STATE`.

Abort condition: local model/UI only. If tooling fails after <=3 targeted
attempts, STOP and report; no provider calls, commits or deployment yet.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 3-6 estimate.
- Server cost: EUR 0.
- Uncertainty: anchor semantics and multi-series frontend tests.
- Model class: standard.

## Your role(s)
Author/File-Holder for backend/frontend/docs; Registrar for BEH/BKL/CHG/STATE/
generated files. Independent review follows after BKL-019.

## Write-scope
- `src/backend/app/`, `src/backend/tests/`
- `src/frontend/src/`
- `docs/BENUTZERHANDBUCH.md`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No secrets, provider calls, commits or deployment.

## Closing report
Concise German: exact behavior/regressions, test/build counts, BEH/CHG evidence,
remaining live-verification step and actual cost/duration. No commit/deploy.
