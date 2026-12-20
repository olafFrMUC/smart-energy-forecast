# Handoff: BKL-056 read-only prospective archive & live-accuracy sub-page

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-11-15 building
  a dedicated sub-page to display the collected prospective archive captures
  (`PENDING` / `FINAL`, forecast vs. actual once finalized).
- Do NOT modify `BKL-040..055` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-056` -> `BKL-057` in `BACKLOG.md` (leave `BKL-056`
  `in-progress` for independent review), `BEH-028` -> `BEH-029` in
  `BEHAVIOUR.md` (increment both in the same edit that claims them); next CHG:
  `CHG-087`.
- **Artifact impact (expected):** `src/backend/app/service.py`,
  `src/docker-compose.yml`, `src/frontend/src/App.tsx`,
  `src/backend/tests/test_api.py`, `src/frontend/src/App.test.tsx`,
  `docs/BENUTZERHANDBUCH.md`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Write fail-first tests BEFORE editing production code:**
   - Backend (`src/backend/tests/test_api.py`):
     - `GET /api/v1/prospective-archive/summary` when archive dir is unset or
       missing returns HTTP 200 with `available: false`, `total_captures: 0`,
       `pending_count: 0`, `final_count: 0`, `captures: []`, and no filesystem
       path leakage.
     - `GET /api/v1/prospective-archive/summary` with a temporary archive
       containing both a `PENDING` and a `FINAL` capture envelope returns exact
       counts (`total_captures: 2`, `pending_count: 1`, `final_count: 1`),
       exposes `baseline_solar_mw`, sets `observed_solar_mw: null` / `error_mw: null`
       for `PENDING`, computes `observed_solar_mw`, `error_mw`, `abs_error_mw`
       for `FINAL`, and computes `final_metrics.mae_mw` & `final_metrics.bias_mw`
       exclusively over `FINAL` captures.
   - Frontend (`src/frontend/src/App.test.tsx`):
     - Clicking the `Archiv & Genauigkeit` navigation button fetches
       `/api/v1/prospective-archive/summary`, renders the German summary cards
       (`Gesamt`, `PENDING`, `FINAL`, `MAE`, `Bias`) and capture table, and
       allows returning to the forecast view.
   Run the new tests first and record the fail-first output.
2. **Backend implementation (`src/backend/app/service.py` + `src/docker-compose.yml`):**
   - Add read-only `GET /api/v1/prospective-archive/summary` reading
     `SEF_PROSPECTIVE_ARCHIVE_DIR` (if configured and existing) from
     `<dir>/v1/captures/cap-*.json` safely without mutating any file and without
     exposing local host paths in the JSON response.
   - In `src/docker-compose.yml`, mount `/home/your-user/sef-prospective-archive:/app/prospective-archive:ro`
     and set `SEF_PROSPECTIVE_ARCHIVE_DIR: ${SEF_PROSPECTIVE_ARCHIVE_DIR:-/app/prospective-archive}`.
3. **Frontend & Docs (`src/frontend/src/App.tsx`, `docs/BENUTZERHANDBUCH.md`):**
   - Add `Archiv & Genauigkeit` navigation button alongside `Hilfe` and
     `API-Dokumentation` and render the German sub-page (`page === 'archive'`)
     with summary metrics, honest explanation that `PENDING` captures finalize
     after > 24h, capture table, and `Zurück zur Prognose` button.
   - Document the new sub-page and `GET /api/v1/prospective-archive/summary`
     briefly in `docs/BENUTZERHANDBUCH.md`.
4. **Register & validate:**
   - Claim `BKL-056` (`in-progress`, marker `BKL-057`), add `BEH-028` (marker
     `BEH-029`) with honest `Verified by` links to backend + frontend tests,
     add `CHG-087`, update `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend tests, full frontend tests, frontend production build,
     and 5 register-tooling tests (`pytest tools/`).
   - Update `workshop/WORKLOG.md`.

## Done criterion
- Fail-first -> PASS on all new backend & frontend tests;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-056` left `in-progress` for independent review.
