# Handoff: BKL-024 lean GitHub Actions CI

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested fixing missing CI on
  2026-11-07. No `.github/workflows` exists at entry.
- M-006: one small deterministic workflow, no deployment, services, matrix,
  containers, paid providers or heavy quality gates.
- Current local suites: backend 49, frontend 13, production build PASS.
  Backend test extra is `src/backend/pyproject.toml [project.optional-dependencies] test`;
  frontend has package-lock and Vitest scripts. Graph generated files are tracked.

## Task
1. Add `.github/workflows/ci.yml` for pushes to main, pull requests and manual
   dispatch on ubuntu-latest with Python 3.12 and Node 20.
2. Use a single lean job (or clearly necessary steps only):
   - checkout; setup Python/Node with built-in dependency caching where reliable;
   - install backend with its `test` extra; run full backend pytest;
   - `npm ci`; run full Vitest with bounded single-worker flags proven for this
     project (`--run --maxWorkers=1 --minWorkers=1`); run production build;
   - regenerate INDEX/TRACEABILITY/graph and fail if generated files drift;
     run behaviour-uncovered and orphan queries. Known CHG-004 orphan remains
     informational, not a new hard failure. No live provider calls.
3. Add a concise CI section/badge to the project README only if useful and
   correct for the actual repository `your-github-user/smart-energy-forecast`.
4. Register BKL-024 from the current marker and increment to BKL-025 in the
   same edit. No BEH row: CI is not observable product behaviour. At local close
   delete BKL-024 and record CHG/STATE; actual GitHub Actions activation/green
   run remains pending until Owner commit/push and must not be claimed early.

Done criterion: workflow statically reviewed for correct paths/commands and all
constituent local checks PASS; graph 0 uncovered BEH/only known CHG-004;
independent review PASS. After a later Owner push, Coordinator must check
`gh run list`/watch and treat red main as critical path.

**Artifact impact:** new `.github/workflows/ci.yml` and README CI documentation;
BKL/CHG/STATE. No BEH because no product/API/UI behaviour changes.

Abort condition: <=3 targeted attempts per local command/tooling failure then
STOP with exact evidence. Do not add actions/services to solve transient local
issues. GitHub live-run verification after push gets <=3 bounded status/fix
rounds and a separate report; no endless watch/nanny loop.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-3 including independent review (estimate).
- Server cost: GitHub hosted minutes unknown/free-tier dependent; no VPS/Pi cost.
- Uncertainty: action/cache syntax can only be proven after Owner push.
- Model class: standard implementation; independent standard review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second, reviewer != author.
- Write only `.github/workflows/ci.yml`, `README.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`,
  `graph.json`, this handoff, `reviews/2026-11-07-bkl024-review.md`
  (Reviewer only), `workshop/WORKLOG.md` at close.
- No backend/frontend product changes, provider calls, deployment, commit/push.

## Closing
- Report exact local commands/results, workflow behavior and post-push check
  required, actual vs estimate and commit draft. Reviewer inspects actual YAML,
  cache/path correctness and absence of secrets/live calls/over-engineering.

## Author/Registrar completion (2026-11-07)
- Added the single lean job exactly as scoped and the repository-correct README
  badge/CI section. BKL-024 is removed, CHG-047/STATE are current, next-free
  BKL-025/BEH-019 are unchanged, and no BEH row or product change was made.
- `src/backend`: `.venv-sef/Scripts/python -m pytest` -> **49 passed**, one
  StarletteDeprecationWarning, 87.45 s.
- `src/frontend`: `npm test -- --run --maxWorkers=1 --minWorkers=1` -> **13
  passed** in 6.87 s; `npm run build` -> **PASS**, 608 modules in 27.08 s with
  the existing chunk-size warning. `npm ci` -> **PASS**, 191 packages; npm
  reported 4 moderate/1 high/2 critical dependency audit findings, not changed
  in this tooling-only unit.
- Backend install evidence: direct local `python -m pip install ".[test]"`
  encountered setuptools' `['app', 'var']` flat-layout error because the
  ignored runtime `var/` directory exists only in this working tree. A bounded
  clean-source-copy retry of the same install with `[test]` -> **PASS**; the
  fresh GitHub checkout has no runtime `var/`. No pyproject/product change was
  made to hide this local artifact.
- Project root: `python tools/build_index.py` -> **PASS**, graph **184 nodes /
  1,048 edges**; `python tools/query_graph.py uncovered --type behaviour` ->
  **0**; `python tools/query_graph.py orphans` -> only known **CHG-004**.
  Repeated generation plus SHA256 manifest diff -> **no drift**. YAML safe-load
  and `git --no-pager diff --check` -> **PASS** (line-ending warnings only).
- Actual effort: S (<1 h), token cost not measured, local/server cost EUR 0;
  GitHub hosted minutes remain unknown until activation. Commit draft: `Add
  lean GitHub Actions CI`.
- **Pending:** independent review; after Owner commit/push use `gh run list
  --workflow ci.yml --limit 1` and inspect/watch that run. No GitHub activation
  or green run is claimed. No commit/push/deploy/live provider call was made.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY.** Independent review PASS; CHG-047/BKL-024 close and
  registers consistent. Actual Actions activation/green run remains pending
  Owner push and is a mandatory post-push check.

## Actual CI/deployment verification (2026-11-07, CHG-049)
- CI commit 0d99977 and subsequent product HEAD 20ac58b are pushed. Independently
  queried run 42399190112 on 20ac58b420067cd0fbeb011c834abdf51b161c04 is
  `completed/success`; the ci job ran 1m8s. Backend/frontend tests, production
  build, register regeneration, generated-file check and graph checks all have
  green steps; only runner deprecation notices were reported.
- The same full HEAD is deployed on the clean Pi clone with backend healthy and
  frontend up. No CI or product-code change was made by this registration.
