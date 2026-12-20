# Handoff: BKL-072 bilingual api-docs.html update and full-width archive charts

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-06 implementing:
  1. Update `src/frontend/public/api-docs.html` to document `GET /api/v1/prospective-archive/summary` and the `recalibration` object (`scheduler`, `request_recalibration_enabled`) in `GET /health`, and make `api-docs.html` bilingual (`EN` default + `English` / `Deutsch` toggle, keeping all German content intact under `Deutsch`).
  2. Stack all 8 archive comparison charts ("Forecast vs Observed over time") vertically (`gridTemplateColumns: '1fr'`, full width) in `src/frontend/src/App.tsx` instead of `repeat(auto-fit, minmax(320px, 1fr))`.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards; one editor per file, reviewer != author).
- Do NOT modify `src/backend/`, `scripts/`, `BKL-040..071` research/reviews, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-072` -> `BKL-073` in `BACKLOG.md` (add `BKL-072` as `in-progress` for independent review), `BEH-040` -> `BEH-041` in `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-103`.
- **Artifact impact (expected):** `src/frontend/public/api-docs.html`, `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/frontend/public/api-docs.html`, `src/frontend/src/App.tsx`, and `src/frontend/src/App.test.tsx`:**
   - Check existing `BEH-018` test assertions in `App.test.tsx` (`links the standalone API documentation from the main navigation`, `documents actual API contracts and proxies OpenAPI routes`) and `BEH-038` archive chart assertions.
2. **Write fail-first tests in `src/frontend/src/App.test.tsx` BEFORE editing `api-docs.html` and `App.tsx`:**
   - Verify `api-docs.html` documents `/api/v1/prospective-archive/summary` and `recalibration` / `request_recalibration_enabled` in `/health`, and contains both English (default `<html lang="en">`, `Back to forecast`) and German (`Zurück zur Prognose`, `API-Dokumentation`) sections with an `EN`/`DE` language toggle.
   - Verify the archive comparison charts container uses single-column full-width layout (`grid-template-columns: 1fr`, `data-testid="archive-charts-grid"`).
   Run `npm test -- --run` in `src/frontend` and record the fail-first output.
3. **Implement cleanly:**
   - `src/frontend/public/api-docs.html`:
     - Default to English (`<html lang="en">`), include a clean inline `English` / `Deutsch` toggle script in `<nav>`, and render both the complete English and complete German documentation (updating both with `GET /api/v1/prospective-archive/summary` and `recalibration` in `GET /health`).
     - Keep all existing contract accuracy: `/health`, `/api/v1/forecast`, `/api/v1/prospective-archive/summary`, `/api/v1/external/forecast`, error codes (`401`/`403`/`404`/`422`/`429`/`503`), env vars, OpenAPI `/docs` & `/openapi.json`, and CO2/source limitations.
   - `src/frontend/src/App.tsx`:
     - Add `data-testid="archive-charts-grid"` and change `gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))'` to `gridTemplateColumns: '1fr'` on the 8 archive comparison charts container, with `style={{ height: 260, width: '100%' }}` on each `<ReactECharts>`.
4. **Register & validate:**
   - Claim `BKL-072` (`in-progress`, increment marker to `BKL-073` in `BACKLOG.md`), add `BEH-040` (increment marker to `BEH-041` in `BEHAVIOUR.md`) with honest `Verified by` links, add `CHG-103` in `CHANGELOG.md`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full frontend (`npm test -- --run` + `npm run build` in `src/frontend`) and `python -m pytest tools/` in `apps/smart-energy-forecast`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-06`.

## Done criterion
- Fail-first -> PASS on `src/frontend/src/App.test.tsx`;
- Full frontend tests + production build and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-072` left `in-progress` for independent review.
