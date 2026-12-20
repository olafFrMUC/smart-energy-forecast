# Handoff: BKL-074 demo & AI-workshop disclaimer in app, help, and api-docs

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested on 2026-12-19:
  - Add a clear notice at the **very top of the app**, in the **Help** page, and in **`api-docs.html`** (in both **EN** and **DE**) stating that this is **only a demo** intended to demonstrate the capabilities of the AI workshop, and include a link to the published workshop: `https://github.com/olafFrMUC/olafs-ai-sw-workshop`.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards; one editor per file, reviewer != author).
- Do NOT modify `src/backend/`, `scripts/`, `src/docker-compose.yml`, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-074` -> `BKL-075` in `BACKLOG.md` (add `BKL-074` as `in-progress` for independent review), `BEH-041` -> `BEH-042` in `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-106`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `src/frontend/public/api-docs.html`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, and `src/frontend/public/api-docs.html`:**
   - Preserve all existing contracts (`BEH-018`, `BEH-031`, `BEH-032`, `BEH-037`, `BEH-038`, `BEH-039`, `BEH-040`).
2. **Write fail-first tests in `src/frontend/src/App.test.tsx` BEFORE editing `App.tsx` and `api-docs.html`:**
   - Verify the top demo banner (`data-testid="demo-workshop-banner"`) renders at the top of the app in both EN and DE (on `forecast`, `archive`, `help`, loading/error states where rendered) with a link pointing to `https://github.com/olafFrMUC/olafs-ai-sw-workshop`.
   - Verify both EN and DE Help sections contain the demo notice and the link to `https://github.com/olafFrMUC/olafs-ai-sw-workshop`.
   - Verify both EN and DE sections of `api-docs.html` contain the demo notice and the link to `https://github.com/olafFrMUC/olafs-ai-sw-workshop`.
   Run `npm test -- --run` in `src/frontend` and record the fail-first output.
3. **Implement cleanly:**
   - `src/frontend/src/App.tsx`:
     - Define a concise, clearly styled reusable `demoBanner` element (`<aside data-testid="demo-workshop-banner" ...>`) in EN & DE:
       - EN: *"Demo only: This application demonstrates the capabilities of the AI Workshop. Workshop repository: [github.com/olafFrMUC/olafs-ai-sw-workshop](https://github.com/olafFrMUC/olafs-ai-sw-workshop)"* (or clean `<a href="https://github.com/olafFrMUC/olafs-ai-sw-workshop" target="_blank" rel="noreferrer">`).
       - DE: *"Nur eine Demo: Diese Anwendung dient ausschließlich dazu, die Fähigkeiten des AI-Workshops zu demonstrieren. Veröffentlichter Workshop: [github.com/olafFrMUC/olafs-ai-sw-workshop](https://github.com/olafFrMUC/olafs-ai-sw-workshop)"*
     - Render `demoBanner` as the **very first element** inside `<main>` across all views (`forecast`, `help`, `archive`, loading/error states).
     - Also include a dedicated first sentence/section in both EN and DE Help (`Weekly Forecast Help` / `Hilfe zur Wochenprognose`) with the same demo statement and link.
   - `src/frontend/public/api-docs.html`:
     - Add the same demo notice and clickable link to `https://github.com/olafFrMUC/olafs-ai-sw-workshop` prominently at the top of both `<article data-lang="en">` and `<article data-lang="de">` (inside `<header>` or a prominent top warning box).
4. **Register & validate:**
   - Claim `BKL-074` (`in-progress`, increment marker to `BKL-075` in `BACKLOG.md`), add `BEH-041` (increment marker to `BEH-042` in `BEHAVIOUR.md`) with honest `Verified by` links, add `CHG-106` in `CHANGELOG.md`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full frontend (`npm test -- --run` + `npm run build` in `src/frontend`) and `python -m pytest tools/` in `apps/smart-energy-forecast`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-19` (current calendar date!).

## Done criterion
- Fail-first -> PASS on `src/frontend/src/App.test.tsx`;
- Full frontend tests + production build and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-074` left `in-progress` for independent review.
