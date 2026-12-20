# Phases 02-08 Adaptation Plan

- Date: 2026-11-01
- Role: Researcher/Planner; Author of this plan only
- Status: PROPOSED EXECUTION PLAN - no fixes executed, no content decided, no gate verdict
- Binding inputs: `reviews/2026-11-01-transfer-consistency-review.md` and the mapping table in `handoffs/2026-11-01-phases-02-08-content-migration.md`
- Baseline constraint: Phase 01 is Owner-gated; REQ-001..REQ-030 and DEC-003..DEC-009 remain authoritative unless the Owner explicitly approves a change through change control.

## 1. Triage of the review findings

### 1.1 Exactly-once triage

Each finding has exactly one bucket. An execution unit may contribute to a finding assigned to another phase, but this does not create a second triage assignment.

| Finding | Bucket | Planned disposition |
|---|---|---|
| F-01 | **(a) Mechanical fixes** | Reconcile all 28 unmapped source sections into explicit targets or reviewable exclusions in U02.1; repeat the mechanical census. |
| F-02 | **(a) Mechanical fixes** | Assign one authoritative V-model target to each of the 14 duplicated sections in U02.1; replace secondary copies with references during the phase units. |
| F-03 | **(a) Mechanical fixes** | Add the workshop-format concept structure and REQ-to-SC coverage/deferral treatment in U02.2/U02.3, including binding REQ-023. The gated requirement text is not rewritten. |
| F-04 | **(b) Owner content options** | Keep source technologies and deployment statements qualified as proposals; Owner selects the OQ-009..OQ-012 options in decision topic D-01 before a chosen concept or architecture treats them as commitments. |
| F-05 | **(b) Owner content options** | Owner selects recommendation-only scope, a disabled experimental remnant, or an explicit requirements/DEC change in D-02; downstream artifacts then follow that verdict. |
| F-06 | **(a) Mechanical fixes** | Build conformant SUB-###/IF-### registers, traced sub-requirements, complete interface contracts and the exact machine-readable allocation table in U04.1. |
| F-07 | **(a) Mechanical fixes** | Preserve an explicit legacy-to-baseline mapping in U03.1 and create current, reviewed REQ/SUB-bound module test cases in U05.1; never reinterpret legacy numbers mechanically. |
| F-08 | **(a) Mechanical fixes** | Normalize both flagged filenames and reconcile the zero-byte backend Dockerfile status in U06.1; real build proof remains with U07.1. |
| F-09 | **(c) Deferred / later phase** | Deferred to Phase 06 (U06.2): executable recovery and module tests require approved module specifications first; the present three test files are not evidence of passing code. |
| F-10 | **(c) Deferred / later phase** | Deferred to Phase 07 (U07.1): real Compose seams and interface-interaction results require working modules first. |
| F-11 | **(c) Deferred / later phase** | Deferred to Phase 08 (U08.2): current REQ results require the integrated build and actual validation runs; Owner sign-off remains separate. |
| F-12 | **(a) Mechanical fixes** | Translate each phase artifact in its dedicated mechanical language unit after provenance and content placement are settled, without silent content changes. |

**Triage totals:** (a) **7** findings; (b) **2** findings; (c) **3** findings; total **12/12**.

### 1.2 Binding count and hygiene corrections

- The existing mapping table contains **21 rows, not 22**: phase 02=3, 03=2, 04=3, 05=4, 06=5, 07=2, 08=2. The earlier 22-row statement is corrected. This count does **not** demonstrate source completeness: the review counted 66 source sections, of which only 24 are mapped exactly once, 28 are unmapped and 14 are duplicated. After reconciliation the row count may change; **66/66 exactly-once section disposition**, not preservation of 21 rows, is the done criterion.
- Filename hygiene item 1: `src/Projektstatus und Anleitungen - Smart EV Forecaster` contains spaces.
- Filename hygiene item 2: `src/backend/Dockerfile (Backend)` contains spaces and brackets and is zero bytes; it must not be presented as the working `src/backend/Dockerfile` merely by renaming it.
- The transfer completion note also records that transfer artifacts, handoffs and `src/` changes remain intentionally uncommitted pending independent review and Owner go. This planning unit does not alter that state.

### 1.3 F-01 disposition plan for all 28 unmapped sections

These are planned provenance/V-model placements, not product-content decisions. U02.1 must record them explicitly and verify the result mechanically. A legacy register or requirement section used as source input does not become a second authoritative current register.

