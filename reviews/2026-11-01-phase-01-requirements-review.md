# Phase-01 requirements — independent formal review

- **Date:** 2026-11-01
- **Reviewer:** independent native Reviewer (not the Author/Registrar)
- **Scope:** all 27 REQ rows, all 14 Gemini FR/NFR source mappings, all 14 OQs, RISK/GLOSSARY/BACKLOG, CHG-002/STATE, generated INDEX/TRACEABILITY/graph
- **Method:** `workshop/skills/testable-requirements/README.md` and `workshop/skills/review-gates/README.md`
- **Overall formal-review verdict:** **NEEDS-FIXES**

This is the independent formal review only. It is not the owner's content verdict, a phase-gate verdict, or approval to baseline. No reviewed artifact was edited by the Reviewer; only this record and the generated build outputs are in scope.

## 1. Finding summary

| Severity | Count | Finding IDs |
|---|---:|---|
| fix before verdict | 6 | F-01, F-02, F-03, F-05, F-06, F-07 |
| should fix | 4 | F-04, F-08, F-09, F-10 |
| minor | 0 | — |
| **Total** | **10** | |

The four formal perspectives are therefore not yet all satisfied: source/input **completeness** has F-05/F-07, **unambiguity** has F-03/F-10, **testability** has F-01/F-02/F-06/F-09, and **owned/traceable source coverage** has the clarification items F-04/F-08. Mechanical register currency itself is sound.

## 2. Mechanical and command evidence

### Required commands

`python tools/build_index.py` — **exit 0**, exact output:

```text
graph: 49 nodes | 45 edges (affects 45) | excerpts 47
IF 0 (pinned 0) | no integration test: none
REQ 27 | DEC 1 | OQ 14 | RISK 3 | CHG 2 | BKL 0 | covered 0 | allocated 0
uncovered (status open): REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027
```

`python tools/query_graph.py orphans` — **exit 0**, exact output:

```text
orphans: 2 node(s) without any edge
  release (2): R0, R1
```

The 27 uncovered REQ rows are expected before the phase-02 coverage table and are not findings. R0/R1 are still template release placeholders (`RELEASES.md` lines 14–20), not orphaned requirements. The generated graph contains the expected 45 CHG `affects` edges: CHG-001→DEC-001 and CHG-002→all 27 REQ + 14 OQ + 3 RISK.

### Independent mechanical row/coverage audit

A read-only Python row parser produced:

```text
REQ 27 REQ-001 REQ-027 sequential True
priorities {'MUST': 25, 'SHOULD': 2}
source rows 14 FR 10 NFR 4
mapped REQ unique 27 missing []
OQ 14 open 14
OQ affected refs 48 invalid []
forbidden architecture/test IDs in REQ statements []
```

Thus every source item has a mapping and every REQ occurs in that mapping; the findings below concern semantic completeness/testability, not missing rows. `INDEX.md` agrees with the actual counts. `TRACEABILITY.md` has all 27 REQ rows, all open with empty downstream coverage as expected. `STATE.md` lines 9–19 correctly says DRAFT/in review, gives 27 REQ / 14 OQ / 3 RISK / 0 real BKL and sequences independent review → incorporation/review verification → owner content review/gate.

## 3. Findings

