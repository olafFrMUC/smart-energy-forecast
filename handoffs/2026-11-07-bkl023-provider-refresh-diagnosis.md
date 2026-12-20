# Handoff: BKL-023 diagnose and fix provider refresh failure

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested fixing the Pi provider
  refresh failure and missing CI on 2026-11-07. CI is a separate following unit.
- M-006: bounded diagnosis and minimal root-cause fix, no heavy quality gate.
- Current project `18f5caf`; Pi product `0e9bb36`. Health is ready with
  `stale_last_good`; backend logs show requests but runtime swallows the actual
  ContractError/OSError without diagnostic logging (`runtime.py:get`).
- Read STATE.md/INDEX.md then targeted runtime/adapters/tests. Pi access:
  `your-user@raspberrypi.local`, existing key `~/.ssh/your-ssh-key`,
  checkout `/home/your-user/smart-energy-forecast`, Compose file `src/docker-compose.yml`.

## Task
1. Reproduce the refresh failure with at most three targeted, bounded live
   adapter/runtime attempts on the Pi (current weather request and current
   24h-past/48h-future market window only; NO bulk backfill). Capture exception
   type/sanitized message and identify weather vs market vs internal generation.
2. Fix the demonstrated internal root cause, if any, with focused regression
   tests. If the provider is externally unavailable/changeable only on its side,
   do not invent a product workaround: record the bounded external finding.
3. Independently of the root cause, add concise safe warning logging on failed
   refresh so the existing stale-last-good path is diagnosable. Include error
   class and sanitized provider/contract detail where already available, never
   URLs with credentials, API keys, `.env`, request headers or payloads. Do not
   log on every successful health request or change refresh retry semantics.
4. Preserve stale-last-good/current recovery behavior and all API contracts;
   no new provider, quality target, forced forecast activation or false-current
   claim. Update German limitation/help only if actual behavior/meaning changes.

Use BKL-023 from the marker and increment to BKL-024 in the same edit. Add a
BEH row only if observable behavior changes beyond diagnostics; if so take the
current BEH marker and increment it in the same edit. Close BKL-023 locally only
after a root-cause fix or a well-evidenced external finding plus diagnostic
logging is complete; record the CHG/STATE and remaining external limitation.

Done criterion: sanitized root-cause evidence; focused regressions plus full
backend/frontend/build PASS if code changes; graph 0 uncovered BEH/only known
CHG-004; independent review PASS. No commit/push/deployment without Owner go.

**Artifact impact:** updates backend runtime/adapters/tests and safe runtime
logging; CHG/BKL/STATE. New/updated BEH only if user-visible behavior changes;
otherwise none for BEH because stale-last-good semantics remain unchanged.

Abort condition: after <=3 targeted live reproduction/diagnostic attempts STOP
live calls and report the exact gap. After <=3 attempts per local test/tooling
failure STOP and report. No credential experiments, provider bulk calls,
repeated health loops, watchdog/nanny processes or unbounded retries.

## Estimate
- Duration: S (<1 h); external provider diagnosis may end as bounded finding.
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: existing Pi only, ~EUR 0 incremental.
- Uncertainty: external provider availability and currently swallowed error.
- Model class: standard Researcher/Author; independent standard review.

