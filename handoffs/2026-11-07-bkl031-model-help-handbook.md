# Handoff: BKL-031 current model help and user handbook

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner explicitly requested updating
  `docs/BENUTZERHANDBUCH.md` and the frontend Hilfe page on 2026-11-07.
- Current docs are stale: three-point constants 45/22, old factor-250 patch,
  all-target guard and three Open-Meteo locations. Current code: six regions,
  median scale/monthly fitting, physical solar capacity form, per-target
  composite activation. BKL-030 is now open for capacity-source research.
- Documentation/help only, separate from BKL-030 registration and all algorithm
  changes. No model/API/UI layout/provider/validator edits.

## Task
1. Update the German user handbook and in-app Hilfe so they accurately explain:
   - no neural network; deterministic physical-inspired weather features plus
     robust median calibration, chronological 70/30 train/later holdout;
   - wind cubic 100m wind, five weighted onshore regions plus separate offshore,
     scale/monthly factors and planning caps (70/15 GW, not exact installed);
   - solar five land regions, radiation/cloud, physical capacity/1000 form,
     performance/monthly factors and 130 GW planning cap; no 15-min energy factor;
   - sun position/daylength primarily come from Open-Meteo radiation forecasts,
     not a separate astronomical algorithm; additional sinusoidal year factor
     and learned monthly weights; nearest hourly weather sample per 15 minutes;
   - per-target guard: candidate target activates only if later-holdout MAE <=
     previous AND <= seasonal baseline, otherwise complete previous calibration
     is retained; composites are selections per target, not averaging; all-fail
     leaves active model unchanged; active models survive restart.
2. Add a clear capacity-growth section in BOTH documents: scale/monthly values
   can adapt indirectly from newer actuals after guarded evidence, but
   `capacity_mw` itself is fixed/not learned/provider-updated. Real capacity
   adaptation needs authoritative timestamped sources; BKL-030 researches this.
   Avoid implying guaranteed learning/accuracy or immediate adaptation.
3. Correct related stale references in the same documentation scope (six live
   Open-Meteo regions, no factor-250/current all-target description). Preserve
   the explicit fixture exception and other unrelated price/CO2/API content.
4. Update BEH-009 text/links if needed; no new BEH row because existing help
   behavior is updated. Add focused help tests for observable truthful content
   (physical capacity, target-specific guard, no neural net, BKL-030 capacity
   limitation), not merely presence of a heading. Register BKL-031 and increment
   to BKL-032 in the same edit; close locally with CHG-057 after review.

Done criterion: both user-facing documents agree with current code and BKL-030;
focused/full frontend tests and production build PASS; graph 0 uncovered BEH/
only CHG-004; independent review compares text to actual algorithm.

**Artifact impact:** updates `docs/BENUTZERHANDBUCH.md`, frontend Hilfe and its
BEH-009 observable help content/tests; BKL/CHG/STATE. No model behavior change.

Abort condition: <=3 targeted attempts per test/build failure then STOP with
exact evidence. No provider calls, algorithm edits, capacity research execution,
commit/push or deployment.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-2 including independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: long one-line help needs careful targeted replacements.
- Model class: standard documentation; independent standard review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second.
- Write only `docs/BENUTZERHANDBUCH.md`, `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `BEHAVIOUR.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated registers, this handoff,
  `reviews/2026-11-07-bkl031-review.md` (Reviewer only), WORKLOG.
- No backend/model/tools/CI/provider changes.

## Closing
- Report corrected sections, exact tests/graph, actual effort and commit draft
  `Document renewable models and capacity adaptation`.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY.** Independent review `b130c09f` PASS against actual
  algorithm. BKL-031 closed under CHG-057, next-free BKL-032 unchanged.
  Frontend 14/build and tooling 5 PASS; graph 199/1190, 0 uncovered BEH, only
  CHG-004. Open only BKL-002/003/005/023/030. Deployment remains Owner-gated.

## Author/Registrar local completion (2026-11-08)
- Updated `docs/BENUTZERHANDBUCH.md` and the frontend Hilfe for six-region
  nearest-hour wind/solar features, cubic 100-m wind, five weighted land regions
  plus offshore, 70/15 GW wind and 130 GW solar planning caps, physical solar
  `capacity_mw / 1000` without a 15-minute energy factor, radiation-based
  sun/daylength with annual/monthly modulation, robust median calibration and
  chronological 70/30 training/later holdout.
- Documented per-target inclusive previous/baseline MAE guards, complete target
  retention, selection-only composites, all-fail active-version retention and
  restart restoration. Added the fixed-`capacity_mw` limitation, guarded indirect
  scale/monthly adaptation and BKL-030 research boundary to both texts. The old
  three-point 45/22 text remains only as the explicit fixture exception; the stale
  factor-250 and all-target live descriptions are removed.
- BEH-009 links the existing navigation/help test and a new observable-content
  regression covering physical capacity, no neural network, median/70-30,
  target-specific guard/composite/restart and fixed capacity/BKL-030. BKL-031 is
  closed and removed after independent review `b130c09f` PASS with no actionable
  findings; next-free BKL-032 is unchanged. CHG-057 is complete locally.
- Focused `npm test -- --run src/App.test.tsx`, full `npm test -- --run` and
  `npm run build` PASS: 14/14 frontend tests; build has only the existing
  bundle-size advisory. `python tools/build_index.py` and five register-tooling
  tests PASS. Final graph 199/1,190; `uncovered --type behaviour` 0; `orphans`
  only CHG-004. No backend suite was rerun because backend/model code is unchanged.
- Effort stayed within the estimated S band under one hour; token cost was not
  measured and server cost was EUR 0. No provider call, capacity research,
  backend/model/tools/CI edit, commit/push or deployment. Final registrar cleanup
  leaves only BKL-002 (blocked), BKL-003/005/023/030 open. Commit draft:
  `Document renewable models and capacity adaptation`.

## Authorized deployment evidence (2026-11-08, CHG-058)
- Registration commit `f8ee174c8d8110f0133f472a0f43aac1e4b98826`
  (`Register capacity source research`) and pushed docs commit
  `4ccac1600284c8b3a386c0f137dfff8833ed8124` are recorded from git.
- CI 42427885085 is SUCCESS in 1m21s including register tooling. Pi is clean at
  4ccac16, backend healthy/frontend up, src/.env and src_sef-data preserved.
  Rebuilt `index-B1YYBUlt.js` contains `kein neuronales Netz`, `capacity_mw`
  and `BKL-030`.
- Health currently reports stale_last_good. The safe log repeatedly reports ONLY
  `refresh_stage=internal error_type=ContractError code=integrity_error detail_keys=[] stale_last_good=True`;
  no detail values or secrets are exposed. This is BKL-023 evidence only.
  BKL-023 remains OPEN with no diagnosis, fix or closure in this docs unit.
- BKL-031 remains closed; only BKL-002 (blocked), BKL-003/005/023/030 remain
  open and next-free BKL-032/BEH-023 is unchanged. Final graph 200/1,200 has
  0 uncovered BEH and only CHG-004. No code/content change, commit/push or
  deployment by the registrar.
