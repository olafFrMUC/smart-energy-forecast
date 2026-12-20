# Handoff: BKL-025 solar magnitude and forecast-chart corrections

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner reported on 2026-11-07:
  solar around 700 MW at midday versus about 13.9 GW elsewhere, `Schätzung ab`
  apparently at the beginning/in the past, and requested light-blue wind plus
  dark-blue Laufwasser. These are SEF items, not GKG.
- Preserve existing uncommitted BKL-023 diagnostics and completed BKL-024 CI;
  do not modify `.github/**`, provider logging or their reviews. Register this
  unit independently with the next approved CHG after CHG-047.
- M-006: evidence-based minimal correction, no hard accuracy target or heavy
  gate. Pi product is `0e9bb36`; local working tree contains earlier units.

## Task
1. **Solar diagnosis first.** Compare live `solar_mw`, weather/radiation inputs,
   active calibration/version and same-timestamp actual solar from the existing
   Energy-Charts data/raw observations. Determine unit/scale/region-weighting/
   calibration/root cause. Use at most three bounded current-data/live queries;
   existing persisted history is preferred. No Electricity Maps token/call,
   bulk backfill or arbitrary factor to match the Owner's screenshot.
2. Fix the demonstrated solar root cause minimally with regression coverage for
   realistic national MW magnitude and unchanged wind/other carriers. Preserve
   guarded activation; do not force a worse candidate or claim forecast accuracy.
   If an external/data gap prevents a fix, report the bounded finding rather than
   fabricating a correction.
3. **Time-marker diagnosis and correction.** Inspect live `issued_at`, current
   UTC, origin transitions and the rendered markLine. `Schätzung ab` must mark
   the actual first `estimated` price, not a stale/wrong historical timestamp.
   Keep genuine future day-ahead `source_copy` values truthful. If that creates
   ambiguity with the present, add a distinct `Jetzt` marker at `issued_at` and
   explain the difference; do not relabel source data as estimated merely to
   move the line. Add timestamp/origin regression coverage.
4. Set Wind to light blue (suggested `#7dd3fc`) and Laufwasser to dark blue
   (suggested `#1d4ed8`) in line/area/legend via the existing color mapping.
   Preserve series order, stacking, load and other colors; test exact values.
5. Update affected German help/guide and BEH/tests honestly. No unrelated UI,
   API shape, CI, deployment or auth changes.

Register BKL-025 from the current marker and increment to BKL-026 in the same
edit. Add BEH-019 for the corrected estimate/current marker semantics and blue
carrier colors (or update existing rows if more appropriate); if added,
increment to BEH-020 in the same edit. Close BKL-025 only when solar has a root-
cause fix or bounded finding and both chart corrections are tested; record CHG.

Done criterion: live/root-cause evidence without secrets; full backend/frontend/
build PASS after code changes; graph 0 uncovered BEH/only known CHG-004;
independent review PASS. No deployment/commit/push without Owner go.

**Artifact impact:** updates solar calibration/forecast and tests if evidenced;
frontend marker/colors/tests/help; BEH-014/015 as applicable and new BEH-019;
BKL/CHG/STATE. No CI or provider-logging changes.

Abort condition: <=3 targeted live/data diagnostics, then STOP live calls and
report the gap. <=3 attempts per local test/build failure. No forced model
activation, screenshot-fitting, provider bulk calls or unbounded retries.

## Estimate
- Duration: S/small M (<2 h), solar evidence is the uncertainty.
- Token cost: ~EUR 2-5 including independent review (estimate).
- Server cost: existing Pi only, ~EUR 0 incremental.
- Model class: standard Researcher/Author; independent standard/strong review.

## Roles and write-scope
- Researcher/Author/Registrar first; independent Reviewer second.
- Write only evidenced `src/backend/app/**` and `src/backend/tests/**`,
  `src/frontend/src/**`, `docs/BENUTZERHANDBUCH.md`, `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`,
  `TRACEABILITY.md`, `graph.json`, this handoff,
  `reviews/2026-11-07-bkl025-review.md` (Reviewer only), WORKLOG at close.
- Do not edit `.github/**`, BKL-023 runtime/logging/tests, CI review or deploy.

## Closing
- Report solar and marker root causes/evidence, exact changes/tests/graph,
  actual vs estimate, remaining model limitations and commit draft.

## Author/Registrar completion (2026-11-07)

