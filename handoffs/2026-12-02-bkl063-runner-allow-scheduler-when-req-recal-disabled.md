# Handoff: BKL-063 allow prospective capture when request_recalibration_enabled is False

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-02 updating
  `scripts/run_prospective_capture.py::check_preflight_no_fit` so the 3-hour
  prospective collector can run on the Pi even while the `01:00` daily
  `CalibrationScheduler` (`scheduler.enabled=True`) is active, as long as
  `recalibration.request_recalibration_enabled is False` (guaranteeing that
  `/health` and `/api/v1/forecast` requests never trigger fitting).
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `scripts/prospective_feed_in_archive.py`, `BKL-040..062` research/reviews, or
  the two excluded untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-063` -> `BKL-064` in `BACKLOG.md` (leave `BKL-063`
  `in-progress` for independent review); `BEH-034` remains unchanged; next CHG:
  `CHG-094`.
- **Artifact impact (expected):** `scripts/run_prospective_capture.py`,
  `scripts/test_prospective_capture_runner.py`, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Write fail-first test update in `scripts/test_prospective_capture_runner.py`
   BEFORE editing `scripts/run_prospective_capture.py`:**
   - Update `test_preflight_guard_refuses_when_recalibration_or_scheduler_enabled`
     (or add a dedicated test):
     - `request_recalibration_enabled=True` (or missing) MUST still raise
       `NoFitGuardError`.
     - `request_recalibration_enabled=False` with `scheduler.enabled=True` MUST
       succeed (`check_preflight_no_fit` passes).
   Run `python -m pytest scripts/test_prospective_capture_runner.py -v` and
   record the fail-first output.
2. **Implement in `scripts/run_prospective_capture.py`:**
   - Update `check_preflight_no_fit` so it requires
     `recal.get("request_recalibration_enabled") is False`, while allowing
     `scheduler.enabled` to be `True` or `False` (still requiring `recalibration`
     dict to be present).
3. **Register & validate:**
   - Claim `BKL-063` (`in-progress`, marker `BKL-064`), add `CHG-094`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run `python -m pytest scripts/test_prospective_capture_runner.py scripts/test_prospective_feed_in_archive.py tools/ -v`.
   - Update `workshop/WORKLOG.md` (`2026-12-02`).

## Done criterion
- Fail-first -> PASS on `scripts/test_prospective_capture_runner.py` + all 21
  archive tests + 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-063` left `in-progress` for independent review.
