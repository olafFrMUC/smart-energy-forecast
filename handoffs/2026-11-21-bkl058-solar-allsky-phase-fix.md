# Handoff: BKL-058 guarded solar all-sky & +30m phase-shift fix

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Option A** (`BKL-058`
  / `BEH-029` / `CHG-089`) on 2026-11-21 after `BKL-057` (`CHG-088`, `2d57a5d`)
  proved on `history-2024-2026.db` that:
  1. `calibration.py::solar_raw` double-damps Open-Meteo all-sky
     `shortwave_radiation` with `(1 - cloud_cover / 150)` and
     `seasonal_daylight`, and
  2. Open-Meteo `shortwave_radiation` at timestamp `t` is the trailing-hour
     mean `[t - 1h, t]` (midpoint `t - 30 min`), causing `15:00 UTC`
     overestimation and morning lag.
  Removing both double-dampings and applying `+30 min` phase alignment cuts
  full-holdout solar MAE by **-45.1%** (`2,472.31 -> 1,358.02 MW`) and
  `15:00Z` MAE by **-73.4%** vs. current fitted baseline.
- Do NOT modify `BKL-040..057` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-058` -> `BKL-059` in `BACKLOG.md` (leave `BKL-058`
  `in-progress` for independent review), `BEH-029` -> `BEH-030` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-089`.
- **Artifact impact (expected):** `src/backend/app/calibration.py` (and
  `forecast.py` if needed for weather sample lookup),
  `src/backend/tests/test_calibration.py`, `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `docs/BENUTZERHANDBUCH.md`, `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect existing contracts first:**
   - Read `src/backend/app/calibration.py`, `src/backend/app/forecast.py`,
     `src/backend/tests/test_calibration.py`, and
     `src/backend/tests/test_live_runtime.py`.
   - **Legacy compatibility & guarded rollout:**
     - Persisted legacy solar calibrations (e.g. `national-20261107T220000Z`
       without the new `solar_formula` / `solar_mode` field) MUST continue to
       deserialize and predict with their legacy formula until a new
       all-sky `+30m` candidate passes `guarded_recalibrate()` on chronological
       holdout.
     - Preserve wind-onshore, wind-offshore, capacity-cap, `BEH-021`, `BEH-022`,
       and fixture-only contracts cleanly.
2. **Write fail-first tests BEFORE editing production code (`src/backend/tests/test_calibration.py`):**
   - `allsky_shifted_v2` solar raw calculation removes `(1 - cloud_cover / 150)`
     and `seasonal_daylight` double-damping and aligns Open-Meteo trailing-hour
     `shortwave_radiation` by `+30 min` (interpolating/selecting `t + 30 min`
     causally from available hourly weather samples);
   - Legacy `CalibrationModel` payloads without `solar_mode` deserialize and
     preserve legacy `solar_raw` behavior;
   - `guarded_recalibrate` fits `allsky_shifted_v2` solar candidates, evaluates
     against `previous` (including legacy `previous`!) and seasonal baseline on
     chronological holdout, activates on holdout improvement, and retains
     `previous` on regression without leaking into wind targets.
   Run `python -m pytest tests/test_calibration.py -q` and record fail-first.
3. **Implement cleanly in `src/backend/app/calibration.py` (and minimal wiring if needed):**
   - Add `solar_mode: str = "legacy"` (or equivalent explicit field on
     `TargetCalibration`) so newly fitted solar models use `"allsky_shifted_v2"`,
     while legacy serialized JSONs default to `"legacy"`.
   - Implement `+30 min` trailing-hour alignment cleanly on the weather series
     index (using `t + 30 min` interpolation over adjacent hourly Open-Meteo
     samples when available, with safe boundary fallback).
4. **Sync German Help & Handbook (`src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `docs/BENUTZERHANDBUCH.md`):**
   - Update `Prognoseformeln` in `App.tsx` and `BENUTZERHANDBUCH.md` to explain
     the all-sky `shortwave_radiation` + `+30 min` trailing-hour alignment
     honestly without live accuracy claims.
5. **Register & validate:**
   - Claim `BKL-058` (`in-progress`, marker `BKL-059`), add `BEH-029` (marker
     `BEH-030`) with honest `Verified by` test links, add `CHG-089`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend tests, full frontend tests, frontend build, and
     `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-11-21`).

## Done criterion
- Fail-first -> PASS on `test_calibration.py`;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-058` left `in-progress` for independent review.
