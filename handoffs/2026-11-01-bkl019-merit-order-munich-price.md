# Handoff: BKL-019 merit order and Munich retail price formation

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, BKL-019, graph inconsistency research, BKL-018 changes,
  active load/price/CO2/storage models and long-history evidence. Owner approved
  this unit with two additions: recent actual prices invalidate zero-price
  forecasts, and retail must include percentage VAT rather than only a fixed
  block. Reference is Munich/your-city and the supplied Tibber screenshot.

## Task
Research and implement an explainable residual merit-order price model plus a
configurable Munich retail price formation. Keep the guarded baseline approach
and actual recent-price evidence; do not pretend a neural network exists.

### A. Research and model semantics

1. Record bounded authoritative/public sources in
  `research/2026-11-01-bkl019-merit-order-munich-price.md` for:
  - residual merit order/dispatch and marginal pricing, including renewable
    surplus and potentially negative prices;
  - why an ML/neural model can only implicitly approximate such mechanisms
    with adequate features/data and cannot guarantee them (current app has no
    neural network);
  - German consumer price formation: dynamic energy/procurement, fixed
    ct/kWh grid/levies/taxes where applicable, and 19% VAT on the relevant net
    subtotal rather than a fixed gross block;
  - Munich/your-city grid/tax components with source/year. Distinguish net/gross
    and supplier-specific items. Do not invent a current exact tariff.
2. Calibrate the supplied Tibber your-city reference (44.27 total, Strom25.63,
  taxes/levies18.64, app exchange12.724313) only after establishing the unit/
  VAT treatment. If the screenshot does not prove the net split, use a clearly
  labelled configurable calibration, not an asserted official decomposition.

### B. Residual merit-order implementation

3. Add a configurable merit-order stack with nuclear/hydro/biomass/wind/solar,
  lignite/coal/gas/imports and documented marginal-cost assumptions. Residual
  load selects the marginal unit; storage-adjusted residual feeds the same
  stack. Include surplus/curtailment and import/export treatment honestly.
4. Learn/calibrate marginal spread and residual/calendar corrections from
  chronological history, comparing against the current linear model and simple
  baselines under the guarded activation policy. Use recent actual price data
  and reject implausible constant/zero fallbacks. Negative prices remain
  possible; no artificial clamp.
5. Preserve actual source_copy prices and BKL-018's 48h bias anchor. Evaluate
  24/48/72/168h where supported and record real metrics/activation decision.
  If the merit-order candidate is worse, retain the previous model and report
  that outcome; do not force a theoretically nicer but empirically worse model.

### C. Munich retail formation

6. Replace the fixed gross retail block with a configurable formula:
  `net_energy = exchange + supplier/procurement`,
  `net_subtotal = net_energy + fixed_grid_levies_taxes`,
  `gross_retail = net_subtotal * (1 + VAT)`.
  Default VAT=19%. Fixed components remain ct/kWh only where research supports
  them; VAT is relative and applies to the configured net subtotal. Expose
  net_energy, fixed_net, VAT and gross components in API metadata or per-point
  details with executed tests. Keep a calibrated your-city reference config and
  clear tariff/year limitations.
7. Ensure recommendation windows use gross retail and remain contiguous.
  Preserve dynamic exchange/merit-order and all 672 intervals.

### D. Registers/docs/review preparation

8. Add BEH-016 for visible net/fixed/VAT/gross component correctness with an
  executed test; update German guide/help for merit order, implicit-vs-explicit
  learning, negative prices and Munich VAT. Add CHG-035 and update STATE/
  BACKLOG/generated files. Keep BKL-018/019 OPEN until live verification.

Done criterion: sourced merit-order stack with guarded real comparison, no
constant/zero fallback, source/bias preservation; configurable Munich net+VAT
retail formula and reference calibration; BEH-016 and German docs; backend/
frontend tests and production build PASS; research and real metrics or explicit
limits; CHG-035/STATE/graph checks current. No deployment yet.

**Artifact impact:** `new: residual merit-order candidate and Munich net+VAT
price components; updates: retail forecast/windows/API/help/tests; BEH-016;
BKL-019; CHG/STATE`.

Abort condition: <=3 targeted attempts per public source/reference and one
bounded existing-history evaluation. STOP and report gaps; no paid calls, new
bulk backfill, deployment or commits.

## Estimate
- Duration: L (day+) for research/model/backtest; keep implementation bounded.
- Token cost: ~EUR 6-12 estimate.
- Server cost: EUR 0 expected public research/local compute.
- Uncertainty: source-year tariff decomposition and actual candidate skill.
- Model class: standard.

## Your role(s)
Author/File-Holder for model/API/frontend/docs; Researcher for merit order/
Munich price formation; Registrar for BEH/BKL/CHG/STATE/generated files.
Independent review follows implementation.

## Write-scope
- `src/backend/app/`, `src/backend/tests/`, `src/backend/pyproject.toml`
- `src/frontend/src/`
- `research/2026-11-01-bkl019-merit-order-munich-price.md`
- `docs/BENUTZERHANDBUCH.md`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No `.env`/secrets, deployment, commits or paid calls.

## Closing report
Concise German: research conclusions, merit-order formula/model comparison,
Munich net/VAT calibration, test/build/metrics, BEH/CHG evidence and remaining
live-verification steps. No commit/deploy.
