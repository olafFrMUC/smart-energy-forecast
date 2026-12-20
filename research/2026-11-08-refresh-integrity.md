# BKL-023 internal refresh integrity investigation

Date: 2026-11-08  
Role: Researcher/Author/Registrar  
Deployed baseline: Pi product `4ccac16`; local baseline `6774e88`

## Boundary

The investigation used exactly three bounded Pi diagnostics and one controlled
refresh reproduction, all without production database writes, deletion,
backfill, deployment, commits or secret/value/URL output. The production source
was opened with SQLite `mode=ro`; the controlled refresh wrote only to a new
temporary scratch copy. No further Pi diagnosis is permitted in this unit.

## Diagnostic evidence

### 1. Read-only production integrity, schema and counts

`PRAGMA integrity_check` returned `ok`. The existing table/view DDL matches the
current persistence schema. `journal_mode` is `delete`.

| Object | Count |
|---|---:|
| `observations` | 0 |
| `metrics` | 0 |
| `models` | 1 |
| `forecasts` | 9 |
| `observation_runs` | 15 |
| `raw_observations` | 957,269 |
| `candidate_models` | 23 |

All 15 observation runs are `energy-charts` / `validated`; this is compatible
with the weather row being replaced by the market row for the same `run_id`, not
evidence of a missing weather capture or a constraint failure.

### 2. One controlled refresh on a scratch copy

A read-only SQLite source backup was copied to a fresh temporary database. An
ephemeral transaction wrapper was prepared to print only SQLite exception class,
`sqlite_errorname` and function-name call path if a failure occurred. One full
`LiveForecastRuntime.get()` refresh returned `refresh_status=current`; no SQLite
exception occurred and no raw exception was logged. The production database was
not used as the refresh target.

This rules out a deterministic failure from the copied persistent state and the
executed refresh path at that time. It does not identify the earlier production
SQLite subtype and does not prove that a transient environmental condition
existed.

### 3. Point-in-time runtime/concurrency inspection

Compose showed one backend container (healthy) and one frontend container. At
the inspected host volume path there was no SQLite journal, WAL or SHM file;
free space was 97,760,956,416 bytes. No matching database handles or POSIX locks
were visible in that snapshot. The handle result is point-in-time and
namespace/path dependent; it is not proof that no earlier writer or lock
existed.

## Code-path finding

`service.py` owns one module application/runtime and `LiveForecastRuntime.get()`
serializes calls with its instance lock. Internal persistence runs in the order
weather capture, market capture, guarded recalibration and forecast replacement.
`SQLiteRepository.transaction()` converts every `sqlite3.Error` into
`ContractError(integrity_error)` with the original exception as `__cause__`.
The previous warning logged only the outer `ContractError`, so the production
evidence cannot distinguish busy, constraint, read-only, disk or other SQLite
causes.

The capture/model/forecast writes use existing conflict handling or replacement
and the inspected schema passed SQLite integrity checking. No lock, duplicate,
disk, schema or concurrency root cause is asserted without direct evidence.

## Bounded conclusion and action

The actual production SQLite subtype/root cause remains unobserved after the
three allowed diagnostics. A persistent corruption/schema/state-deterministic
code fix is not supported by the evidence, and no speculative transaction,
retry, timeout or lock semantics were changed.

The minimal safe diagnostics change now exposes, only on an existing refresh
failure, the wrapped SQLite exception class and standardized
`sqlite_errorname`. It never logs exception messages, SQL, values, payload,
credentials or URLs and adds no success/high-frequency logging. A fail-first
regression initially failed on the absent `cause_type=IntegrityError` and
`sqlite_category=SQLITE_CONSTRAINT_CHECK`; after the change it passes using a
real SQLite CHECK-constraint exception. It also proves one warning only,
stale-last-good and subsequent current recovery. Existing idempotency,
transaction, active-model restoration and stale recovery tests remain green.

Validation: 12 focused runtime tests, full backend 62 tests, unchanged frontend
14 tests and production build PASS. Five register-tooling tests PASS; generated
graph 201 nodes/1,206 edges has 0 uncovered BEH and only known CHG-004 orphan.

BEH-008 is unchanged because observable health/recovery behavior did not
change. BKL-023 stays OPEN for independent review and later Owner deployment.
The next real failure can then provide the actual safe SQLite class/category;
only that evidence should select a root fix. No production recovery or fix is
claimed.

## Owner options

1. Recommended: after independent review, deploy only the safe cause
   diagnostics and inspect the next actual failure; then authorize a targeted
   root-fix unit if the failure recurs.
2. Keep the current deployed behavior without this diagnostics change and stop
   here; BKL-023 remains open with the bounded evidence above.
