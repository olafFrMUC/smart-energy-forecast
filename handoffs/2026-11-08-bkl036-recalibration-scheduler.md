# Handoff: BKL-036 durable deterministic recalibration scheduler

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved the recommended recurring
  calibration architecture on 2026-11-08. Implement the lean in-app path, no LLM.
- Current daily recalibration runs on first request/health refresh per UTC day;
  day marker is volatile, later-family failures suppress retries, only process
  lock exists, health lacks run freshness. BKL-032 research has the target design.
- Preserve all uncommitted CHG-059..064 including BKL-023 safe diagnostics,
  storage/trade scenarios and active-model restoration. No model formula changes.
- This unit must be deployable DISABLED by default; enabling is a separate Owner
  operations decision. No actual background scheduler is started in research/tests
  beyond bounded fake-clock unit tests.

## Task
1. Add a small persistent recalibration run ledger in SQLite with deterministic
   `run_key` (scheduled day + immutable input snapshot hash), per-family status/
   attempts/safe failure, input cutoff/hash, started/completed times, candidate/
   selected active versions and previous-active pointers. Preserve generated DB
   compatibility/migration and secrets discipline.
2. Add a database-backed lease with owner token, fencing generation and expiry so
   only one runtime/worker can fit/activate for a run. Keep process lock only as
   optimization. Atomic candidate+active+run outcome writes per family; repeated
   successful run returns recorded result without refit/rewrite. Incomplete
   families retry independently under the same identity; restart cannot duplicate
   a successful day. No shared-state race or partial success hidden.
3. Centralize the existing guarded renewable/load-price/CO2 calls behind this
   orchestration without changing their formulas/guards. Require usable/new input
   evidence before activation; stale/insufficient input retains previous models.
   Do not auto-backfill. Contain and safely categorize failures; stale-last-good
   forecast behavior remains.
4. Add an OPTIONAL deterministic in-app scheduled worker (configurable local
   01:00 Europe/Berlin default proposal), lifespan-managed and disabled unless
   `SEF_CALIBRATION_SCHEDULE_ENABLED=true`. Startup catches up only latest due
   run; missed history is marked incomplete, not fabricated/bulk-backfilled.
   When enabled, requests do not independently activate models; when disabled,
   hardened on-demand path remains. Backoff repeated refresh failures; no nanny.
5. Expose safe scheduler/run health evidence: enabled/alive/due state, last run
   key/attempt/completion/outcome, input cutoff/hash prefix, active versions,
   consecutive failures/stale/degraded. Add BEH-024 and increment to BEH-025.
   Register BKL-036->BKL-037 and CHG-065.
6. Tests: same-day restart success idempotency, failure after renewable with
   independent later retry, two runtimes one writer/fencing, crash reconciliation,
   old/stale input retention, no-request fake-clock due run, catch-up once,
   disabled default/no thread, health fields and existing full suite.

Done criterion: deterministic single-writer and no-duplicate tests PASS; no
scheduler enabled by default; full backend/frontend/build/tooling PASS; graph
0 uncovered BEH/only CHG-004; independent strong review PASS. Production enabling
and 01:00 activation remain Owner-gated.

**Artifact impact:** new persistent orchestration/lease/scheduler/health and
BEH-024; BKL/CHG/STATE. No model formula/storage/trade/capacity/provider changes.

Abort condition: <=3 targeted attempts per failing test/tooling step then STOP
with exact evidence. No real background loop left running, provider calls, bulk,
external agent, deployment/commit/push.

