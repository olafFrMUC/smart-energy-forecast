# Project: smart-energy-forecast

## What this is
The unreviewed project vision is a modular, containerised web application for EV owners, initially focused on a VW ID.3. It combines electricity-price and CO2-intensity forecasts for a 1-7 day horizon with vehicle and mobility data to recommend cost- or CO2-optimised charging windows. The source vision includes data ingestion, time-series persistence, self-learning forecasts, EV profiling and optimisation, a backend API, and a responsive PWA. These statements are source material for later workshop phases, not approved requirements or architecture decisions.

## Working method - V-model lifecycle
Left branch top-down (decomposition), right branch bottom-up (verification):

    01 Requirements ----------------------------->  08 System Validation
       02 Solution Concept
          03 Validation Concept -----------------> (defines 08 tests)
             04 Architecture ------------------->  07 Integration & Test
                05 Module Specification -------->  06 Module Design & Test

## Rules
- Stable IDs: REQ-###, ARC-###, SUB-###, IF-###, TC-###, RISK-###, DEC-###, OQ-###.
- Traceability is mandatory - update TRACEABILITY.md on every change.
- Log every change in CHANGELOG.md with reason.
- Record structural decisions in DECISIONS.md (ADR).
- Track open questions in OPEN-QUESTIONS.md - never leave one without a phase or release
  that must answer it.
- Schedule work in RELEASES.md by referencing REQ IDs, never by restating requirement text.
- Do not close a phase until its review gate passes (ORCHESTRATION.md).
- Record reviews in reviews/.

## Project-specific instructions for coding agents
- Project documents are English.
- `geminiPrework/` is unreviewed, local-only source material and is ignored by git. Raw Markdown and raw code are authoritative; `wrongFormat/` DOCX/ZIP exports are excluded from the repository.
- Do not import or normalise the Gemini raw code tree during phase 0. Treat all source statements as unverified until the relevant takeover, review, and test phases complete.
- Candidate technologies mentioned by the source vision include Python 3.12+, FastAPI, PostgreSQL/TimescaleDB, LightGBM/scikit-learn/Pandas, SciPy/PuLP, a React or Vue PWA, and Docker Compose. None is an approved technology decision yet.
- Do not invent requirements or product decisions to fill gaps; record genuine gaps through the workshop registers and decision process.

## Method support (workshop skills)
Roles (who does what): see workshop/agent-roles.md - one editor per file,
reviewer != author. Skills (how): per phase, distilled from
practice - a skill is written *after* its phase has been lived, never before.

| Phase | Skill (workshop/skills/) | Status |
|-------|--------------------------|--------|
| 01 Requirements | testable-requirements | exists |
| 02 Solution Concept | decision-research (+ closure-proposal pattern in review-gates) | exists |
| every gate | review-gates | exists |
| cross-cutting | consistency-sweep | exists |
| 03 Validation Concept | - | distill after the phase |
| 04 Architecture | architecture-design | exists |
| 05-08 | - | distill after the phase |
