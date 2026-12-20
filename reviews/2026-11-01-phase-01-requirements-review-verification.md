# Phase-01 requirements review — incorporation verification

- **Date:** 2026-11-01
- **Reviewer:** the same independent native Reviewer who issued F-01..F-10
- **Verified against:** actual draft/register/generated files, not the fixer's incorporation report
- **Overall verification verdict:** **PASS**

All ten original findings are **VERIFIED-FIXED**. No original finding remains open or partially resolved, and no new formal finding was identified in the changed scope. This is solely the independent formal re-review; it is not the owner's content verdict, a phase-gate verdict, or approval to baseline. The original review record remains untouched.

## 1. Finding-by-finding verification

| Original finding | Status | Actual-file evidence |
|---|---|---|
| **F-01 — metric targets, model gate and 90-day weighting** | **VERIFIED-FIXED** | `requirements.md` lines 26–27 now name electricity price, grid demand and CO₂ intensity separately, require eight MAE/RMSE metrics per target / 24 total, and make every controlling target-specific or explicitly aggregated MAE decisive for REQ-007. REQ-006 also requires recorded weights proving every recent-90-day observation outweighs every older observation. `OPEN-QUESTIONS.md` lines 54–60 offers consistent target-specific and normalised cross-target gate options. |
| **F-02 — subjective REQ-019 usability** | **VERIFIED-FIXED** | `requirements.md` line 39 replaces “remains usable” with per-client checks on every OQ-013 reference client: readable values, no overlap, no horizontal page scrolling and operable time-selection controls. |
| **F-03 — deferral could violate departure target** | **VERIFIED-FIXED** | `requirements.md` line 36 requires the later window to be before departure, the vehicle to be available/plugged during every proposed charging period, and the complete deferred schedule to pass every REQ-014 check. It expressly denies target relaxation through OQ-006 and routes infeasible targets to OQ-014; OQ-014 now also affects REQ-016 (`OPEN-QUESTIONS.md` line 27). |
| **F-04 — silent narrowing to three weighting presets** | **VERIFIED-FIXED** | `requirements.md` line 35 separates the immediately testable three-preset portion from the undecided continuous-weighting portion and forbids passing the latter before scope/normalisation are chosen. `OPEN-QUESTIONS.md` lines 28 and 122–126 adds phase-01 OQ-015 with three-preset, continuous and phased options, explicit source-fidelity/effort consequences and the normalisation prerequisite. No scope option was silently selected. |
| **F-05 — incomplete generation-carrier coverage** | **VERIFIED-FIXED** | `requirements.md` lines 22–23 requires a non-empty owner-selected carrier set for both historical and current data; every required carrier must be present, and empty/unavailable coverage fails and routes to OQ-007/OQ-016. `OPEN-QUESTIONS.md` lines 29 and 128–132 adds phase-01 OQ-016 with full source-available, wind/solar-only and owner-named reduced-set options plus forecast/analysis consequences. |
| **F-06 — empty vehicle history could pass** | **VERIFIED-FIXED** | `requirements.md` line 29 requires an agreed non-empty fixture with at least one known trip and one known charging event. Both categories and both imported counts must be non-zero, counts/records must match without duplication, and absent capability/category fails and routes to OQ-008. |
| **F-07 — dangling wind/solar generation outlook** | **VERIFIED-FIXED** | New technology-neutral MUST `REQ-028` (`requirements.md` line 48) supplies complete 168-hour wind and solar generation series, with source-copy/derived-value rules and REQ-019 value consistency. REQ-019 consumes REQ-028; OQ-003/OQ-007/OQ-009 include REQ-028; OQ-007 verifies its fields; source coverage maps it under FR-03 and FR-08 (`requirements.md` lines 56 and 61). CHG/STATE/generated counts include it. |
| **F-08 — responsive-client omissions** | **VERIFIED-FIXED** | `requirements.md` lines 37 and 40 applies readable/no-overlap/no-horizontal-scroll and operable-control checks to REQ-017 and REQ-020 on every OQ-013 client. `OPEN-QUESTIONS.md` line 26 now lists both requirements in OQ-013's affected IDs. |
| **F-09 — credential statement broader than test** | **VERIFIED-FIXED** | `requirements.md` line 45 narrows the statement expressly to persistent storage and application logs, matching the existing plaintext/encrypted-at-rest criterion and primary NFR-03 without adding an algorithm or unapproved security scope. |
| **F-10 — untested “driving status” promise** | **VERIFIED-FIXED** | `requirements.md` line 28 narrows REQ-008's statement to current SoC, remaining range, plug state and charging power, exactly the four fields imported/displayed by its criterion and grounded in FR-05. |

