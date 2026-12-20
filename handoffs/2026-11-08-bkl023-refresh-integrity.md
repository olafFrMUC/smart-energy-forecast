# Handoff: BKL-023 internal refresh integrity root cause

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested BKL-023 on 2026-11-08.
- Production now repeatedly logs SAFE evidence only:
  `refresh_stage=internal error_type=ContractError code=integrity_error
  detail_keys=[] stale_last_good=True`. Weather/market stage is excluded by the
  deployed instrumentation. Health is ready with stale-last-good.
- `persistence.transaction()` wraps every sqlite3.Error as ContractError
  integrity_error. Actual sqlite subtype is not yet known: do NOT assume locks,
  duplicates, disk or schema before bounded evidence. Pi product 4ccac16.
- Current HEAD 6774e88. M-006 small evidence-based root fix, no unrelated work.

## Task
1. Diagnose first with <=3 targeted Pi diagnostics:
   - read-only SQLite integrity_check and relevant schema/run/row counts;
   - inspect current runtime/persistence call path and any concurrent access;
   - if needed, one bounded refresh reproduction that captures the underlying
     sqlite exception CLASS and sanitized category to the diagnostic console,
     never credentials/payloads/URLs or persistent raw exception logging.
   Use a read-only copy for destructive-free experiments; no DB writes/backfill.
2. Implement the minimal fix for the demonstrated root cause with fail-first
   regression(s). Preserve idempotent capture, transactional behavior, active
   model restoration, stale-last-good and later current recovery. If the actual
   cause is environmental and not code-fixable, report a bounded finding with
   owner options rather than changing semantics speculatively.
3. Improve safe diagnostics only if needed to expose exception CAUSE CLASS /
   safe category (e.g. sqlite busy vs constraint) while keeping values/messages/
   SQL/payloads out of logs. No high-frequency extra logging beyond failures.
4. Update BEH-008 only if observable health/recovery behavior changes; no new
   BEH for an internal bugfix with existing behavior coverage. Record CHG-059.
   Close BKL-023 locally only after independent review; final close requires
   later Owner deployment and actual current recovery/no repeated integrity
   errors, otherwise keep it open with precise evidence.

Done criterion: evidenced internal root cause or bounded environmental finding;
fail-first/full backend/frontend/build as applicable; independent review PASS;
0 uncovered BEH/only CHG-004. No production claim before Pi verification.

**Artifact impact:** updates evidenced persistence/runtime diagnostics and tests;
BEH-008 if health behavior changes; BKL-023/CHG/STATE. No model/UI/research edits.

Abort condition: <=3 targeted Pi diagnostics and <=3 attempts per local failure,
then STOP with exact evidence/options. No repeated refresh/nanny loops, bulk
history, DB deletion/rebuild, secret output, deployment or commit/push.

## Estimate
- Duration: S/small M (<2 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: existing Pi, ~EUR 0 incremental.
- Uncertainty: sqlite subtype and concurrency/persistence path.
- Model class: standard Researcher/Author; independent strong review.

## Roles and write-scope
- Researcher/Author/Registrar first; independent Reviewer second.
- Write only evidenced `src/backend/app/persistence.py`, `runtime.py`, focused
  tests, `BEHAVIOUR.md` only if needed, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`,
  generated registers, this handoff, `research/2026-11-08-refresh-integrity.md`,
  `reviews/2026-11-08-bkl023-review.md` (Reviewer only), WORKLOG.
- No frontend/model algorithm/capacity/provider-source changes.

## Closing
- Report actual sqlite/root evidence without secrets, fix/fail-first/tests,
  remaining Pi verification and commit draft `Fix internal refresh integrity failure`.

## Outcome (Researcher/Author/Registrar, 2026-11-08)
- Used all three permitted Pi diagnostics. Read-only production
  `integrity_check` returned `ok`; schema matched current persistence. One
  controlled refresh on a fresh scratch copy returned `current` without a
  SQLite exception. The final point-in-time process/lock inspection found one
  healthy backend but no matching handles/locks; this does not prove absence of
  an earlier transient condition.
- The actual production SQLite subtype/root cause remains unobserved. No
  lock/duplicate/disk/schema cause is assumed and no speculative persistence,
  timeout, retry or transaction fix was made. Full evidence and Owner options:
  `research/2026-11-08-refresh-integrity.md`.
- Minimal safe diagnostics now add wrapped SQLite `cause_type` and
  `sqlite_category` only to existing failure warnings. A real
  `IntegrityError`/`SQLITE_CONSTRAINT_CHECK` regression failed first on the
  missing fields, then passed with one warning, no raw detail leakage,
  stale-last-good and later current recovery. Focused runtime 12, full backend
  62, unchanged frontend 14 and production build PASS. Five register-tooling
  tests PASS; graph 201/1,206 has 0 uncovered BEH and only known CHG-004 orphan.
- CHG-059 is registered. BEH-008 is unchanged. BKL-023 stays OPEN for the
  independent Reviewer and later Owner deployment/actual failure capture; no
  production fix or recovery is claimed. No production DB writes/deletion/
  backfill, commit/push or deployment occurred.
- Requested commit draft: `Fix internal refresh integrity failure` (actual
  implementation scope is safe cause diagnostics; no root repair is claimed).

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Read-only Pi verification found clean HEAD=origin/main=72a0d174008f89312daf70be27b352d9ce779318,
  healthy backend/frontend and current ready health; CI 42563096829 is SUCCESS.
- BKL-023 remains OPEN for the next real failure. Current health and expected CO2
  `insufficient_data` are not a root-cause diagnosis or closure. No product edit,
  new item, scheduler activation, deployment action, commit or push by this registrar.
