# Handoff: SEF - solar scale ROOT-CAUSE diagnosis (no factor patch)

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, then this handoff. Targeted greps.
- Binding constraint (owner 2026-11-07): the solar deviation must NOT
  be corrected by another hand-tuned factor. The 18->250 start-factor
  patch (see `src/frontend/src/App.tsx` help text) is a SYMPTOM patch,
  not a fix. Find and fix the root cause in the algorithm, validated
  from the training data.

## Context (evidence)
- The solar start factor was raised 18 -> 250 on 2026-11-07 to mask a
  ~14x deviation. A subsequent hotfix reverted the scale again. The
  factor was never derived from data - the help text itself says
  "no accuracy guarantee".
- Model path (from the code/help): `solar = Σ max(0, radiation_wm2)
  * 22 * (1 - cloud_cover_pct / 150)` over three unweighted points;
  the live path uses six configurable regions with weighted regional
  shapes, month weights and UTC radiation. Actual national solar
  output is available in the Energy-Charts series already in the
  dataset.

## Task (diagnose FIRST, then fix the cause - not the factor)
1. **Deviation diagnosis against real values.** Compare modelled
   solar output vs the actual Energy-Charts solar series for one
   week, per hour. Answer with data: is the deviation CONSTANT
   MULTIPLICATIVE (points to a units/capacity error) or FORM-/TIME-
   dependent (points to sun-path/cloud handling)? Record the ratio
   distribution.
2. **Units check.** Is `radiation_wm2` power (W/m²) or energy
   (Wh/m²)? Is the 15-minute interval integrated correctly (x0.25 h)?
   A missing factor 4 or 96 here is the prime suspect for an order-
   of-magnitude error.
3. **Capacity model check.** Is installed solar capacity present as a
   physical multiplier, or does the model sum three unweighted points
   with an arbitrary constant? National output should be
   Σ regional generation x installed capacity per region - not
   three points x an invented constant.
4. **Derive the correction FROM the training data.** Whatever the
   cause, the corrected coefficient/scale must be LEARNED from the
   chronologically split training data and PROVEN on the holdout
   (the same guarded pattern the price candidates already use:
   activate only if it beats the previous version AND the seasonal
   baseline on the later holdout). No hand-set factor.

Done criterion: a written diagnosis naming the evidenced root cause
(units / capacity / cloud / sun-path), the corrected algorithm with
the data-derived coefficient, and the holdout proof (metrics before/
after vs the previous version and the seasonal baseline). A new BEH
row checks the solar order of magnitude against real values. If the
data does not reveal the cause, STOP and report the gap - do NOT
introduce another hand-tuned factor.

**Artifact impact:** updates: the solar forecast algorithm + its
validation record + a new BEH row (solar magnitude vs real values).
`none` is not acceptable here - this is observable behaviour.

Abort condition: <=3 targeted analyses per hypothesis (units /
capacity / cloud). If the data does not discriminate between them,
STOP and report which hypotheses remain and what data would decide
them - no factor patch, no unbounded rework.

