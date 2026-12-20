# Handoff: BKL-011 representative seasonal renewable calibration

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED/CLOSED after long-history follow-up.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; six regions/offshore, seasonal guarded calibration, reusable storage/export and BEH-011 implemented.
- CHG-021 initially kept BKL-011 open for longer evidence. CHG-025 supplied >12 months with 943,753 raw rows/9,673 renewable examples and independent SQL/metric verification; BKL-011 closed. No 24-month claim; BKL-002 remains blocked.
- Final bundle: 35 backend + 7 frontend tests/build PASS, independent model review and evidence verification PASS. Actual L-scale work, server EUR 0, token unavailable. No commit/deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, BKL-011, current weather/market adapters,
  persistence, forecast/runtime/learning and tests. Housekeeping baseline is
  clean commit `4cdb215`. Owner approved the concept with these additions:
  seasonal solar/day-length effects, automatic guarded recalibration and
  reusable raw/derived data capture.

## Task
Implement the first model-package unit: representative weather-to-national-
renewable generation with seasonal, automatically recalibrated models and a
versioned reusable evidence base. Keep it statistical and configurable, not a
neural network.

### Requirements

1. **Representative configurable locations:** replace the hardcoded three-point
  simple-sum approach with documented configurable regions covering coast/
  north, inland north, east, west/Ruhr and south/Munich, plus a separate
  offshore-weather region. Do not claim plant-level coverage. Keep fixture
  compatibility through explicit fixture locations/payloads.
2. **Seasonality:** model solar radiation/day length and wind seasonal effects
  through weather inputs plus month/season/hour-of-year calibration terms.
  Verify summer/winter and day/night cases. Open-Meteo forecast radiation and
  UTC timestamps remain inputs; no fixed annual solar multiplier alone.
3. **National calibration:** replace fixed `wind=v^3*45` and
  `solar=radiation*22*(...)` national claims with configurable raw regional
  shapes plus learned non-negative scale/bias/weights for wind_onshore,
  wind_offshore and solar against actual Energy-Charts national generation.
  Use rolling chronological train/holdout data; no future leakage. Record the
  baseline and actual metrics per horizon where available.
4. **Automatic but guarded learning:** implement scheduled/on-demand daily
  recalibration when enough new observations exist. Fit candidate, evaluate on
  later holdout, and activate only if it does not regress against the previous
  model and a simple seasonal baseline under an explicit lightweight policy.
  Otherwise retain the previous active version. Persist active/candidate
  versions, evidence and activation time. This is automatic recalibration, not
  an accuracy guarantee or unconstrained self-modifying code.
5. **Reusable data capture:** persist raw weather and Energy-Charts observations
  with UTC timestamp, provider/location/carrier, source unit/value, origin,
  ingestion run and quality status; preserve idempotency. Store forecasts and
  model/calibration versions separately from observations so BKL-010/009 and
  later scenario analysis can reuse exactly the same evidence. Provide a small
  documented SQL view or CSV export path for analysis without new heavy
  dependencies.
6. **Runtime/UI evidence:** use the calibrated renewable forecast in live mode,
  with model version and origin labels. `/health` or forecast metadata exposes
  calibration version/status without claiming quality. Add BEH-011 with an
  executed test for visible active-calibration status. Update German guide/
  help for seasonal automatic recalibration and reusable data capture.
7. **Bounded real evidence:** implement a backfill/analysis command for public
  Open-Meteo archive and Energy-Charts history with explicit start/end and
  pagination. Run a bounded representative verification including winter and
  summer if feasible within <=3 attempts per endpoint; record actual results in
  `research/2026-11-01-bkl011-renewable-calibration.md`. Do not run paid or
  unbounded bulk jobs. If full 24-month live evidence cannot be obtained within
  the bounded unit, keep BKL-011 open with the precise gap rather than faking it.
8. Add CHG-021 and update STATE/BACKLOG/BEH/generated files. Close BKL-011 only
  if representative seasonal calibration, guarded auto-recalibration, reusable
  persistence and meaningful executed evidence are all present. Otherwise
  update its remaining work precisely.

Done criterion: configurable representative weather, seasonal national
calibration, guarded automatic versioned recalibration, reusable idempotent
raw/forecast/model storage, live metadata and German docs; deterministic unit/
integration tests including seasonal/holdout/activation cases and real bounded
provider evidence or a bounded STOP; full backend/frontend tests and production
build PASS; BEH/BKL/CHG/STATE and graph checks current. No deployment yet.

**Artifact impact:** `updates: src weather/market/persistence/calibrated
renewable runtime and tests; reusable analysis data/export; BEH-011 active
calibration status; BKL-011; German guide/help; CHG/STATE`.

Abort condition: <=3 targeted attempts per external endpoint/setup and a clear
time/size bound for history verification. STOP that check and report exact gaps;
do not loop or silently reduce seasonal evidence. No Electricity Maps calls,
deployment, commits, pushes or tags.

## Estimate
- Duration: L (day+) if full history is exercised; keep code/simple backtest bounded.
- Token cost: ~EUR 5-10 estimate.
- Server cost: EUR 0 expected public APIs/existing local compute.
- Uncertainty: provider history schema/rate limits and calibration data quality.
- Model class: standard.

## Your role(s)
Author/File-Holder for model/data/frontend docs; Researcher for bounded provider
evidence; Registrar for BEH/BKL/CHG/STATE/generated files. One editor per file.
Independent review waits for the complete BKL-011/010/009 bundle.

## Write-scope
- `src/backend/app/`, `src/backend/tests/`, `src/backend/pyproject.toml`
- `src/frontend/src/`
- `research/2026-11-01-bkl011-renewable-calibration.md`
- `docs/BENUTZERHANDBUCH.md`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No `.env`/secrets, commits, deployment or R2 work.

## Rules
- Evidence over claims; raw source and derived/model values stay distinguishable.
- No random train/test split, future leakage, negative generation or silent
  replacement of a better previous model. Handle DST/UTC explicitly.
- No hard universal quality target; use a documented lightweight baseline/
  predecessor activation policy and actual holdout evidence.
- Project/handoff docs English except user-facing German guide/help.

## Closing report
Concise German: locations/seasonal model, auto-learning activation and data
capture, actual real/bounded evidence, remaining BKL-011 gaps, tests/build/
counts, BEH/BKL/CHG/STATE checks and actual cost/duration. No commit/deploy.
