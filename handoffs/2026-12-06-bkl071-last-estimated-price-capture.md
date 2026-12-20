# Handoff: BKL-071 last-estimated exchange price capture before Energy-Charts takeover

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-06 implementing Unit 3 (Schritt B: capture and visualize the last `estimated` `exchange_ct_kwh` forecast before Energy-Charts `source_copy` takeover).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards; one editor per file, reviewer != author).
- Do NOT modify `scripts/prospective_feed_in_archive.py` (`v1`/`v2` manifest hashes), `BKL-040..070` research/reviews, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-071` -> `BKL-072` in `BACKLOG.md` (add `BKL-071` as `in-progress` for independent review), `BEH-039` -> `BEH-040` in `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-102`.
- **Artifact impact (expected):** `scripts/run_prospective_capture.py`, `scripts/test_prospective_capture_runner.py`, `src/backend/app/service.py`, `src/backend/tests/test_api.py`, `src/frontend/src/types.ts`, `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `scripts/run_prospective_capture.py`, `scripts/test_prospective_capture_runner.py`, `src/backend/app/service.py`, and `src/frontend/src/App.tsx`:**
   - Preserve all existing `v1`/`v2` manifest, anchor-ledger, multi-target sidecar, `BEH-028`, `BEH-030`, `BEH-031`, `BEH-032`, `BEH-037`, and `BEH-038` contracts.
2. **Write fail-first tests BEFORE editing implementation:**
   - In `scripts/test_prospective_capture_runner.py`: test that `run_once` writes/updates `v1/last_estimated_prices.json` for forecast `exchange_ct_kwh` points with `origin == "estimated"`, overwrites with newer `estimated` forecasts on subsequent runs, **freezes** the last `estimated` value once a later run marks that timestamp `origin == "source_copy"`, and finalizes `observed_ct_kwh` (`finality_status = "FINAL"`) once `>= 24h` past the interval (using Energy-Charts `/price?bzn=DE-LU`, respecting `--max-revisions` and polite rate-limiting), without altering any `v1`/`v2` capture manifest.
   - In `src/backend/tests/test_api.py`: test that `GET /api/v1/prospective-archive/summary` uses `v1/last_estimated_prices.json` for `target_series["exchange_ct_kwh"]` and `target_metrics["exchange_ct_kwh"]` when present (and sets `exchange_price_mode: "last_estimated"`), while falling back cleanly to `sidecar_fallback` when absent.
   - In `src/frontend/src/App.test.tsx`: test that when `exchange_price_mode === "last_estimated"`, the archive page displays the EN/DE note explaining that the exchange-price series reflects the last estimated model forecast before Energy-Charts day-ahead takeover.
   Run runner, backend, and frontend tests to confirm fail-first.
3. **Implement cleanly:**
   - `scripts/run_prospective_capture.py`:
     - Add atomic read/write helpers for `<archive>/v1/last_estimated_prices.json` (schema `"prospective-last-estimated-prices-v1"`, map of ISO UTC `ts` -> `{"ts", "issue_time", "predicted_ct_kwh", "origin": "estimated", "observed_ct_kwh": None | float, "finality_status": "PENDING" | "FINAL"}`).
     - On `PENDING` capture: update entries for every `exchange_ct_kwh` point with `origin == "estimated"` (never overwrite if `finality_status == "FINAL"` or if the incoming point is `source_copy`).
     - On `FINAL` revision pass (bounded by `max_revisions`): for `PENDING` entries `>= 24h` past `ts + 15min`, fetch Energy-Charts `/price?bzn=DE-LU` (batching by date/hour window where possible to minimize requests) and populate `observed_ct_kwh` + `finality_status = "FINAL"`.
   - `src/backend/app/service.py` (`_read_prospective_archive_summary`):
     - If `v1/last_estimated_prices.json` exists and has valid entries, populate `target_series["exchange_ct_kwh"]` and `target_metrics["exchange_ct_kwh"]` from it and set `exchange_price_mode = "last_estimated"`; otherwise keep existing sidecar behavior and set `exchange_price_mode = "sidecar_fallback"`.
   - `src/frontend/src/types.ts` & `src/frontend/src/App.tsx`:
     - Add optional `exchange_price_mode?: 'last_estimated' | 'sidecar_fallback'` to `ProspectiveArchiveSummary` and render the EN/DE note on the exchange-price chart when `exchange_price_mode === 'last_estimated'`.
4. **Register & validate:**
   - Claim `BKL-071` (`in-progress`, increment marker to `BKL-072` in `BACKLOG.md`), add `BEH-039` (increment marker to `BEH-040` in `BEHAVIOUR.md`) with honest `Verified by` links, add `CHG-102` in `CHANGELOG.md`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run `python -m unittest discover -s scripts -p "test_prospective_*.py" -v`, full backend (`python -m pytest`), full frontend (`npm test -- --run` + `npm run build`), and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-06`.

## Done criterion
- Fail-first -> PASS across runner, backend, and frontend tests;
- All runner, archive, backend, frontend + build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-071` left `in-progress` for independent review.
