# Handoff: BKL-050 guarded product integration of A1_zero_anchor price model

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved starting the guarded
  product integration of `A1_zero_anchor` (`BKL-050` / `BEH-026`) on 2026-11-14
  after `CHG-079` (`6196463`, CI `43643236675` SUCCESS) closed `BKL-049`.
- Do NOT deploy to Pi, contact the Pi, commit, or push in this unit.
- Do NOT modify `BKL-040..049` research/offline scripts or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Next-free markers: `BKL-050` -> `BKL-051` in `BACKLOG.md`, `BEH-026` ->
  `BEH-027` in `BEHAVIOUR.md` (increment both in the same edit that claims
  them); next CHG: `CHG-080`.
- **Artifact impact (expected):** `src/backend/app/load_price.py`,
  `src/backend/app/merit_order.py` (if ridge/helper needed),
  `src/backend/app/forecast.py` (if series context wiring needed),
  `src/backend/tests/` (fail-first + regression tests),
  `src/frontend/src/App.tsx`, `docs/BENUTZERHANDBUCH.md` (and API docs if
  applicable), `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`,
  generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Authoritative evidence
- `BKL-049` (`CHG-079`, `reviews/2026-11-14-bkl049-review.md` PASS) proved on
  immutable `history-2024-2026.db` (`17` inner-val 168h origins + `39` holdout
  168h origins / `26,208` pairs) that **`A1_zero_anchor` (`w=0.0`, 3-regime
  structure + `Europe/Berlin` weekday/weekend hourly profile, no 7d anchor)**
  reduces 168h overall MAE by **-20.9%** (`2.354563 -> 1.863112 ct/kWh`) and
  squared-error integral `sum(e^2*0.25h)` by **-21.0%** (`70074.869 ->
  55344.280`) at `33.028 ms` median per 672 points, while any `w > 0` 7d anchor
  monotonically degrades 168h performance.
- Reference implementation to port cleanly into production:
  `scripts/offline_price_regime_anchor.py` (`ThreeRegimeModel`,
  `Q=(0.15, 0.85)`, `alpha_normal=1000.0`, `alpha_extreme=500.0`,
  `Europe/Berlin` weekday/weekend hourly profile, causal 24h spread/dev + 1h/3h
  ramps + north/south wind features where available, ridge regression).

## Task
1. **Inspect existing contracts first:** read `src/backend/app/load_price.py`,
   `merit_order.py`, `forecast.py`, `runtime.py`, and existing tests in
   `src/backend/tests/test_forecast_learning.py`, `test_live_runtime.py`,
   `test_recalibration_scheduler.py`, `test_api.py`. Preserve all existing
   contracts:
   - `StorageScenario` quarter-hour accounting & `TradeScenario` `F` term
     (`residual_override`),
   - 48h bias-decay anchor and preserved negative prices (`BEH-014`),
   - `source_copy` future preservation (`BEH-019`),
   - net/fixed/VAT/gross retail components (`BEH-016`),
   - guarded recalibration (`guarded_load_price_recalibrate`), run ledger, and
     lease/fencing (`BEH-024`),
   - **legacy deserialization:** persisted `LoadPriceModel` JSON payloads from
     `merit-order-20261106T220000Z` / `merit-order-20261114T000000Z` without
     3-regime fields must still deserialize via `model_from_evidence()` and
     predict cleanly on Pi startup.
2. **Write fail-first tests BEFORE editing production code:**
   - 3-regime fitting (`Q15`/`Q85` cutoffs, ridge regularization, `Europe/Berlin`
     weekday/weekend hourly profile, zero 7d anchor `w=0.0`, zero future leakage);
   - guarded recalibration activation vs retention: activates candidate when
     holdout MAE (overall) and load MAE beat/match previous & baselines, retains
     previous active model on regression or insufficient data;
   - legacy `LoadPriceModel` payload deserialization & prediction compatibility
     in `model_from_evidence()` / `LiveForecastRuntime`;
   - preservation of `StorageScenario` + `TradeScenario` `residual_override`,
     48h bias-decay anchor, `source_copy`, and retail components.
   Run the new tests first and record the fail-first failure output.
3. **Implement `A1_zero_anchor` cleanly in `src/backend/app/`:**
   - Port ridge solver / 3-regime fitting and prediction into
     `merit_order.py` / `load_price.py` (with `fit_merit_order` or dedicated
     candidate wiring in `guarded_load_price_recalibrate`, keeping single-point
     `predict_price(ts, wind, solar, ...)` backward-compatible when called
     without series context, and using causal series context in `forecast.py` /
     `guarded_load_price_recalibrate` where available).
   - Ensure deterministic `asdict()` / `model_from_evidence()` round-trip and
     clean handling of missing optional weather/series fields.
4. **Sync German Help / API-Docs / Handbook:**
   - Update German help in `src/frontend/src/App.tsx`,
     `docs/BENUTZERHANDBUCH.md`, and API docs if they describe the price model,
     explaining the 3-regime merit-order + weekday/weekend profile (`w=0.0`,
     no 7d price anchor) honestly without unverified live accuracy claims.
   - Update/add frontend tests if help assertions change (`BEH-009` etc.).
5. **Register & validate:**
   - Claim `BKL-050` in `BACKLOG.md` (incrementing `Next free BKL id` to
     `BKL-051` in the same edit; leave `BKL-050` `in-progress` for independent
     review).
   - Add `BEH-026` in `BEHAVIOUR.md` (incrementing `Next free BEH id` to
     `BEH-027` in the same edit) with honest `Verified by` test links to the
     observable product behaviour.
   - Add `CHG-080` in `CHANGELOG.md`, update `STATE.md`, run
     `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour`
     = 0 and `query_graph.py orphans` = only `CHG-004`.
   - Run full backend tests, full frontend tests, frontend production build, and
     register tooling tests (`pytest tools/`).
   - Update `workshop/WORKLOG.md` (daily section for `2026-11-14` + snapshot).

## Done criterion
- Fail-first -> PASS on all new `BKL-050` / `BEH-026` tests;
- Full backend, full frontend, frontend production build, and 5 register-tooling
  tests PASS;
- `BEH-026` registered with `0` uncovered BEH and only `CHG-004` orphan;
- Help / API-docs / `BENUTZERHANDBUCH.md` synced;
- `BKL-050` left `in-progress` for independent review (closed only after
  independent Reviewer PASS).