| Source section(s) | Count | Explicit target or exclusion | Reviewable rationale |
|---|---:|---|---|
| Document 03, section 1 `Projekt-Kontext & Steuerung` | 1 | Phase 02 `solution-concept.md`, source-context input | Context informs the concept; it does not override the gated baseline. |
| Document 03, section 2 `Testbare Anforderungen`, including its ten legacy requirement subsections | 11 | Phase 03 `validation-concept.md`, explicitly labelled legacy-to-baseline mapping input | Preserves validation provenance without reusing legacy REQ meanings as current REQ-001..REQ-030. |
| Document 03, section 3 container `Projekt-Register` | 1 | Phase 04 `architecture.md`, provenance heading/reference only | Children retain their separate authoritative targets; the container is not a new register. |
| Document 03, section 3.1 `Architekturentscheidungen` | 1 | Phase 02 evaluated-options record | Source DECs are proposals and option history, not accepted current DECs. |
| Document 03, section 3.3 `Offene Fragen` | 1 | Phase 02 evaluated-options record | Source options inform existing OQs; current `OPEN-QUESTIONS.md` remains authoritative. |
| Document 03, section 4 `Projekt-Backlog` | 1 | **Explicit exclusion from current phase artifacts**, retained in the reconciled mapping as historical source status | Current `BACKLOG.md` and gated releases remain authoritative; legacy DONE/OPEN claims are not imported as current status. |
| Document 04, section 4 container `Verbindliche Coordinator-Handoffs` | 1 | Phase 05 `module-specification.md`, historical handoff provenance | Keeps the handoff collection coherent without treating source instructions as current assignments. |
| Document 04, Handoff 1 `Phase01-02_Bootstrap-and-Registers` | 1 | Phase 05 `module-specification.md`, historical handoff provenance | Completes the source handoff set; Handoffs 2-6 retain their existing Phase 05 target. |
| Document 05, section 1 `Register-Update: Owner-Entscheidungen` | 1 | Phase 02 evaluated-options record, labelled source history | No source Owner label is accepted as a current Owner verdict. |
| Document 05, sections 2, 3 and 4 (`Implementierung SUB-02`, `SUB-01/IF-01`, `SUB-01/IF-02`) | 3 | Phase 06 `module-design-and-test.md` and approved implementation input | Implementation detail belongs to module design/test, after current specifications exist. |
| Document 06, sections 1, 2 and 3 (vehicle connector, profiles, forecast engine) | 3 | Phase 06 `module-design-and-test.md` and approved implementation input | Same implementation placement; current REQ/SUB/IF bindings come from Phases 01/04/05. |
| Document 07, sections 1, 2 and 3 (optimizer, FastAPI backend, PWA) | 3 | Phase 06 `module-design-and-test.md` and approved implementation input | Same implementation placement; active-control material remains subject to D-02. |
| **Total** | **28** | **27 targeted + 1 explicit exclusion** | No source section is silently dropped. |

### 1.4 F-02 authoritative targets for all 14 duplicated sections

| Source section(s) | Count | Authoritative target | Secondary-copy treatment |
|---|---:|---|---|
| Document 02, section 2 subtree: nine headings | 9 | Phase 02 `solution-concept.md` | Phase 05 replaces the copied concept subtree with references and derives current SUB specifications from Phase 04. |
| Document 03, section 3.4 `Initiale Testfälle` | 1 | Phase 05 current module test-case design, with legacy mapping | Phase 03 retains only the system-validation strategy and references; no legacy TC row is treated as currently bound. |
| Document 04, sections 2 and 2.1 (persistence architecture/schema) | 2 | Phase 04 `architecture.md` | Phase 05 references the architecture and specifies modules without duplicating the architecture source. |
| Document 07, section 5 (module verification suite/release claims) | 1 | Phase 06 `module-design-and-test.md` | Phase 07 references module evidence and adds distinct interface-interaction tests; legacy release claims stay unverified history. |
| Document 07, section 6 (legacy backlog/traceability status) | 1 | Phase 08 `system-validation.md`, labelled legacy source history | Phase 07 removes the duplicate status copy and references actual module/integration evidence. |
| **Total** | **14** | **One authoritative target per source heading** | U02.1 and the affected phase units rerun both-direction checks. |

## 2. Per-phase execution plan

### 2.1 Common sequencing and close rules

