# Handoff: smart-energy-forecast - workshop bootstrap + Gemini prework conformance program

## Project & entry
- Project: `apps/smart-energy-forecast` (NEW project, its OWN git repo:
  github.com/your-github-user/smart-energy-forecast - owner created the remote;
  the local directory is NOT yet a git repo).
- Read `workshop/handoff-coordinator.md` first (standing role), then
  `workshop/agent-roles.md` (roles, evidence rule), then this handoff.
- This is the program handoff for the whole bootstrap + conformance
  program; derive the dated per-unit handoffs from it
  (`workshop/handoff-template.md`).

## Situation (verified by the methods chat 2026-10-31, evidence)
- `apps/smart-energy-forecast/` contains ONLY `geminiPrework/` - no git,
  no template, no registers.
- Gemini prework (created online, outside the workshop):
  - 7 markdown docs (3,272 lines total):
    `01_Anforderungen_und_Datenquellen...md` (81),
    `02_Architektur_und_Fachkonzept...md` (212),
    `03_...Phase01_Requirements_und_Register...md` (216),
    `04_...Phase02_Architektur_und_Handoffs...md` (273),
    `05_...Unit02_Code_DB_und_Weather_Market_ETL.md` (614),
    `06_...Unit03_Unit04_VW_Connector_Profiler_ML_Forecaster.md` (821),
    `07_...Unit05_Unit06_LP_Optimizer_FastAPI_PWA_Docker.md` (1,055).
  - `geminiPrework/smart-ev-forecaster/` - raw code tree
    (backend/app/{api,connectors,db,forecasting,ingestion,optimizer},
    frontend/src, docker-compose.yml, 3 test_*.py files, .env.example).
  - `geminiPrework/wrongFormat/smart-ev-forecaster-code/` - the SAME
    tree but every file is a .docx (Google Drive export artifacts).
    Clarify once which source is authoritative (raw text preferred);
    do not carry .docx into the repo.
  - Filenames with spaces/brackets exist ('Dockerfile (Backend)',
    'Projektstatus und Anleitungen...') - normalize on takeover.
  - The Gemini docs already speak workshop language (REQ-###, phases,
    handoffs, evidence rule) but were NOT produced by our process -
    treat them as SOURCE MATERIAL, never as reviewed artifacts.

## The program (owner instruction 2026-10-31)
Build the workshop project structure, pre-fill it from the Gemini
material, then bring every phase 01-08 into workshop conformity - with
AT LEAST one takeover/adaptation AND one independent review per phase.
All log/register/steering files are created from day 1.

### Phase 0 - bootstrap (one unit, S)
1. Copy the project template from the BLUEPRINT repo
   (`olafs-ai-sw-workshop/workshop/_template-software-project/` - the
   complete reference incl. tools/build_index.py, query_graph.py,
   BACKLOG.md, BEHAVIOUR.md, next-free id markers, graph.bat). The
   private `workshop/_template-software-project/` is the SLIMMER
   variant without tools/ - do NOT use it for this bootstrap.
2. `git init`, connect the owner remote
   (github.com/your-github-user/smart-energy-forecast), first commit only with
   owner approval.
3. Fill `CLAUDE.md` + `README.md` from the Gemini vision (German prose
   is fine for the project vision; registers stay English per the
   language rule - project documents English).
4. `geminiPrework/` is NOT committed into the project repo - it is
   source material. Either move it to a repo-external location or keep
   it gitignored with a one-line pointer in README (owner preference:
   ask once at the start).
5. Sanity: `python tools/build_index.py` runs green on the template
   skeleton; `query_graph.py orphans` works.
Done: repo live on the owner remote, template committed, INDEX/
TRACEABILITY/graph.json generated, STATE.md phase 01.

### Phases 01-08 - per-phase units (takeover + review each)
Per phase, derive a dated handoff with this shape:
- **Takeover/adaptation unit (Author):** mine the Gemini docs for the
  phase's content, adapt it into the phase's register/artifact format
  (01: requirements.md with PLAIN-LANGUAGE statements + SEPARATE
  measurable acceptance criteria - skill testable-requirements section
  0 is binding here, the Gemini REQ texts need this pass;
  02: solution-concept + coverage table; 03: validation-concept;
  04: architecture + IF/SUB registers + allocation; 05: module-spec +
  TC allocation; 06: code + tests from the raw tree, normalized
  filenames; 07: integration; 08: system validation).
- **Review unit (Reviewer != Author, independent window):** verify
  against files (evidence rule), findings with location/why/fix. Phase
  01+02: OWNER content review is MANDATORY (agent-roles.md); phase 03+:
  independent review agent + owner gate verdict.
- **Registrar close:** CHG entry, STATE.md, INDEX/TRACEABILITY/graph
  rebuild; follow-ups as BKL rows (id from the next-free marker,
  incremented in the same edit); observable behaviour as BEH rows.
- Each handoff carries: `Artifact impact:` line, done criterion, abort
  condition, estimate block, write-scope.

### Standing rules for the whole program
- **Content-migration pattern (owner methods delta 2026-11-01), mandatory for phase 02 solution-concept, phase 04 architecture and phase 06 code takeover:** split every takeover into (a) mechanical 1:1 extraction (mechanical class; no splitting/rewording/improvement; `<UNRESOLVED: ...>` + OQ link where content does not fit) and (b) targeted marker judgement (standard/strong class with options). Preserve source over rewrite; every adaptation needs a one-line rule-based reason. Enforce ~2-minute per-element judgement time-box and a 50% coordinator checkpoint (mapped/total + marker count). Binding method: `workshop/handoff-template.md`, `workshop/skills/testable-requirements/README.md` section 0b, and `workshop/handoff-coordinator.md`.
- Evidence rule everywhere: "done" only with verifiable output.
- The Gemini code is UNVERIFIED until tests run - never claim the code
  works because the docs say so. Phase 06 includes a real test run.
- Gaps in the Gemini material are OQ/BKL items, not inventions to
  paper over. Abort condition per unit: <=3 targeted attempts on a
  named expectation, then STOP and report the gap.
- Every phase ends with a gate record in `reviews/`; baseline tags at
  the owner-gated phases (per workshop convention).
- Model classes: builds on standard (Kimi K3); reviews via the owner
  relay (external review class); the coordinator names the class in
  each handoff's estimate block.
- Estimated overall effort: L (multi-unit program, days). Token cost
  order of magnitude: tens of EUR across the program (estimate).

## Coordinator handoff file for this project
Write and maintain `workshop/handoff-coordinator-sef-current.md`
(project suffix - the existing handoff-coordinator-current.md belongs
to the geo-knowledge-guide coordinator and is theirs). At every window
switch: archive dated under `workshop/archive/coordinator-handoffs/`
with the `sef` marker in the name.

## First action after the owner go
1. Read the standing coordinator handoff + this handoff.
2. Present the situation picture (5-10 lines) to the owner, including
   the phase-mapping plan (which Gemini doc feeds which phase) and the
   open questions (docx handling, geminiPrework location).
3. On owner go: dispatch phase 0 (bootstrap) as the first dated unit.
