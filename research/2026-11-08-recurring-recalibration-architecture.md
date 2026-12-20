# BKL-032 recurring guarded recalibration architecture

- **Date:** 2026-11-08
- **Role:** Researcher/Registrar; architecture research only
- **Status:** CLOSED under CHG-061; independent review `9827af05` PASS with no actionable findings
- **Scope:** existing renewable, load/price and derived-CO2 recalibration, persistence and runtime triggering. No provider calls, product/model/scheduler changes or production activation.

## Executive conclusion

The application already has deterministic guarded fitting, chronological holdout evaluation, active-model persistence/restoration and stale-last-good forecast fallback. It does **not** need an LLM to discover or activate routine calibrations. The actual weakness is orchestration: recalibration runs on the first successful refresh of a UTC day in one runtime instance, not on a durable schedule; its day marker is volatile; the three model families are not one idempotent unit; and health does not expose run freshness or repeated failure.

**Recommended target, not an Owner decision:** keep the existing model math and guards, add durable idempotent orchestration and observability first, then a single deterministic in-app scheduled worker. Use a database-backed lease/fencing token so only one writer can activate models. Do not add an external agent/service or LLM to the activation path. An external agent would add credentials, failure modes and operating/token cost without improving the deterministic fit or holdout evidence.

## Evidence method and boundary

This record comes from targeted static inspection of the current backend, tests, Dockerfile and Compose configuration. No live provider, Pi, LLM or external agent was called and no background job was started. Existing uncommitted BKL-023 diagnostics and BKL-030 research were left unchanged. Runtime concurrency beyond the checked-in single-Uvicorn configuration remains a design risk, not a claim about an observed production incident.

## 1. Current calibration loop, as implemented

### 1.1 Trigger and cadence

1. In live mode, `create_app()` constructs one `LiveForecastRuntime` per application process and calls `get()` at startup. Every `/health`, `/api/v1/forecast` and external-forecast request also calls `runtime.get()` (`src/backend/app/service.py:46-74`, `:88-96`).
2. `get()` serializes calls with a **per-instance** `threading.Lock`. A cached bundle is returned for 3,600 monotonic seconds. Otherwise weather is refreshed after four hours and market data for `issued-24h` through `issued+48h` is read on every hourly refresh (`src/backend/app/runtime.py:27-30`, `:49-67`).
3. The Dockerfile starts one Uvicorn command without a worker count; Compose defines one backend service and a named SQLite volume (`src/backend/Dockerfile:8-9`; `src/docker-compose.yml:1-18`). The Docker health check calls `/health`, so health polling can indirectly drive refreshes even without user traffic. This is still request/health-poll dependent, not a durable schedule.
4. After weather/market capture, the runtime compares `last_calibration_day` with the UTC date of the hour-truncated `issued` timestamp. The first refresh that reaches this point on a new UTC day runs all three recalibrators sequentially (`src/backend/app/runtime.py:63-85`). There is no fixed 01:00 scheduler, persisted due marker, catch-up ledger or independent worker.
5. `last_calibration_day` is initialized to `None` on every runtime construction (`src/backend/app/runtime.py:42`). A restart therefore permits another run on the same UTC date. Conversely, no application/health/request traffic means no fresh capture and no recalibration.

### 1.2 Data capture and example construction

