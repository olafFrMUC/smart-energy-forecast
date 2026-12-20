# Handoff: BKL-055 automated prospective capture runner for Pi timer

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-11-15 setting up
  regular/automatic prospective capture on the Pi (for `BKL-040` data
  collection) after `BKL-042` (`CHG-085`, `4921816`, CI `43741166659` SUCCESS)
  verified the first live `PENDING` capture (`cap-a763258d97105152cad75db8`).
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..054` research/reviews, or the two excluded untracked HTML files
  (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit (the Coordinator
  will handle commit/push + Pi timer setup after independent review PASS).
- Next-free markers: `BKL-055` -> `BKL-056` in `BACKLOG.md` (leave `BKL-055`
  `in-progress` for independent review); `BEH-028` remains unchanged; next CHG:
  `CHG-086`.
- **Artifact impact (expected):** `scripts/run_prospective_capture.py`,
  `scripts/test_prospective_capture_runner.py`, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. Inspect `scripts/prospective_feed_in_archive.py` (especially `v2` capture,
   `previous_capture_id` revision chaining, `verify_capture`, and ledger
   anchors) to reuse its exact contract cleanly without duplicating validation
   logic.
2. Write fail-first tests in `scripts/test_prospective_capture_runner.py` BEFORE
   implementing `scripts/run_prospective_capture.py`:
   - **Pre-flight no-fit guard:** refuses to run if `/health` does not report
     `recalibration.request_recalibration_enabled is False` and
     `recalibration.scheduler.enabled is False` (unless overridden in unit tests
     via explicit mock);
   - **One-shot `PENDING` capture (`v2`):** builds valid `v2` metadata, adapted
     baseline, and `PENDING` Energy-Charts label, calls `prospective_feed_in_archive.py`
     capture + appends anchor to external ledger JSONL + verifies capture;
   - **Idempotency / duplicate safety:** if the current `issue_time` +
     `delivery_start` capture already exists in the archive/ledger, does not
     fail destructively or overwrite;
   - **Revision follow-up (`FINAL` after > 24h):** scans existing `PENDING`
     captures in the archive whose `delivery_start` is at least `24h` in the
     past and have no successor yet, fetches the finalized Energy-Charts
     `public_power` value, and writes an append-only `FINAL` revision
     (`previous_capture_id` pointing to the `PENDING` capture, `finality_status="FINAL"`,
     `published_at`/`final_at` derived conservatively as `delivery_end + 24h` or
     explicitly configured delay, **respecting Energy-Charts rate limits** with
     a polite bounded max revisions per run, e.g. `<= 2`, and delay/backoff);
   - **No network in unit tests:** all HTTP calls are injected/mocked in tests.
3. Implement `scripts/run_prospective_capture.py` (standard-library-only,
   executable via CLI with `--archive`, `--ledger`, `--health-url`,
   `--forecast-url`, `--max-revisions 2`, `--dry-run` / `--once`).
4. Register `BKL-055` (`in-progress`, marker `BKL-056`), `CHG-086`, update
   `STATE.md`, run `python tools/build_index.py`, verify
   `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
   == only `CHG-004`, run `python -m pytest scripts/test_prospective_capture_runner.py -v`
   + `scripts/test_prospective_feed_in_archive.py -v` + `pytest tools/`, and
   update `workshop/WORKLOG.md`.

## Done criterion
- Fail-first -> PASS on `scripts/test_prospective_capture_runner.py` + all 21
  `test_prospective_feed_in_archive.py` tests + 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-055` left `in-progress` for independent review.
