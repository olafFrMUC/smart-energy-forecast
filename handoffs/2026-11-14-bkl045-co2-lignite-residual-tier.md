# Handoff: BKL-045 integrate lignite accounting and covered residual-tier CO2 mix

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved implementing the
  `BKL-043`-proven CO2 improvement on 2026-11-14 (after publishing `CHG-072..074`
  as `6ebd988`, `83becfd`, `b2f5fc2`, CI `43627423358` SUCCESS).
- Current Pi runtime remains unchanged at `72a0d17`; do NOT deploy, commit or
  push in this unit. Next-free markers: `BKL-045 / BEH-025`, next CHG: `CHG-075`.
- Binding evidence: `research/2026-11-13-offline-price-co2-ablation.md` proved:
  1. Omitting `lignite` (900 g/kWh) from the observed carrier emission sum in
     `src/backend/app/co2.py` causes a `-131.437513 g/kWh` underestimation bias.
  2. Replacing `80% gas / 20% hard_coal` (`556 g/kWh`) 1:1 with the observed
     fossil mix (`745.42 g/kWh`) fails (`133.05` vs `57.16 g/kWh` MAE) because
     only ~68.8% of positive residual load is covered by domestic fossils.
  3. Jointly calibrating the **residual-tier fossil mix AND coverage ratio**
     (`residual_tier_covered_candidate`, 3 tiers split by training Q25/Q75) cuts
     holdout proxy-MAE by `-38.2%` (`35.344521` vs `57.160743 g/kWh`).
- **Honesty boundary:** This improves carrier-mix proxy consistency with
  `public_power` + IPCC factors. It is NOT measured grid carbon intensity and
  does NOT resolve or replace `BKL-002` (Electricity Maps).

## Task
1. Inspect `src/backend/app/co2.py`, `forecast.py`, `load_price.py`, `runtime.py`,
   `persistence.py` and `src/backend/tests/test_co2.py`, `test_live_runtime.py`,
   `test_recalibration_scheduler.py` to preserve all existing contracts
   (StorageScenario quarter-hour accounting, TradeScenario `F` term,
   `co2_guard_status`, run ledger, lease/fencing, and `source_limitations`).
2. Write fail-first tests BEFORE editing production code:
   - `lignite` inclusion in observed carrier CO2 sum (using existing 900 g/kWh
     factor; backward-compatible if a minimal synthetic fixture omits `lignite`,
     while real/complete `public_power` rows include `lignite` in emissions);
   - residual-tier covered fossil mix fitting (training Q25/Q75 cutoffs, per-tier
     fossil mix + coverage ratio, zero future leakage);
   - guarded recalibration activation on a later chronological holdout (activates
     only when candidate proxy-MAE beats/matches previous and baseline; retains
     previous active model on regression or insufficient data);
   - **legacy deserialization compatibility:** persisted `mix-factors-v1` / older
     JSON payloads without tier fields still deserialize and predict cleanly so
     runtime startup on Pi never breaks;
   - preservation of StorageScenario + TradeScenario composition and exact
     zero-default identity.
3. Implement the minimal root-cause changes in `src/backend/app/co2.py` (and
   only minimal wiring in `forecast.py`/`runtime.py` if needed, plus German help/
   handbook text if it describes the old fixed 80/20 split). Keep `mix-factors-v1`
   default fallback clean and ensure `MixCO2Model.to_dict()` / `from_dict()`
   round-trips the calibrated tiers deterministically.
4. Register `BKL-045` using marker `BKL-045 -> BKL-046` in the same edit, add
   `BEH-025` (taking from `Next free BEH id: BEH-025` and incrementing to
   `BEH-026` in the same edit!) with an honest `Verified by` test link on the
   observable CO2 output/recalibration behavior, and register `CHG-075`.
   Update `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json` and
   `workshop/WORKLOG.md`. Leave `BKL-045` `in-progress` for independent review;
   close only after independent PASS.

