# Handoff: BKL-068 guarded product integration of tanh wind saturation curve

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-04
  implementing the `BKL-067`-proven wind saturation curve (`GO` recommendation
  after `reviews/2026-12-04-bkl067-review.md` PASS):
  - `v_eff = v_rated * tanh(max(0.0, wind_100m_ms) / v_rated)` with
    `v_rated = 11.0 m/s` for `wind_onshore` and `10.0 m/s` for
    `wind_offshore`, cutting holdout MAE by **-42.4%** (onshore) and
    **-66.7%** (offshore) and high-wind MAE by **-58.8%** / **-69.5%**.
- Do NOT modify `BKL-040..067` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-068` -> `BKL-069` in `BACKLOG.md` (leave `BKL-068`
  `in-progress` for independent review), `BEH-036` -> `BEH-037` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-099`.
- **Artifact impact (expected):** `src/backend/app/calibration.py`,
  `src/backend/tests/test_calibration.py`, `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `docs/BENUTZERHANDBUCH.md`, `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/calibration.py`, `src/backend/tests/test_calibration.py`, and `src/frontend/src/App.tsx`:**
   - Preserve all existing contracts: `allsky_shifted_v2` solar, legacy
     `CalibrationModel` deserialization (`TargetCalibration` without
     `wind_mode`/`wind_rated_ms` MUST default to legacy cubic `max(0, v)^3`),
     capacity caps (`70 GW` onshore, `15 GW` offshore), `BEH-021`, `BEH-022`,
     `BEH-029`, and fixture-only behavior.
2. **Write fail-first tests in `src/backend/tests/test_calibration.py` BEFORE editing `calibration.py`:**
   - `tanh_sat_v1` wind raw calculation uses
     `v_eff = wind_rated_ms * tanh(max(0.0, wind_100m_ms) / wind_rated_ms)`
     (`11.0 m/s` onshore, `10.0 m/s` offshore) and flattens high-wind growth
     compared to pure cubic `v^3` while remaining monotonic and non-negative;
   - Legacy `CalibrationModel` payloads without `wind_mode` / `wind_rated_ms`
     deserialize cleanly and preserve legacy cubic `v^3` behavior;
   - `guarded_recalibrate()` fits `tanh_sat_v1` wind candidates (`wind_onshore`
     with `11.0`, `wind_offshore` with `10.0`), evaluates against `previous`
     (including legacy `previous`) and `seasonal_baseline` on chronological
     holdout, activates on holdout improvement, and retains `previous` on
     regression without leaking into other targets.
   Run `python -m pytest tests/test_calibration.py -v` and record fail-first output.
3. **Implement cleanly in `src/backend/app/calibration.py`:**
   - Add `wind_mode: str = "legacy"` and `wind_rated_ms: float | None = None`
     to `TargetCalibration` (defaulting to legacy cubic for existing persisted
     models).
   - Update `CalibrationModel.predict()` and `fit_candidate()` so newly fitted
     `wind_onshore` / `wind_offshore` candidates use `wind_mode="tanh_sat_v1"`
     with `wind_rated_ms=11.0` / `10.0`.
4. **Sync bilingual Help & Handbook (`src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `docs/BENUTZERHANDBUCH.md`):**
   - Document `tanh_sat_v1` wind saturation (`v_rated = 11 m/s` onshore,
     `10 m/s` offshore) in both EN & DE Help (`Prognoseformeln` / `Forecast
     Formulas`) and `BENUTZERHANDBUCH.md` without live accuracy claims.
5. **Register & validate:**
   - Claim `BKL-068` (`in-progress`, marker `BKL-069`), add `BEH-036` (marker
     `BEH-037`) with honest `Verified by` links, add `CHG-099`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend (`src/backend`), full frontend + build (`src/frontend`),
     and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-12-04`).

## Done criterion
- Fail-first -> PASS on `test_calibration.py`;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-068` left `in-progress` for independent review.