## Estimate
- Duration: M (hours; diagnosis + guarded correction).
- Token cost: ~EUR 3-6 (estimate).
- Server cost: EUR 0 (Pi compute is the owner's existing box).
- Uncertainty: whether the deviation is a clean units bug (quick) or a
  modelling-capacity issue (needs the regional capacity model).
- Model class: standard (kimi-k3.1-pro) for the analysis; the guarded
  activation follows the existing learning-guard pattern.

## Your role(s)
- Researcher/Author for the diagnosis + the algorithm correction +
  the validation record. Independent review (reviewer != author) of
  the corrected algorithm before activation.

## Write-scope (only these files)
- `src/backend/app/forecasting/` (the solar algorithm)
- the validation/learning path that derives the coefficient
- `BEHAVIOUR.md` (one new row + next-free marker)
- a new `research/2026-11-07-solar-root-cause.md` diagnosis record
- generated registers via `python tools/build_index.py`
Everything else read-only.

## Rules
- Evidence rule: every claim with a data/command output.
- No hand-tuned factor, ever. The correction is data-derived and
  holdout-proven.
- No commit without owner approval.
- At close: report the root cause (with the discriminating data), the
  corrected algorithm, the holdout metrics, the new BEH row, and a
  commit-message draft.

## Coordinator dispatch addendum (2026-11-07)
- Current project HEAD is `d11590b`. The 18->250 default-scale patch from
  CHG-048 is STILL present in `src/backend/app/calibration.py`; the later
  BKL-026 restart hotfix restored active models but did NOT revert that scale.
  Verify current code/data rather than assuming the context's reversion claim.
- Actual algorithm paths are `src/backend/app/calibration.py`, `forecast.py`,
  `runtime.py` and their existing tests (there is no `forecasting/` directory).
  Preserve BKL-026 active-model restoration and the deployed safe diagnostics.
- Register this as BKL-027 using the current marker and increment to BKL-028
  in the same edit. Add BEH-021 for observable solar magnitude and increment
  to BEH-022 in the same edit. Use next CHG-052. Update BACKLOG/STATE/CHANGELOG/
  INDEX/TRACEABILITY/graph and WORKLOG at close; write the independent review
  to `reviews/2026-11-07-bkl027-solar-root-cause-review.md` (Reviewer only).
- This unit is ALGORITHM + validation + required register/docs only. No color,
  marker, UI, validator, CI or unrelated runtime change in its commit. This
  follows the Owner's one-change-type-per-commit rule.
- Use existing persisted Energy-Charts/training data, chronological train/
  holdout and the existing guarded candidate pattern. Do not activate a new
  production model before independent review and a later Owner deployment go;
  local fixture activation tests are allowed. No provider bulk backfill.
- Run full backend/frontend/build plus graph checks after changes. Actual Pi
  activation is outside this local unit. If the evidence is insufficient, a
  bounded diagnosis without a corrected model is a valid completed finding.

## Coordinator local completion (2026-11-07)
- **DIAGNOSIS/CANDIDATE COMPLETED; BKL-027 OPEN FOR ACTIVATION DECISION.**
  Ratio 0.031078/median 0.856463/max 13.840062/CV 1.654920 over 65 positive
  hourly pairs proves form/time dependence, not constant multiplication.
  radiation_wm2 and Energy-Charts are already power/MW; no 15-minute factor.
- Learned physical capacity normalization coefficient 0.7841747403949847;
  6,771 chronological train vs 2,902 later holdout rows. Solar MAE candidate
  2,621.608508 vs previous-250 4,754.520300 and seasonal baseline 8,661.260770
  MW. Existing ALL-TARGET guard retained national-seasonal-v1 due wind controls;
  no production activation. Independent review `13c4812d` PASS.
- Full backend 55/frontend 13/build PASS; BEH-021, CHG-052, research record.
  Next-free BKL-028/BEH-022 at unit close. No UI/validator/CI/runtime change.

## Deployment/Pi close (2026-11-07, CHG-055)
- **BKL-027 CLOSED on actual authorized-deployment evidence.** Product commits
  c90d473, 522c6ee and 04163db are pushed. Independently queried CI 42422273256
  is completed SUCCESS in 1m2s on full SHA
  04163db19659a4df84b49c57e0b55fc711993a9f, including backend, frontend, build,
  register tooling, generated-file and graph steps. Pi checkout is clean at the
  same SHA; backend is healthy, frontend HTTP 200 text/html, src/.env mode 600
  and named volume src_sef-data present.
- `/health` is ready with calibration national-20261107T220000Z/active and
  load-price merit-order-20261106T220000Z/active. SQLite was opened mode=ro.
  ACTIVE and candidate evidence are byte-equivalent after JSON parsing: previous
  national-seasonal-v1, candidate/active national-20261107T220000Z, 6,821 train
  and 2,924 later-holdout rows, trained_until 2025-08-12T04:00:00+00:00,
  activated_at 2026-11-07T22:00:00+00:00, solar_form physical_capacity_v2.
- Actual target_decisions: solar activated/selected national-20261107T220000Z;
  onshore/offshore retained/selected national-seasonal-v1. Complete retained
  calibrations are unchanged: onshore scale 35.0, bias 0.0, monthly weights
  12x1.0, capacity 70000.0; offshore scale 55.0, bias 0.0, monthly weights
  12x1.0, capacity 15000.0. Activated solar performance is 0.7829616375214463,
  bias 0.0, capacity 130000.0, with 12 persisted monthly weights.
- Actual later-holdout MAE MW: solar candidate 2,536.081593975939 <= previous
  5,594.858983178353 and baseline 8,564.926788533881; onshore candidate
  3,835.012324915971 > previous 3,649.0853091176473; offshore candidate
  6,314.626486151286 > baseline 1,837.8253298034897. These are deployed-data
  guard metrics, not a general accuracy claim.
- Current forecast issued 2026-11-07T22:00:00Z: solar 672 points, 143 unique,
  284 positive, min 0.0, max 21,275.933635 MW at 2026-11-09T12:00:00Z. Load
  672 points/168 unique, min 38,519.028125 MW at 2026-11-08T02:00:00Z, max
  64,296.786441 MW at 2026-11-12T10:00:00Z. Under storage none,
  residual-load+biomass+hydro+wind+solar=load has max absolute error
  0.0000010000148904509842 MW at 2026-11-11T19:45:00Z and zero points above
  0.000003 MW.
- BKL-027 is removed from BACKLOG; BKL-028 remains closed, BKL-029 unchanged,
  next-free BKL-030/BEH-023 unchanged, next CHG-056. Graph 197/1,181 has 0
  uncovered BEH and only known CHG-004 orphan; generation is hash-stable.
  No product code, new BKL/BEH ID, verification-driven production write, commit or push. No accuracy,
  visual, physical-browser, live-CO2 or continuous-24-month claim.