### F-01 — Forecast metric count and model gate do not identify their target variables
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` lines 26–27 (REQ-006, REQ-007); `OPEN-QUESTIONS.md` lines 17 and 52–56 (OQ-004). Source comparison: `geminiPrework/01_...md` line 21 and `03_...md` lines 78–83.
- **What:** REQ-006 promises to learn from prices, grid demand and carbon intensity, then requires “all eight metrics” without saying which forecast target(s) they describe. MAE/RMSE × four horizons gives eight **per target**; price and CO₂ together would give 16, and grid demand would add another eight. REQ-007 then compares a singular “validation MAE”, while OQ-004 does not explicitly decide target-specific gates or cross-target aggregation. REQ-006's pass line also checks only metric retention and run completion, not that the stated 90-day weighting was applied.
- **Why:** Two implementations can retain different metric sets or activate different models and both claim compliance. The three-part criterion lacks an unambiguous measured quantity, and the source's learning/weighting behaviour can be absent while the pass line still succeeds.
- **Suggested fix:** Name the metric set per forecast target and horizon (or an explicitly owner-approved aggregation), extend OQ-004's options/affected wording accordingly, define which target-specific MAE(s) control REQ-007, and add a pass check that the recent-90-day weighting is actually applied.

### F-02 — “Usable” is an undecidable UI pass condition
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` line 39 (REQ-019), final clause.
- **What:** The criterion requires the forecast view to “remain usable” on OQ-013 clients without defining an observable layout/interaction pass line.
- **Why:** “Usable” is a judgement, not a measurement with conditions and pass/fail threshold; two reviewers can reach different verdicts even after OQ-013 selects the clients.
- **Suggested fix:** Replace it with concrete checks, for example the REQ-018 conditions (no overlap or horizontal page scrolling, readable values and operable time-selection controls) applied to every OQ-013 reference client. Do not move those test conditions into the requirement statement.

### F-03 — Smart deferral can pass while violating the departure target
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` lines 34 and 36 (REQ-014 and REQ-016); `OPEN-QUESTIONS.md` lines 64–68 (OQ-006).
- **What:** REQ-016 passes when charge above the safety minimum moves to a window 2–5 days later, but its fixture and pass line do not require that window to precede departure or the resulting schedule to satisfy REQ-014. A safety minimum under OQ-006 is not necessarily the requested target.
- **Why:** A proposal can satisfy REQ-016 literally yet miss the driver's target at departure, contradicting a MUST requirement and creating a safety-relevant optimisation error.
- **Suggested fix:** Add departure/availability constraints to the deferral fixture and require the complete deferred schedule to satisfy REQ-014; if intentional target relaxation is desired, prepare that as an explicit owner scope decision rather than implying it through OQ-006.

### F-04 — Detailed source's continuous weighting is silently narrowed to three presets
- **Severity:** should fix
- **Location:** `01-requirements/requirements.md` line 35 (REQ-015); source `geminiPrework/03_SW_Workshop_Phase01_Requirements_und_Register_Smart_EV.md` line 108; primary FR-07 at `geminiPrework/01_...md` line 24.
- **What:** The detailed candidate explicitly supports continuous `α ∈ [0,1]`; the draft tests only 1, 0 and 0.5 and its statement offers only cost/carbon/balance choices. The primary FR permits three modes, so this is a source-adaptation/scope clarification, not a request to adopt the solver design.
- **Why:** The takeover silently drops a detailed source behaviour without an OQ or explicit adaptation note; later design cannot tell whether three presets are the intended product scope or an accidental reduction.
- **Suggested fix:** Either retain technology-neutral acceptance coverage for intermediate weightings (including how cost/CO₂ normalisation is decided) or explicitly record the three-preset reduction for owner content review.

### F-05 — FR-02 historical generation coverage is narrower than the primary source
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` lines 22–23 and source-coverage line 54 (REQ-002/REQ-003, FR-02); primary source `geminiPrework/01_...md` line 19.
- **What:** FR-02 requires historical and current electricity generation **by energy carrier**. REQ-002's initial historical load requires only wind and solar generation. REQ-003 says “generation-by-source” for updates but does not repair the initial-history pass set or define the required carriers.
- **Why:** The FR-02 mapping exists mechanically but an implementation with only wind/solar history passes while part of the primary source intent is absent. This is a completeness gap, unless the owner deliberately reduces scope.
- **Suggested fix:** Align the historical and current generation-series definitions with the intended carrier set, or add an owner-decidable scope OQ/adaptation note identifying the reduced set and its forecast consequences.

