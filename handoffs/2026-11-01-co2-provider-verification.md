# Handoff: smart-energy-forecast - bounded CO2 provider verification

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Researcher session `1baf2467-d50d-41f5-8987-422e960ef604`; report `research/2026-11-01-co2-provider-verification.md`.
- 26 dimensions: 8 verified/11 partial/7 gaps. Electricity Maps fits CO2eq semantics but needs token/rights; forecast typically 72h, realtime history 3 months. GSI sample ~101h with null CO2 values, not equivalent fallback.
- Actual duration/token billing unavailable; server EUR 0. M-008 provider decision prepared in `decision-meetings/2026-11-01-research-followup.md`; no provider selected or product changes.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, `research/2026-11-01-oq-007-source-capability-verification.md` and DEC-005/DEC-007. Option A source base is accepted; a targeted C carbon provider still needs verification.
- Owner authorized bounded verification of one CO2 provider on 2026-11-01. No provider is pre-selected, no registration/paid/bulk call is authorized.

## Task
1. Identify the most plausible public candidate(s) for German CO₂ intensity, prioritizing one bounded candidate and at most one fallback if needed (for example GrünStromIndex or Electricity Maps). Use official documentation and small public samples only.
2. Produce `research/2026-11-01-co2-provider-verification.md` with URLs/access dates and ✓ / ~ / ‽ evidence for: German geographic coverage/zone; meaning of CO₂eq intensity; units g CO₂eq/kWh; current values and cadence; 24-month history; 168-hour forecast support; timestamp/UTC contract; licence/attribution; registration/API-key requirement; cost and rate limits; fallback availability.
3. Compare the verified contract against REQ-002/003/004/028 and DEC-005 (15-minute product) without assuming native 15-minute data or forecast support. Clearly separate native, interpolated, derived and unverified capabilities.
4. Provide 2-3 owner-decidable provider/integration options with trade-offs and, if evidence supports it, a recommendation. Do not select a provider or change requirements/concept/code/registers.
5. Include the exact remaining integration checks and any registration/key Owner action needed. No paid calls, bulk history downloads or whole-list fetching.

Done criterion: report covers all required contract dimensions with bounded official evidence and gaps; provider options and integration checks exist; no content decision or unsupported capability claim.

**Artifact impact:** new research report only. No register/product/BEH changes.

Abort condition: <=3 targeted attempts per provider/field/endpoint. If a key/paid access or missing documentation blocks verification, STOP that leg, mark ‽ and report the exact Owner action; do not guess or enter unbounded retries.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 2-4 (estimate).
- Server cost: EUR 0 for public bounded endpoints; no paid services.
- Uncertainty: public CO₂ forecast/history access and key requirements.
- Model class: standard research, native.

## Your role(s)
- Researcher only; output is input, never a provider decision.
- Owner selects after evidence; integration tests verify the actual contract.

## Write-scope (only these files)
- `apps/smart-energy-forecast/research/2026-11-01-co2-provider-verification.md`.
- Everything else read-only.

## Rules
- Report English; completion note German. Evidence and fetch discipline.
- No commits, pushes, tags, deployment, code changes, content decisions or gate verdicts.
- Return actual vs estimate, verified/gap counts, exact source/query evidence, provider options and Owner actions. Coordinator updates handoffs/WORKLOG.