- Weather and market rows are written before recalibration. Raw observations use natural-key conflict handling (`DO NOTHING`); observation runs and forecasts use replacement. Each repository method has its own SQLite transaction (`src/backend/app/persistence.py:15-21`, `:78-105`). Re-capturing identical raw keys is therefore idempotent, but that does not make a recalibration run idempotent.
- `calibration_examples()` joins exact-timestamp Open-Meteo weather with Energy-Charts onshore/offshore/solar observations. It requires all three generation values and at least one complete weather sample; prediction itself requires all six configured regions (`src/backend/app/persistence.py:123-145`; `src/backend/app/calibration.py:53-95`).
- `learning_examples()` requires timestamps containing load, day-ahead price, onshore/offshore/solar, biomass and hydro. The CO2 guard subsequently skips rows missing any of its additional required carriers (`src/backend/app/persistence.py:115-121`; `src/backend/app/co2.py:75-84`).
- The normal refresh has only a 24-hour lookback. It has no automatic downtime backfill; the separate backfill CLI is manual (`src/backend/app/runtime.py:63-71`; `src/backend/app/backfill.py:73-76`). Longer outages can therefore leave history gaps even after a later scheduled run resumes.
- The guards require at least 48 examples and strict chronological train/holdout ordering, but there is no contiguous-history or maximum-input-age gate. A run can evaluate old data without proving that new observations arrived. The full accumulated example set is used; the current implementation is not the REQ-006 sliding 90-day weighting design (`src/backend/app/calibration.py:137-145`; `src/backend/app/load_price.py:191-198`; `src/backend/app/co2.py:75-84`).

### 1.3 Chronological fitting and activation guards

All three families sort examples and use the first 70% for training and later 30% for holdout. This is no-worse activation (`<=`), not strictly better activation.

| Family | Candidate and controls | Activation and evidence |
|---|---|---|
| Renewable | Robust median scale/performance and monthly factors fitted per onshore/offshore/solar target; fixed model structure and planning capacities (`src/backend/app/calibration.py:98-130`). Later-holdout MAE is compared with the previous model and a seasonal training-mean baseline (`:156-175`). | Each target passes independently only when candidate MAE is `<= previous` and `<= seasonal baseline`. Any pass activates a composite with passing candidate targets and complete retained previous targets. All-fail leaves the active row/version unchanged. Candidate evidence stores train/holdout counts, metrics, per-target decisions and selected-version lineage (`:167-189`). |
| Load/price | A merit-order candidate, previous model, fresh linear candidate, same-weekday/hour load baseline and hourly price baseline are evaluated on the same later holdout. Price horizons 24/48/72/168h are recorded (`src/backend/app/load_price.py:191-223`). | Activation requires plausible nonconstant/nonzero price predictions, load MAE no worse than previous and load baseline, and price MAE no worse than previous, linear and hourly baseline. Load and price therefore pass as one combined family, not independently. Evidence and candidate are persisted (`:221-228`). This does not persist all REQ-006 MAE/RMSE target/horizon combinations. |
| Derived CO2 | Rolling fossil-mix shares/import factor are fitted from training rows. Holdout error uses a carrier-mix proxy computed with default emission factors, explicitly **not measured CO2 validation** (`src/backend/app/co2.py:59-65`, `:75-99`). | Candidate proxy MAE `<= previous` activates; otherwise previous remains. Candidate and active evidence are persisted (`:97-102`). There is no measured-CO2 quality claim or separate seasonal baseline. |

The renewable model adapts coefficients, not its features/model family or installed-capacity source. `capacity_mw` remains fixed planning input (70 GW onshore, 15 GW offshore, 130 GW solar). Solar physical form also uses capacity as a multiplier; wind uses it only as a cap (`src/backend/app/calibration.py:10-11`, `:77-95`, `:103-130`). BKL-030 separately established that no current provider/capacity integration is approved.

### 1.4 Persistence and restart

- Renewable active state is one singleton row in `models`; load/price and CO2 active state are JSON values under separate `config` keys. All candidates share `candidate_models`, keyed by a family-prefixed version (`src/backend/app/persistence.py:23-49`, `:70-76`, `:103-113`).
- Runtime construction restores all three persisted active models unless explicit test injection takes precedence. The last forecast is also restored (`src/backend/app/runtime.py:32-49`). Restart tests cover active objects, composite lineage, stale health metadata and current recovery (`src/backend/tests/test_live_runtime.py:305-410`; BEH-020/022).
- Candidate versions use the supplied run timestamp (`src/backend/app/calibration.py:154`; `src/backend/app/load_price.py:199`; `src/backend/app/co2.py:85`). In the live runtime this is hour-truncated. Same-hour retries can replace evidence under the same version, while a restart in a later hour creates another candidate for the same day. There is no deterministic daily run key, input snapshot hash or durable completed-run record.
- Candidate save and active replacement are separate transactions. The three families also commit independently. A failure can leave a candidate without its active update, or some families activated while a later family fails. There is no uniform previous-active pointer/rollback runbook for all three families.

