# Handoff: BKL-052 Option B1 (6-region archive lineage) + B2 no-fit analysis

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Schritt 1: Option B1**
  (extend the prospective archive collector to support the productive 6-region
  Open-Meteo weather bundle without modifying the productive adapter) **plus**
  a detailed code-based analysis of **Option B2** (what is needed for a
  guaranteed no-fit capture path, effort, pros/cons) before proceeding to
  Schritt 2 (`BKL-042` Pi activation).
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..051` research/reviews, or the two excluded untracked HTML files
  (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi.
- Next-free markers: `BKL-052` -> `BKL-053` in `BACKLOG.md` (increment in the
  same edit that claims `BKL-052`; leave `BKL-052` `in-progress` for
  independent review); `BEH-027` remains unchanged; next CHG: `CHG-082`.
- **Artifact impact (expected):** `scripts/prospective_feed_in_archive.py`,
  `scripts/test_prospective_feed_in_archive.py`,
  `research/2026-11-15-bkl052-archive-lineage-and-nofit-analysis.md`,
  `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect existing collector & product contracts:**
   - Read `scripts/prospective_feed_in_archive.py`,
     `scripts/test_prospective_feed_in_archive.py`, and
     `reviews/2026-11-13-bkl042-review.md` (C1 & C2 blocker details).
   - Read `src/backend/app/adapters.py`, `calibration.py` (`REGION_COORDINATES`),
     `runtime.py`, `service.py`, and `persistence.py` (read-only) to map exact
     6-region weather parameters and C2 no-fit mechanics.
2. **Option B1 — Fail-first tests & 6-region collector schema (`v2`):**
   - Write fail-first tests in `scripts/test_prospective_feed_in_archive.py`
     BEFORE editing `scripts/prospective_feed_in_archive.py`, run them to record
     the fail-first output, and keep **all 15 existing `v1` tests** passing.
   - Add support for `SCHEMA_VERSION_V2 = "prospective-feed-in-archive-v2"`
     (additive, preserving `v1` unchanged!) that accepts and cryptographically
     verifies a **6-region Open-Meteo `v1/forecast` bundle** matching the
     productive `REGION_COORDINATES` (`de_coast`, `de_inland_north`, `de_east`,
     `de_west`, `de_south`, `offshore`) with each region's `endpoint`
     (`api.open-meteo.com/v1/forecast`), coordinates (`latitude`/`longitude`),
     `issued_at` / `collected_at`, per-region raw payload SHA256, and weighted
     / per-region `shortwave_radiation` + `cloud_cover` extraction for the
     target interval — while still rejecting incomplete regions, mismatched
     coordinates, missing timestamps, or tampered raw payloads/anchors.
   - Keep `prospective_feed_in_archive.py` standard-library-only (no network
     calls, no product imports) and preserve all POSIX/Windows path-confinement
     and immutable create-only ledger/chain invariants.
3. **Option B2 — Detailed No-Fit Capture Analysis (`research/2026-11-15-bkl052-archive-lineage-and-nofit-analysis.md`):**
   - Analyze `src/backend/app/service.py` (`/health`, `/api/v1/forecast`),
     `runtime.py` (`LiveForecastRuntime.get()`, `recalibration.run()`,
     `scheduler`), and `persistence.py` to answer concretely:
     - **What exact code/config changes are required for B2** (compare at least
       2 concrete sub-options: e.g., (a) a dedicated read-only endpoint/flag
       such as `GET /api/v1/forecast?readonly=true` or `GET /api/v1/archive-snapshot`
       using `runtime.get_cached_only()` / read-only SQLite vs. (b) external
       read-only SQLite snapshot without touching `service.py` vs. (c)
       decoupling `recalibration.run()` from `/health` & `/api/v1/forecast`
       when `SEF_CALIBRATION_SCHEDULE_ENABLED=false`);
     - **Estimated effort** (files touched, BEH/TC/help impact, test & review
       scope);
     - **Pros & cons / risks** of each sub-option (e.g., stale cache vs.
       freshness, operational safety, C2 proof strength).
   - Also document how Option B1 resolves C1 and why `BKL-040` / `BKL-042`
     remain `blocked` until B2 (C2) + Schritt 2 (target POSIX test + Pi
     activation) are Owner-approved and executed.
4. **Register & validate:**
   - Claim `BKL-052` (`in-progress`, `Next free BKL id` -> `BKL-053` in the
     same edit), add `CHG-082` in `CHANGELOG.md`, update `STATE.md`, run
     `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour`
     = 0 and `query_graph.py orphans` = only `CHG-004`.
   - Run `python -m pytest scripts/test_prospective_feed_in_archive.py -v`,
     `python -m pytest scripts/test_offline_realized_feed_in.py -v` (if
     present/applicable), and `python -m pytest tools/ -v`.
   - Update `workshop/WORKLOG.md` (daily section `2026-11-15` + snapshot).

## Done criterion
- Fail-first -> PASS on `scripts/test_prospective_feed_in_archive.py` (all 15
  existing `v1` tests + new `v2` 6-region tests PASS);
- `research/2026-11-15-bkl052-archive-lineage-and-nofit-analysis.md` complete
  with concrete B2 options, effort, pros/cons, and C1/C2 status;
- 5 tooling tests PASS, `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-052` left `in-progress` for independent review.
