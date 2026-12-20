# Handoff: smart-energy-forecast - OQ-004 horizon-dependent forecast-quality research

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Researcher session `15cab47c-03bb-4937-a039-57060b11e2da`; report `research/2026-11-01-oq-004-forecast-quality-targets.md`.
- Three options with evidence gaps; research recommendation Option 2 measurement-first baseline parity (rMAE<=1.00 per target/band + predecessor gate), no final thresholds or product decisions.
- Actual duration/token billing unavailable; server EUR 0. Owner decision batch M-006 prepared in `decision-meetings/2026-11-01-research-followup.md`.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, the OQ-004 block in `reviews/2026-11-01-phase-02-owner-gate.md`, REQ-004/006/007, and DEC-005 (15-minute resolution). Source code/model performance is unverified.
- Owner direction 2026-11-01: research what is realistically possible and meaningful/helpful. Targets depend on horizon: short-term should be more accurate, long-term less accurate. Relative targets appear sensible. This is a RESEARCH direction, not a final threshold or release-quality decision.

## Task
1. Produce `research/2026-11-01-oq-004-forecast-quality-targets.md` with verified evidence and clearly marked ✓ / ~ / ‽ claims. Separate source evidence from inference; no invented benchmark numbers.
2. Compare meaningful acceptance approaches for electricity price, grid demand and CO₂ intensity across 24h/48h/72h/168h horizons: absolute thresholds, predecessor-relative gates, and comparison against a reference forecast. Explain why horizon-dependent error tolerances are or are not sound and how 15-minute outputs should be aggregated for evaluation.
3. Propose 2-3 concrete, horizon-aware validation/gate options with relative targets, target-specific vs normalized aggregation choices, baseline/reference definitions, data requirements and trade-offs. Address how to avoid preserving a consistently weak model and how to handle different units/volatility. No final selection by the Researcher.
4. Define a minimal validation asset/protocol: actual-vs-forecast pairs, horizon assignment, MAE/RMSE per target, baseline(s), holdout/backtesting windows, missing-data rules, and evidence required before any release-quality claim. Identify what can only be measured after real data/model implementation.
5. Include a management-ready Owner decision block with options, recommendation if evidence supports one, and exact remaining decisions. Do not edit requirements, DEC/OQ registers, concept, code or gate records.

Done criterion: research file exists with evidence marks/sources, 2-3 horizon-aware relative-gate options, target-specific/aggregation treatment, validation protocol and Owner decision block; no unsupported realistic numbers and no content decision.

**Artifact impact:** new research report only. No register/product/BEH changes.

Abort condition: <=3 targeted attempts per external benchmark/source claim; if no defensible numbers are available, state the evidence gap and propose a measurement-first option instead of fabricating thresholds.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 2-4 (estimate).
- Server cost: EUR 0 (public targeted research only).
- Uncertainty: availability of comparable horizon-specific benchmark evidence across all three targets.
- Model class: standard research, native (external Gemini unavailable).

## Your role(s)
- Researcher only; output is input, never a decision.
- Owner later chooses targets/gate; independent reviewers verify subsequent artifacts.

## Write-scope (only these files)
- `apps/smart-energy-forecast/research/2026-11-01-oq-004-forecast-quality-targets.md`.
- Everything else read-only.

## Rules
- Research report English; completion note German. Evidence rule and bounded/targeted fetching.
- No commits, pushes, tags, deployment, model training, content decisions or gate verdicts.
- Report actual vs estimate, evidence gaps, option summary and Owner decisions needed. Coordinator updates handoffs/WORKLOG.