### F-06 — Vehicle-history criterion can pass on an empty source
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` line 29 (REQ-009); `OPEN-QUESTIONS.md` lines 76–80 (OQ-008). Source FR-05 at `geminiPrework/01_...md` line 22.
- **What:** REQ-009 imports “every … record exposed by that source” and compares counts. If the selected access option exposes no trip/charging history, zero imported records equals zero source records and the MUST requirement passes. Unlike REQ-008, missing capability does not fail or trigger an OQ-008 scope review.
- **Why:** The acceptance test is vacuous precisely when the unverified vehicle source lacks the required history; it does not establish the promised learning/analysis data.
- **Suggested fix:** Use an agreed non-empty source fixture containing known trip and charging events, require both categories and their counts/records to match, and make absent history capability fail and route to OQ-008 scope review.

### F-07 — REQ-019 requires renewable-generation forecasts that no REQ supplies
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` lines 21, 24 and 39 (REQ-001, REQ-004, REQ-019); source candidate `geminiPrework/03_...md` lines 68–73 and 113–121.
- **What:** REQ-019 must display wind and solar **forecasts**. REQ-001 supplies weather variables, REQ-003 current/historical generation, and REQ-004 only price/CO₂ outlooks. No requirement or linked source-selection OQ establishes the wind/solar generation-forecast input to the view.
- **Why:** This is a dangling dependency: the UI acceptance cannot be derived from the promised system capabilities. Copying only the source's presentation row while omitting its functional generation-forecast predecessor leaves FR-08 incomplete.
- **Suggested fix:** Add or extend a technology-neutral requirement for the needed wind/solar generation outlook and link it to REQ-019/OQ-007, or identify a verified external generation-forecast input through the existing source-selection decision. Keep model/stage choices out of the statement.

### F-08 — Responsive-client coverage and OQ-013 omit the comparison/history views
- **Severity:** should fix
- **Location:** `01-requirements/requirements.md` lines 37 and 40 (REQ-017, REQ-020); `OPEN-QUESTIONS.md` lines 26 and 106–110 (OQ-013); source candidate `geminiPrework/03_...md` lines 113–121.
- **What:** OQ-013 names REQ-018/019/021/022 but not REQ-017/020. The comparison and history criteria have no reference-client/layout checks, although the source candidate places live, forecast and history views in one responsive desktop/smartphone app.
- **Why:** Client acceptance is inconsistent across sibling UI requirements, and the OQ's affected-ID list does not cover all affected views. Desktop-only history could pass despite the source's responsive-app intent.
- **Suggested fix:** Add REQ-017 and REQ-020 to OQ-013 and apply objective reference-client checks to their criteria, or explicitly record why those views are excluded from responsive scope.

### F-09 — Credential statement is broader than its disclosure test
- **Severity:** should fix
- **Location:** `01-requirements/requirements.md` line 45 (REQ-025); primary NFR-03 at `geminiPrework/01_...md` line 35.
- **What:** The statement protects credentials against disclosure generally, while the criterion checks only persistent storage and application logs. Plaintext disclosure in transit or another exposed output would not fail. The primary source specifically requires encrypted storage.
- **Why:** A broad security promise receives a narrower acceptance test, allowing a false pass on the stated requirement.
- **Suggested fix:** Either narrow the plain-domain statement to the source-grounded storage/log protection or extend the criterion to the intended disclosure channels through an explicit owner scope decision; do not prescribe an encryption product/algorithm.

### F-10 — “Driving status” has no corresponding field or acceptance check
- **Severity:** should fix
- **Location:** `01-requirements/requirements.md` line 28 (REQ-008); source FR-05 at `geminiPrework/01_...md` line 22.
- **What:** The statement promises current charging **and driving status**, but the criterion reads/displays only SoC, remaining range, plug state and charging power. No driving-state term is defined or tested.
- **Why:** A stakeholder can reasonably expect parked/driving state from the statement, while an implementation without it passes; the statement and test do not describe the same promise.
- **Suggested fix:** Narrow the statement to the source-grounded charge/range/plug/charging-power status, or define the intended driving-status field and add it to the OQ-008 capability check and acceptance criterion.

