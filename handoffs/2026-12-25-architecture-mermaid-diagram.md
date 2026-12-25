# Handoff: Architecture Mermaid diagram & CI drift test (CHG-120)

## Project & entry
- Project: `apps/smart-energy-forecast`
- Date: `2026-12-25`
- Role: Author/Registrar
- Next-free markers: `Next free BKL id: BKL-086` (unchanged), `Next free BEH id: BEH-049` (unchanged); new CHG: `CHG-120`.
- **Artifact impact:** Documentation & register-tooling test only (`README.md`, `04-architecture/architecture.md` bottom cross-reference note, `tools/test_build_index.py`, `handoffs/2026-12-25-architecture-mermaid-diagram.md`, `CHANGELOG.md`, and generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`). No product code (`src/`), config, model, deployment, `BEHAVIOUR.md`, `BACKLOG.md`, `DECISIONS.md`, `requirements.md`, or observable behaviour change.

## Scope & changes (Option 1A)
- Added a clean, hand-grouped Mermaid `flowchart TB` diagram under `## Architecture & Stack` in `README.md`, wrapped in `<!-- arch-diagram:start -->` and `<!-- arch-diagram:end -->`.
  - Four subgraphs: **External Data Sources**, **Backend (`src/backend/`)**, **Clients & UI (`src/frontend/`)**, and **Packaging & Runtime**.
  - Covers all `SUB-001..007` submodules and labels edges with all `IF-001..008` interfaces using public-mirror-safe generic labels and no inline HTML tags.
  - Notes below the diagram that CI verifies IDs against `04-architecture/architecture.md`.
- Added a 1-line cross-reference note at the bottom of `04-architecture/architecture.md` (existing line 7 Electricity Maps sentence left untouched).
- Added `ArchitectureDiagramDriftTest.test_readme_mermaid_diagram_matches_architecture_ids` to `tools/test_build_index.py` to verify exact set equality of `SUB-\d+` and `IF-\d+` IDs between `04-architecture/architecture.md` headings and the README Mermaid block.
- Registered `CHG-120` in `CHANGELOG.md`.

## Done criterion
- `python tools/build_index.py` passes cleanly.
- `python tools/query_graph.py uncovered --type behaviour` returns `0`.
- `python tools/query_graph.py orphans` returns only `CHG-004`.
- `python -m unittest discover -s tools -p "test_*.py"` passes all tooling tests including the new drift test and export scrub test.
- `git --no-pager diff --check` passes cleanly.
- No commit, push, or edits to `src/`, `BEHAVIOUR.md`, `BACKLOG.md`, `DECISIONS.md`, `requirements.md`, `04-architecture/architecture.md` line 7, or the 3 excluded untracked files.
