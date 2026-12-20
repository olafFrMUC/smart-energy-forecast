# Handoff: BKL-060 English primary UI & EN/DE toggleable Help page

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested on 2026-11-21 removing
  the current German/English language mix:
  1. **English as the primary UI language** across the main forecast view,
     navigation (`Help`, `API Docs`, `Archive & Accuracy`), loading/error states,
     and the `Archive & Accuracy` sub-page.
  2. **Toggleable Help page (`English` / `Deutsch`)**, defaulting to English,
     so the user can switch the entire Help page between English and German.
- Do NOT modify `src/backend/`, `scripts/`, `BKL-040..059` research/reviews, or
  the two excluded untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-060` -> `BKL-061` in `BACKLOG.md` (leave `BKL-060`
  `in-progress` for independent review), `BEH-031` -> `BEH-032` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-091`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `docs/BENUTZERHANDBUCH.md`, `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/frontend/src/App.tsx` and `src/frontend/src/App.test.tsx`**
   (and `index.html` if title/lang needs alignment) to list every German string
   currently in the primary UI, navigation, `Archive & Accuracy` sub-page, and
   `Help` sub-page.
2. **Write fail-first tests in `src/frontend/src/App.test.tsx` BEFORE editing `App.tsx`:**
   - Primary forecast view & navigation use English consistently (`Help`,
     `API Docs`, `Archive & Accuracy`, `Loading forecast…`, `Back to forecast`).
   - `Archive & Accuracy` sub-page renders in English (`Total`, `PENDING`,
     `FINAL`, `Accuracy by target (FINAL)`, English CO2 proxy disclaimer,
     English table headers) and returns to the forecast.
   - `Help` sub-page defaults to English (`Weekly Forecast Help`, `English` /
     `Deutsch` toggle buttons), and clicking `Deutsch` switches the full Help
     content to German (preserving all technical accuracy/formula/scheduler
     explanations in both languages), while clicking `English` switches back.
   Run `npm test -- --run` in `src/frontend` and record fail-first output.
3. **Implement cleanly in `src/frontend/src/App.tsx`:**
   - Convert all primary UI labels, buttons, loading/error messages, and the
     `Archive & Accuracy` sub-page (`page === 'archive'`) to consistent English.
   - Add `helpLang` state (`'en' | 'de'`, default `'en'`) on the Help page
     (`page === 'help'`) with accessible `English` / `Deutsch` toggle buttons
     (e.g. `aria-pressed`) and complete, technically equivalent English and
     German Help sections (including `allsky_shifted_v2` solar formula, 3-regime
     price model, CO2 tier mix, storage/trade scenarios, disabled scheduler, and
     limitations).
   - Update `docs/BENUTZERHANDBUCH.md` briefly to note English primary UI and
     the EN/DE Help toggle.
4. **Register & validate:**
   - Claim `BKL-060` (`in-progress`, marker `BKL-061`), add `BEH-031` (marker
     `BEH-032`) with honest `Verified by` test links in `App.test.tsx` (and
     keep `BEH-009`/`BEH-028`/`BEH-030` `Verified by` links valid!), add
     `CHG-091`, update `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run `npm test -- --run` and `npm run build` in `src/frontend`, backend
     tests (`python -m pytest -q` in `src/backend`), and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-11-21`).

## Done criterion
- Fail-first -> PASS on `src/frontend/src/App.test.tsx`;
- Full frontend (`npm test -- --run` + `npm run build`), full backend, and
  5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-060` left `in-progress` for independent review.