## 4. REQ-by-REQ review record

Every statement was separately checked for plain-domain WHAT/WHOM wording and absence of metrics, thresholds, fixtures, SUB/IF/TC IDs and technology choices. Every criterion was checked for measurement, conditions, pass/fail line, source fidelity and non-vacuous OQ linkage.

| REQ | Result | Evidence / linked finding |
|---|---|---|
| REQ-001 | Sound | FR-01 weather fields, 168 h, refresh/gap/outage conditions separated into criterion. |
| REQ-002 | Finding | F-05; units and 0.1 €/MWh→ct/kWh conversion are otherwise correct. |
| REQ-003 | Sound | Current-vs-historical split from REQ-002 is meaningful; source update timing retained as candidate. |
| REQ-004 | Sound | Complete horizon, exact published-price branch, prediction bands, OQ-002/OQ-003 links. |
| REQ-005 | Sound | Source <10 s candidate has environment, workload and elapsed-time pass line. |
| REQ-006 | Finding | F-01 target/metric ambiguity and missing weighting pass check. |
| REQ-007 | Finding | F-01 singular validation MAE; predecessor-retention branches otherwise testable. |
| REQ-008 | Finding | F-10; required source fields and missing-field failure are otherwise explicit. |
| REQ-009 | Finding | F-06 empty-source vacuity. |
| REQ-010 | Sound | State-specific polling and asleep wake/poll limits retained without connector choice. |
| REQ-011 | Sound | Manual fallback has disabled-access condition, exact inputs and no-request check. |
| REQ-012 | Sound | Criterion is explicitly open under assigned OQ-005 and cannot be reported passed prematurely. |
| REQ-013 | Sound | Seven profiles, recurring fixture and insufficient-history default are separated; OQ-005 is genuine. |
| REQ-014 | Sound individually | Feasible constraints and infeasible OQ-014 split are clear; interaction defect is F-03. |
| REQ-015 | Finding | F-04; extreme-mode and compromise checks are otherwise separated from statement. |
| REQ-016 | Finding | F-03 departure-target conflict; >15% boundary itself is explicit. |
| REQ-017 | Finding | F-08; baseline arithmetic and units are otherwise decidable. |
| REQ-018 | Sound | Objective client/layout/value checks and OQ-013 linkage. |
| REQ-019 | Findings | F-02 subjective usability and F-07 dangling generation forecasts. |
| REQ-020 | Finding | F-08; fixture-based historical counts/totals/differences are otherwise exact. |
| REQ-021 | Sound | OQ-001 control-scope branch and <2 s source candidate are explicit. |
| REQ-022 | Sound | Separate/combined input changes, latest-input and REQ-014 checks, latency candidate. |
| REQ-023 | Sound | Same-package/no-code-change test leaves deployment/packaging to OQ-012. |
| REQ-024 | Sound | Extension demonstration and existing-function regression line without adapter/protocol DEC. |
| REQ-025 | Finding | F-09 statement/test scope mismatch; storage/log checks themselves are precise. |
| REQ-026 | Sound | Local journeys, outbound capture and vehicle-service inbound exception are explicit. |
| REQ-027 | Sound | Separate outages, cached/fallback behaviour, OQ-001/OQ-014 and REQ-014 safety constraint. |

No additional contradictory or duplicate pair was found: acquisition/currentness (REQ-002/003), forecast content/latency (REQ-004/005), learning/gating (REQ-006/007), vehicle acquisition/dashboard (REQ-008/018), current/historical comparison (REQ-017/020), and normal/manual/fallback charging are meaningful splits apart from the findings above.

## 5. All 14 source FR/NFR mappings

