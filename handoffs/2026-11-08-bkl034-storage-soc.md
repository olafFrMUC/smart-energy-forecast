# Handoff: BKL-034 physically correct 15-minute storage SOC

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved the recommended storage/
  trade path on 2026-11-08. BKL-034 is already open P1.
- Preserve all uncommitted CHG-059..062 work. Current StorageScenario is zero
  default but its 15-minute caller updates SOC as if each step were one hour.
  Fix this FIRST; no trade/scheduler/capacity/docs work in this unit.
- Current storage fields: capacity_mwh, power_mw, round_trip_efficiency,
  initial_soc_mwh, name. No public scenario endpoint; keep it that way.

## Task
1. Make interval duration explicit through `StorageScenario.apply` and all
   production callers (`0.25h` for 15 minutes). Use physically coherent separate
   efficiencies `eta_c = eta_d = sqrt(round_trip_efficiency)`:
   - SOC charge increase `charge_mw * eta_c * dt`;
   - SOC discharge decrease `discharge_mw * dt / eta_d`;
   - charge headroom `(C-SOC)/(eta_c*dt)` and available discharge `eta_d*SOC/dt`.
   Validate finite nonnegative capacity/power/SOC and `0 < eta <= 1`; prevent
   simultaneous charge/discharge and preserve zero-default identity.
2. Keep the current transparent surplus heuristic and API shape. Do NOT add
   optimization, terminal-SOC, trade, new dispatch or telemetry claims in this
   minimal bugfix. Document that initial SOC can still create a horizon effect.
3. Add fail-first tests for 4MW/15min vectors, 15/60-minute conversion,
   multi-cycle energy conservation, efficiency bounds, SOC/power limits,
   near-full charge headroom, no simultaneous operation and zero-default identity.
   Update old one-hour contract expectations intentionally. Test actual forecast
   integration, not just direct arithmetic.
4. Update BEH-013 or add BEH-023 from the current marker for observable storage
   scenario correctness; if adding increment to BEH-024 in the same edit.
   Record CHG-063 and close BKL-034 locally only after independent review;
   next-free BKL-035 stays reserved for trade accounting.

Done criterion: fail-first old behavior then full backend/frontend/build PASS;
physical scenario tests prove energy balance; graph 0 uncovered BEH/only CHG-004;
independent review PASS. Pi deployment is a separate Owner-gated step.

**Artifact impact:** updates StorageScenario energy accounting, callers/tests,
German help where scenario behavior is described, BEH-013/new BEH-023 as
appropriate, BKL/CHG/STATE. No trade/scheduler/capacity/provider changes.

Abort condition: <=3 targeted attempts per failing test/tooling step then STOP
with evidence. No live calls, bulk, new scenario endpoint, commit/push/deploy.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 2-3 including independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: existing direct-call tests and efficiency convention migration.
- Model class: standard implementation; independent strong physical review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second.
- Write only `src/backend/app/co2.py`, `forecast.py`, focused tests,
  `docs/BENUTZERHANDBUCH.md`/in-app help only for this scenario correction,
  `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated registers,
  this handoff, `reviews/2026-11-08-bkl034-review.md` (Reviewer only), WORKLOG.
- No trade/scheduler/capacity/frontend layout changes.

## Closing
- Report formulas, fail-first/full evidence and commit draft
  `Correct storage energy accounting`.

## Independent-review follow-up: BKL034-01
- Added `test_bkl034_storage_charge_power_limit_is_uniquely_binding` and
  `test_bkl034_storage_discharge_power_limit_is_uniquely_binding` with the
  review's exact vectors. No production change was retained.
- Command for every result below, from `src/backend`:
  `.venv-sef/Scripts/python.exe -m pytest tests/test_co2.py -k power_limit_is_uniquely_binding`
- Real implementation before mutations: `2 passed, 13 deselected`.
- Charge mutation only (`min(-residual_mw, charge_headroom)`): `F.`,
  `1 failed, 1 passed, 13 deselected`. Obtained charge 100 MW, SOC 20 MWh,
  adjusted residual 0 MW versus required 4 MW, 0.8 MWh, -96 MW; the discharge
  control passed.
- Discharge mutation only (`min(residual_mw, available_discharge)`): `.F`,
  `1 failed, 1 passed, 13 deselected`. Obtained discharge 32 MW, SOC 0 MWh,
  adjusted residual 68 MW versus required 4 MW, 8.75 MWh, 96 MW; the charge
  control passed.
- Restored real implementation: `2 passed, 13 deselected`; focused
  `tests/test_co2.py` 15 PASS and full backend 70 PASS (one existing Starlette
  deprecation warning). Frontend/build were not rerun for this backend-test-only
  follow-up. BKL-034 stays open for same-reviewer verification/PASS.

## Final registrar closure
- Same-reviewer final PASS in `reviews/2026-11-08-bkl034-review.md` closes
  BKL034-01 with no remaining findings and no required production change.
  Independent execution confirms `2 passed, 13 deselected` for the power-limit
  tests and full backend 70 PASS.
- BKL-034 is closed and removed from BACKLOG under CHG-063. Next-free BKL-035
  is unchanged and reserved for the trade unit. Open items are exactly BKL-002
  (blocked) and BKL-003/005/023 (open).
- Final generated graph: 204 nodes/1,238 edges, 0 uncovered BEH and only the
  known CHG-004 orphan. No product edits, new IDs, commit or push.

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Direct live health/forecast at clean 72a0d17 reports `storage_scenario=none`;
  deployed ForecastInput defaults remain zero-capacity/power/SOC `StorageScenario`
  named `none`. No storage behavior change is claimed.
- Current 672-point forecast preserves stack identity: max absolute error
  0.00000100000761449337 MW and zero points above 0.000003 MW. No product edit,
  new ID, deployment action, commit or push by this registrar.
