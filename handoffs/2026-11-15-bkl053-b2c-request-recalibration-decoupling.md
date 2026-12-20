# Handoff: BKL-053 Option B2c request-recalibration decoupling (SEF_REQUEST_RECALIBRATION_ENABLED)

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Option B2c** (`BKL-053`
  / `BEH-027` / `CHG-083`) on 2026-11-15 after `CHG-082` (`ab9d8d7`, CI
  `43708923935` SUCCESS) completed `BKL-052`.
- Do NOT modify `BKL-040..052` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-053` -> `BKL-054` in `BACKLOG.md` (leave `BKL-053`
  `in-progress` for independent review), `BEH-027` -> `BEH-028` in
  `BEHAVIOUR.md` (increment both in the same edit that claims them); next CHG:
  `CHG-083`.
- **Artifact impact (expected):** `src/backend/app/runtime.py`,
  `src/backend/app/service.py`, `src/docker-compose.yml`,
  `src/backend/tests/test_recalibration_scheduler.py` (and/or `test_api.py`),
  `src/frontend/src/App.tsx` / `docs/BENUTZERHANDBUCH.md` (if help/docs mention
  request-driven recalibration or Compose env), `BACKLOG.md`, `BEHAVIOUR.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Inspect existing contracts first:**
   - Read `src/backend/app/runtime.py`, `src/backend/app/service.py`,
     `src/docker-compose.yml`, `src/backend/tests/test_recalibration_scheduler.py`,
     `src/backend/tests/test_live_runtime.py`, and `src/backend/tests/test_api.py`.
   - Preserve all existing contracts: `SEF_CALIBRATION_SCHEDULE_ENABLED=false`
     remains disabled by default, all 101 existing backend tests continue to
     pass, and `LiveForecastRuntime.get()` still fetches fresh weather/market
     data and computes a fresh forecast on cache miss/refresh when
     `request_recalibration_enabled=False` — it only skips `self.recalibration.run(...)`
     (and never activates or writes candidate/active models during requests).
2. **Write fail-first tests BEFORE editing production code:**
   - When `SEF_REQUEST_RECALIBRATION_ENABLED=false` (or `request_recalibration_enabled=False`),
     calling `/health` and `/api/v1/forecast` (even on cold cache / cache miss /
     day rollover with fresh provider mocks) **never** invokes
     `recalibration.run(...)` or fits/activates any model, while still returning
     a fresh `issued_at` forecast with current weather/market data.
   - `/health` explicitly exposes `request_recalibration_enabled` (under
     `recalibration` / `scheduler` health metadata) so an operator or collector
     can verify the live no-fit guarantee without guessing.
   - When `SEF_REQUEST_RECALIBRATION_ENABLED=true`, existing request-time
     recalibration behavior (when scheduler is disabled) is preserved.
   Run the new tests first and record the fail-first failure output.
3. **Implement Option B2c cleanly:**
   - Add `SEF_REQUEST_RECALIBRATION_ENABLED` (and constructor parameter
     `request_recalibration_enabled` on `LiveForecastRuntime` / `service.py`
     config reading) with safe boolean parsing.
   - Add `SEF_REQUEST_RECALIBRATION_ENABLED: ${SEF_REQUEST_RECALIBRATION_ENABLED:-false}`
     to `src/docker-compose.yml` so production Compose deployments default to
     `false` without requiring manual `.env` edits.
   - Expose `request_recalibration_enabled` in `/health` JSON (`service.py` /
     `runtime.py`).
   - Update German help/API/handbook text if needed to mention that
     request-driven recalibration is decoupled and configurable via
     `SEF_REQUEST_RECALIBRATION_ENABLED`.
4. **Register & validate:**
   - Claim `BKL-053` in `BACKLOG.md` (`in-progress`, marker `BKL-054`), add
     `BEH-027` in `BEHAVIOUR.md` (marker `BEH-028`) with honest `Verified by`
     test links to the observable `/health` + no-fit `/api/v1/forecast` behaviour,
     and register `CHG-083` in `CHANGELOG.md`.
   - Update `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend tests, full frontend tests, frontend production build, and
     5 register-tooling tests (`pytest tools/`).
   - Update `workshop/WORKLOG.md` (`2026-11-15` daily entry + snapshot).

## Done criterion
- Fail-first -> PASS on all new `BKL-053` / `BEH-027` tests;
- Full backend, full frontend, frontend production build, and 5 register-tooling
  tests PASS;
- `BEH-027` registered with `0` uncovered BEH and only `CHG-004` orphan;
- `BKL-053` left `in-progress` for independent review (closed only after
  independent Reviewer PASS).
