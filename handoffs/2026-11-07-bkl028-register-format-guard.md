# Handoff: BKL-028 port register table format guard

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner/Methods directive 2026-11-07.
- Source of truth to port: `olafs-ai-sw-workshop/workshop/_template-software-project/tools/build_index.py::check_register_table_format` (Blueprint 5d7cd22).
- Current SEF parser has `check_next_free_markers` but no table-format guard.
  Owner twice hit blank lines after the Markdown header separator rendering
  register rows as raw pipe text. This is TOOLING only, one change type/commit.
- Current HEAD d11590b plus uncommitted reviewed BKL-027 solar algorithm work;
  preserve it and do not include solar files in this unit/commit.

## Task
1. Port `check_register_table_format` faithfully into SEF `tools/build_index.py`:
   warn on blank/gap immediately after header separator and blank lines inside
   the table; WARNING only, never hard fail; missing file/separator tolerated.
   Call it for BACKLOG.md and BEHAVIOUR.md beside the existing marker check.
2. Add focused automated regressions using temporary register files/ROOT and
   captured stderr: valid table no warning, post-separator blank warns, internal
   blank warns, missing file/separator no warning. Do not modify real registers
   for the test. Keep implementation standard-library only.
3. Run the new test in CI with a minimal validator-related command addition;
   no unrelated workflow changes. Verify real BACKLOG/BEHAVIOUR currently emit
   no such warning and generated files remain reproducible.
4. Register BKL-028 from the current marker and increment to BKL-029 in the
   same edit. No BEH row because parser tooling is not product behavior. Close
   locally with CHG-053 after independent review; do not mix with BKL-027.

Done criterion: regression tests prove broken/valid/missing cases, CI invokes
them, full relevant local checks and build_index PASS, graph 0 uncovered BEH/
only known CHG-004, independent review PASS. Actual GitHub run after Owner push
is separately verified.

**Artifact impact:** updates `tools/build_index.py`, new focused tooling test,
CI invocation and BKL/CHG/STATE. No BEH: no observable UI/API/product change.

Abort condition: <=3 targeted attempts per test/tooling failure then STOP with
exact evidence. No validator hard-fail expansion, unrelated parser refactor,
solar changes, deployment or commit/push.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-2 including independent review (estimate).
- Server cost: EUR 0 locally; existing GitHub CI after push.
- Uncertainty: minimal; port plus temp-file stderr tests.
- Model class: mechanical/standard implementation; independent standard review.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second, reviewer != author.
- Write only `tools/build_index.py`, one focused `tools/test_build_index.py`,
  validator-related line(s) in `.github/workflows/ci.yml`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`,
  `graph.json`, this handoff, `reviews/2026-11-07-bkl028-review.md`
  (Reviewer only), WORKLOG at close.
- Do not edit backend/frontend/solar/runtime files or BKL-027 handoff/review.

## Closing
- Report exact tests/warnings/CI command/graph, actual effort and commit draft
  `Add register table format guard`. Reviewer verifies faithful port and that
  the original blank-line defect is actually caught without false hard failure.

## Author/Registrar completion (2026-11-07)
- BKL-028 is locally closed with CHG-053 and removed from the open register;
  next-free markers are BKL-029/BEH-022 and next change is CHG-054. BKL-027
  remains open and its reviewed solar/backend changes were not edited.
- Fail-first: five AttributeError instances because the guard was absent.
  Final `python -m unittest tools/test_build_index.py`: 5 tests PASS. Ruff
  import check and editor diagnostics for both tooling files PASS.
- CI invokes only `python -m unittest tools/test_build_index.py` for this
  tooling regression, immediately before register regeneration.
- Two real `python tools/build_index.py` runs emitted no table-format warning
  and produced identical SHA-256 hashes for INDEX.md, TRACEABILITY.md and
  graph.json. Final graph: 194 nodes/1,142 edges; 0 uncovered BEH; only the
  known CHG-004 orphan. Backlog query: BKL-002/003/005/023/027 only.
- Actual effort: within the S estimate (<1 h); server cost EUR 0. No product,
  solar, backend, frontend or runtime edit; no BEH row; no commit/push/deploy.
- Independent review and actual GitHub Actions verification after Owner push
  remain pending. Commit draft: `Add register table format guard`.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY.** Independent final PASS after removing an accidental
  CHG-053->CHG-052 relation and adding only honest TC-001..018 validation-asset
  links. Five tooling regressions PASS, CI invokes them, real tables no warning.
  Graph 194/1142, 0 uncovered BEH, only CHG-004. BKL-028 closed; next-free 029.