1. Execute in the listed order. A dependent phase starts only after the preceding phase's independent review and **Owner gate verdict**. D-01/D-02 and other existing OQs required by a phase must follow the Owner decision loop; no agent fills an open content choice silently.
2. **One editor per file at a time.** All register-touching units are sequential. Reviewers are independent of the artifact Authors and write only their review record.
3. `Write-scope` entries below are additive to the **common Registrar close scope**: `CHANGELOG.md` for the unit entry and, only after a register/coverage/allocation/BEH change, generated `INDEX.md`, `TRACEABILITY.md` and `graph.json`. Generated files are refreshed only by `python tools/build_index.py`, never hand-edited. `STATE.md` is updated only by the assigned Registrar/Coordinator when actual state changes, not in anticipation of a gate.
4. After every register touch, `python tools/build_index.py` must exit 0 and its counts must be checked against the unit's done criterion. External review unavailability is reported to the Owner; no fallback is silently represented as external/model-diverse review.
5. Any unit that changes observable behaviour has a **BEH-row duty**: update `BEHAVIOUR.md` in the same unit, allocate the next-free BEH ID and increment the marker atomically, link current REQ/BKL IDs and a verifying test, delete removed-behaviour rows with the closing CHG, then run the build and `python tools/query_graph.py uncovered --type behaviour`. Documentation-only, migration and review units have no BEH row unless they separately change observable behaviour.
6. Estimates are relative effort classes: **S** small, **M** medium, **L** large/high-uncertainty. They are planning estimates, not elapsed-time claims. No unit includes a commit, push, tag or Owner gate verdict; those require separate approval.

### 2.2 Phase 02 - Solution Concept

#### U02.1 - Reconcile exactly-once source mapping (F-01, F-02)

- **Goal:** Apply the section 1.3/1.4 dispositions to the mapping record without changing product content.
- **Done criterion:** The mapping/disposition record accounts for all 66 source sections exactly once: 0 unmapped, 0 duplicated; all 28 prior omissions have a target/exclusion and all 14 prior duplicates have one authoritative target. Repeat A-to-B and B-to-A mechanical checks and retain the corrected historical fact that the pre-reconciliation table had 21, not 22, rows.
- **Estimate / model class:** **M / mechanical** (content-migration reconciliation).
- **Write-scope:** `handoffs/2026-11-01-phases-02-08-content-migration.md`; common close. No phase artifact or product register edits.
- **Artifact impact:** updates the transfer mapping/disposition record and unit CHG only; no product behaviour and no BEH row.
- **BEH-row duty:** None; no observable behaviour changes.

#### U02.2 - Build evaluated-options record and coverage skeleton (F-03, F-04, F-05)

- **Goal:** Restructure the transferred material into an evaluated-options proposal, label unapproved technology/deployment and active-charging material, and prepare traceability without choosing an option.
- **Done criterion:** The concept contains substantive `SC 3.x` sections and a machine-readable coverage table covering every one of the 29 R1/R2 requirements or an explicit baseline-consistent deferral, plus explicit binding REQ-023 treatment. Every coverage row points to a section that actually addresses the REQ. OQ-009..OQ-012 remain visibly open, stale source DEC references are corrected as references (not new decisions), and the active-control conflict is marked for D-02 rather than resolved by the Author.
- **Estimate / model class:** **M / standard**.
- **Write-scope:** `02-solution-concept/solution-concept.md`; common close. No DEC/OQ/REQ edits in this proposal unit.
- **Artifact impact:** updates the proposed solution concept, coverage-derived generated outputs if applicable and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None; this is a proposal, not implemented behaviour.

#### U02.3 - Incorporate Owner verdicts and finalize the concept proposal for review

- **Goal:** Apply D-01/D-02 and any other separately decided concept OQs exactly as recorded by the Owner; preserve rejected alternatives.
- **Done criterion:** The chosen-concept record matches the new accepted DEC(s), rejected alternatives remain documented, all coverage/deferral rows still resolve, and no open source choice is worded as an Owner commitment. If and only if the Owner changes scope, the affected gated REQ/DEC/release artifacts carry the explicit superseding/change relation; otherwise those baselines are byte-for-byte outside this unit's edit scope.
- **Estimate / model class:** **M / standard**.
- **Write-scope:** `02-solution-concept/solution-concept.md`, `DECISIONS.md`, `OPEN-QUESTIONS.md`; `01-requirements/requirements.md` and `RELEASES.md` only under an explicit Owner scope-change verdict; common close.
- **Artifact impact:** updates concept and approved decision/question registers, generated trace outputs and CHG; conditional requirement/release impact only after Owner change approval; no direct observable behaviour change and no BEH row.
- **BEH-row duty:** None at concept stage; implementation units carry the later behaviour duty.

#### U02.4 - Translate the Phase 02 artifact (F-12)

- **Goal:** Convert substantive German prose to English after mapping and content placement stabilize.
- **Done criterion:** Phase 02 substantive project prose is English; technical identifiers, commands and necessary source titles/references are preserved, and a source-to-target spot check finds no scope, threshold or decision change introduced by translation.
- **Estimate / model class:** **S / mechanical**.
- **Write-scope:** `02-solution-concept/solution-concept.md`; common close.
- **Artifact impact:** language-only update to the Phase 02 artifact and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