**Result count:** 10 VERIFIED-FIXED | 0 partial | 0 open | 0 new findings.

## 2. Cross-reference and register verification

- All **28 REQ IDs** are sequential REQ-001..REQ-028; priorities are 26 MUST and 2 SHOULD. All **16 OQs** are open and assigned. All 57 machine-readable REQ/RISK references in OQ affected cells resolve to actual entities.
- The source-coverage note still contains exactly **14 rows (10 FR + 4 NFR)** and now maps all 28 REQ IDs at least once. REQ-028 is linked from REQ-019, OQ-003/OQ-007/OQ-009 and the FR-03/FR-08 coverage rows. OQ-013 includes REQ-017/020, and OQ-014 includes REQ-016.
- New OQ-015/OQ-016 have owner-decidable alternatives, trade-offs, phase-01 resolve-by assignments and affected REQ IDs. `OPEN-QUESTIONS.md` lines 140–142 correctly adds both to the phase-01 critical path.
- CHG-002 (`CHANGELOG.md` lines 17–23) accurately describes takeover plus review fixes, 28 REQ / 16 OQ / 3 RISK, new REQ-028/OQ-015/OQ-016, affected ranges REQ-001..028 and OQ-001..016, regenerated artifacts, no implementation/BEH impact and pending verification/owner/gate status.
- `STATE.md` lines 9–19 remains DRAFT/in review, reports 28 REQ / 16 OQ / 3 RISK / 0 real BKL, and sequences same-reviewer verification before owner content decisions and the later owner gate verdict.
- `INDEX.md` reports the same 28/16/3 counts. `TRACEABILITY.md` contains all 28 REQ rows; downstream coverage remains empty/open as expected before phase 02. The graph contains 52 nodes and 48 CHG `affects` edges (one from CHG-001 and 47 from CHG-002).

## 3. Exact command and mechanical evidence

`python tools/build_index.py` — **exit 0**, exact output:

```text
graph: 52 nodes | 48 edges (affects 48) | excerpts 50
IF 0 (pinned 0) | no integration test: none
REQ 28 | DEC 1 | OQ 16 | RISK 3 | CHG 2 | BKL 0 | covered 0 | allocated 0
uncovered (status open): REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028
```

`python tools/query_graph.py orphans` — **exit 0**, exact output:

```text
orphans: 2 node(s) without any edge
  release (2): R0, R1
```

The uncovered REQ rows remain expected before the phase-02 coverage table. R0/R1 remain the unassigned template release placeholders, not orphaned requirements.

Independent read-only parser output after the build:

```text
REQ 28 REQ-001 REQ-028 sequential True
priorities {'MUST': 26, 'SHOULD': 2}
source rows 14 FR 10 NFR 4
mapped REQ unique 28 missing []
OQ 16 open 16
OQ affected refs 57 invalid []
TRACE REQ rows 28
graph nodes 52 edges 48 affects 48
forbidden IDs in REQ statements []
```

## 4. Remaining owner decisions

The formal verification does not close any OQ. The owner must still decide the six phase-01 questions: OQ-001 (control scope), OQ-002 (price basis), OQ-003 (time resolution), OQ-014 (infeasible target), OQ-015 (weighting scope) and OQ-016 (carrier scope). OQ-004..013 remain assigned to phase 02. The mandatory owner content review and the owner's later phase-gate verdict remain pending; no baseline has been set.
