# Handoff: BKL-010/011 long-history backtest and disposition

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED.** Author/Researcher session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; contiguous >12-month range 2024-11-01..2025-12-09, 943,753 raw rows, 0 duplicates, 14,647 learning and 9,673 renewable examples. CHG-025 closes BKL-010/011; 24-month target remains open within BKL-002.
- Independent Claude evidence verification PASS via direct SQL/Python against ignored 157 MB DB; guard decisions independently recomputed. Confusing stale ignored analysis JSON was removed. No forced activation: load/renewable predecessors retained where candidates lost.
- Final 35 backend + 7 frontend tests/build PASS; graph156/784, 3 BKL, 0 uncovered BEH, known CHG-004 only. Actual L-scale work, server EUR 0, token unavailable. No commit/deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, BKL-010/011, existing backfill/calibration/load/price code,
  prior STOP research and the fixed UTC CLI path. Review fixes CHG-024 are in
  scope. Do not redesign models in this evidence unit unless a concrete runtime
  defect requires a focused fix.

## Task
Complete the missing real-history evidence if feasible: a contiguous 24-month
public Energy-Charts/Open-Meteo capture, chronological backtest and guarded
activation assessment using the existing models and persistent analysis store.

1. Use monthly pagination for the contiguous UTC range 2024-11-01 through
  2026-10-31 (or the nearest actually available complete 24-month range). Reuse
  the fixed CLI; do not repeat the earlier naive-timezone failure. Store the
  working database only in an ignored local path such as `src/backend/var/`
  and add that generated path to `.gitignore` if needed.
2. Capture load, all required carriers, cbpf, day-ahead prices and representative
  weather with source/origin/run/quality metadata. Record actual row counts,
  first/last timestamps, per-month duplicate/missing/incomplete counts and
  database path (ignored). Never call a gapped range continuous.
3. Run the existing chronological train/holdout calibration/load/price
  evaluation. Report real baseline/predecessor/candidate metrics for available
  24/48/72/168-hour horizons, renewable national accuracy, holiday/seasonal
  coverage and actual activation/retain decisions. Do not invent metrics or
  force activation. If candidate is worse, retaining the old model is valid
  evidence of the guard, not a reason to hide the result.
4. Close BKL-010 and/or BKL-011 only when their actual long-history and real
  baseline/holdout/national evidence requirements are satisfied. Poor but
  honestly measured quality is not automatically a blocker under the Owner's
  no-hard-target directive; false claims are. If evidence remains incomplete,
  keep each open with its precise remaining gap.
5. Update BKL-002 wording if continuous Energy-Charts history is now proven;
  keep its Electricity Maps token/rights blocker unchanged. Add CHG-025,
  STATE and German guide/help only for actual new evidence/status. Write
  `research/2026-11-01-bkl010-011-long-history-backtest.md` with exact commands,
  outputs, metrics and limitations.

Done criterion: executed contiguous backfill/backtest or bounded STOP with exact
month/provider gaps; real counts/metrics/activation evidence; truthful BKL-010/
011 dispositions; CHG-025/STATE/BACKLOG/generated files current; backend/
frontend tests and build PASS after any code change; graph/orphans/behaviour/
diff checks run. No deployment yet.

**Artifact impact:** `updates: real long-history/backtest evidence and model/
BKL status; .gitignore for generated database; German guide/help if learning
status changes; CHG/STATE`.

Abort condition: <=3 targeted attempts per monthly endpoint/page and bounded
24 pages/runtime/memory. STOP remaining work on persistent rate/schema/resource
failure and report exact completed months/gaps; do not loop or silently reduce
the required range. No paid/Electricity Maps calls, new model architecture,
deployment, commits or tags.

## Estimate
- Duration: L (day+) possible for capture/backtest; use existing local compute.
- Token cost: ~EUR 4-8 estimate.
- Server cost: EUR 0 expected public APIs/local compute.
- Uncertainty: provider rate limits, dataset size and genuine model performance.
- Model class: standard.

## Your role(s)
Researcher/File-Holder for bounded history/backtest; Registrar for BKL/CHG/
STATE/generated docs. Author only for concrete defect fixes with tests.
Independent Reviewer will verify the resulting evidence without rerunning bulk.

## Write-scope
- `src/backend/app/`, `src/backend/tests/` only for evidenced defect fixes
- `src/backend/var/` generated ignored database only
- `.gitignore`
- `research/2026-11-01-bkl010-011-long-history-backtest.md`
- `docs/BENUTZERHANDBUCH.md`, `src/frontend/src/` only for actual status docs
- `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No secrets, deployment, commits or paid calls.

## Closing report
Concise German: actual range/rows/gaps, real metrics/activation, BKL dispositions,
commands/evidence path, tests/build/checks and actual cost/duration. No commit/
deploy. Coordinator will dispatch targeted independent evidence verification.
