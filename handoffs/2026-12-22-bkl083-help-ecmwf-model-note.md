# Handoff: BKL-083 document ecmwf_ifs025 Open-Meteo model in EN/DE Help

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-22 documenting the unified Open-Meteo `ecmwf_ifs025` model (`BKL-082` / `121476f`) in the EN/DE Help page.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/backend/`, `scripts/`, `tools/`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-083` -> `BKL-084` in `BACKLOG.md` (add `BKL-083` as `in-progress`), `BEH-047` unchanged in `BEHAVIOUR.md`; next CHG: `CHG-115`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. Update the **`Data Sources` / `Datenquellen`** section in both EN and DE Help in `src/frontend/src/App.tsx`:
   - Briefly state that Open-Meteo is queried with the unified 7-day model **`ecmwf_ifs025`** by default (configurable via `SEF_OPEN_METEO_MODEL`) to avoid the ~120h model-seam jump in Open-Meteo's default `best_match` feed.
2. Add/update test assertions in `src/frontend/src/App.test.tsx` checking that both EN and DE Help mention `ecmwf_ifs025` and `SEF_OPEN_METEO_MODEL`.
3. Register `BKL-083` (`in-progress`, marker `BKL-084`), add `CHG-115` (with `Affected artifacts: BKL-083, REQ-019, REQ-028, TC-013`), update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
4. Run `npm test -- --run --no-file-parallelism` + `npm run build` (in `src/frontend`) and `python -m pytest tools/`.
5. Update `workshop/WORKLOG.md` under `## 2026-12-22`.

## Done criterion
- EN & DE Help mention `ecmwf_ifs025` and `SEF_OPEN_METEO_MODEL`;
- Full frontend tests + production build and `9/9` tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-083` left `in-progress` for independent review.
