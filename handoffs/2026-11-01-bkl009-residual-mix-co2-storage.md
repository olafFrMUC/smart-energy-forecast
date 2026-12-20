# Handoff: BKL-009 residual-mix CO2 and storage adaptation

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED/CLOSED.** Author/Researcher/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; artificial 20 g/kWh floor removed, documented factors with load/mix/imports, guarded rolling allocation, zero-default battery scenarios and BEH-013 implemented (CHG-023).
- Independent model review PASS; WARN-001 double-count and WARN-002 triple prediction were fixed and same-reviewer verified PASS (CHG-024/BKL-012/013 closed). BKL-010/011 remained open at this unit's close and were later closed by CHG-025 evidence.
- Final 35 backend + 7 frontend tests/build PASS, graph/BEH checks green. Actual L-scale work, server EUR 0, token unavailable. No commit/deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, BKL-009..011, current forecast/load/calibration/backfill/
  persistence implementation and the two bounded research reports. Reuse the
  seasonal load/residual/price and guarded activation paths.

## Task
Implement the third model-package unit: replace the artificial CO2 heuristic
and floor with an explainable generation-mix/residual-load model that adapts to
mix changes and storage scenarios. Preserve honest uncertainty and data reuse.

### Requirements

1. **Documented factors:** research bounded authoritative/public emission-factor
  references and record configurable operational factors for coal, gas, biomass,
  hydro, nuclear, wind, solar and imports. Cite source/URL/assumptions in
  `research/2026-11-01-bkl009-co2-mix-storage.md`. Do not imply lifecycle-perfect
  or country-specific measured intensity; imports need an explicit estimated
  configurable factor.
2. **CO2 formula:** compute intensity from energy-weighted emissions divided by
  load, using actual/forecast carriers and residual load. Include imports/
  exports and surplus honestly; handle zero/negative load and missing carriers
  with typed limitations. Remove the `max(20, 420 - wind/150 - solar/120)`
  formula and its artificial floor from the active forecast path. Zero/low
  values are allowed only when the model mix supports them, with origin labels.
3. **Adaptation to mix changes:** learn/update fossil residual allocation and
  import assumptions from rolling recent dispatch data with guarded versioned
  activation, not fixed forever gas/coal shares. Preserve the previous version
  on worse/insufficient evidence. Show model/factor version and limitations.
4. **Battery/storage scenarios:** represent storage separately from generation
  with configurable energy capacity, charge/discharge power and round-trip
  efficiency. Default zero storage means no hidden battery. Implement a small
  deterministic scenario that shifts residual load/charging/discharging and
  changes both price features and CO2 estimates; no unsupported live-battery
  telemetry claim. Keep scenario inputs/results reusable for later optimization.
5. **Price interaction:** use scenario-adjusted residual load in the BKL-010
  price model. Keep day-ahead source_copy where known and empirical uncertainty;
  acknowledge price forecasting limits and battery/market shocks, no certainty.
6. **Real/local evidence:** test known mixes, high/low residual load, imports/
  exports, zero load/missing data, changed fossil shares and storage charge/
  discharge/efficiency. If feasible without reformulating the prior STOP, run
  one bounded evaluation on the already captured January+June data after the
  documented UTC CLI fix. Record actual result; no extra provider loop. Do not
  close BKL-010/011 without their required long real-history evidence.
7. **UI/docs:** expose CO2 model/factor/storage-scenario status with BEH-013
  and executed test. Update German guide/help with load-based formula, mix
  adaptation, battery scenarios and remaining uncertainty. Add CHG-023 and
  update STATE/BACKLOG/BEH/generated files. Close BKL-009 only when the active
  heuristic/floor is gone and evidence/tests support the new model.

Done criterion: documented configurable factors; active load/mix CO2 model
without artificial floor; rolling mix adaptation and storage scenarios tied to
price; actual tests and any bounded evaluation recorded; BEH-013/German docs;
full backend/frontend tests and production build PASS; BKL-009 disposition
truthful and BKL-010/011 gaps unchanged unless independently satisfied;
CHG-023/STATE and graph checks current. No deployment yet.

**Artifact impact:** `obsoletes: artificial CO2 floor/heuristic; updates:
generation-mix/residual-load CO2, rolling allocation, battery scenarios and
price interaction/tests; BEH-013; BKL-009; German guide/help; CHG/STATE`.

Abort condition: <=3 targeted source/reference attempts and at most one bounded
re-evaluation of already captured data after the documented UTC fix. STOP and
report gaps; no paid/Electricity Maps calls, deployment, commits or new bulk
backfill in this unit.

## Estimate
- Duration: L (day+) if broad validation is possible; keep model bounded.
- Token cost: ~EUR 5-10 estimate.
- Server cost: EUR 0 expected.
- Uncertainty: factor comparability, import assumptions and limited real history.
- Model class: standard.

## Your role(s)
Author/File-Holder for model/scenarios/runtime/docs; Researcher for factors/
bounded evidence; Registrar for BEH/BKL/CHG/STATE/generated files. Independent
review of the complete BKL-011/010/009 bundle follows next.

## Write-scope
- `src/backend/app/`, `src/backend/tests/`, `src/backend/pyproject.toml`
- `src/frontend/src/`
- `research/2026-11-01-bkl009-co2-mix-storage.md`
- `docs/BENUTZERHANDBUCH.md`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No `.env`/secrets, deployment, commits or R2 work.

## Rules
- No artificial CO2 floor, unsupported measured-intensity claim or silent
  import/dispatch assumption. Keep negative residual/surplus and data gaps visible.
- Storage is a scenario, not fake measured battery data. Default zero storage.
- German user docs; research English. Preserve all BKL-010/011 functionality.

## Closing report
Concise German: factors/formula/mix adaptation/storage/price interaction,
actual tests/evaluation, BKL dispositions, BEH/CHG/STATE checks and actual cost/
duration. No commit/deploy. Coordinator dispatches the independent bundle review.
