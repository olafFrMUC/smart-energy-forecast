# Handoff: smart-energy-forecast - owner-added forecast module and API requirements

## Completion note (Coordinator, 2026-11-01)
- COMPLETED: Author/Registrar session `0aeca273-4f3f-4f7c-bd80-240c34cd7ee3` added REQ-029/REQ-030, OQ-017 and RISK-004.
- Independent same-reviewer formal review PASS with no findings (`reviews/2026-11-01-phase-01-forecast-module-api-review.md`). Owner-gate worksheet refreshed to 30 REQ / 17 OQ / 4 RISK with OQ-017 carried to phase 02.
- Actual author S (<1 h), review ~3 min, gate refresh S; server EUR 0; token billing unavailable. Owner item/final verdicts and commit/baseline remain pending.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, then `INDEX.md`, the current requirements draft and the prior formal verification. Follow `workshop/skills/testable-requirements/README.md`.
- New binding OWNER content input, 2026-11-01 (German): "die Vorhersage für Energiekosten und CO2 soll in einem separatem SW-Modul erfolgen und soll über eine API verfügen, über die man die Daten abrufen kann und die man auch anderen oder öffentlich zur Verfügung stellen kann."
- This is an owner-added product requirement, not Gemini source material. The owner has not yet given item/final gate verdicts.

## Task
1. Adapt the new owner input into two separate, plain-language, technology-neutral requirements:
   - a separately operable software module for electricity-price and CO2-intensity forecasting;
   - an API through which external consumers can retrieve those forecasts and which the owner can make available to others or publicly.
   Use the next sequential REQ IDs (expected REQ-029/REQ-030). Keep all test machinery in acceptance criteria. Do not prescribe programming language, framework, cloud provider, protocol implementation, or an unrequested vehicle-control capability.
2. Make the separation criterion observable: the forecast module can be started/stopped and exercised through its documented boundary without the UI, charging optimizer, or vehicle connector running, while still producing the applicable REQ-004 output from known inputs. Do not weaken "separate SW module" into only a folder/naming convention.
3. Make the API criterion observable with an external client and known forecast fixture: documented retrieval of both forecast series, correct values/horizon/units, owner-controlled sharing behaviour, and no credentials or private vehicle movement/consumption payload exposed. Include disabled-sharing denial and the selected controlled/public mode(s); do not claim an already deployed public service.
4. Add OQ-017 for the access/sharing policy to be decided in phase 02: controlled access, public unauthenticated access, or configurable support for both, with trade-offs. Recommendation may be configurable both because it matches the owner's "others or public" intent, but do not pre-select it. Link the API REQ and any relevant deployment/security REQ/RISK.
5. Add a source-grounded RISK for public/external forecast API exposure (abuse/availability/cost and accidental private-data exposure), with mitigation/owner role. Add the owner addition to the source-coverage/takeover note separately from Gemini FR/NFR mappings. Update GLOSSARY only if a new term genuinely needs definition.
6. As Registrar, update CHG-002 (owner-added REQ/API scope, actual counts and affected IDs), STATE counts and next action (independent review of this addition before owner gate), and rebuild INDEX/TRACEABILITY/graph. Run `python tools/build_index.py`, `python tools/query_graph.py orphans`, and `git diff --check`. Keep everything DRAFT/unbaselined.

Done criterion: two owner-grounded REQ rows with decidable criteria cover separate module and external/shareable API; OQ-017 captures access policy without an agent decision; risk/source-note/CHG/STATE/counts/generated files are consistent; all prior Gemini mappings remain intact; required checks exit 0; no review/gate/commit/baseline is claimed.

**Artifact impact:** updates: `01-requirements/requirements.md`, `OPEN-QUESTIONS.md`, `RISKS.md`, `CHANGELOG.md`, `STATE.md`; conditional `GLOSSARY.md`; generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`. This defines requested future observable API behaviour during phase 01 but does not implement/deploy behaviour, so no BEH row yet.

Abort condition: at most 3 targeted attempts per new requirement/cross-reference/tool check. If a criterion would require an unavailable owner scope choice, add an assigned OQ/options or STOP with the exact gap; do not invent public-access, security, or deployment decisions.

## Estimate
- Duration: S (<1 h) to M if cross-register issues emerge.
- Token cost: ~EUR 2-4 (estimate, order of magnitude).
- Server cost: EUR 0.
- Uncertainty: module-boundary and public-sharing acceptance need careful testability without architecture over-specification.
- Model class: standard.

## Your role(s)
- Author/File-Holder for this owner-added requirement adaptation; Registrar for CHG/STATE/generated consistency.
- The independent phase-01 Reviewer will review the addition afterward; reviewer != author.
- Owner retains OQ-017, all item verdicts and the final gate verdict.

## Write-scope (only these files)
- `apps/smart-energy-forecast/01-requirements/requirements.md`
- `apps/smart-energy-forecast/OPEN-QUESTIONS.md`
- `apps/smart-energy-forecast/RISKS.md`
- `apps/smart-energy-forecast/CHANGELOG.md`
- `apps/smart-energy-forecast/STATE.md`
- Conditional `apps/smart-energy-forecast/GLOSSARY.md`
- Generated `INDEX.md`, `TRACEABILITY.md`, `graph.json` via build tool only
- Everything else read-only, including owner gate worksheet, prior reviews, handoffs, DECISIONS.md, tools, source material and product code.

## Rules
- Project documents English; report German. Evidence and one-editor rules apply.
- No commits, pushes, tags, public deployment, owner gate or baseline.
- Do not edit prior review/verification/gate records in this unit; the worksheet will be refreshed after independent review.
- Report actual vs estimate, new IDs/counts, exact changes, validation evidence and open OQ-017 options. Coordinator updates handoffs/WORKLOG.
