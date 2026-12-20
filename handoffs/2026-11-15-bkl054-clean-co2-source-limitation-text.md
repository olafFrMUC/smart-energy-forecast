# Handoff: BKL-054 clean up CO2 source_limitations wording in runtime.py

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested on 2026-11-15 to clean
  up the misleading `"no Electricity Maps token or usage rights are configured."`
  text in the app's `source_limitations` banner (`src/backend/app/runtime.py::LIMITATIONS`),
  since the app does not use Electricity Maps.
- Do NOT modify `BKL-040..053` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-054` -> `BKL-055` in `BACKLOG.md` (leave `BKL-054`
  `in-progress` for independent review); `BEH-028` remains unchanged; next CHG:
  `CHG-084`.
- **Artifact impact (expected):** `src/backend/app/runtime.py`,
  `src/backend/tests/test_live_runtime.py`, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. Update `src/backend/tests/test_live_runtime.py::test_live_runtime_cache_labels_and_last_good_on_failed_refresh`
   (fail-first BEFORE editing `runtime.py`) to assert that `first["source_limitations"][0]`
   honestly states the derived Energy-Charts / IPCC carrier-mix proxy and does
   **not** mention `"Electricity Maps"`. Run `python -m pytest tests/test_live_runtime.py -q`
   and record the fail-first failure.
2. Update `LIMITATIONS[0]` in `src/backend/app/runtime.py` to:
   `"CO2 is internally estimated from Energy-Charts generation mix and IPCC emission factors (derived proxy, not measured grid carbon intensity)."`
   (preserving `LIMITATIONS[1]` unchanged).
3. Run full backend tests (`python -m pytest` in `src/backend`), full frontend
   tests (`npm test -- --run` in `src/frontend`), frontend build (`npm run build`),
   and 5 register-tooling tests (`pytest tools/`).
4. Register `BKL-054` (`in-progress`, marker `BKL-055`), `CHG-084`, update
   `STATE.md`, run `python tools/build_index.py`, verify
   `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
   == only `CHG-004`, and update `workshop/WORKLOG.md`.

## Done criterion
- Fail-first -> PASS on `test_live_runtime.py`;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-054` left `in-progress` for independent review.