### 1.5 Failure, stale behavior and observability

- `ContractError` and `OSError` during refresh are logged with safe stage/class/code fields. With a previous bundle, the runtime returns stale-last-good; without one it raises and the forecast becomes unavailable. A later successful refresh recovers (`src/backend/app/runtime.py:94-114`; `src/backend/app/service.py:59-76`). Other exception types, including guard `ValueError`, are not covered by this fallback.
- A failed refresh does not advance `market_loaded`, so the next request retries immediately; there is no backoff, consecutive-failure counter or stale-age alarm. Repeated health/request traffic can therefore repeat provider calls and warnings during an outage.
- The day marker is set immediately after the renewable guard returns, **before** load/price and CO2 (`src/backend/app/runtime.py:72-85`). If either later guard fails, later same-day refreshes skip all three families. A restart resets the marker and permits retry. Partial active-model changes can thus coexist with the last persisted forecast until a successful generation.
- `/health` reports active model versions/statuses from the latest bundle and the current CO2 guard status; stale-last-good appears through source limitations. It does not expose last scheduled/attempted/completed recalibration, input cutoff, per-family attempt outcome, consecutive errors, scheduler/lease state or stale age (`src/backend/app/service.py:67-70`; `src/backend/app/forecast.py:133-140`). No recalibration success log or alert transport was found.
- The instance lock protects only one runtime object. Individual SQLite transactions serialize writes, but there is no cross-process read-fit-activate lease or fencing check. Multiple application workers/replicas or an added external writer could duplicate fits and race active replacement even though the checked-in deployment starts one process.

## 2. Actual gaps to solve

1. **Guaranteed cadence:** execution depends on startup and request/health traffic, with no durable due/catch-up semantics.
2. **Durable idempotency:** volatile day state and timestamp versions do not prevent duplicate daily candidates/activations after restart; unchanged/old input can produce a new no-worse active version.
3. **Independent retry:** a later-family failure can suppress retries until the next UTC day; partial run state is not represented explicitly.
4. **Single writer:** the lock is process-local, with no database lease/fencing token for future workers or services.
5. **Atomic evidence and rollback:** per-family candidate/active writes are separate, previous-active lineage is not uniform, and no operational rollback path is defined.
6. **Freshness/completeness:** no maximum input age, contiguous-history or automatic missed-data recovery gate exists. Do not confuse a new version with new evidence.
7. **Actionable monitoring:** active-version metadata exists, but run status, duration, input hash/cutoff, selected target versions, repeated stale/error and alerting do not.
8. **Learning boundary:** current fitting is deterministic within fixed model families. It neither discovers new algorithms nor updates installed capacity; REQ-006's full metrics/window weighting is not implemented by this loop.

BKL-023 remains a separate open investigation of the actual production SQLite failure subtype. This research does not attribute that failure to scheduling, locks or concurrency.

## 3. Lean option comparison

