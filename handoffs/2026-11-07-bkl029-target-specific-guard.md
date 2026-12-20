# Handoff: BKL-029 target-specific renewable learning guard

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner explicitly approved target-specific
  guarded activation on 2026-11-07 and requested a model explanation in chat.
- Current uncommitted reviewed units: CHG-052 data-derived solar candidate and
  CHG-053 register format guard. Preserve both; do not include their files in
  this guard-only commit. Current all-target guard in `calibration.py` requires
  candidate to win for onshore AND offshore AND solar, so solar remains retained
  despite better solar holdout. BKL-027 stays open until later Pi activation.
- M-006 small algorithm/guard change only; no UI, colors, validator, provider or
  unrelated model changes. No production activation/commit/push without Owner go.

## Task
1. Replace the all-target pass/fail with PER-TARGET guarded decisions for
   `wind_onshore`, `wind_offshore`, `solar`. For each target independently:
   activate candidate calibration only if its later-holdout MAE <= previous AND
   <= seasonal baseline; otherwise retain the complete previous calibration for
   that target (scale, bias, monthly weights, capacity).
2. If at least one target passes, persist an ACTIVE COMPOSITE model containing
   candidate target(s) that passed and previous target(s) that failed. Record
   explicit per-target activated/retained statuses and metrics/lineage in evidence.
   If none passes, return retained and leave previous active model/version intact.
3. Preserve `solar_form` compatibility: when solar is retained from a legacy
   model, keep its legacy form; when solar is activated, use candidate physical
   capacity form. Composite serialization/deserialization and BKL-026 runtime
   restoration must work. No coefficient changes/retraining/forced activation.
4. Add fail-first regressions for the evidenced real case (solar passes, both
   wind targets fail) proving solar-only activation with wind calibrations
   unchanged, plus each-wind-only pass, all-fail retained, all-pass, composite
   restart round-trip and no leakage. Update affected existing expectations
   intentionally. Full backend/frontend/build and graph checks required.
5. Add BEH-022 for target-specific active/retained model behavior and honest
   health/guard test links; increment BEH marker to BEH-023 in the same edit.
   Register BKL-029 and increment to BKL-030 in the same edit. Record CHG-054.
   Close BKL-029 locally after independent review; BKL-027 remains for actual
   later Owner-approved Pi activation/verification.

Done criterion: real-case composite only improves solar, previous wind values
byte/value-identical; all-fail does not activate; metrics are later-holdout;
independent review PASS; full tests/build and 0 uncovered BEH/only CHG-004.

**Artifact impact:** updates renewable guarded activation/composite evidence,
tests and health/model status behavior; new BEH-022 plus affected BEH-011/021;
BKL/CHG/STATE. No UI/validator/provider changes.

Abort condition: <=3 targeted attempts per test/tooling failure then STOP with
exact evidence. No live calls, provider bulk, coefficient tuning or repeated
activation until success. If composite legacy handling is ambiguous, report it
rather than silently dropping previous solar behavior.

## Estimate
- Duration: S/small M (<2 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: EUR 0 locally; existing CI after push.
- Uncertainty: mixed legacy solar_form and exact all-fail version semantics.
- Model class: standard implementation; independent standard/strong review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second, reviewer != author.
- Write only `src/backend/app/calibration.py`, focused calibration/runtime tests,
  `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated registers,
  this handoff, `reviews/2026-11-07-bkl029-review.md` (Reviewer only), WORKLOG.
- Do not edit tools/CI/frontend/provider/runtime or CHG-052 research/coefficients.

## Closing
- Report per-target real-case decisions, fail-first/full tests, composite/restart
  evidence, actual effort and commit draft `Activate renewable guards per target`.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY.** Independent review `53eccac3` PASS. Real holdout:
  solar activated (2,621.608508 vs previous 4,754.520300/baseline 8,661.260770
  MW); onshore/offshore retained, all 2,902 wind predictions unchanged.
  All-fail/all-pass/wind-only/composite restart covered. Full backend 61,
  frontend 13/build and tooling 5 PASS. BKL-027 remains open for Pi activation.

## Author/Registrar local completion (2026-11-07)
- Implemented CHG-054 within the declared write scope. Fail-first was `FFFFFF`;
  six BKL-029 regressions, 24 focused calibration/runtime tests, full backend 61,
  unchanged frontend 13, production build and five register-tooling tests PASS.
- Existing history stayed read-only and only an in-memory repository was activated.
  Real 6,771/2,902 chronological split: solar ACTIVATED (MAE 2,621.608508 vs
  previous 4,754.520300 and seasonal baseline 8,661.260770 MW); onshore RETAINED
  (3,825.123315 > previous 3,637.522253); offshore RETAINED (6,364.778197 >
  baseline 1,855.695630). Both previous wind target dictionaries and every wind
  prediction on all 2,902 holdout rows are identical.
- ACTIVE composite evidence contains per-target decisions/metrics/version lineage.
  All-fail preserves the exact previous active row/version; all-pass and inclusive
  thresholds pass. Physical/legacy `solar_form` and monthly-weight tuple round-trip
  are preserved, including BKL-026 runtime restoration and active health metadata.
- BEH-022/BKL-029/CHG-054 registered; markers BEH-023/BKL-030, next CHG-055.
  Generated graph 197/1,175 has 0 uncovered BEH and only known CHG-004 orphan.
  BKL-029 remains OPEN for the independent review that follows; BKL-027 remains
  OPEN for later Owner-approved Pi activation/verification. No production
  activation, coefficient/UI/validator/provider/runtime edit, commit or push.
- Effort stayed within the estimated S/small-M band under two hours; token cost
  not measured; server cost EUR 0. Commit draft: `Activate renewable guards per target`.

## Authorized Pi CLOSURE (2026-11-07, CHG-055)
- **BKL-029 CLOSED.** Independent review `53eccac3` PASS and the following actual
  active Pi target decisions complete local and deployed verification.
- Deployed target guard 04163db is verified together with solar c90d473 and
  register guard 522c6ee. CI 42422273256 completed SUCCESS in 1m2s on full SHA
  04163db19659a4df84b49c57e0b55fc711993a9f; Pi is clean at that SHA, backend
  healthy, frontend HTTP 200, src/.env mode 600 and src_sef-data present.
- Persisted ACTIVE/candidate evidence is identical after JSON parsing. Actual
  6,821/2,924 split activates only solar: MAE 2,536.081593975939 <= previous
  5,594.858983178353 and baseline 8,564.926788533881 MW. Onshore retained at
  3,835.012324915971 > previous 3,649.0853091176473; offshore retained at
  6,314.626486151286 > baseline 1,837.8253298034897. Target decisions select
  solar national-20261107T220000Z and both winds national-seasonal-v1; complete
  wind calibrations are unchanged. solar_form is physical_capacity_v2 and the
  activated solar performance is 0.7829616375214463.
- Actual forecast is current at 2026-11-07T22:00:00Z with nonconstant 672-point
  solar/load series and stack max absolute error 0.0000010000148904509842 MW,
  zero points above 0.000003 MW. Detailed live evidence and BKL-027 closure are
  recorded in the BKL-027 handoff. BKL-029 is closed and removed under the same
  CHG-055 close; only BKL-002/003/005/023 remain open. BKL-028 remains closed
  and BKL-030/BEH-023 markers are unchanged. Graph
  196/1,171 has 0 uncovered BEH and only known CHG-004 orphan. No product
  code, new ID, production verification write, commit/push, accuracy or physical-
  browser claim.
