# Handoff: smart-energy-forecast - phase 0 workshop bootstrap

## Unit state (Coordinator, 2026-11-01)
- done: BLUEPRINT bootstrap, source-ignore protection, local git/remote setup, register adaptation, generated index/graph, and Coordinator evidence check.
- done: independent review PASS with no findings (`reviews/2026-11-01-phase-00-bootstrap-review.md`).
- completed: owner-approved initial project commit `a580730885aced60104d45ec20d9e3b4e5d3dd10` pushed to `origin/main` on 2026-11-01; local, upstream, and remote hashes match.
- status: COMPLETED. This completion note itself remains uncommitted until separately approved.
- owner approval: initial project commit and push approved 2026-11-01.
- closure verification: status-neutral pre-commit updates to `STATE.md`, `README.md`, and `CHANGELOG.md` re-verified PASS by the same independent reviewer.
- commit-gate fix: normalized generated INDEX EOF in `tools/build_index.py`, regenerated `INDEX.md`/`graph.json`, and re-verified PASS with the same reviewer; no product behaviour impact.
- evidence: bootstrap base `c8782f3`; pushed closure commit `a580730`; all 30 template files present; `build_index.py` and `query_graph.py orphans` exit 0; `gh run list` reports no runs found.
- blockers: none.
- cost so far: build ~8 min; review S (<1 h); server EUR 0; actual token billing unavailable.

## Project & entry
- Project: `apps/smart-energy-forecast` (new project, own git repository).
- Read `apps/smart-energy-forecast/handoffs/2026-10-31-workshop-bootstrap.md` for the binding program. There is no project `STATE.md` yet; do not read another project's registers.
- Authoritative template: `olafs-ai-sw-workshop/workshop/_template-software-project/` (BLUEPRINT, including `tools/`). Do NOT use the slimmer private `workshop/_template-software-project/`.
- Source material: `apps/smart-energy-forecast/geminiPrework/`. The owner decided on 2026-10-31: raw Markdown/code is authoritative; `wrongFormat/` DOCX/ZIP exports are not project sources and must not enter the repository. Keep `geminiPrework/` in place, gitignore it, and point to it from `README.md`.

## Task
1. Copy the complete BLUEPRINT template contents into the project root, preserving the existing `handoffs/` directory and leaving `geminiPrework/` untouched. Normalize only project-template artifacts in this unit; do not import or normalize the Gemini raw code tree yet.
2. Add `/geminiPrework/` to `.gitignore`. Verify that neither the source tree nor any DOCX/ZIP artifact is reported as a committable untracked file.
3. Initialize git on `main` and connect `https://github.com/your-github-user/smart-energy-forecast.git` as `origin`. Fetch and inspect the existing remote history before establishing the local branch. Remote `main`/`HEAD` was `c8782f38388c125573d41713085d017d7f669401` at handoff creation. Preserve this history and reconcile any pre-existing remote files without deleting owner content; do not commit, push, or tag.
4. Adapt `CLAUDE.md` and `README.md` from the Gemini vision in source docs 01 and 02. Project documents are English. State that the Gemini material is unreviewed source material, raw text/code is authoritative, `geminiPrework/` is local-only, and `wrongFormat/` is excluded.
5. Remove or replace template placeholder identity/state as appropriate for this project without inventing requirements or product decisions. As Registrar, prepare the phase-0 CHG entry and set `STATE.md` to phase 01, with counts derived from the actual registers and the next action set to phase-01 takeover/adaptation. Keep owner approvals/commit pending explicit.
6. Run `python tools/build_index.py` from the project root and then `python tools/query_graph.py orphans`. Ensure `INDEX.md`, `TRACEABILITY.md`, and `graph.json` are generated. Report exact command outcomes and `git status --short --branch` plus `git remote -v` and local/remote HEAD evidence.

Done criterion: the complete BLUEPRINT skeleton is present with its tools; `CLAUDE.md`, `README.md`, `.gitignore`, `STATE.md`, and the initial change/register state are adapted; `geminiPrework/` is ignored and unmodified; local git is connected to and based on the preserved remote `main`; index/graph generation and `query_graph.py orphans` run green; all work remains uncommitted for owner approval; the completion report includes evidence and a commit-message draft.

**Artifact impact:** updates: `.gitignore`, `CLAUDE.md`, `README.md`, `STATE.md`, `CHANGELOG.md`; new generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`. No observable product behaviour and no BEH row: this unit only bootstraps the workshop skeleton and explicitly does not import product code.

Abort condition: for each concrete external/tool expectation (remote fetch/history inspection, template copy, index build, graph query), make at most 3 targeted attempts. If still blocked, STOP and report the exact gap and partial state; do not reformulate indefinitely, delete remote/local owner content, or commit a partial bootstrap.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-3 (estimate, order of magnitude).
- Server cost: EUR 0 (local work plus read-only remote fetch).
- Uncertainty: pre-existing remote files may require careful reconciliation; template scripts may expose local Python/tool assumptions.
- Model class: standard.

## Your role(s)
- Author/File-Holder for the bootstrapped project files.
- Registrar for the initial `CHANGELOG.md`, `STATE.md`, generated index/traceability/graph state, and register-currency check.
- Reviewer: a separate independent reviewer after the build; you do not review your own work.
- Coordinator maintains the dated handoff, coordinator-current handoff, and `workshop/WORKLOG.md`.

## Write-scope (only these files)
- `apps/smart-energy-forecast/` template and generated project artifacts, including `.gitignore`, `.git/`, and root registers.
- Everything under `apps/smart-energy-forecast/geminiPrework/` is read-only and must remain in place.
- Everything under `apps/smart-energy-forecast/handoffs/` is read-only for this unit.
- Everything outside `apps/smart-energy-forecast/` is read-only.

## Rules
- Follow `workshop/agent-roles.md`: evidence rule, one editor per file, reviewer != author.
- Do not commit, push, tag, or change the remote without explicit owner approval.
- Do not import Gemini product code or treat Gemini statements as reviewed requirements. Gaps are findings/OQ/BKL candidates, not material for invention.
- Use the template's next-free ID markers for any genuinely surfaced follow-up; do not create placeholder backlog items merely to populate registers.
- Keep the source material and all DOCX/ZIP files out of git. Do not use `> nul` redirects.
- Chat language German; project documents English.
- At close, report actual vs estimate, files changed, validation output, open findings, deferred owner items, and a concise commit-message draft. The Coordinator performs the completion check and updates workshop steering records.
