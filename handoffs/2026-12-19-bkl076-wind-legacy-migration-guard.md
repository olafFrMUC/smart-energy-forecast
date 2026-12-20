# Handoff: BKL-076 allow guarded legacy-to-tanh_sat_v1 wind migration when candidate improves on previous

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved fixing all 4 prioritized optimization items on 2026-12-19.
- Root cause evidenced on Pi (`raspberrypi.local`, 2026-12-19):
  - Active `national-20261214T000000Z-...` keeps `wind_offshore` stuck in **`wind_mode="legacy"` cubic `v^3` (`scale=55.0`)** with holdout MAE **`9,568.72 MW`**!
  - The `tanh_sat_v1` candidate achieved holdout MAE **`2,300.26 MW`** (**4.1× better** than `previous`), but was rejected because `2,300.26 > seasonal_baseline (2,142.45 MW)` by only `157.8 MW`.
  - That single stuck `legacy` `wind_offshore` model drives the **+8.0 GW** live wind bias, cascading into **-9.0 GW** residual-load bias, **-150 g/kWh** CO₂-proxy bias, and **-2.23 ct/kWh** price bias.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/frontend/`, `scripts/`, `src/backend/app/co2.py`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-076` -> `BKL-077` in `BACKLOG.md` (add `BKL-076` as `in-progress`), `BEH-043` -> `BEH-044` in `BEHAVIOUR.md`; next CHG: `CHG-108`.
- **Artifact impact (expected):** `src/backend/app/calibration.py`, `src/backend/tests/test_calibration.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/calibration.py` (`guarded_recalibrate`) and `src/backend/tests/test_calibration.py`:**
   - Preserve `BEH-021`, `BEH-022`, `BEH-029`, and `BEH-036`.
2. **Write fail-first tests in `src/backend/tests/test_calibration.py` BEFORE editing `calibration.py`:**
   - Test that when `previous` for `wind_offshore` (or `wind_onshore`) has `wind_mode="legacy"` and a `tanh_sat_v1` candidate strictly improves holdout MAE over `previous` (`scores["candidate"] < scores["previous"]`), the candidate activates **even if** `scores["candidate"] > scores["seasonal_baseline"]`, recording `"migration_reason": "legacy_to_tanh_sat_v1"` (or equivalent clear field) in `evidence["target_decisions"][target]`.
   - Test that when `previous` is **already** `tanh_sat_v1`, a candidate worse than `seasonal_baseline` is **still retained** (strict guard preserved after migration).
   - Test that a `tanh_sat_v1` candidate **worse than or equal to** a `legacy` `previous` is **still retained**.
   Run `python -m pytest tests/test_calibration.py -v` and record fail-first output.
3. **Implement cleanly in `src/backend/app/calibration.py` (`guarded_recalibrate`):**
   - For each target:
     ```python
     prev_target = previous.targets.get(target)
     cand_target = candidate.targets[target]
     beats_baseline = scores["candidate"] <= scores["seasonal_baseline"]
     legacy_wind_migration = (
         target in {"wind_onshore", "wind_offshore"}
         and prev_target is not None
         and prev_target.wind_mode == "legacy"
         and cand_target.wind_mode == "tanh_sat_v1"
         and scores["candidate"] < scores["previous"]
     )
     passed[target] = (
         scores["candidate"] <= scores["previous"]
         and (beats_baseline or legacy_wind_migration)
     )
     ```
   - When `legacy_wind_migration and not beats_baseline`, record `"migration_reason": "legacy_to_tanh_sat_v1"` on `evidence["target_decisions"][target]`.
4. **Register & validate:**
   - Claim `BKL-076` (`in-progress`, marker `BKL-077`), add `BEH-043` (marker `BEH-044`), add `CHG-108`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full backend (`python -m pytest` in `src/backend`) and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`## 2026-12-19`).

## Done criterion
- Fail-first -> PASS on `src/backend/tests/test_calibration.py`;
- Full backend and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-076` left `in-progress` for independent review.
