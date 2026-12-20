# Handoff: explain actual forecast learning and CO2 calculation

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; German guide/help now give exact weather/price/CO2 formulas and simple 85/115 bands.
- Explicit truth: no neural network; live runtime does not call learning.py or improve automatically; CO2 uses modelled wind/solar only, no load/actual mix, and 20 does not prove high renewable share. BKL-010 registered for baseline-validated live learning, BKL-009 remains CO2 model work.
- Actual 7 frontend tests and production build PASS; CHG-020/STATE current, graph150/702, 0 uncovered BEH, only known CHG-004 orphan, clean diff-check. Actual <1 h, server EUR 0, token unavailable. No commit/deploy/model change.
- **Owner follow-up incorporated:** exact three unweighted weather coordinates/regions documented; 90 days identified as insufficient for seasonality; current load/calendar non-use made explicit. BKL-010 now requires 12/target24 months plus calendar/residual load; BKL-011 added for representative area weighting/national calibration. Final graph151/713, 6 BKL, 0 uncovered BEH, tests/build PASS.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read current `forecast.py`, `runtime.py`, `learning.py`, German user guide and
  in-app help. Owner asks how weather becomes price forecasts, whether a small
  network learns/improves, why CO2 reaches 20, and whether load or generation is
  used.

## Task
Make the actual implementation understandable in the German markdown guide and
in-app help. Do not change the models in this documentation unit and do not
claim planned learning is already live.

Document explicitly, in user-friendly German:

1. **Weather to renewable generation:** for each interval the model selects the
  nearest weather sample per each of three locations, then sums
  `wind = Σ max(0, wind_100m_ms)^3 * 45` and
  `solar = Σ max(0, radiation_wm2) * 22 * (1 - cloud_cover_pct / 150)`.
  These are deterministic modelling coefficients, not measured national power
  and not a neural network.
2. **Price:** when an Energy-Charts day-ahead value exists for the hour, it is
  used as `source_copy`; otherwise the current fallback is
  `exchange = max(2, 24 - wind/5000 - solar/7000)` ct/kWh. Retail adds the
  configured Tibber reference components. Estimated-price p10/p90 are currently
  simple 85%/115% bands, not learned statistical confidence intervals.
3. **Learning over time:** `learning.py` can compute 24 MAE/RMSE metrics,
  recent-90-day weights and explicit retain/replace activation, but
  `LiveForecastRuntime` currently calls `WeeklyForecaster.generate` directly
  and does not invoke those functions or persist an improved live model.
  Therefore the deployed forecast does **not currently learn or automatically
  get better over time**. Add BKL-010 for integrating and validating actual
  live learning against a baseline before claiming improvement; no neural-net
  promise.
4. **CO2 and load/generation:** current CO2 is
  `max(20, 420 - wind/150 - solar/120)` using only the modelled wind/solar
  generation above. It uses neither grid load nor the actual Energy-Charts
  carrier mix. The 20 floor does NOT demonstrate nearly 100% renewables; it is
  an artificial development bound and absolute values are not reliable. BKL-009
  remains the place to replace this with an evidence-based generation-mix/load
  model.
5. Keep the existing operation/help/axes/Tibber sections. Add CHG-020, BKL-010
  with next-free marker and update STATE counts/status. No new BEH row: BEH-009
  already verifies help and its test should be extended for these explanations.

Done criterion: German guide and in-app help answer all Owner questions with
the exact current formulas and live/non-live learning distinction; BKL-010 and
CHG-020/STATE current; frontend tests and production build PASS; graph/orphans/
behaviour/diff checks run. No model/accuracy/renewable-share claim is invented.

**Artifact impact:** `updates: docs/BENUTZERHANDBUCH.md and in-app help forecast/
learning/CO2 explanation; BEH-009 test; BKL-010 live-learning follow-up;
CHG/STATE`.

Abort condition: local docs/UI only. If tooling fails after <=3 targeted
attempts, STOP and report; no provider calls/deployment/model changes.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-2 estimate.
- Server cost: EUR 0.
- Uncertainty: low; explain code accurately without introducing design changes.
- Model class: standard.

## Your role(s)
Author for German docs/help; Registrar for BKL/CHG/STATE/generated outputs.
Coordinator checks evidence.

## Write-scope (only these files)
- `docs/BENUTZERHANDBUCH.md`
- `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`
- `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only, including backend model code. No commits/pushes/
deployments/provider calls.

## Closing report
Concise German: documented formulas, live-learning truth, CO2/load answer,
BKL/CHG evidence, tests/build/checks, actual cost/duration. No commit/deploy.
