# Handoff: BKL-078 energy-weighted solar calibration to fix December midday underestimation

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved `#3 (BKL-078)` on 2026-12-19.
- Evidenced root cause on Pi (`2026-12-05..12-18`, `FINAL` captures):
  - `10:00 UTC`: `pred 3,800.7 MW` vs `obs 6,740.1 MW` (**Bias `-2,939.4 MW`, `ratio 0.564`**)
  - `13:00 UTC`: `pred 3,209.5 MW` vs `obs 4,873.7 MW` (**Bias `-1,664.2 MW`, `ratio 0.659`**)
  - `07:00 UTC`: `pred 211.7 MW` vs `obs 31.7 MW` (**Bias `+180.0 MW`**)
  - In `src/backend/app/calibration.py`, `fit_candidate()` fits solar `scale` and `monthly_weights` using **unweighted median ratios** (`obs / raw`), which are pulled downward by low-irradiance shoulder hours (even with `solar_mode="allsky_shifted_v2"`).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/frontend/`, `scripts/`, `src/backend/app/co2.py`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-078` -> `BKL-079` in `BACKLOG.md` (add `BKL-078` as `in-progress`), `BEH-045` -> `BEH-046` in `BEHAVIOUR.md`; next CHG: `CHG-110`.
- **Artifact impact (expected):** `src/backend/app/calibration.py`, `src/backend/tests/test_calibration.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/calibration.py` (`fit_candidate`, `_solar_raw`, `TargetCalibration`, `guarded_recalibrate`) and `src/backend/tests/test_calibration.py`:**
   - Preserve all existing contracts: `BEH-021`, `BEH-022`, `BEH-029`, `BEH-036`, `BEH-043`, legacy `CalibrationModel` deserialization, capacity caps (`130 GW` solar, `70 GW`/`15 GW` wind), and target isolation.
2. **Write fail-first test(s) in `src/backend/tests/test_calibration.py` BEFORE editing `calibration.py`:**
   - Construct a realistic solar training set with many low-irradiance shoulder rows (having low `obs/raw` ratios, e.g., `0.35`) and high-irradiance midday rows (having true ratio `~0.65`).
   - Verify that `fit_candidate()` estimates solar performance (`scale`) and monthly factor close to the **energy-weighted ratio** `sum(obs) / sum(capacity_factor * raw)` (bounded/clamped safely as before) rather than being dragged down to `0.35` by the unweighted median of shoulder hours.
   - Verify `guarded_recalibrate()` evaluates the energy-weighted solar candidate against `previous` and `seasonal_baseline` on chronological holdout without leaking into wind targets.
   Run `python -m pytest tests/test_calibration.py -v` and record fail-first output.
3. **Implement cleanly in `src/backend/app/calibration.py`:**
   - For solar in `fit_candidate()`, compute `scale` (physical performance) using energy-weighted ratio `sum(obs) / sum((capacity_mw / 1000.0) * raw)` over valid daytime samples (keeping finite positive guards and capping outliers safely) instead of unweighted `median(ratios)`.
   - Compute solar `monthly_weights[month - 1]` using energy-weighted ratio `sum(obs) / sum(predicted_unweighted)` for each month with sufficient daytime samples (clamped cleanly to a sensible range e.g. `[0.5, 1.5]` or existing bounds).
   - Keep wind fitting unchanged.
4. **Register & validate:**
   - Claim `BKL-078` (`in-progress`, marker `BKL-079`), add `BEH-045` (marker `BEH-046`), add `CHG-110`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full backend (`python -m pytest` in `src/backend`) and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`## 2026-12-19`).

## Done criterion
- Fail-first -> PASS on `src/backend/tests/test_calibration.py`;
- Full backend and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-078` left `in-progress` for independent review.
