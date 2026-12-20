# Handoff: BKL-064 enable hourly forecast refresh when scheduler is enabled and request_recalibration_enabled is False

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-02 fixing
  the live Pi freeze where `issued_at` stayed at `2026-12-02T00:00:00Z` all
  day after `SEF_CALIBRATION_SCHEDULE_ENABLED=true` was enabled.
- Root cause (`src/backend/app/service.py:82-99`): `create_app()` and
  `current_bundle()` skip `app.state.runtime.get()` whenever
  `app.state.scheduler.enabled` is `True`. That legacy `BKL-036` guard was
  written before `BKL-053` (`SEF_REQUEST_RECALIBRATION_ENABLED=false`) existed.
  When `scheduler.enabled=True` AND `request_recalibration_enabled=False`,
  requests cannot trigger fitting (`recalibration.run()`), so skipping `get()`
  freezes the forecast at `00:00Z` for 24 hours, missing the 13:15 Day-Ahead
  `source_copy` prices and breaking the 3h prospective collector.
- Do NOT modify `BKL-040..063` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-064` -> `BKL-065` in `BACKLOG.md` (leave `BKL-064`
  `in-progress` for independent review), `BEH-034` -> `BEH-035` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-095`.
- **Artifact impact (expected):** `src/backend/app/service.py`,
  `src/backend/tests/test_recalibration_scheduler.py`, `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Write fail-first test in `src/backend/tests/test_recalibration_scheduler.py`
   BEFORE editing `src/backend/app/service.py`:**
   - Preserve `test_beh024_enabled_requests_do_not_refresh_or_activate_and_expose_health`
     unchanged (`request_recalibration_enabled=True` default -> `Market.calls == 0`).
   - Add `test_beh034_scheduler_enabled_with_request_recalibration_disabled_refreshes_hourly_without_fitting`:
     - Configure `SEF_DATA_MODE=live`, `SEF_CALIBRATION_SCHEDULE_ENABLED=true`,
       and `request_recalibration_enabled=False` on the runtime.
     - Verify `GET /api/v1/forecast` refreshes weather/market on startup and
       again after `> 3600s` (updating `issued_at` and including `source_copy`
       day-ahead prices) while invoking **zero** recalibration/guard calls.
   Run `python -m pytest tests/test_recalibration_scheduler.py -v` and record
   the fail-first failure output.
2. **Implement in `src/backend/app/service.py`:**
   - In `create_app()` startup and `current_bundle()`, allow `app.state.runtime.get()`
     when `app.state.scheduler is None or not app.state.scheduler.enabled or not getattr(app.state.runtime, "request_recalibration_enabled", True)`.
3. **Register & validate:**
   - Claim `BKL-064` (`in-progress`, marker `BKL-065`), add `BEH-034` (marker
     `BEH-035`) with honest `Verified by` link, add `CHG-095`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend (`src/backend`), full frontend + build (`src/frontend`),
     and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-12-02`).

## Done criterion
- Fail-first -> PASS on `test_recalibration_scheduler.py`;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-064` left `in-progress` for independent review.