#### U02.5 - Independent Phase 02 review and Owner-gate preparation

- **Goal:** Verify F-01..F-05 dispositions relevant to the concept and the four formal gate criteria.
- **Done criterion:** A new independent review record cites mechanical coverage evidence, checks each referenced SC section for substance, reports every finding with location/impact/suggested fix, leaves the Owner verdict blank, and records any protocol/model-route deviation honestly. The Author does not edit the review record.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 02 record under `reviews/`; common close. Reviewer has no artifact patch scope.
- **Artifact impact:** adds the Phase 02 review/gate-preparation record and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

### 2.3 Phase 03 - Validation Concept

#### U03.1 - Create current validation strategy and legacy REQ mapping (F-07)

- **Goal:** Define how the integrated system will be validated against the gated requirements and preserve the ten legacy TCs as explicit source history rather than current bindings.
- **Done criterion:** The validation strategy maps every baselined REQ-001..REQ-030 to a current validation treatment or an explicit baseline-consistent release/deferral treatment, including REQ-023; all ten legacy TCs have an explicit mapping/disposition with no numeric legacy-to-current assumption; validation methods have decidable evidence and unresolved quality-threshold choices remain assigned to their existing OQ/Owner loop.
- **Estimate / model class:** **M / standard**.
- **Write-scope:** `03-validation-concept/validation-concept.md`; common close. No current TC or REQ renumbering in other files.
- **Artifact impact:** updates the validation concept and CHG, with generated outputs if machine-readable coverage changes; no product behaviour and no BEH row.
- **BEH-row duty:** None.

#### U03.2 - Translate the Phase 03 artifact (F-12)

- **Goal:** Translate substantive German source prose without changing validation meaning or legacy identifiers.
- **Done criterion:** Substantive project prose is English; the legacy mapping, REQ IDs, thresholds and evidence criteria are unchanged by translation.
- **Estimate / model class:** **S / mechanical**.
- **Write-scope:** `03-validation-concept/validation-concept.md`; common close.
- **Artifact impact:** language-only Phase 03 update and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

#### U03.3 - Independent Phase 03 review and Owner-gate preparation

- **Goal:** Review requirement coverage, decidable validation evidence and legacy/current separation.
- **Done criterion:** An independent record checks every REQ mapping and all ten legacy dispositions, lists findings with evidence, leaves the Owner verdict blank and identifies any unresolved validation-threshold decision explicitly.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 03 record under `reviews/`; common close; no artifact patch scope.
- **Artifact impact:** adds the Phase 03 review record and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

### 2.4 Phase 04 - Architecture

#### U04.1 - Build conformant registers, contracts and allocation (F-04, F-05, F-06)

- **Goal:** Decompose the Owner-approved concept into single-responsibility submodules and complete interfaces using only accepted technology/scope decisions.
- **Done criterion:** Every SUB-### has one non-shared responsibility; every IF-### names parties, typed data shapes/units/encodings, error/empty/partial cases and versioning; every sub-requirement names a current parent REQ; the allocation header is exactly `| REQ-### | SUB-### | IF-### |` with IDs only. The set of allocated parent REQs equals REQ-001..REQ-030, all referenced SUB/IF IDs exist, no unreasoned double allocation exists, and recommendation-only scope is preserved unless D-02 explicitly changed it. `python tools/build_index.py` exits 0 with nonzero IF/allocation counts and no missing-ID/orphaned-allocation warning.
- **Estimate / model class:** **L / standard**.
- **Write-scope:** `04-architecture/architecture.md`; common close. No retroactive REQ/DEC edits.
- **Artifact impact:** updates architecture, allocation-derived `TRACEABILITY.md`/`graph.json`/`INDEX.md` and CHG; no direct observable behaviour and no BEH row.
- **BEH-row duty:** None at architecture stage.

#### U04.2 - Translate the Phase 04 artifact (F-12)

- **Goal:** Translate substantive German prose while preserving contracts and parser-sensitive tables.
- **Done criterion:** Substantive project prose is English; all IDs, allocation cells, field names, units and contract semantics are unchanged, and the build still exits 0 with the same allocation coverage.
- **Estimate / model class:** **S / mechanical**.
- **Write-scope:** `04-architecture/architecture.md`; common close.
- **Artifact impact:** language-only architecture update, regenerated outputs if touched and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

#### U04.3 - Independent Phase 04 review and Owner-gate preparation

- **Goal:** Check the architecture before implementation, including no orphans/no drops and complete contracts.
- **Done criterion:** An independent record mechanically verifies allocation coverage and ID validity, reviews every IF contract and carried Phase 01/02 action, records findings and leaves the Owner verdict blank.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 04 record under `reviews/`; common close; no artifact patch scope.
- **Artifact impact:** adds the Phase 04 review record and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

