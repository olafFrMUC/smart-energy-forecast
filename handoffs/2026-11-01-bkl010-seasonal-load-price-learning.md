# Handoff: BKL-010 seasonal load/residual-load and price learning

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED/CLOSED after long-history follow-up.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; calendar/load/residual/price models, empirical intervals, guarded live learning and BEH-012 implemented.
- CHG-022 initially stopped before real metrics after the documented UTC fix. CHG-025 supplied >12 months with 14,647 learning examples and independently verified baseline/holdout decisions. Load predecessor retained because 3,188.81 MW beat candidate 4,878.69 MW; no false improvement claim. BKL-010 closed; 24-month target remains BKL-002.
- Final bundle: 35 backend + 7 frontend tests/build PASS, independent model/evidence review PASS. Actual L-scale work, server EUR 0, token unavailable. No commit/deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, BKL-010/011 and the new BKL-011 calibration/backfill/
  persistence implementation and research. Reuse its raw observations, guarded
  activation and analysis storage; do not create a parallel learning system.

## Task
Implement the second model-package unit: automatically learned seasonal load,
residual-load and price forecasting with reusable history and baseline-
validated live activation. Use at least 12, target 24 months when obtainable;
no neural network requirement and no accuracy promise.

### Requirements

1. **Reusable history:** backfill/store Energy-Charts load, carrier generation,
  `cbpf` flows and prices with UTC/source/origin/run/quality metadata using the
  BKL-011 schema and idempotent monthly pagination. Keep raw observations,
  forecasts and model versions separate and exportable for later optimization,
  concept comparison and scenarios. Record gaps; never interpolate a complete
  24-month claim silently.
2. **Load model:** learn hourly load from hour, weekday/weekend, German public
  holiday, week/month/season and recent trend/weather-relevant terms using a
  transparent seasonal profile or lightweight regression. Include UTC/local
  timezone and DST correctness. A simple same-weekday/hour historical profile
  must be the comparison baseline.
3. **Residual load:** calculate `load - wind_onshore - wind_offshore - solar -
  biomass - hydro` at observed and forecast intervals. Preserve other carriers
  separately; do not treat nuclear as renewable. Negative residual load must be
  represented as surplus/curtailment/export information, not silently clipped
  into a misleading normal-load case.
4. **Price model:** use actual available day-ahead values as source_copy. For
  future unknown prices, train a lightweight, explainable model using residual
  load, renewable share, hour/weekday/holiday/season and recent price history.
  Replace the fixed 85/115 bands with empirical residual quantiles or another
  documented data-derived interval. Price formation is difficult: report
  baseline/holdout error and uncertainty, not a certainty claim.
5. **Automatic live learning:** daily/on-demand candidate training with
  chronological train/holdout, baseline and predecessor comparisons and the
  existing guarded active-version persistence. The live runtime must actually
  invoke this path, so active load/price/renewable models can improve over time
  only when evidence permits. Insufficient data or worse candidates retain the
  previous model and expose that status.
6. **Evidence:** run a bounded real-history backfill/backtest with monthly pages,
  preferably 24 months and at minimum 12 if provider limits permit. Record exact
  row/date/gap counts, seasonal/holiday coverage, baseline/candidate metrics per
  available horizon and activation result in
  `research/2026-11-01-bkl010-load-price-learning.md`. If bounded execution
  cannot obtain enough real history, keep BKL-010 open with that exact gap and
  do not claim live seasonal learning. BKL-011 may be closed only if this unit
  also supplies its required longer calibration/holdout/national evidence.
7. **UI/docs:** expose active load/price model version/status through metadata
  or health with BEH-012 and an executed test. Update German guide/help: actual
  automatic learning, reusable data, residual load, calendar/holiday effects
  and uncertainty. Add CHG-022 and update STATE/BACKLOG/BEH/generated files.

Done criterion: reusable 12-24-month or explicitly gapped history; learned
calendar load/residual-load/price models; empirical price intervals; guarded
live automatic training with baseline/holdout evidence; real backtest or bounded
STOP; BEH-012 and German docs; full backend/frontend tests and production build
PASS; BKL-010/011 dispositions truthful; CHG-022/STATE and graph checks current.
No deployment yet.

**Artifact impact:** `updates: reusable history/backfill, seasonal load/residual
and price models, live guarded learning and tests; analysis export; BEH-012;
BKL-010/possibly BKL-011; German guide/help; CHG/STATE`.

Abort condition: <=3 targeted attempts per endpoint/backfill page and bounded
monthly pages/runtime/memory. STOP remaining external work and report exact
gaps; never fabricate continuity, quality or completion. No paid/Electricity
Maps calls, deployment, commits, pushes or tags.

## Estimate
- Duration: L (day+) for full history; keep model/backtest simple.
- Token cost: ~EUR 6-12 estimate.
- Server cost: EUR 0 expected public APIs/existing local compute.
- Uncertainty: provider history size/rate limits and genuine model skill.
- Model class: standard.

## Your role(s)
Author/File-Holder for data/models/runtime/docs; Researcher for bounded history/
backtest; Registrar for BEH/BKL/CHG/STATE/generated files. Independent review
waits for the complete BKL-011/010/009 bundle.

## Write-scope
- `src/backend/app/`, `src/backend/tests/`, `src/backend/pyproject.toml`
- `src/frontend/src/`
- `research/2026-11-01-bkl010-load-price-learning.md`
- `research/2026-11-01-bkl011-renewable-calibration.md` (append only if BKL-011
  evidence disposition changes)
- `docs/BENUTZERHANDBUCH.md`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No `.env`/secrets, deployment, commits or R2 work.

## Rules
- No random train/test split, future leakage, silent history interpolation or
  activation of a worse candidate. Keep negative residual/surplus visible.
- No universal price/quality promise. Use actual baselines and empirical errors.
- German user docs; evidence English. Preserve previous BKL-011 functionality.

## Closing report
Concise German: history coverage, models/live auto-learning, real baseline/
holdout results, BKL-010/011 dispositions, tests/build/counts, BEH/CHG/STATE
checks and actual cost/duration. No commit/deploy.