## Roles and write-scope
- Researcher/Author/Registrar first; separate independent Reviewer second.
- Write only `src/backend/app/**`, `src/backend/tests/**`, directly affected
  German docs, `BACKLOG.md`, `BEHAVIOUR.md` only if needed, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`, this
  handoff completion, `reviews/2026-11-07-bkl023-review.md` (Reviewer only),
  and `workshop/WORKLOG.md` at close.
- No CI files in this unit, no deployment/commit/push, no `.env` changes.

## Closing
- Report root-cause evidence (without secrets), code/doc/register changes,
  exact tests/build/graph, actual vs estimate, remaining external action and
  commit draft. Reviewer verifies diagnosis/fix/logging and stale recovery.

## Author/Registrar completion (2026-11-07)

- Bounded live evidence, stopping at exactly three provider/runtime attempts:
  1. Current Open-Meteo read PASS: 1,008 samples across six regions.
  2. Current Energy-Charts 24h-past/48h-future read with the current next-day
     rule PASS: 1,732 points across 19 series.
  3. Full `LiveForecastRuntime.get()` with exception tracing PASS:
     `refresh_status=current`; no caught `ContractError` or `OSError` occurred.
  An initial Docker socket permission error did not reach a provider and was
  corrected by using the existing passwordless sudo Docker access; it is not
  counted as a live provider attempt. No bulk calls or further health loops.
- Root-cause result: NOT REPRODUCED. Weather and market were available and the
  runtime recovered to current, so there is no evidence for an internal code
  fix or a provider-side external finding. BKL-023 remains OPEN by the handoff
  close criterion. No provider, adapter, retry, forecast or stale semantics
  were changed.
- Implemented only the independent diagnostic requirement: caught refresh
  failures log internally assigned `weather`, `market` or `internal` stage,
  exception class, contract code and sorted allowlisted detail KEYS only
  (`location`, `endpoint`, `fields`, `series`, `unit`, `carriers`). Detail
  values, exception messages and tracebacks are never logged, so URLs,
  credentials, request headers/payloads and arbitrary OS text cannot leak
  through those fields.
- Regressions: stale-last-good plus later behavior remains covered; assertions
  prove no success warning, `refresh_stage=market` for a failed market refresh,
  `refresh_stage=weather` for initial weather failure, safe ContractError/
  OSError diagnostics and unchanged initial OSError -> provider_unavailable
  behavior. Every allowlisted detail key carries a malicious scalar, list or
  nested value in the market failure fixture; none appears in the log.
- Exact local results after both independent-review corrections: focused
  `tests/test_live_runtime.py` 7 PASS; full backend 49 PASS in 76.62s (one
  existing StarletteDeprecationWarning). Frontend/build were unchanged and
  not rerun in this correction pass; their pre-review results remain frontend
  13 PASS in 22.17s and production build PASS, 608 modules in 29.63s (existing
  >500 kB chunk warning).
- CHG-046, BKL-023/next-free BKL-024 and STATE updated; no BEH change because
  behavior is diagnostic only. Generated graph results are recorded below
  regeneration: 183 nodes/1,030 edges, 0 uncovered BEH, and only the known
  CHG-004 orphan. Independent review remains for the separate Reviewer.
- Independent-review follow-up: HIGH value leakage and MEDIUM indistinguishable
  provider stages were corrected without live calls. Same-reviewer verification
  is pending; the author did not edit the review or claim PASS.
- No deployment, commit, push, CI, `.env` or secret change. The new logging is
  not active on the Pi until separately authorized deployment. Next action:
  deploy under Owner go, then use the next real failure warning to identify
  weather vs market vs internal before changing any root-cause logic.
- Actual effort remained within the S/<1h implementation estimate; three live
  attempts and local validation consumed most of the session. Commit draft:
  `Add safe live refresh failure diagnostics`.

## Coordinator completion (2026-11-07)
- **COMPLETED WITH OPEN FOLLOW-UP BKL-023.** Independent review final PASS after
  value-free/stage logging fixes. CHG-046 is local only; BKL-023 correctly stays
  open to capture the next real deployed failure. No speculative root-cause fix.

## Deployment verification (2026-11-07, CHG-049)
- Diagnostics commit bb97ff9 is included in deployed Pi HEAD
  20ac58b420067cd0fbeb011c834abdf51b161c04. Independent read-only SSH found
  clean status, backend healthy and frontend up; `/health` is ready and forecast
  refresh is current at 2026-11-07T18:00:00Z. src/.env is mode 600 and
  src_sef-data exists.
- No new failure was induced. BKL-023 remains OPEN to capture the next real
  failure with the now-deployed stage/key-only diagnostics; no root cause is
  inferred from the current successful refresh.
