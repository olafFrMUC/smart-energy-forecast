# Handoff: BKL-079 remove internal repo-copy parenthetical and replace your-city with Munich/München

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested on 2026-12-19:
  1. Remove the internal parenthetical note `"(eine bereinigte Kopie ohne historische oder personenbezogene Daten wird dort später veröffentlicht)"` and its English equivalent `"(a clean copy without historical or personal data will be published there later)"` from the top demo banner, EN/DE Help (`src/frontend/src/App.tsx`), EN/DE `src/frontend/public/api-docs.html`, and corresponding test assertions (`src/frontend/src/App.test.tsx`). **Keep** the clickable link `https://github.com/olafFrMUC/smart-energy-forecast`.
  2. Replace all occurrences of postal code `your-city` in `src/` (`src/backend/app/domain.py`, `src/backend/tests/test_forecast_learning.py`, `src/frontend/src/App.tsx`) with `Munich` (EN) / `München` (DE).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `scripts/`, `src/backend/app/calibration.py`, `src/backend/app/co2.py`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-079` -> `BKL-080` in `BACKLOG.md` (add `BKL-079` as `in-progress`), `BEH-045` unchanged (update `BEH-041` wording if it mentions the parenthetical); next CHG: `CHG-111`.
- **Artifact impact (expected):** `src/backend/app/domain.py`, `src/backend/tests/test_forecast_learning.py`, `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `src/frontend/public/api-docs.html`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. Remove the EN/DE clean-copy parenthetical note everywhere in `src/frontend/src/App.tsx`, `src/frontend/public/api-docs.html`, and `src/frontend/src/App.test.tsx` (asserting the URL `https://github.com/olafFrMUC/smart-energy-forecast` stays present AND the parenthetical is absent).
2. Replace `Munich your-city` with `Munich` (EN) / `München` (DE) in `src/backend/app/domain.py`, `src/backend/tests/test_forecast_learning.py`, and `src/frontend/src/App.tsx` (verify zero matches for `your-city` remain in `src/`).
3. Register `BKL-079` (`in-progress`, marker `BKL-080`), update `BEH-041` / `BEH-016` wording only if referencing `your-city` or the parenthetical, add `CHG-111`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
4. Run `python -m pytest tests/test_forecast_learning.py -v` (in `src/backend`), `npm test -- --run --no-file-parallelism` + `npm run build` (in `src/frontend`), and `python -m pytest tools/`.
5. Update `workshop/WORKLOG.md` (`## 2026-12-19`).

## Done criterion
- Zero `your-city` and zero internal clean-copy parentheticals in `src/`;
- Both GitHub URLs preserved in banner, EN/DE Help, and EN/DE `api-docs.html`;
- Focused backend, full frontend + production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-079` left `in-progress` for independent review.
