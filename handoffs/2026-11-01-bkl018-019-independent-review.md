# Handoff: independent BKL-018/019 implementation review

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, BKL-018/019 handoffs/research, current backend/frontend and
  working diff. Reviewer != Authors. Do not deploy or fix.

## Task
Review the graph/price consistency and merit-order/Munich-price implementation
before Pi deployment. Findings only.

Verify:
1. Cheap windows contain only contiguous intervals; estimate boundary and 48h
  bias anchor are mathematically correct without altering source_copy or hiding
  later error. Negative prices and empirical quantiles are not clamped.
2. `load_mw` and signed/scenario-adjusted `residual_load_mw` have correct 672-
  interval values/UI mapping. Fossil CO2 is counted exactly once in actual,
  averaged and missing-carrier paths.
3. Merit-order dispatch/marginal unit, surplus/import/export/storage semantics,
  model fitting and real holdout metrics are sound. Previous model must remain
  when load guard fails (reported Load-MAE 4,878.69 vs 3,188.81); no forced
  activation or constant/zero fallback. Price-MAE merit 2.384084 vs previous
  2.652522/linear2.385806/baseline3.431333 and horizon metrics are recorded
  honestly.
4. Munich/your-city formula is net energy + fixed net, then 19% VAT, with correct
  dynamic gross retail/windows and visible components. Reference calibration
  must equal44.27 without being called an official tariff decomposition.
  Check rounding and VAT base.
5. German docs match code, BEH-014..016 tests exist and actually guard the
  behaviours, CHG-034/035/STATE/BACKLOG/next-free IDs/graph are current.
  BKL-018/019 must remain open for live verification.

Run `.venv-sef/Scripts/python -m pytest -s` in `src/backend`,
`npm test -- --run` and `npm run build` in `src/frontend`, and build/orphans/
behaviour/diff checks in project root. Expect approximately 42 backend and 8
frontend tests; report actual results.

Done criterion: `reviews/2026-11-01-bkl018-019-independent-review.md` with PASS
or NEEDS-FIXES, numbered severity/evidence findings, actual checks and blank
Owner verdict. PASS only without fix-before-deploy defects.

**Artifact impact:** new independent review only; no BEH/product change.
Abort: no provider calls; <=3 local tooling attempts then record gap. No fixes,
commits, deployment or heavy quality target.

## Estimate
- Duration: M; token ~EUR2-4; server EUR0; model external independent Claude
  Sonnet 4.6 via native Zed, not Owner relay.

## Write-scope
- `reviews/2026-11-01-bkl018-019-independent-review.md` only.
Everything else read-only. Closing report German, concise, with verdict/findings
and actual test/build counts.
