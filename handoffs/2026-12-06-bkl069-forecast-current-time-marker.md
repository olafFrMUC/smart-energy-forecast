# Handoff: BKL-069 current-time marker and x-axis start in forecast charts

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-06 implementing Unit 1 (current-time marker in both forecast grids and x-axis start aligned to `times[0]`).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards; one editor per file, reviewer != author).
- Do NOT modify `BKL-040..068` scripts/research/reviews, `src/backend/`, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-069` -> `BKL-070` in `BACKLOG.md` (add `BKL-069` as `in-progress` for independent review), `BEH-037` -> `BEH-038` in `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-100`.
- **Artifact impact (expected):** `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/frontend/src/App.tsx` and `src/frontend/src/App.test.tsx`:**
   - Preserve all existing contracts: `BEH-010`, `BEH-017`, `BEH-019` (`issued_at` `"Now"` / `"Jetzt"` distinct from `firstEstimate` `"Estimated from"` / `"Schätzung ab"`), `BEH-031`, `BEH-032`, and all existing chart colors/axes/night shading.
2. **Write fail-first tests in `src/frontend/src/App.test.tsx` BEFORE editing `App.tsx`:**
   - Using deterministic fake system time (e.g. `vi.useFakeTimers()` + `vi.setSystemTime(...)` inside `try/finally` restoring real timers) within the fixture forecast window `[times[0], times[last]]`:
     - Verify both the upper price/CO₂ grid (`exchange_ct_kwh` `markLine`) and the lower generation/load grid (`load_mw` `markLine`) contain the current-time marker (`Current time` in EN, `Aktuelle Zeit` in DE) at the current UTC timestamp, alongside `issued_at` (`Now`/`Jetzt`) and `firstEstimate` (`Estimated from`/`Schätzung ab`);
     - Verify both `xAxis[0].min` and `xAxis[1].min` equal `times[0]` so `night_intervals` do not stretch the x-axis into the past before the first forecast point;
     - Verify that when system time is outside `[times[0], times[last]]`, no out-of-range current-time marker is added.
   Run `npm test` in `src/frontend` and record the fail-first output.
3. **Implement cleanly in `src/frontend/src/App.tsx`:**
   - Add `currentTime` label (`'Current time'` in EN, `'Aktuelle Zeit'` in DE) to translations.
   - Compute `nowIso = new Date().toISOString()` (inside `option` `useMemo` or derived when `forecast` is present) and include `{ xAxis: nowIso, label: { formatter: t.chart.currentTime }, lineStyle: { type: 'dashed' } }` in the time markers when `Date.parse(nowIso) >= Date.parse(times[0]) && Date.parse(nowIso) <= Date.parse(times[times.length - 1])`.
   - Apply `markLine: { data: timeMarkers }` to both `exchange_ct_kwh` (upper grid) and `load_mw` (lower grid).
   - Set `min: times[0]` on both `xAxis` entries (`gridIndex: 0` and `gridIndex: 1`).
   - Briefly document the current-time marker in EN & DE Help (`Windows, Prices and Load` / `Fenster, Preise und Last`).
4. **Register & validate:**
   - Claim `BKL-069` (`in-progress`, increment marker to `BKL-070` in `BACKLOG.md`), add `BEH-037` (increment marker to `BEH-038` in `BEHAVIOUR.md`) with honest `Verified by` test link(s) to `src/frontend/src/App.test.tsx`, add `CHG-100` in `CHANGELOG.md`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full frontend (`npm test` + `npm run build` in `src/frontend`) and `python -m pytest tools/` in `apps/smart-energy-forecast`.
   - Update `workshop/WORKLOG.md` under `2026-12-06` (and snapshot if appropriate).

## Done criterion
- Fail-first -> PASS on `src/frontend/src/App.test.tsx`;
- Full frontend tests + production build and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-069` left `in-progress` for independent review.