### 2.5 Phase 05 - Module Specification and Test-Case Design

#### U05.1 - Specify modules and create current test cases (F-05, F-07)

- **Goal:** Replace copied concept/implementation fragments with current SUB specifications and design tests before code.
- **Done criterion:** Every current SUB-### has a specification; every sub-requirement has at least one TC-### with current reviewed REQ/SUB/IF links and decidable expected evidence; `05-module-specification/test-cases.md` exists; all ten legacy TCs retain explicit mapping/disposition; no legacy binding is silently reused; active start/stop behaviour is excluded unless the Owner approved a baseline change. A mechanical cross-check finds no reference to nonexistent current IDs.
- **Estimate / model class:** **L / standard**.
- **Write-scope:** `05-module-specification/module-specification.md`, `05-module-specification/test-cases.md`; common close.
- **Artifact impact:** adds/updates module specifications and current TC allocation, generated trace outputs and CHG; no implementation behaviour and no BEH row.
- **BEH-row duty:** None before implementation.

#### U05.2 - Translate the Phase 05 artifacts (F-12)

- **Goal:** Translate substantive German prose after current bindings stabilize.
- **Done criterion:** Both Phase 05 artifacts use English substantive prose; IDs, test inputs/expected results and links are unchanged, and the current-ID cross-check still passes.
- **Estimate / model class:** **S / mechanical**.
- **Write-scope:** `05-module-specification/module-specification.md`, `05-module-specification/test-cases.md`; common close.
- **Artifact impact:** language-only Phase 05 updates, generated outputs if touched and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

#### U05.3 - Independent Phase 05 review and Owner-gate preparation

- **Goal:** Verify specification completeness and test coverage before code recovery/implementation.
- **Done criterion:** An independent record checks each SUB and sub-requirement, every TC binding and all ten legacy mappings, records findings with evidence and leaves the Owner verdict blank.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 05 record under `reviews/`; common close; no artifact patch scope.
- **Artifact impact:** adds the Phase 05 review record and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

### 2.6 Phase 06 - Module Design and Test

#### U06.1 - Normalize both filename hygiene items (F-08)

- **Goal:** Normalize `src/Projektstatus und Anleitungen - Smart EV Forecaster` and `src/backend/Dockerfile (Backend)`, including honest treatment of the latter's zero-byte content.
- **Done criterion:** Both original non-normalized paths are absent; all transferred filenames contain no spaces or brackets; references use the normalized paths; the zero-byte backend artifact is not represented as a working Dockerfile; the intended backend/frontend build-file gap is explicitly carried to U07.1. A tree/hygiene check and reference grep confirm the result.
- **Estimate / model class:** **S / mechanical** (filename migration; no claim of build completion).
- **Write-scope:** The two named `src/` paths and directly affected path references; `06-module-design-and-test/module-design-and-test.md`; common close. No Dockerfile content invention.
- **Artifact impact:** renames/normalizes the two flagged paths, updates references/status and CHG; no observable product behaviour and no BEH row.
- **BEH-row duty:** None; build-seam proof is deferred to U07.1.

#### U06.2 - Recover/adapt executable modules and run real module tests (F-05, F-09)

- **Goal:** Recover executable source from authoritative material and implement only the approved current specifications, without preserving corrupted prose or unapproved active charging as product behaviour.
- **Done criterion:** Every retained Python source/test file passes static AST parsing; every current module TC executes against the actual tree and has a recorded command/transcript/result; failures are reported rather than relabelled; all legacy PASSED/DONE claims remain marked unverified until replaced by matching evidence. The approved D-02 scope is visible in code/tests, and all BEH rows for implemented current behaviour have valid test links with no uncovered behaviour remaining unless explicitly marked boundary.
- **Estimate / model class:** **L / standard** (implementation/build with hard test criteria; high recovery uncertainty).
- **Write-scope:** `src/`, `06-module-design-and-test/module-design-and-test.md`, `BEHAVIOUR.md`; common close. Changes to approved specs/registers require a separate change unit, not silent code-driven edits.
- **Artifact impact:** recovers/implements modules and tests, records actual module results, updates current behaviour/trace records and CHG; **observable behaviour may change**.
- **BEH-row duty:** **Required** for every added/changed/removed observable behaviour, including next-free ID handling, verified-by test links, deleted-row CHG reference, build and uncovered-BEH check.

#### U06.3 - Translate the Phase 06 artifact (F-12)

