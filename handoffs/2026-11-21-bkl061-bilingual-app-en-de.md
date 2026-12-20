# Handoff: BKL-061 full bilingual EN/DE UI toggle

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner instructed on 2026-11-21 to
  make the **entire app** toggleable between English (default) and German
  (`EN` / `DE`), building on `BKL-060` (`76c8fd3`, CI `44959367482` SUCCESS).
- Do NOT modify `src/backend/` or `BKL-040..060` scripts/research/reviews or
  the two excluded untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-061` -> `BKL-062` in `BACKLOG.md` (leave `BKL-061`
  `in-progress` for independent review), `BEH-032` -> `BEH-033` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-092`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`,
  `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Write fail-first tests in `src/frontend/src/App.test.tsx` BEFORE editing `App.tsx`:**
   - Global `English` / `Deutsch` toggle is visible in the top navigation on the
     main forecast view (defaulting to `English`).
   - Switching to `Deutsch` translates the entire UI:
     - Top navigation (`Hilfe`, `Archiv & Genauigkeit`, `API-Doku`),
     - Main forecast view (`Nur-Empfehlungsfenster`, `Exaktes Intervall`,
       chart axis/series/marker labels such as `Biomasse MW`, `Laufwasser MW`,
       `Last (MW)`, `Residuallast (MW)`, `Jetzt`, `Schätzung ab`, retail
       components `Netto-Energie`),
     - `Archiv & Genauigkeit` sub-page (`Prospektives Archiv & Live-Genauigkeit`,
       `Zusammenfassung`, `Gesamt`, `Genauigkeit je Zielgröße (FINAL)`,
       `Erfassungen`, `Zurück zur Prognose`),
     - `Hilfe` sub-page (`Hilfe zur Wochenprognose`).
   - Switching back to `English` restores English across all views.
   Run `npm test -- --run` in `src/frontend` and record fail-first output.
2. **Implement cleanly in `src/frontend/src/App.tsx`:**
   - Replace page-local `helpLang` with a global `lang: 'en' | 'de'` state
     (default `'en'`) and a persistent `English` / `Deutsch` toggle (`aria-pressed`)
     in the top navigation across all views (`forecast`, `help`, `archive`).
   - Translate all UI strings cleanly for both `'en'` and `'de'`, preserving
     all chart/series/axis/accessibility (`aria-label`) semantics and `BEH-*`
     contracts.
3. **Register & validate:**
   - Claim `BKL-061` (`in-progress`, marker `BKL-062`), add `BEH-032` (marker
     `BEH-033`) with honest `Verified by` links, add `CHG-092`, update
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
- `BKL-061` left `in-progress` for independent review.
