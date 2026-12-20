# Handoff: German user guide, in-app help, labelled axes and CO2 transparency

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED.** Author/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; German `docs/BENUTZERHANDBUCH.md` and complete in-app help with return path, three unit-correct labelled y-axes plus UTC x-axis.
- CO2 heuristic remains unchanged and transparent: 20 g/kWh is explicitly an artificial floor, not a measurement; BKL-009 owns evidence-based replacement. BEH-009/010 added, next-free BEH-011/BKL-010, CHG-016/STATE current.
- Actual 21 backend + 7 frontend tests and production build PASS. Coordinator verified 145 nodes/672 edges, 0 uncovered BEH, only known CHG-004 orphan and clean diff-check. Actual <1 h, server EUR 0, token actual unavailable. No commit/push/deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, current `src/frontend/src/`, forecast model and
  live runtime, BEH/BACKLOG. Current deployed app is live weather/market with
  derived CO2. The screenshot shows a value of 20 g/kWh.

## Task

1. **German user documentation:** create `docs/BENUTZERHANDBUCH.md` for actual
  current users, with the requested sections: Bedienung und Nutzung;
  Interpretation der Daten/einzelnen Werte; Funktionsweise und Architektur;
  Datenquellen; Limitierungen. Cover the 168h/672x15-minute grid, UTC, tooltip,
  legend, zoom/slider, exact interval, recommendation-only windows, help page,
  live/fixture modes and Pi URL/operations where useful. Do not document
  unimplemented vehicle/charging behaviour.
2. **In-app German help:** add a clearly accessible `Hilfe` button/page and a
  return path to the forecast. Present the same essential user guidance in a
  compact readable form without requiring the markdown file or a new router/
  dependency. Keep forecast behaviour intact.
3. **Axis labels and unit correctness:** label x as time in UTC. Separate price
  (ct/kWh), CO2 (g/kWh) and wind/solar generation (MW) into distinct labelled
  y-axes with correct series assignments; do not keep CO2 and MW on one
  ambiguous scale. Preserve the price uncertainty band and series-level
  recommendation markArea. Keep layout responsive; physical-browser sign-off
  remains BKL-003.
4. **CO2 finding:** the current code uses
  `max(20.0, 420.0 - wind / 150 - solar / 120)`. Document explicitly that
  **20 g/kWh is an artificial lower bound of a simple development heuristic,
  not a measured value**. Live CO2 is estimated/derived development data and
  must not be presented as Electricity Maps or validated grid intensity. Add
  BKL-009 to validate/replace this heuristic and its floor with an evidence-
  based generation-mix model before relying on absolute CO2 values. Do not
  silently invent a new scientific model in this documentation/UI unit.
5. Add BEH-009 for opening/reading/returning from German help and BEH-010 for
  the three correctly assigned labelled axes, each with executed test links.
  Increment the next-free marker atomically. Add CHG-016, update STATE counts/
  status and register BKL-009 using next-free ID/marker. Refresh generated files.

Done criterion: complete German markdown guide and working in-app help; x/y
axis names and three correct unit assignments; explicit CO2 floor/limitation in
both guides and BKL-009; existing forecast tests plus new help/axis tests PASS;
backend suite and production build PASS; BEH-009/010 and CHG-016/STATE current;
graph/orphans/behaviour/diff checks run. No claim that the CO2 model is fixed
or physically validated.

**Artifact impact:** `new: docs/BENUTZERHANDBUCH.md user guide; updates:
src/frontend help and separated labelled axes/tests; BEH-009/010; BKL-009
CO2-model follow-up; CHG/STATE`.

Abort condition: local implementation only. If tooling fails after <=3 targeted
attempts, STOP that check and report the gap; no provider calls or deployment.

## Estimate
- Duration: M (hours), keep implementation simple.
- Token cost: ~EUR 2-4 estimate.
- Server cost: EUR 0.
- Uncertainty: ECharts multi-axis layout/test mocks.
- Model class: standard.

## Your role(s)
Author/File-Holder for German user docs/frontend; Registrar for BEH/BKL/CHG/
STATE/generated outputs. No separate review loop; Coordinator checks evidence.

## Write-scope (only these files)
- `docs/BENUTZERHANDBUCH.md` (new user-facing German document)
- `src/frontend/src/`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only, including backend forecast formula in this unit.
No commits/pushes/tags/deployments/provider calls.

## Rules
- German user-facing documentation/help; handoff/report conventions unchanged.
- Evidence over claims. Preserve actual data-mode labels, recommendation-only
  scope, exact interval and all BKL-006..008 fixes.
- No new scientific/CO2 thresholds or accuracy claims. BKL-009 owns model work.
- No R2 implementation, no physical-browser claim.

## Closing report
Concise German: guide/help/axes/CO2 transparency, exact tests/build counts,
BEH/BKL/CHG/STATE evidence, check outputs, actual duration/token/server cost vs
estimate. No commit or deployment.
