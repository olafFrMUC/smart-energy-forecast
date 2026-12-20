# Handoff: BKL-070 prospective archive period and 8 target comparison charts

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-06 implementing Unit 2 (Schritt A: `FINAL` period display, chronological `target_series` in `/api/v1/prospective-archive/summary`, 8 forecast-vs-observed ECharts graphs on the archive page, and collapsible raw captures table).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards; one editor per file, reviewer != author).
- Do NOT modify `scripts/prospective_feed_in_archive.py` (`v1`/`v2` manifest hashes), `BKL-040..069` scripts/research/reviews, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-070` -> `BKL-071` in `BACKLOG.md` (add `BKL-070` as `in-progress` for independent review), `BEH-038` -> `BEH-039` in `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-101`.
- **Artifact impact (expected):** `src/backend/app/service.py`, `src/backend/tests/test_api.py`, `src/frontend/src/types.ts`, `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/service.py`, `src/backend/tests/test_api.py`, `src/frontend/src/types.ts`, `src/frontend/src/App.tsx`, and `src/frontend/src/App.test.tsx`:**
   - Preserve all existing contracts: `BEH-028`, `BEH-030`, `BEH-031`, `BEH-032`, `BEH-037`, no host path leakage, and backward compatibility when `target_series` or `period_start`/`period_end` are absent.
2. **Write fail-first tests BEFORE editing implementation:**
   - In `src/backend/tests/test_api.py`: test that `GET /api/v1/prospective-archive/summary` returns `period_start` and `period_end` (min/max `delivery_start` of `FINAL` captures, or `None` when `final_count == 0`) and chronological `target_series` (ascending by `delivery_start`) for all 8 targets (`solar_mw`, `wind_mw`, `biomass_mw`, `hydro_mw`, `load_mw`, `residual_load_mw`, `exchange_ct_kwh`, `co2_g_kwh`), with `PENDING` points having `observed: None`, `FINAL` points having `predicted` and `observed`, and `solar_mw` falling back to manifest values when sidecars are absent.
   - In `src/frontend/src/App.test.tsx`: test that the archive page displays `Period (FINAL)` / `Zeitraum (FINAL)`, renders 8 ECharts comparison charts (`Predicted` vs `Observed` in EN, `Prognose` vs `Ist-Wert` in DE) when `target_series` is present, and wraps the raw captures table in a collapsible `<details>` element (check existing `App.test.tsx` archive assertions so none break).
   Run backend & frontend tests to record fail-first output.
3. **Implement cleanly:**
   - `src/backend/app/service.py` (`_read_prospective_archive_summary`):
     - Add `period_start` and `period_end` (min/max `delivery_start` among `FINAL` captures; `None` if no `FINAL` captures).
     - Add `target_series` keyed by the 8 target keys, sorted ascending by `(delivery_start, issue_time, capture_id)`, each entry `{ "ts": delivery_start, "predicted": pred_val, "observed": obs_val if finality_status == "FINAL" else None, "finality_status": finality_status }`.
   - `src/frontend/src/types.ts`:
     - Add `ArchiveSeriesPoint` and optional `period_start`, `period_end`, `target_series` on `ProspectiveArchiveSummary`.
   - `src/frontend/src/App.tsx`:
     - Show `Period (FINAL)` / `Zeitraum (FINAL)` in the archive summary/target section.
     - Render a responsive grid of 8 ECharts charts (one per target, `Predicted` dashed vs `Observed` solid over UTC time).
     - Wrap the raw `Captures` / `Erfasste Zeitpunkte` table inside a `<details>` element (`<summary>...</summary>`) so the page is clean and scannable.
     - Keep EN/DE translations complete (`BEH-031`, `BEH-032`).
4. **Register & validate:**
   - Claim `BKL-070` (`in-progress`, increment marker to `BKL-071` in `BACKLOG.md`), add `BEH-038` (increment marker to `BEH-039` in `BEHAVIOUR.md`) with honest `Verified by` links, add `CHG-101` in `CHANGELOG.md`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full backend (`python -m pytest` in `src/backend`), full frontend (`npm test -- --run` + `npm run build` in `src/frontend`), and `python -m pytest tools/` in `apps/smart-energy-forecast`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-06`.

## Done criterion
- Fail-first -> PASS on `test_api.py` and `App.test.tsx`;
- Full backend, full frontend + production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-070` left `in-progress` for independent review.