- **Goal:** Translate substantive German narrative while retaining exact commands and test transcripts.
- **Done criterion:** Substantive project prose is English; file paths, code identifiers, commands, expected values and actual result transcripts are not altered by translation.
- **Estimate / model class:** **S / mechanical**.
- **Write-scope:** `06-module-design-and-test/module-design-and-test.md`; common close.
- **Artifact impact:** language-only Phase 06 update and CHG; no additional product behaviour and no new BEH row.
- **BEH-row duty:** None in this language-only unit.

#### U06.4 - Independent Phase 06 code/test review and Owner-gate preparation

- **Goal:** Independently verify executable source, current TC results and BEH evidence.
- **Done criterion:** An independent reviewer reruns the relevant static/test commands, checks all F-08/F-09 dispositions and BEH test links, records findings and actual output references, and leaves the Owner verdict blank; source-only claims are not accepted as run evidence.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 06 record under `reviews/`; common close; no source/artifact patch scope.
- **Artifact impact:** adds the Phase 06 review record and CHG; no reviewer-driven product behaviour change and no reviewer BEH edit.
- **BEH-row duty:** None for the reviewer; failures are reported to the file-holder.

### 2.7 Phase 07 - Integration and Test

#### U07.1 - Establish real build seams and run interface-interaction tests (F-05, F-08, F-10)

- **Goal:** Reconcile the actual backend/frontend Dockerfiles and Compose configuration, integrate approved modules and test each IF interaction rather than copying aspirational status.
- **Done criterion:** `src/backend/Dockerfile` and `src/frontend/Dockerfile` exist with non-empty, reviewed build content appropriate to the actual tree; the declared Compose build completes successfully; distinct integration tests execute the observable interaction for every current IF-###, including error/empty cases required by its contract; command-backed transcripts replace aspirational claims; no active charging is exercised unless explicitly Owner-approved. Any changed observable behaviour is reflected in BEH rows and the uncovered-BEH check.
- **Estimate / model class:** **L / standard** (integrated build/tests with hard done criteria).
- **Write-scope:** `src/`, `07-integration/integration.md`, `BEHAVIOUR.md` when behaviour changes; common close. No unapproved interface-contract changes.
- **Artifact impact:** establishes real build/integration seams and evidence, updates integration/status records and CHG; **observable behaviour may change**.
- **BEH-row duty:** **Required whenever integration changes observable behaviour**; otherwise record explicitly that no behaviour delta occurred and do not add a BEH row.

#### U07.2 - Translate the Phase 07 artifact (F-12)

- **Goal:** Translate substantive German narrative after integration evidence exists.
- **Done criterion:** Substantive project prose is English; Compose paths, interface IDs, commands and transcripts remain exact and no aspirational result is introduced.
- **Estimate / model class:** **S / mechanical**.
- **Write-scope:** `07-integration/integration.md`; common close.
- **Artifact impact:** language-only Phase 07 update and CHG; no additional product behaviour and no new BEH row.
- **BEH-row duty:** None in this language-only unit.

#### U07.3 - Independent Phase 07 review and Owner-gate preparation

- **Goal:** Verify the integrated build and every interface-interaction result against current IF contracts.
- **Done criterion:** An independent reviewer reruns or audits the actual build/test evidence, checks all IFs and F-10 disposition, records any missing seam/failed interaction with evidence and leaves the Owner verdict blank.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 07 record under `reviews/`; common close; no source/artifact patch scope.
- **Artifact impact:** adds the Phase 07 review record and CHG; no reviewer-driven product behaviour change and no reviewer BEH edit.
- **BEH-row duty:** None for the reviewer.

### 2.8 Phase 08 - System Validation

#### U08.1 - Translate and quarantine legacy validation status (F-11, F-12)

- **Goal:** Translate the Phase 08 narrative and clearly separate legacy DONE/PASSED/release claims from the empty current-results matrix before execution.
- **Done criterion:** Substantive project prose is English; legacy status is labelled unverified source history; a current result row exists for every REQ-001..REQ-030 with no result claimed before a run; the Owner sign-off field remains blank.
- **Estimate / model class:** **S / mechanical** (language/status-label migration only).
- **Write-scope:** `08-system-validation/system-validation.md`; common close. No test result or sign-off fabrication.
- **Artifact impact:** language/provenance-only Phase 08 update and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

#### U08.2 - Execute current system validation per baselined REQ (F-11)

