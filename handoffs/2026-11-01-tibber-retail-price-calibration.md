# Handoff: calibrate retail price to Owner Tibber reference

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; explicit supplier 12.905687 + taxes 18.64 = **31.545687 ct/kWh**, dynamic exchange and custom configs preserved.
- Coordinator arithmetic correction: the original handoff's 30.905687 total was wrong; only 31.545687 satisfies the exact 44.27 reference. Code, guide, help, CHG-018 and this handoff use the corrected total.
- Actual 21 backend + 7 frontend tests and production build PASS; graph 147/681, 0 uncovered BEH, only known CHG-004 orphan, clean diff-check. Actual <1 h, server EUR 0, token actual unavailable. No commit/deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, current `PriceConfig`, forecast retail calculation/tests and
  German user guide/help. The Owner supplied a Tibber your-city screenshot and
  asked to use its values because the current +34 ct/kWh offset is too high.

## Task
Replace the generic default retail offset with the Owner-approved Tibber
reference components while preserving dynamic exchange prices.

Reference interval from the two Owner screenshots:
- App exchange: 12.724313 ct/kWh.
- Tibber `Strom`: 25.63 ct/kWh.
- Therefore supplier/energy addon = 25.63 - 12.724313 =
  **12.905687 ct/kWh**.
- Tibber `Steuern und Abgaben`: **18.64 ct/kWh**.
- New total offset = **31.545687 ct/kWh** instead of 34.
- Calibration assertion: 12.724313 + 12.905687 + 18.64 =
  **44.27 ct/kWh**.

Implementation requirements:
1. Extend `PriceConfig` with an explicit supplier/energy component and defaults
   that represent grid=0, taxes/levies=18.64 total, supplier=12.905687. Avoid
   ambiguous duplication between taxes and levies. Keep the additive dynamic
   formula `retail = exchange + supplier + grid + taxes + levies`.
2. Preserve the ability to supply custom test/runtime configurations. Add
   environment overrides with clear `SEF_RETAIL_*_CT_KWH` names if useful for
   operation, but no secret values and no extra framework. Defaults must match
   the Tibber reference above.
3. Update TC-008 and add an exact calibration regression including 44.27 and
   the changed custom-config case. Keep all existing API/behaviour contracts.
4. Update `docs/BENUTZERHANDBUCH.md` and in-app help to explain
   `Endkundenpreis = Börsenpreis + 12.905687 Energie/Anbieter + 18.64 Steuern/
   Abgaben` for the current your-city reference. State clearly this is a calibrated
   configurable reference, not a universal Tibber tariff guarantee; other
   tariffs/postcodes/contracts require different components.
5. Add CHG-018 and update STATE. No BKL/BEH row additions: existing forecast/
   API behaviours and tests are updated, no new observable feature category.

Done criterion: new default offset 31.545687 with exact 44.27 regression;
custom configuration still works; backend/frontend tests and production build
PASS; German guide/help accurate; CHG-018/STATE and generated files current;
graph/orphans/behaviour/diff checks run. No tariff accuracy claim beyond the
supplied reference.

**Artifact impact:** `updates: backend PriceConfig/default retail calculation
and TC-008; German guide/help retail interpretation; CHG/STATE`.

Abort condition: local arithmetic/code only. If tooling fails after <=3
targeted attempts, STOP and report; no provider calls or deployment.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-2 estimate.
- Server cost: EUR 0.
- Uncertainty: low; positional test configuration may need explicit fields.
- Model class: standard.

## Your role(s)
Author/File-Holder for backend price config/tests/German docs; Registrar for
CHG/STATE/generated outputs. Coordinator checks evidence.

## Write-scope (only these files)
- `src/backend/app/domain.py`, `src/backend/app/forecast.py`,
  `src/backend/app/runtime.py` only if needed for config
- `src/backend/tests/`
- `src/frontend/src/App.tsx`, `src/frontend/src/App.test.tsx` only if help
  assertion needs updating
- `docs/BENUTZERHANDBUCH.md`
- `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No commits/pushes/tags/deployments/provider calls.

## Closing report
Concise German: exact component arithmetic, test/build results, docs/CHG/STATE,
checks and actual duration/token/server cost vs estimate. No commit/deploy.
