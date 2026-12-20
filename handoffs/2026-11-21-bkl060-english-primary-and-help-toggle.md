# Handoff: BKL-060 English primary UI language & EN/DE toggleable Help

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner instructed on 2026-11-21 to
  eliminate the German/English UI language mix:
  1. **English as the primary language** across the entire UI (navigation
     buttons, loading/error states, forecast view, `Archive & Accuracy`
     sub-page, table headers, disclaimers, and labels).
  2. **Help sub-page (`page === 'help'`) toggleable between English (default)
     and German (`EN` / `DE`)**, preserving the complete accurate German help
     content while providing an equally accurate English translation as the
     default view.
- Do NOT modify `src/backend/` or `BKL-040..059` scripts/research/reviews or
  the two excluded untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-060` -> `BKL-061` in `BACKLOG.md` (leave `BKL-060`
  `in-progress` for independent review), `BEH-031` -> `BEH-032` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-091`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/frontend/src/App.tsx` and `src/frontend/src/App.test.tsx`:**
   - Identify every German string in main navigation, loading/error states,
     main forecast view, and `page === 'archive'` (`Archiv & Genauigkeit` ->
     `Archive & Accuracy`, `Hilfe` -> `Help`, `API-Doku` -> `API Docs`,
     `Zurück zur Prognose` -> `Back to forecast`, `Prognose wird geladen…` ->
     `Loading forecast…`, etc.).
   - Keep `BEH-001..004`, `BEH-009`, `BEH-010`, `BEH-016..019`, `BEH-028`,
     `BEH-030` semantics intact; update existing `App.test.tsx` tests where
     German button labels changed (and toggle Help to `DE` when asserting the
     German help paragraphs for `BEH-009`).
2. **Write fail-first tests in `src/frontend/src/App.test.tsx` BEFORE editing `App.tsx`:**
   - Main UI & `Archive & Accuracy` sub-page render consistently in English
     (`Help`, `API Docs`, `Archive & Accuracy`, `Back to forecast`, `Loading forecast…`,
     `Total`, `Accuracy by target (FINAL)`, etc.) without German UI mix.
   - `Help` sub-page defaults to English (`Forecast Help`) and has an `EN` / `DE`
     language toggle that switches cleanly to German (`Hilfe zur Wochenprognose`)
     and back to English.
   Run `npm test -- --run` in `src/frontend` and record fail-first output.
3. **Implement cleanly in `src/frontend/src/App.tsx`:**
   - Standardize all primary UI text to English.
   - Add `helpLang` state (`'en' | 'de'`, default `'en'`) with an accessible
     toggle (`English` / `Deutsch`) in `page === 'help'`, rendering accurate
     English help by default and the preserved German help when toggled to `DE`.
4. **Register & validate:**
   - Claim `BKL-060` (`in-progress`, marker `BKL-061`), add `BEH-031` (marker
     `BEH-032`) with honest `Verified by` links, add `CHG-091`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full frontend tests + build (`npm test -- --run`, `npm run build`),
     full backend tests (`src/backend`), and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-11-21`).

## Done criterion
- Fail-first -> PASS on `src/frontend/src/App.test.tsx`;
- Full frontend (all tests PASS + production build PASS), full backend PASS,
  5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-060` left `in-progress` for independent review.