| Criterion | A. Harden existing on-demand loop | B. Deterministic in-app scheduled worker | C. Separate external agent/service |
|---|---|---|---|
| Correctness/cadence | Can fix durable markers, retries and guards, but still cannot run while there is no trigger. | Best fit: explicit due/catch-up schedule plus the same deterministic guards; works without forecast traffic while the backend is running. | Can trigger remotely, but adds distributed timing and availability dependencies; does not improve fit or holdout correctness. |
| Duplicate writes/locks | Still needs the same persistent lease/idempotency for restart and any multi-worker future. | One lifespan-managed worker plus SQLite lease/fencing and deterministic run IDs; request path must not become a second writer. | Also needs a lease or authenticated single-writer API. Direct shared-SQLite writes would enlarge the race surface. |
| Failure/recovery | Existing stale-last-good remains; persistent per-family attempts can repair current retry gaps. | Durable retry/catch-up and crash reconciliation can be centralized; worker lifecycle must be tested. | Retry requires monitoring two runtimes and the network/auth path. More partial-failure combinations. |
| Security | No new trust boundary or credentials. | No new trust boundary; retains local DB and provider credentials. | New service/API credential, network policy, patch/audit scope and possible data egress. An LLM also introduces untrusted prompt/tool/output risk. |
| Operations | Smallest change and easiest rollback. | Moderate, contained change: fake-clock, crash, lease and deployment tests; no queue or new service is necessary. | Highest: deployment, secrets, monitoring, versioning and rollback of another component. |
| Cost | Existing server; no token cost. | Existing server with small scheduling/DB overhead; fitting cost remains deterministic and no tokens are needed. Actual CPU overhead was not measured here. | Additional runtime/egress/operations cost; LLM use adds recurring variable token/provider cost. No precise price is assumed. |
| LLM value | None in the execution path. | None in the execution path. | No routine value: fitting, comparisons, locks and activation are deterministic. Any offline LLM analysis would be optional, human-reviewed and outside activation, not a reason for this architecture. |

**Assessment:** A is a useful first hardening stage but not the final guaranteed cadence. B is the lean target for the existing single-host application. C is not justified now; reconsider only a deterministic external orchestrator if a future deployment cannot keep the backend running, and then through an authenticated single-writer boundary rather than shared database writes.

## 4. Recommended target architecture (proposal only)

### 4.1 One deterministic source of truth

Keep provider capture, fitting formulas, chronological splits and activation guards as the only model authority. Introduce one orchestration entry point used by the scheduled worker; do not let requests, an external agent and the worker activate independently. Model/provider changes remain separate Owner-approved units.

Use a persistent run ledger with at least:

- deterministic `run_key` and scheduled day, model-family attempt states, attempt count and safe failure category;
- input cutoff and content/snapshot hash, train/holdout counts and earliest/latest timestamps;
- lease owner token, fencing generation, lease expiry and heartbeat;
- started/completed timestamps, duration, candidate and selected active versions;
- previous-active versions/evidence pointers and per-target renewable decisions;
- last successful run and consecutive failure/stale-age fields for health.

A lightweight lifespan-managed worker is sufficient; Celery, a distributed queue and an LLM framework are unnecessary. Recommended initial cadence is the proposed REQ-006 **01:00 Europe/Berlin**, explicitly configurable and tested with a fake clock. This would replace the current implicit first-request/UTC-day behavior only in a later approved implementation. Startup catches up the latest due run once; older missing source intervals are marked incomplete rather than silently fabricated or automatically bulk-backfilled.

### 4.2 Idempotency, locking and failure semantics

1. Refresh/capture input first, then derive one immutable input snapshot/hash. The daily successful-run key and deterministic candidate IDs derive from schedule plus that snapshot, not a later wall-clock retry.
2. Acquire a SQLite-backed lease in one atomic operation before reading active state or fitting. Include a fencing generation in activation writes so an expired worker cannot commit after a replacement worker takes over. Keep the process lock as local optimization, not the correctness mechanism.
3. A repeated successful `run_key` returns its recorded result without refitting or rewriting active state. Failed/incomplete families retry under the same run identity; success in one family does not suppress another family's retry.
4. Evaluate without mutating active state. For each family, persist candidate evidence, active selection and its run outcome in one transaction. Cross-family activation may remain independently guarded, but the overall ledger must expose partial completion and retry only incomplete work.
5. On crash, reconcile deterministic candidate/active evidence by run ID and fencing generation. If activation already committed, record completion; otherwise discard/retain an unselected candidate as evidence and retry safely. Never mark a day successful merely because a guard returned.
6. On provider, parse, lock or guard failure, retain every previous active model and the last good forecast. Apply bounded exponential backoff to refresh attempts. Unexpected exceptions must be contained and safely categorized without secrets, SQL, payloads or raw exception text.
7. Require configured input freshness/completeness before activation. Insufficient/stale input yields an explicit skipped/failed attempt and retention, not a new active version based only on old history.

