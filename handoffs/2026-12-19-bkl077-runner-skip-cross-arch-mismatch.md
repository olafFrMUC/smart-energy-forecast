# Handoff: BKL-077 skip cross-architecture manifest mismatch during finalization instead of stalling queue

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved fixing all 4 prioritized optimization items on 2026-12-19.
- Root cause evidenced on Scaleway (`your-cloud-host`, `x86_64`, 2026-12-19):
  - `cap-69e98df59d9289fded49659c` (`2026-12-10T22:00:00Z`, created on ARM64 Pi and copied to x86_64 Scaleway) fails `verify_capture()` with `manifest_reconstruction_mismatch:manifest_sha256,weather` due to a **1-ULP IEEE-754 float rounding difference** (`cloud_cover_pct`: `92.05000000000001` on ARM64 vs `92.05` on x86_64).
  - Because `_run_final_revisions()` sorts oldest-first and lets `ContractViolation` abort the entire run with exit code `2`, that single ARM64 capture blocks **every** subsequent `PENDING` capture on Scaleway (keeping `final_count` stuck at `159` since `2026-12-10`).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `scripts/prospective_feed_in_archive.py` (keep strict cryptographic verification intact!), `src/backend/`, `src/frontend/`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-077` -> `BKL-078` in `BACKLOG.md` (add `BKL-077` as `in-progress`), `BEH-044` -> `BEH-045` in `BEHAVIOUR.md`; next CHG: `CHG-109`.
- **Artifact impact (expected):** `scripts/run_prospective_capture.py`, `scripts/test_prospective_capture_runner.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `scripts/run_prospective_capture.py` (`_run_final_revisions`) and `scripts/test_prospective_capture_runner.py`:**
   - Preserve all `v1`/`v2` manifest, anchor-ledger, multi-target sidecar, and `last_estimated_prices.json` contracts.
2. **Write fail-first test in `scripts/test_prospective_capture_runner.py` BEFORE editing `run_prospective_capture.py`:**
   - Test that when the oldest eligible `PENDING` capture raises `archive.ContractViolation("manifest_reconstruction_mismatch:manifest_sha256,weather")` during `_create_capture` or `verify_capture`, `_run_final_revisions` records `{"status": "SKIPPED_VERIFY_ERROR", "previous_capture_id": ..., "delivery_start": ..., "error": ...}` and **continues** to finalize the next valid `PENDING` capture in the same run (with `run_once` returning `status: "OK"`).
   - Verify that when `max_revisions` is reached only by valid/attempted captures (or skip doesn't loop forever), the runner finishes cleanly without exit code `2`.
   Run `python -m unittest discover -s scripts -p "test_prospective_*.py" -v` and record fail-first output.
3. **Implement cleanly in `scripts/run_prospective_capture.py`:**
   - Inside the `for pending in selected:` loop in `_run_final_revisions`, wrap `archive._create_capture(...)` + `archive.verify_capture(...)` (actually guard **before** `append_ledger` so a failed capture is never anchored as bad!) in `except archive.ContractViolation as error:` when `str(error).startswith("manifest_reconstruction_mismatch:")`: record `SKIPPED_VERIFY_ERROR` and `continue` to the next eligible pending capture.
   - Note: Since `eligible` is sorted oldest-first, also pre-filter or iterate through `eligible` until `finalized_count >= max_revisions` (or bound total attempts safely) so a few permanently skipped cross-arch captures never permanently starve newer valid `PENDING` captures! Keep `max_revisions` bounding actual HTTP requests to Energy-Charts (so if a capture fails verification *after* fetching Energy-Charts, it counts toward the HTTP budget for this run, and we avoid re-fetching Energy-Charts on the same unfinalizable capture if we persist/check or pre-check `pending` manifest integrity *before* fetching Energy-Charts!).
   - **Even cleaner:** before fetching Energy-Charts for `pending`, call `archive.verify_capture(pending_path, archive_root=archive_root, expected_manifest_hash=pending["manifest_sha256"], predecessor_anchors=anchors)` inside `try ... except archive.ContractViolation as error:`! If the **existing** `pending` capture fails verification (`manifest_reconstruction_mismatch:...`), skip it **before** making any HTTP call to Energy-Charts, record `SKIPPED_VERIFY_ERROR`, and move on to the next eligible capture!
4. **Register & validate:**
   - Claim `BKL-077` (`in-progress`, marker `BKL-078`), add `BEH-044` (marker `BEH-045`), add `CHG-109`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run `python -m unittest discover -s scripts -p "test_prospective_*.py" -v` and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`## 2026-12-19`).

## Done criterion
- Fail-first -> PASS on `scripts/test_prospective_capture_runner.py`;
- All 30+ runner/archive tests and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-077` left `in-progress` for independent review.