- **Goal:** Run the approved Phase 03 validation against the integrated Phase 07 build and record actual outcomes for the original requirements.
- **Done criterion:** Every REQ-001..REQ-030 has an actual run result or an explicit blocked/not-run outcome with command/evidence and reason; every claimed pass links to reproducible output; failures remain failures and generate findings rather than silent fixes; legacy TC/BKL numbers are not used as current proof; validation sign-off remains reserved for the Owner. This unit executes tests only and does not change product behaviour.
- **Estimate / model class:** **L / standard** (validation execution with hard evidence criteria).
- **Write-scope:** Validation outputs/test evidence locations already approved for the project and `08-system-validation/system-validation.md`; common close. No source fixes or BEH changes in this unit.
- **Artifact impact:** records current per-REQ validation results/evidence and CHG; no intended product behaviour change and no BEH row. Defects route back to the responsible file-holder through a new unit.
- **BEH-row duty:** None; any behavioural fix requires a separate authorized unit with the full BEH duty.

#### U08.3 - Independent Phase 08 review and Owner sign-off preparation

- **Goal:** Verify that the V closes against Phase 01 using actual evidence and prepare, but not decide, final sign-off.
- **Done criterion:** An independent record checks all 30 current REQ outcomes, evidence links and unresolved failures, distinguishes blocked/not-run from pass, records findings and leaves the validation sign-off/gate verdict entirely to the Owner.
- **Estimate / model class:** **M / external (independent review)**.
- **Write-scope:** One new Phase 08 record under `reviews/`; common close; no result/artifact patch scope.
- **Artifact impact:** adds the Phase 08 validation review/sign-off-preparation record and CHG; no product behaviour and no BEH row.
- **BEH-row duty:** None.

## 3. Owner decision batch

No selection is made in this plan. The batch contains **two agenda topics with five selections**: four existing technology/deployment OQs under F-04 and one product-boundary decision under F-05. Recommendations are planner recommendations, not verdicts. After the Owner selects, the file-holder records accepted DEC(s), closes/updates the corresponding OQ(s) with prose, and only then executes U02.3.

### D-01 / F-04 - Technology and deployment baseline (OQ-009..OQ-012)

#### D-01.1 / OQ-009 - Backend, forecasting and solver stack

| Option | Trade-off |
|---|---|
| **A: Adopt the source candidate stack as one baseline** (Python 3.12+, FastAPI, LightGBM/scikit-learn/Pandas, SciPy/PuLP) | Maximum source continuity and least redesign, but the transferred code is unverified and the full ML choice may be premature. |
| **B: Adopt Python/FastAPI now; keep forecasting and solver libraries behind explicit interfaces pending focused spikes** | **Recommended.** Preserves a coherent backend while keeping the two highest-uncertainty choices reversible; costs additional interface/prototype work before final library commitment. |
| **C: Keep the whole stack technology-neutral for now** | Maximizes future freedom but blocks concrete architecture, module specifications and build recovery. |

**Planner recommendation:** B. **Owner selection:** _open_.

#### D-01.2 / OQ-010 - Persistence

| Option | Trade-off |
|---|---|
| **A: SQLite first behind a tested persistence abstraction, with a later PostgreSQL/TimescaleDB profile** | **Recommended for the local-first MVP.** Low local resource/operations cost; cloud portability and dialect/feature differences require explicit proof before REQ-023 sign-off. |
| **B: PostgreSQL/TimescaleDB as the single local and cloud baseline** | One primary dialect and production-like testing simplify portability; higher local memory/operations burden. |
| **C: Support SQLite and PostgreSQL/TimescaleDB as equal first-class profiles from the outset** | Maximum deployment flexibility, but the highest schema, migration and integration-test burden. |

**Planner recommendation:** A, with the REQ-023 portability verification obligation retained. **Owner selection:** _open_.

#### D-01.3 / OQ-011 - Web-interface implementation

| Option | Trade-off |
|---|---|
| **A: React + Vite + TypeScript + Apache ECharts** | **Recommended, conditionally.** Continuity with the transferred `App.tsx` and strong chart support; the existing file is not evidence of quality or executability. |
| **B: Vue 3 + Vite + TypeScript + Apache ECharts** | Comparable dashboard capability and a coherent alternative, but discards the limited source continuity and requires rewrite. |
| **C: Lightweight server-rendered UI with minimal client scripting** | Smaller frontend toolchain, but more work/risk for the interactive forecast exploration required by REQ-019. |

**Planner recommendation:** A, subject to normal module tests rather than source fidelity. **Owner selection:** _open_.

#### D-01.4 / OQ-012 - Deployment and packaging

| Option | Trade-off |
|---|---|
| **A: One containerized product with Compose/local and cloud profiles using the same images and configuration-only differences** | **Recommended.** Directly supports binding REQ-023 and gives reproducible build seams; requires early container and environment-test investment. |
| **B: Local-first packaging now, with portable interfaces and cloud packaging later** | Lower immediate effort, but creates retrofit risk and cannot be read as cancelling REQ-023 architecture input. |
| **C: Separate native-local and managed-cloud implementations** | Environment-specific optimization, but highest divergence/maintenance cost and substantial tension with REQ-023; would require explicit baseline reconsideration if selected. |