### 4.3 Active-version evidence, alarms and rollback

Expose in health, without raw training data or credentials: scheduler alive/due state, last run key, attempt/completion time, per-family outcome, input cutoff/hash, active and selected target versions, last success age, consecutive failures and stale/degraded state. Keep detailed MAE/baseline evidence in the candidate/run records. Emit one structured completion/failure event per attempt; rate-limit repeated outage logs.

Define a configurable alarm rule in the implementation unit; a lean starting candidate is **three consecutive failed attempts or more than 36 hours without a successful due run**. Health should become explicitly degraded and emit an actionable safe alert event. A notification transport is an operations choice, not installed by this research.

Before activation, verify deserialization, finite predictions, required targets and existing caps. On post-activation regression or operator rollback, disable the worker through configuration, transactionally restore the recorded previous active pointer/evidence per affected family, regenerate a forecast, and verify health and restart restoration. Do not delete candidates or raw observations. Guard rejection and scheduler failure already mean no active change; rollback must not require retraining.

## 5. Staged validation plan for a later Owner-approved BKL

| Stage | Deliverable and evidence | Exit/rollback condition |
|---|---|---|
| 0. Characterize | On scratch/in-memory repositories, reproduce same-day restart reruns, no-request inactivity, failure after renewable, two-runtime contention and repeated stale refresh. Freeze current guard metrics on one fixed snapshot. | Findings map to tests; no production DB or provider use. Stop if current behavior cannot be characterized safely. |
| 1. Durable orchestration | Add ledger, deterministic IDs, per-family retry, lease/fencing and health evidence without enabling a scheduler. Prove duplicate success writes zero new candidates/active changes, every crash point reconciles, two competitors yield one writer and all existing guard/restoration/stale tests pass. | Any duplicate writer, leakage or metric change blocks progress. Roll back orchestration while preserving active evidence. |
| 2. Scheduled worker | With fake time and no HTTP requests, prove due execution, restart catch-up, no duplicate run across health polls/workers, capture-before-fit, stale-input retention and backoff. | Worker can remain disabled by configuration; fallback is the hardened manual/on-demand entry point with the same single-writer lease. |
| 3. Rehearsal | On a disposable copy of representative history, compare active/candidate evidence and metrics with the characterized run; measure duration/memory/provider request count and test process kill/restart. | No production activation. Any unexplained metric/input difference blocks deployment. |
| 4. Owner-gated rollout | Deploy disabled, verify migration/restore/health, then enable only with Owner approval. Monitor first due, retry, stale and rollback drills; retain previous active versions and forecast. | Disable schedule and restore previous active pointers transactionally; no model deletion or emergency retraining. |

No stage authorizes a new model family, capacity source, provider, LLM, external agent or production scheduler under BKL-032.

## 6. Explicit unknowns and non-claims

- Actual production request rate, worker count outside the checked-in configuration, run duration and resource overhead were not measured in this unit.
- A production concurrency root cause is **not** asserted; BKL-023 remains separate and open.
- Thresholds for maximum input age, retry backoff and alert notification require later configuration/validation. The proposed 36-hour/three-attempt alarm is a starting recommendation, not an Owner decision.
- No forecast accuracy, measured-CO2 validation, complete 24-month history, capacity freshness or strict improvement claim follows from this research.
- No scheduler, agent, provider, model, code, BEH row, background job, commit, push or deployment was created by this unit.