## Estimate
- Duration: M (hours; concurrency and recovery tests).
- Token cost: ~EUR 4-7 including independent strong review (estimate).
- Server cost: EUR 0 locally; existing Pi/CI later.
- Uncertainty: SQLite lease/fencing and lifespan/test determinism.
- Model class: strong implementation; independent strong review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second.
- Write only `src/backend/app/{persistence,runtime,service}.py`, focused tests,
  deployment config documentation if needed, `BEHAVIOUR.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated registers, this handoff,
  `reviews/2026-11-08-bkl036-review.md` (Reviewer only), WORKLOG.
- No calibration/co2/forecast model formulas, frontend, provider/capacity changes.

## Closing
- Report schema/lease/idempotency/worker semantics, fail-first/full evidence,
  enable instructions and commit draft `Add durable recalibration scheduler`.

## Execution record (2026-11-09, Author/Registrar)
- Added `recalibration_runs`, `recalibration_run_families` and
  `recalibration_leases`. One scheduled day has one `day:sha256` run; incomplete
  retries filter to the persisted cutoff and reject a changed historical snapshot.
  Successful days return the recorded result before loading input or fitting.
- Lease acquisition is `BEGIN IMMEDIATE`; owner token, expiry and monotonic fencing
  are checked at family start and before every outcome commit. Existing repository
  writes join the outer family transaction through savepoints, so candidate,
  active evidence and outcome commit or roll back together. The process lock is
  only a local optimization. Crash rehearsal leaves a running attempt for the
  fenced successor to reconcile.
- Existing guarded formulas/calls are unchanged and centralized. Fresh enough,
  minimum-complete and newer-than-last-completed family evidence is mandatory;
  stale/insufficient/unchanged input retains active objects. Activation evidence
  is deserialized and sampled for finite predictions before commit.
- `SEF_CALIBRATION_SCHEDULE_ENABLED=false` remains the default. For the separate
  Owner-gated enable, set `SEF_CALIBRATION_SCHEDULE_ENABLED=true` with documented
  defaults `SEF_CALIBRATION_SCHEDULE_TIME=01:00` and
  `SEF_CALIBRATION_SCHEDULE_TIMEZONE=Europe/Berlin`, then recreate the backend.
  Enabled requests only read the worker-updated bundle. Startup/polls process only
  latest due, persist intervening days as `missed`/incomplete and never bulk-fetch.
- Fail-first: initial ten focused tests `FFFFFFFFFF`. Final evidence: 12 focused,
  88 backend, 14 frontend, production build and five register-tooling tests PASS.
  Generated graph 209 nodes/1,285 edges, zero uncovered BEH, only CHG-004 orphan.
  BKL-036 remains open for independent strong review; BEH-024 added, markers are
  BKL-037/BEH-025/CHG-065. No real background loop/provider/deploy/commit/push.
- Commit draft: `Add durable recalibration scheduler`.

## Independent-finding corrections (2026-11-09, Author/Registrar)
- BKL036-01: `latest_completed_family_cutoff` now reads only the latest
  `activated`/`retained` evaluation lineage. Parameterized insufficient-data and
  stale gap-day regressions replay exactly the day-1 snapshots with input age
  isolated to 100 hours; both return `stale_input`/`no_new_input` for all three
  families, keep guard calls at three, candidates at three and active evidence
  byte-identical.
- BKL036-02: guard/persistence failures remain pre-commit failures, while
  committed result application is handled separately. Callback errors can no
  longer replace activated/retained outcomes or clear `result_json`; the handler
  reloads the persisted family result and contains recovery and failure-
  notification errors without raw exception text. A real renewable activation
  whose callback raises once finishes `completed`/`succeeded`, with renewable
  `activated`, NULL safe failure, selected==ACTIVE and consistent model evidence.
  `LiveForecastRuntime` restart restores that ACTIVE version without refit.
- Fail-first for the three new cases: `FFF` (two retained-after-gap failures and
  one incomplete/failed-after-real-activation failure). After the root fixes and
  one test-only second-day candidate-count correction, targeted selection is
  `...` (3 passed), focused file 15 passed and full backend 91 passed. Graph
  regeneration remains 209 nodes/1,285 edges with zero uncovered BEH and only the
  known CHG-004 orphan; five tooling tests PASS. No frontend/build rerun was
  needed for this backend-only correction. Same-reviewer verification follows;
  no real loop/provider/deployment/commit/push or model formula change occurred.

## Local closure (2026-11-09, Registrar)
- Same-reviewer final PASS in `reviews/2026-11-08-bkl036-review.md`: BKL036-01
  and BKL036-02 are closed, no actionable findings remain. Independent execution
  confirms the targeted 3, focused 15 and full backend 91 PASS.
- BKL-036 is closed and removed from BACKLOG under CHG-065. Open items are only
  BKL-002 (blocked) and BKL-003/005/023 (open). Next-free BKL-037 remains
  unchanged and reserved for the capacity offline evaluation; BEH-025 is next free.
- Final graph: 208 nodes/1,274 edges, zero uncovered BEH and only the known
  CHG-004 orphan; five register-tooling tests PASS.
- The worker remains disabled and production deployment/enabling is a separate
  Owner decision. This closure changes registers only: no product edit, new ID,
  real loop/provider call, deployment, commit or push.

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Pi is clean at 72a0d17; `.env` has zero scheduler-enable entries, Compose supplies
  effective `SEF_CALIBRATION_SCHEDULE_ENABLED=false`, and PID 1 has only two `uvicorn`
  threads. Direct health reports enabled/alive/due false and consecutive_failures 0.
- Last run `2026-11-09:d19c1436bdce1b7d87926e0a6fcd58e3e54743c1b0fb933f5fdd31e8fd83a51d`
  completed at 2026-11-09T04:43:07.743085+00:00 with input hash prefix d19c1436bdce;
  lease generation 1 is released (`held=false`, `expires_at=null`). Renewable/load-price
  retained their active versions. CO2 `insufficient_data` explains degraded=true and
  creates no bug. Scheduler enabling remains Owner-gated; no product edit or new ID.
