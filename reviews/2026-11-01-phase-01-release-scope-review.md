# Owner-directed release scope — independent formal review

- **Date:** 2026-11-01
- **Reviewer:** same independent phase-01 Reviewer; not the release-scope Author
- **Scope:** exact owner sequence decision, DEC-002, all R1/R2/unscheduled memberships for 30 REQ, OQ-018, CHG/STATE/generated graph
- **Overall formal-review verdict:** **PASS**

This is not an owner content/item verdict, final gate verdict, release implementation or baseline approval. No reviewed file, gate worksheet or prior review record was edited.

## 1. Findings

**No findings.** Severity counts: 0 `fix before verdict` | 0 `should fix` | 0 `minor`.

DEC-002 faithfully records the accepted owner sequence. Every requirement is assigned exactly once across R1, R2 or explicit unscheduled treatment, and OQ-018 preserves the undecided MVP UI/portability boundary.

## 2. Owner decision and DEC-002 verification

The binding owner handoff line 6 and `DECISIONS.md` line 25 contain the exact same German decision text; the mechanical comparison returned `owner quote exact in DEC-002 True`.

`DECISIONS.md` lines 20–26 is sound:

- status is accepted explicitly as the owner's 2026-11-01 decision;
- context distinguishes the decided forecast/API-first sequence from the still-open UI/full-portability boundary;
- alternatives are genuine and have trade-offs: forecast/API first, one combined release, or vehicle/charging first;
- option A implements the owner's actual sequence: R1 has the mandated REQ-004/029/030 core plus identified forecast enablers, followed by vehicle integration/learned profile/charging in R2;
- consequences keep REQ-019/023 explicitly unscheduled under OQ-018, OQ-017 in phase 02 and RISK-004 relevant;
- the entry expressly does not claim item/gate/baseline approval or release implementation.

The marker links REQ-004/019/023/029/030, OQ-017/018, RISK-004, R1 and R2. Generated INDEX shows two accepted DECs and the same DEC-002 links.

## 3. Complete release-membership verification

### R1 — MVP: sound

`RELEASES.md` lines 16–21 contains exactly ten whole requirements:

- **Owner-mandated core:** REQ-004, REQ-029, REQ-030.
- **Explicit enabling dependencies:** REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-028.

This is a coherent enabling chain: weather/generation inputs, historical/current data, forecast output/performance, continuous learning/model gate, the separately operable module and its external API. The dependencies are clearly marked as existing supporting requirements for owner-gate review, not new product scope. No vehicle integration, learned driver profile, charging planning/override or vehicle/history UI requirement is present. REQ-029's mention of the charging optimizer only defines the module-isolation condition; it does not pull charging functionality into R1.

### R2 — vehicle/charging follow-up: sound

`RELEASES.md` lines 23–26 contains exactly 18 whole requirements:

- REQ-008..018;
- REQ-020..022;
- REQ-024..027.

This covers vehicle access/history/polling/manual fallback, learned driver profiles, charging optimization/deferral/comparison/override, associated vehicle/history UI and vehicle-related extensibility/security/fault tolerance. Combined requirements remain whole: notably REQ-020 is not split to move its price/CO₂ history portion into R1, and REQ-024..027 are not partially reworded for release purposes. REQ-019 is not automatically included.

### Explicitly unscheduled: sound

`RELEASES.md` lines 28–32 contains only REQ-019 and REQ-023, each pending OQ-018 and expressly not forced into R2. Neither is deleted nor silently scheduled. “Not planned” remains empty.

### Mechanical all-30 result

```text
R1 10 REQ-001,REQ-002,REQ-003,REQ-004,REQ-005,REQ-006,REQ-007,REQ-028,REQ-029,REQ-030 exact True
R2 18 REQ-008,REQ-009,REQ-010,REQ-011,REQ-012,REQ-013,REQ-014,REQ-015,REQ-016,REQ-017,REQ-018,REQ-020,REQ-021,REQ-022,REQ-024,REQ-025,REQ-026,REQ-027 exact True
unscheduled 2 REQ-019,REQ-023 exact True
union 30 missing [] overlaps []
R1 vehicle/charging leakage []
owner quote exact in DEC-002 True
MUST not MVP rule True
release date tokens []
graph in_release 28 R1 10 R2 18
graph nodes 58 edges 90 edge types {'affects': 54, 'decides': 5, 'links': 1, 'closes': 2, 'in_release': 28}
```

The release file is ordered, uses ID-only requirement membership entries and has no dates. Line 14 explicitly states that MUST priority does not itself mean MVP membership, removing the template conflict.

## 4. OQ-018 verification

`OPEN-QUESTIONS.md` line 32 assigns OQ-018 to **phase 01**, status open, with affected REQ-004/019/023/028/030 and RISK-002/004. Lines 142–146 provide all required owner-decidable alternatives without selecting one:

- **A — API-only:** excludes REQ-019 and does not commit REQ-023; smallest scope and least validation effort, but no graphical view or full portability commitment.
- **B — API plus graphical forecast view:** adds REQ-019 only; adds UI/reference-client effort while full portability remains uncommitted.
- **C — API, graphical view and full portability:** adds REQ-019 and REQ-023; broadest MVP with UI and multi-environment installation/startup/journey validation.

The unselected treatment is explicit: under A both REQ-019/023 remain unscheduled; under B REQ-023 remains unscheduled; no unselected requirement is deleted or forced into vehicle/charging R2. The text says “no option is selected”, and OQ-018 is correctly included in the phase-01 critical path at lines 154–157.

## 5. CHG, STATE and generated-register consistency

- CHG-002 (`CHANGELOG.md` lines 17–23) accurately records accepted DEC-002, the owner-mandated R1 core and seven enablers, R2 follow-up, REQ-019/023 unscheduled under phase-01 OQ-018, actual 30 REQ / 18 OQ / 4 RISK / 2 DEC counts, affected IDs, MUST/MVP rule removal and no requirement/implementation/BEH change.
- `STATE.md` lines 9–19 remains DRAFT/in review, reports 30 REQ / 18 OQ / 4 RISK / 2 DEC, places this independent release-scope review before the refreshed owner gate and leaves OQ-018 as an owner phase-01 choice.
- `INDEX.md` matches those counts and DEC-002's links. `TRACEABILITY.md` continues to contain all 30 REQ rows. The generated graph has 58 nodes and 90 edges, including 28 `in_release` edges (10 R1 + 18 R2); the two unscheduled requirements correctly have no release edge.

## 6. Exact required-command evidence

`python tools/build_index.py` — **exit 0**, exact output:

```text
graph: 58 nodes | 90 edges (affects 54, closes 2, decides 5, in_release 28, links 1) | excerpts 56
IF 0 (pinned 0) | no integration test: none
REQ 30 | DEC 2 | OQ 18 | RISK 4 | CHG 2 | BKL 0 | covered 0 | allocated 0
uncovered (status open): REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029, REQ-030
```

`python tools/query_graph.py orphans` — **exit 0**, exact output:

```text
orphans: 0 node(s) without any edge
```

The 30 uncovered REQ rows remain expected before the phase-02 coverage table and are not release-scope findings.

## 7. Remaining owner items

The owner must still decide OQ-018 (A/B/C) and the other phase-01 OQ-001/002/003/014/015/016, then perform the mandatory content/item review and later final gate verdict. OQ-017 and OQ-004..013 remain phase-02 decisions. Coordinator refresh of the gate worksheet after this formal PASS is separate follow-up work, not Reviewer scope.
