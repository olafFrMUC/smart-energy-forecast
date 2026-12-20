# Handoff: smart-energy-forecast - OQ-007 external source capability verification

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Researcher session `44be2599-2762-4786-816f-9b0b6b04fa30`; report `research/2026-11-01-oq-007-source-capability-verification.md`.
- 20 capability rows, A=7/10/3 and B=1/13/6 evidence marks; official bounded samples/URLs. No source selected; CO2 and direct 168h MW gaps explicit.
- Actual duration/token billing unavailable; server EUR 0. Owner decision batch M-007 prepared in `decision-meetings/2026-11-01-research-followup.md`.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, OQ-007 in the phase-02 owner gate, REQ-001..004/027/028 and DEC-005/DEC-007. Treat Gemini source claims as unverified.
- Owner selected the OQ-007 **Proposal** on 2026-11-01: verify option A (Open-Meteo + Energy-Charts) and option B (Bright Sky/DWD + SMARD) against every required field first; use C (mixed/additional sources) only for a demonstrated gap. No source is selected yet.

## Task
1. Produce `research/2026-11-01-oq-007-source-capability-verification.md` with targeted official-source evidence, URLs/access dates and ✓ / ~ / ‽ marks. Do not rely on Gemini prose as proof.
2. Build a requirement-vs-source capability matrix for A and B covering: hourly and **15-minute** weather/forecast fields; 168-hour horizon; historical/current German grid load and full source-available generation carriers; imports/exports if supported; day-ahead prices; CO₂ intensity; wind/solar outlook inputs; 24-month history; timestamps/units; update cadence; fallback behaviour; licence/registration/rate/cost constraints.
3. Use only bounded, targeted official documentation/API queries needed to answer each field. No bulk downloads, credentials, paid calls or whole-list fetching. Distinguish documented capability, observed sample payload, inferred availability and unverified claims. Record any 15-minute vs hourly mismatch explicitly rather than assuming interpolation is acceptable.
4. List demonstrated gaps separately for A and B and state which C source(s), if any, are justified only for those gaps. Provide 2-3 owner-decidable source-selection options with trade-offs; do not select a source.
5. Include exact verification steps/evidence needed later in integration and an Owner decision block. Do not edit requirements, DEC/OQ registers, concept, code or gate records.

Done criterion: matrix covers every REQ-001..004/027/028 capability for A and B; evidence is sourced/bounded and marked; gaps and C justification are explicit; options and later verification steps exist; no source/content decision or unbounded fetch.

**Artifact impact:** new research report only. No register/product/BEH changes.

Abort condition: <=3 targeted attempts per named source/field/endpoint. If still unverifiable, mark ‽ and report the gap; do not reformulate indefinitely or infer capability from absence.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 3-5 (estimate).
- Server cost: EUR 0 for public bounded endpoints; no paid services.
- Uncertainty: official documentation completeness, API availability/rate limits and 15-minute/import-export fields.
- Model class: standard research, native (external Gemini unavailable).

## Your role(s)
- Researcher only; output is input, never a source decision.
- Owner selects after evidence; later integration tests verify actual contracts.

## Write-scope (only these files)
- `apps/smart-energy-forecast/research/2026-11-01-oq-007-source-capability-verification.md`.
- Everything else read-only.

## Rules
- Research report English; completion note German. Evidence rule and fetch discipline.
- No commits, pushes, tags, deployment, code changes, content decisions or gate verdicts.
- Report actual vs estimate, coverage/gap counts, exact source/query evidence and Owner decisions needed. Coordinator updates handoffs/WORKLOG.