Done criterion: fail-first -> PASS on all new CO2/lignite/tier/legacy tests,
full backend suite PASS, full frontend suite + build PASS, 5 register-tooling
tests PASS, graph 0 uncovered BEH / only `CHG-004` orphan, independent strong
review PASS. No Pi contact, deployment, commit or push.

**Artifact impact:** updates `src/backend/app/co2.py` (and minimal wiring/help
if touched), `src/backend/tests/test_co2.py` (+ runtime tests if needed), adds
`BEH-025`, `BKL-045`/`CHG-075`/`STATE.md`/generated registers, handoff/review/
WORKLOG. No scheduler activation, no price-model formula change, no `BKL-002`
claim.

Abort condition: <=3 targeted attempts per failing test/check, then STOP with
exact evidence. No Pi contact, provider calls, DB writes/copies, commit/push
or deployment.

## Estimate
- Duration: M (fail-first tests, implementation, full suites, independent review).
- Token cost: ~EUR 4-7 including independent strong review.
- Server cost: EUR 0 locally.
- Uncertainty: ensuring existing `test_co2.py` / `test_api.py` / `test_live_runtime.py`
  fixtures remain clean when `lignite` is included and legacy models deserialize.
- Model class: strong Author/Registrar; independent strong Reviewer.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second; same Author/Registrar
  closes only after PASS. Reviewer != Author throughout.
- Author may write only `src/backend/app/{co2,forecast,runtime}.py` (only where
  needed), `src/backend/tests/`, German help/docs if `80/20` is stated there,
  `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated registers,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-14-bkl045-review.md`.
- No edits to `load_price.py`, `merit_order.py`, `calibration.py`,
  `BKL-043`/`044` offline scripts, deployment files or supplied HTML.

## Closing
- Report fail-first -> PASS evidence, full backend/frontend/build/tooling counts,
  `BEH-025`, legacy deserialization proof, review outcome, actual vs estimate
  and commit draft `Improve CO2 lignite accounting and residual mix`.

## Author/Registrar Execution Status (2026-11-14, awaiting Independent Strong Review)
- **Fail-first -> PASS:** Five new tests in `src/backend/tests/test_co2.py` failed first (`.....................FFFFF`), then passed (`26 passed` in `test_co2.py`).
- **Suites & build:** Full backend `96 passed`, full frontend `14 passed` + `tsc -b && vite build` PASS (`index-Bek5Dv2r.js`).
- **Legacy compatibility:** `model_from_evidence()` and `MixCO2Model.from_dict()` deserialize legacy `mix-factors-v1` payloads without `lignite_share` or `residual_tiers` and restore cleanly in `LiveForecastRuntime`.
- **Registers:** `BKL-045` (`in-progress`, marker `BKL-045 -> BKL-046`), `BEH-025` (marker `BEH-025 -> BEH-026`), `CHG-075`, `STATE.md`, generated registers and `workshop/WORKLOG.md` updated. `load_price.py`, `merit_order.py`, `calibration.py`, Pi (`72a0d17`) and both untracked HTMLs untouched.

## Final Closure (Author/Registrar, 2026-11-14)
- **Independent Strong Review (`reviews/2026-11-14-bkl045-review.md`):** **PASS** (0 actionable findings).
- **Closure:** `BKL-045` is closed under `CHG-075` and removed from `BACKLOG.md`; markers `BKL-046` and `BEH-026` remain unchanged; open backlog returns to exact 6 rows (`BKL-002/040/042` blocked + `BKL-003/005/023` open).
- **Actual vs Estimate:** Duration `M` (= estimate `M`), server cost `EUR 0` (= estimate `EUR 0`), token/EUR actual not metered.
- **No prohibited actions:** No new follow-up/BEH ID, no product-code edit after review, no Pi contact, commit, push or deployment; review file untouched.
- **Commit draft:** `Improve CO2 lignite accounting and residual mix`.
