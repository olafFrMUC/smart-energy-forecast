# Handoff: BKL-002 CO2 proxy decision closure (DEC-017, CHG-119)

## Project & entry
- Project: `apps/smart-energy-forecast`
- Date: `2026-12-25`
- Role: Registrar (recording Owner 2026-12-25 decision Option A)
- Next-free markers: `Next free BKL id: BKL-086` (unchanged), `Next free BEH id: BEH-049` (unchanged); new DEC: `DEC-017`; new CHG: `CHG-119`.
- **Artifact impact:** Decision/register/traceability closure only (`DECISIONS.md`, `handoffs/2026-12-25-bkl002-co2-proxy-decision-closure.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, and generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`). No product code (`src/`), config, model, deployment, `BEHAVIOUR.md`, or observable behaviour change.

## Owner decision rationale (2026-12-25, Option A)
- Requiring an Electricity Maps token forces every self-hoster/open-source user to obtain their own account/token and runs into restrictive free-tier ML/ETL/external-use/24-month-history rights.
- Even with Electricity Maps, the 168-hour forward outlook is always a forecast (expected mix × factors), never measured future CO₂ intensity.
- On the 168-hour horizon, weather/residual-load uncertainty dominates (Pi `post_1220` live metrics: CO₂ proxy MAE already down `-70.4%` to `38.4 g/kWh`, while wind MAE is `2,571 MW`, solar `835 MW`, residual load `1,949 MW`).
- Therefore, SEF intentionally accepts the token-free derived CO₂ proxy (Energy-Charts generation mix + IPCC emission factors, explicitly labelled `derived_co2` with source limitations in UI/API) as the standard. No Electricity Maps live-CO₂ or 24-month Electricity Maps history claim is made.
- Optional future improvements (e.g., SMARD as a token-free market-data fallback against Energy-Charts outages, or optional user-supplied CO₂ tokens) remain outside MVP and are not created as new BKL items here.
- Scope note: `REQ-002`/`REQ-003` live-CO₂-history wording is intentionally superseded/scoped for this MVP by `DEC-017` (`requirements.md` is not silently edited).

## Done criterion
- `DEC-017` added to `DECISIONS.md` (amending `DEC-016`, linking `REQ-002, REQ-003, REQ-004, REQ-028, RISK-002`).
- `BKL-002` removed from `BACKLOG.md`; remaining open rows are exactly `BKL-040` (`blocked`) and `BKL-023` (`open`); `Next free BKL id: BKL-086` unchanged.
- `CHG-119` added to `CHANGELOG.md`; `STATE.md` updated to `Latest CHG: CHG-119`, `DECs: 17`, `BKL open: 2 (BKL-040 blocked, BKL-023 open)`.
- `python tools/build_index.py`, graph queries (`uncovered`, `orphans`, `backlog`), tooling tests, and `git diff --check` pass.
- No commit, push, or edits to `src/`, `BEHAVIOUR.md`, or excluded untracked files.
