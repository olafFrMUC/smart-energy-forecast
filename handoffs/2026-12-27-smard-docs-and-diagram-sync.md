# Handoff: SMARD.de fallback documentation & diagram sync (CHG-125)

**Date:** 2026-12-27  
**Change ID:** `CHG-125`  
**Artifact impact:** documentation & register traceability only (`README.md`, `04-architecture/architecture.md`, `CHANGELOG.md`, generated `INDEX.md`/`graph.json`); no product code, configuration, model, deployment, or observable behaviour change.

## What changed

- **`README.md`:**
  - Overview notes automatic SMARD.de fallback in `SEF_DATA_MODE=live`.
  - Mermaid architecture diagram adds `SMARD["SMARD.de fallback API (Bundesnetzagentur)"]` with dashed edge `SMARD -.->|"IF-002 fallback"| SUB001` (public-mirror safe, no inline HTML).
  - Data Sources attribution adds SMARD.de (Bundesnetzagentur, CC BY 4.0); derived CO2 proxy note references active generation mix (Energy-Charts or SMARD.de fallback).
- **`04-architecture/architecture.md`:**
  - Updated `IF-002` to document `FallbackMarketAdapter` + `SmardLiveAdapter` (quarter-hour `× 4.0` MWh→MW, `4169` in `EUR_MWH`, `provider_unavailable`-only fallback, `schema_error` propagation, lagging `solar` without zero fabrication, attribution limitation). Line 7 left untouched.
- **`CHANGELOG.md`:** Prepended `CHG-125`.

## Verification

- `python tools/build_index.py`
- `python tools/query_graph.py uncovered --type behaviour` (`0`)
- `python tools/query_graph.py orphans` (only `CHG-004`)
- `python -m unittest discover -s tools -p "test_*.py"` (`10/10 OK`, incl. `ArchitectureDiagramDriftTest` and export scrub tests)
- `git --no-pager diff --check`
