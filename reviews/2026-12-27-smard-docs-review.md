# Review: SMARD.de fallback docs & diagram sync (`CHG-125`)

- **Date:** 2026-12-27
- **Author:** coordinator-direct
- **Reviewer:** independent reviewer (`reviewer != author`)
- **Scope:** `README.md`, `04-architecture/architecture.md`, `CHANGELOG.md`, `handoffs/2026-12-27-smard-docs-and-diagram-sync.md`, generated `INDEX.md` / `graph.json`
- **Verdict:** **PASS**

## Verification summary

1. **Diff (`README.md`, `04-architecture/architecture.md`, `CHANGELOG.md`):**
   - Changes are minimal, focused, and consistent across all three files (`git --no-pager diff --stat`: 55 insertions, 9 deletions incl. regenerated `INDEX.md` and `graph.json`).
   - `git --no-pager diff --check` passed with no whitespace errors.
   - `CHANGELOG.md` prepends `CHG-125` with reason, affected artifacts, and impact matching the diff.

2. **`README.md` Mermaid diagram:**
   - Valid `flowchart TB` syntax.
   - Adds `SMARD["SMARD.de fallback API (Bundesnetzagentur)"]` inside `subgraph EXT["External Data Sources"]` with dashed edge `SMARD -.->|"IF-002 fallback"| SUB001`.
   - No inline HTML.
   - Public-mirror safe: no IPs, internal hostnames, tokens, or local paths.
   - Overview, Data Sources attribution (`CC BY 4.0`), and CO2-proxy wording consistently reflect the Energy-Charts / SMARD.de fallback setup.

3. **`04-architecture/architecture.md`:**
   - Line 7 is untouched (diff only modifies lines 41–44).
   - `IF-002` accurately matches `src/backend/app/adapters.py`: `FallbackMarketAdapter` wraps the primary adapter with token-free `SmardLiveAdapter` (SMARD.de / Bundesnetzagentur, CC BY 4.0); triggers strictly on `provider_unavailable` and propagates `schema_error`; quarter-hour `MWh/15min` × `4.0` → `MW`, `day_ahead_price` (`4169`) in `EUR_MWH`; omits unavailable `cbpf` / optional `nuclear` and lagging `solar` gaps without fabricating zeros; records fallback attribution in `source_limitations`.

4. **Handoff `handoffs/2026-12-27-smard-docs-and-diagram-sync.md`:**
   - Contains an explicit, truthful `Artifact impact:` line (line 5) confirming documentation and register traceability only with no product code, config, model, deployment, or observable behaviour change.

5. **Untouched files:**
   - `src/`, `BEHAVIOUR.md`, `BACKLOG.md` are untouched.
   - The 3 excluded untracked files remain untouched (`graph.html`, `handoffs/2026-12-06-public-release-scrub.md`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).

6. **Automated checks:**
   - `python -m unittest discover -s tools -p "test_*.py"` → `Ran 10 tests in 2.521s — OK` (export scrub checks reported `PASS: zero forbidden hits in exported tree.`).
   - `python tools/query_graph.py uncovered --type behaviour` → `0 behaviour(s) without a verifying test`.
   - `python tools/query_graph.py orphans` → `1 node(s) without any edge` (`CHG-004` only).

## Notes

- No blocking issues found.
- Minor non-blocking git warning: LF→CRLF line-ending notice on `CHANGELOG.md` and `README.md` (Windows working copy).