**Planner recommendation:** A. **Owner selection:** _open_.

### D-02 / F-05 - Charging-control product boundary (DEC-003 / REQ-021)

| Option | Trade-off |
|---|---|
| **A: Retain recommendation-only scope** | **Recommended.** Conforms to DEC-003/REQ-021 and minimizes safety, integration and validation scope; remove/adapt active `set_charge_control`/Boost activation material and preserve immediate charging as user-controlled action/recommendation. |
| **B: Keep active-control code only as a disabled, non-product experimental remnant** | Preserves future implementation material without exposing behaviour, but adds dead-code/security/maintenance burden and must not appear as current capability or passing product evidence. |
| **C: Expand the product to active start/stop charging** | Retains the source vision but changes the gated scope; requires explicit Owner requirement/change decisions, superseding DEC-003 as applicable, new safety/interface/validation work and revised release planning. |

**Planner recommendation:** A. **Owner selection:** _open_.

## 4. Residual risk and open questions

### 4.1 Named verification steps and residual evidence gaps

| Risk / unverified area | Evidence boundary | Planned verification / disposition |
|---|---|---|
| Source completeness is not yet established | 21 mapping rows are confirmed, but 28 omissions and 14 duplicates mean the review did not confirm exactly-once transfer coverage | U02.1 repeats both-direction mechanical checks; no semantic review is smuggled into that migration. |
| Review model diversity | The delivered review was a native standard-class independent fallback after the external Gemini route failed; the external failure was not independently reproduced | Do not label the delivered review external/Gemini. Future review units use the external class or record a separately Owner-authorized deviation. No new transfer review is part of this plan. |
| Python executability | Only static AST parsing was performed; 0/11 transferred Python files parsed, and the three test files were not run | U06.2 recovers/adapts source and captures actual module-test transcripts; U06.4 independently checks them. |
| Integration/build claims | Backend/frontend Dockerfiles referenced by Compose are absent; the backend-like alternative is zero bytes; no integrated build was run | U06.1 handles filename hygiene honestly; U07.1 establishes and executes real build/interface seams. |
| System validation | Legacy DONE/PASSED/release claims have no current per-REQ result or sign-off | U08.2 records actual outcomes, including blocked/not-run; U08.3 prepares but does not cast the Owner verdict. |
| Textual provenance versus semantic correctness | The review found zero invented substantive target lines and 16/16 hash-identical raw files, which proves fidelity only | Phase reviews U02.5-U08.3 verify current meaning and evidence; this plan does not infer correctness from hashes/provenance. |
| External data and service capabilities | Source claims about weather, market, grid, carbon and VW services were not verified by this transfer review | Existing OQ-007/OQ-008 and RISK-001/RISK-002 remain open inputs; Phase 02 research and later contract/integration tests must verify them without assuming availability. |
| Quality, profile, safety and access thresholds/mechanisms | Existing OQ-004..OQ-006, OQ-015 and OQ-019 are not answered by F-01..F-12 | Keep them in their existing Owner/OQ process; do not let adaptation units silently choose thresholds, presets or controlled-access mechanisms. |
| Other carried technology/data questions | OQ-009..OQ-012 are optioned here, but OQ-013 and the remaining carried OQs still require their own disposition | Coordinator tracks them in the decision agenda; a concept/architecture gate must not treat this five-selection batch as closing unrelated OQs. |
| Recovery effort and external dependencies | Code corruption, absent build files and unverified services make L-class units especially uncertain | Re-estimate after U02.1 and each gate; report blockers with command evidence rather than converting failed runs into passes. |
| Working-tree state | The transfer completion note says transfer artifacts/handoffs/`src/` changes are intentionally uncommitted | This planning unit makes no commit/push/tag/gate. Later commits remain separate Owner-approved actions and are not done criteria here. |

### 4.2 Planning-unit validation requirements

This plan is complete only when a local read-only check confirms: (1) four top-level task sections, (2) F-01..F-12 exactly once in the triage table with totals 7/2/3, (3) all 28 omission and 14 duplicate dispositions counted, (4) ordered units for every Phase 02..08, (5) every unit has goal, done criterion, S/M/L estimate, model class, write-scope, `Artifact impact:` and BEH treatment, and (6) D-01/D-02 provide options plus recommendations without an Owner selection. No product/register files are touched by this planning unit, so running the generated-index build is neither required nor permitted as a write-side effect here; the delivered review's exit-0 build is cited as input evidence, not rerun as validation of this plan.
