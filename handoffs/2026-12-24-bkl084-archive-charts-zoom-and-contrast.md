# Handoff: BKL-084 improve archive comparison chart readability, zoom, contrast, and gap handling

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-24 implementing the archive comparison chart readability upgrade and deploying to Pi & Scaleway.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- CRITICAL: NEVER run `cat WORKLOG.md` or read the full `WORKLOG.md` (14,000+ lines). Use `read_file` with `start_line`/`end_line` on the last ~40 lines only.
- Do NOT modify `src/backend/`, `scripts/`, `tools/`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-084` -> `BKL-085` in `BACKLOG.md` (add `BKL-084` as `in-progress`), `BEH-047` -> `BEH-048` in `BEHAVIOUR.md`; next CHG: `CHG-116`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/frontend/src/App.tsx` (archive chart `chartOpt` around lines 250–300) and `src/frontend/src/App.test.tsx`.**
2. **Write fail-first test(s) in `src/frontend/src/App.test.tsx` BEFORE editing `App.tsx`:**
   - Verify archive comparison charts include `dataZoom` (`inside` and `slider`).
   - Verify `Predicted` uses distinct contrast styling (`#ea580c`, `type: 'dashed'`, `showSymbol: true`) and `Observed` uses `#0f172a` (`type: 'solid'`, `showSymbol: true`, `width: 2.2`).
   - Verify gaps larger than 6 hours insert a `null` break so no misleading bridge line connects across multi-day outages (e.g., `2026-11-28` -> `2026-12-02`).
   Run `npm test -- --run --no-file-parallelism` in `src/frontend` and record fail-first output.
3. **Implement cleanly in `src/frontend/src/App.tsx`:**
   - Helper to break series across gaps `> 6 * 3600 * 1000` ms by inserting `[midpointIso, null]`.
   - Contrast colors & symbols across all 8 archive charts:
     - `Predicted` / `Prognose`: `lineStyle: { color: '#ea580c', type: 'dashed', width: 2 }`, `itemStyle: { color: '#ea580c' }`, `showSymbol: true`, `symbol: 'circle'`, `symbolSize: 3`.
     - `Observed` / `Ist-Wert`: `lineStyle: { color: '#0f172a', type: 'solid', width: 2.2 }`, `itemStyle: { color: '#0f172a' }`, `showSymbol: true`, `symbol: 'circle'`, `symbolSize: 4`.
   - Add `dataZoom: [{ type: 'inside' }, { type: 'slider', bottom: 8 }]` and increase chart height to `290` with `grid: { left: 60, right: 24, top: 38, bottom: 68 }`.
   - When the series spans more than 14 days, default `dataZoom` `startValue` to `lastTs - 14d` (or leave full range if `<= 14 days`) so recent daily cycles are sharp on open and users can drag left for full history.
   - Add a clear tooltip formatter showing timestamp, Predicted, Observed, and Error (`Predicted - Observed`) when both are finite numbers.
4. **Register & validate:**
   - Claim `BKL-084` (`in-progress`, marker `BKL-085`), add `BEH-047` (marker `BEH-048`), add `CHG-116`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run `npm test -- --run --no-file-parallelism` + `npm run build` in `src/frontend` and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-24` (using targeted `read_file` near EOF only).

## Done criterion
- Fail-first -> PASS on `src/frontend/src/App.test.tsx`;
- Full frontend tests + production build and `9/9` tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-084` left `in-progress` for independent review.
