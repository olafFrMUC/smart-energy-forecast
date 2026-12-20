# Handoff: BKL-059 multi-target prospective live verification & UI summary

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Option B** (`BKL-059`
  / `BEH-030` / `CHG-090`) on 2026-11-21 after `BKL-058` (`CHG-089`, solar
  `allsky_shifted_v2` + `+30m` phase fix) closed.
- Do NOT modify `BKL-040..058` research/reviews or the two excluded untracked
  HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-059` -> `BKL-060` in `BACKLOG.md` (leave `BKL-059`
  `in-progress` for independent review), `BEH-030` -> `BEH-031` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-090`.
- **Artifact impact (expected):** `scripts/run_prospective_capture.py`,
  `scripts/test_prospective_capture_runner.py`, `src/backend/app/service.py`,
  `src/backend/tests/test_api.py`, `src/frontend/src/App.tsx`,
  `src/frontend/src/types.ts`, `src/frontend/src/App.test.tsx`,
  `docs/BENUTZERHANDBUCH.md`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Keep existing `v1`/`v2` archive & 81 Pi captures 100% compatible:**
   - Do NOT alter the `prospective-feed-in-archive-v1/v2` manifest hash
     contract (`scripts/prospective_feed_in_archive.py` stays untouched; all
     21 `test_prospective_feed_in_archive.py` tests stay green).
   - Store multi-target forecast & realized observations in an additive
     create-only sidecar `<archive>/v1/multi_target/<capture_id>.json` written
     by `scripts/run_prospective_capture.py` (for both `PENDING` captures and
     `FINAL` > 24h revisions).
2. **Write fail-first tests BEFORE editing implementation:**
   - `scripts/test_prospective_capture_runner.py`:
     - On `PENDING` capture, writes `<archive>/v1/multi_target/<capture_id>.json`
       with predicted `solar_mw`, `wind_mw`, `biomass_mw`, `hydro_mw`, `load_mw`,
       `residual_load_mw`, `exchange_ct_kwh`, `co2_g_kwh` from `/api/v1/forecast`
       at `delivery_start`.
     - On `FINAL` > 24h revision, extracts realized `wind_mw` (`Wind onshore` +
       `Wind offshore`), `biomass_mw`, `hydro_mw` (`Hydro Run-of-River`), `load_mw`,
       `residual_load_mw`, Energy-Charts `/price?bzn=DE-LU` (`EUR/MWh * 0.1` ->
       `exchange_ct_kwh`), and observed carrier-mix CO2 proxy (`co2_proxy_g_kwh`,
       explicitly labeled as mix proxy, not measured grid carbon intensity),
       preserving Energy-Charts rate limits.
   - `src/backend/tests/test_api.py`:
     - `GET /api/v1/prospective-archive/summary` gracefully handles captures
       without multi-target sidecars (like the existing 81 Pi captures) AND
       computes `target_metrics` (`count`, `mae`, `bias` per target across
       `FINAL` captures with multi-target sidecars).
   - `src/frontend/src/App.test.tsx`:
     - `Archiv & Genauigkeit` sub-page displays the per-target accuracy table
       (Solar, Wind, Biomasse, Laufwasser, Last, Residuallast, Börsenpreis
       `ct/kWh`, CO₂-Mix-Proxy `g/kWh`) and honest CO₂-proxy disclaimer.
   Run tests first and record fail-first output.
3. **Implement cleanly:**
   - `scripts/run_prospective_capture.py`: write multi-target sidecars on
     `PENDING` and `FINAL` (fetching `https://api.energy-charts.info/price?bzn=DE-LU&start=...&end=...`
     with polite rate-limit handling during `FINAL` revisions).
   - `src/backend/app/service.py`: read `<archive>/v1/multi_target/*.json`
     read-only in `_read_prospective_archive_summary()`, returning `target_metrics`
     and per-capture multi-target fields cleanly without host path leakage.
   - `src/frontend/src/App.tsx`, `types.ts`, `docs/BENUTZERHANDBUCH.md`:
     render the multi-target accuracy overview on `page === 'archive'` and
     document it in `BENUTZERHANDBUCH.md`.
4. **Register & validate:**
   - Claim `BKL-059` (`in-progress`, marker `BKL-060`), add `BEH-030` (marker
     `BEH-031`) with honest `Verified by` test links, add `CHG-090`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend (`src/backend`), full frontend (`src/frontend`) + build,
     `scripts/test_prospective_capture_runner.py`,
     `scripts/test_prospective_feed_in_archive.py`, and `pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-11-21`).

## Done criterion
- Fail-first -> PASS on all new runner, backend, and frontend tests;
- Full backend, full frontend, production build, 21 archive, and 5 tooling
  tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-059` left `in-progress` for independent review.