| Source item | Mapped REQ | Review result |
|---|---|---|
| FR-01 weather aggregation | REQ-001 | Sound, including cloud cover from the primary source. |
| FR-02 grid and market aggregation | REQ-002, REQ-003 | F-05 historical carrier coverage. |
| FR-03 price and CO₂ forecasts | REQ-004, REQ-005 | Sound; architecture/model proposals not adopted. |
| FR-04 continuous learning | REQ-006, REQ-007 | F-01 metric/gate decidability. |
| FR-05 VW ID.3 integration | REQ-008..011 | F-06/F-10; polling and manual fallback sound. |
| FR-06 mobility and consumption learning | REQ-012, REQ-013 | Sound with explicit OQ-005 quality/default decision. |
| FR-07 charging recommendation/optimization | REQ-014..017 | F-03/F-04; output arithmetic retained. |
| FR-08 web dashboard | REQ-018, REQ-019 | F-02/F-07; PWA/framework not silently accepted. |
| FR-09 historical analysis | REQ-020 | F-08 responsive-client scope; historical calculations sound. |
| FR-10 manual override | REQ-021, REQ-022 | Sound. |
| NFR-01 local/cloud portability | REQ-023 | Sound; Docker remains an OQ candidate, not a DEC. |
| NFR-02 extensibility | REQ-024 | Sound and technology-neutral. |
| NFR-03 credential/local-data protection | REQ-025, REQ-026 | F-09 for credential breadth; local-data criterion sound. |
| NFR-04 external-service fault tolerance | REQ-011, REQ-021, REQ-027 | Sound; no guaranteed physically infeasible target is claimed. |

## 6. OQ, risk, glossary, backlog and decision review

### Sound areas

- All 14 OQ rows are open, have a resolve-by phase and valid affected IDs; each proposal offers named alternatives, trade-offs and a recommendation. OQ-001/002/003/014 are correctly identified as phase-01 content blockers; OQ-004..013 are assigned to phase 02. Except for F-01/F-04/F-08 clarifications, they are owner-decidable and do not make their criteria silently pass.
- OQ-007/008 appropriately treat API/source capabilities as unverified. OQ-009..012 keep backend, ML/solver, persistence, frontend and deployment technologies as proposals, not accepted requirements or decisions.
- `RISKS.md` contains three source-grounded risks with likelihood/impact, mitigation, owner role and open status. Vehicle access, external-data and forecast/profile safety risks are justified; no generic project plan was imported.
- `GLOSSARY.md` defines ten relevant domain terms, including SoC, plug state, price/tariff, CO₂ intensity, immediate baseline and smart-deferral terms. No architecture register was introduced.
- `BACKLOG.md` has only the template sentinel; build correctly counts zero real open BKL items. The next-free marker is intact and Gemini BKL-001..008 were not imported.
- `DECISIONS.md` contains only accepted DEC-001 “Adopt V-model lifecycle”. No Gemini DEC-001..004 technology proposal, SUB/IF architecture register, TC phase-05 row or generic backlog plan was adopted.

### Register/change/generated-file consistency

- CHG-002 (`CHANGELOG.md` lines 17–22) has the correct date, reason, actual 27/14/3 counts, machine-readable REQ-001..027 / OQ-001..014 / RISK-001..003 affected IDs and generated-file impact. Its no-implementation/no-BEH statement matches the artifact scope.
- `INDEX.md`, `TRACEABILITY.md` and `graph.json` were regenerated by the required command, not edited manually. Counts and graph relations match the actual registers.
- Source numeric targets are framed as unreviewed candidates, not verified facts. Requirements remain DRAFT, unapproved and unbaselined.

## 7. Deferred owner/content items

The owner still needs to resolve phase-01 OQ-001 (control scope), OQ-002 (price basis), OQ-003 (time resolution) and OQ-014 (infeasible target), then perform the mandatory content review and later issue the gate verdict. OQ-004..013 remain assigned to phase 02. Findings F-04/F-05/F-07/F-08/F-09/F-10 may require explicit scope choices; the File-Holder should prepare/incorporate the formal fixes without pre-empting those choices. This review makes none of them.
