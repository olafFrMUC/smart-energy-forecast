# Handoff: BKL-075 make nuclear optional in CO2 REQUIRED carriers

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved fixing all 4 prioritized optimization items on 2026-12-19.
- Root cause evidenced on Pi (`raspberrypi.local`, 2026-12-19): `recalibration_run_families` reports `('co2', 'insufficient_data', None, ...)` every day while `raw_observations` has `~42,916..42,997` rows for `coal`, `lignite`, `gas`, `biomass`, `hydro`, `wind_onshore`, `wind_offshore`, `solar`, `load`, `import`, `export` — and **0 rows for `nuclear`** (Germany phased out nuclear in April 2023).
- In `src/backend/app/co2.py` line 13: `REQUIRED = ("coal", "gas", "biomass", "hydro", "nuclear", "wind_onshore", "wind_offshore", "solar")` causes `guarded_mix_recalibrate()` (and `runtime.py` `_input_retention_result()`) to skip **every** real observation row!
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/frontend/`, `scripts/`, `src/backend/app/calibration.py`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-075` -> `BKL-076` in `BACKLOG.md` (add `BKL-075` as `in-progress`), `BEH-042` -> `BEH-043` in `BEHAVIOUR.md`; next CHG: `CHG-107`.
- **Artifact impact (expected):** `src/backend/app/co2.py`, `src/backend/tests/test_co2.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/co2.py` and `src/backend/app/runtime.py`** (where `REQUIRED` / `ACCOUNTED_CARRIERS` are referenced).
2. **Write fail-first test(s) in `src/backend/tests/test_co2.py` BEFORE editing `co2.py`:**
   - Test that `guarded_mix_recalibrate()` accepts rows omitting `nuclear` (treating missing `nuclear` as `0.0`), calibrates and activates/retains normally (no `insufficient_data` when `>= 48` rows exist without `nuclear`), while still accounting for `nuclear` when present in fixtures.
   - Verify `observed_co2()` and `fit_rolling_mix()` also handle omitted `nuclear` safely (default `0.0`).
   Run `python -m pytest tests/test_co2.py -v` and record fail-first output.
3. **Implement cleanly in `src/backend/app/co2.py`:**
   - Remove `"nuclear"` from `REQUIRED` so `REQUIRED = ("coal", "gas", "biomass", "hydro", "wind_onshore", "wind_offshore", "solar")`.
   - Keep `"nuclear"` in `ACCOUNTED_CARRIERS = REQUIRED + ("lignite", "nuclear")` so `nuclear` emissions (`12.0 g/kWh`) are still included whenever a row contains `"nuclear"`.
4. **Register & validate:**
   - Claim `BKL-075` (`in-progress`, marker `BKL-076`), add `BEH-042` (marker `BEH-043`), add `CHG-107`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full backend (`python -m pytest` in `src/backend`) and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`## 2026-12-19`).

## Done criterion
- Fail-first -> PASS on `src/backend/tests/test_co2.py`;
- Full backend and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-075` left `in-progress` for independent review.