- Bounded diagnosis used exactly three live/persisted-data queries, then stopped:
  1. Pi forecast was `stale_last_good`, issued 2026-11-06 22:00 UTC; observed
     current UTC was 2026-11-07 17:34. First estimated price was 2026-11-06
     22:15, while 96 genuine day-ahead `source_copy` points extended through
     2026-11-07 22:45. Active calibration was
     `national-seasonal-v1/configured_unverified`; forecast solar peaked at
     1,319.175063 MW.
  2. Persisted raw observations at 2026-11-07 12:00 UTC showed Energy-Charts
     solar 12,943 MW and all six regional weather inputs. Replaying the active
     solar scale 18 locally against those exact radiation/cloud values produced
     916.067309 MW (actual/default ratio 14.128874), demonstrating an
     under-scaled uncalibrated national default rather than an MW/GW unit error.
  3. A broader same-day ratio summary attempt hit `ZeroDivisionError` on a
     zero predicted daylight row and returned no summary. No further live/data
     query was made. The correction therefore explicitly relies on the single
     complete same-timestamp comparison, not a multi-point accuracy claim.
- Solar fix: only the initial national solar scale changed from 18 to 250, the
  rounded magnitude supported by the recorded ratio (18 × 14.128874 = 254.32).
  The recorded regression now yields 12,723.157070 MW versus 12,943 MW actual;
  onshore/offshore wind are asserted unchanged. Candidate fitting, chronological
  holdout and all-or-nothing guarded activation are unchanged; no candidate was
  forced or activated.
- Marker fix: the old frontend already found the first actual `estimated`
  point. The apparent past marker came from the old issued_at of the explicitly
  stale forecast, not a wrong origin lookup. A separate `Jetzt` markLine now
  identifies issued_at, while `Schätzung ab` remains on the first estimated
  point. Future source_copy values remain source_copy. German help explains
  that Jetzt is also historical under stale_last_good.
- Colors: existing shared mapping now sets Wind to exact #7dd3fc and
  Laufwasser to exact #1d4ed8; line, item/legend and explicit area colors are
  regression-tested. Series order, stacking, load and other colors are intact.
- Validation: focused backend 18 PASS after correcting two test expectations;
  full frontend 13 PASS in 8.82s, full backend 51 PASS, production build PASS
  with 608 modules in 12.35s and only the existing >500 kB chunk warning.
  `git diff --check` PASS. Generated graph: 186 nodes/1,066 edges, 0 uncovered
  BEH, only known CHG-004 orphan. CHG-048, BEH-019, next-free BKL-026/BEH-020,
  STATE and generated registers are updated; BKL-025 is locally closed.
- Existing uncommitted BKL-023 runtime/logging/tests and BKL-024 CI/README were
  preserved; no `.github` edit, Electricity Maps call, bulk request, forced
  activation, deployment, commit or push. Independent review remains pending.
- Registrar rendering fix: removed only the blank line between the BACKLOG.md
  table separator and BKL-023 row so Markdown renders the register as a table;
  IDs, row order/content and next-free BKL-026 are unchanged.
- Actual effort stayed within S/small-M (<2 h); token billing unavailable,
  incremental server cost EUR 0. Remaining limitation: one-timestamp default
  magnitude correction only, no forecast-accuracy or physical-browser claim.
  Commit draft: `Correct solar scale and forecast chart markers`.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY.** Independent review PASS; solar same-timestamp evidence,
  marker semantics, exact colors and CHG-048/BEH-019/register currency verified.
  Full 51 backend + 13 frontend/build PASS; 0 uncovered BEH, only CHG-004 orphan.

## Deployment verification (2026-11-07, CHG-049)
- Product commit 20ac58b is deployed at clean full Pi HEAD
  20ac58b420067cd0fbeb011c834abdf51b161c04; backend is healthy and frontend up.
  src/.env remains mode 600 and src_sef-data exists. `/health` is ready and
  `/api/v1/forecast` reports current with issued_at 2026-11-07T18:00:00Z.
- Active metadata: national-seasonal-v1/configured_unverified and
  load-price-configured-v1/configured_unverified. Solar contains 672 points,
  including 280 positive points from 44.719507 to 25,989.314287 MW. Maximum:
  25,989.314287 MW at 2026-11-14T11:00:00Z. Exact 12:00 UTC values are:
  2026-11-08 8,770.591829; 11-09 18,524.857465; 11-10 5,076.463332;
  11-11 4,202.449239; 11-12 7,236.999164; 11-13 17,835.479425;
  11-14 25,496.275969 MW.
- Served `/assets/index-nVRYwYsm.js` contains #7dd3fc once, #1d4ed8 once,
  `Jetzt` twice and `Schätzung ab` twice. These are live model/asset observations,
  not an accuracy or physical-browser claim.
