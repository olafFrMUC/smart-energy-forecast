# Phase-01 owner closure — independent formal verification

- **Date:** 2026-11-01
- **Reviewer:** same independent phase-01 Reviewer; not the closure Author
- **Scope:** every owner gate/choice, OQ/DEC answers, targeted requirement changes, releases, risks/glossary, CHG/STATE/generated graph
- **Overall formal-verification result:** **NEEDS-FIXES**

This is not a new owner verdict or gate verdict. The recorded owner content and final gate verdicts remain the owner's own PASS decisions. One targeted editorial/test-scope inconsistency prevents independent closure verification from being PASS. No reviewed file, prior review, gate record or baseline was changed by the Reviewer.

## 1. Finding summary

| Severity | Count | IDs |
|---|---:|---|
| fix before verdict | 1 | C-01 |
| should fix | 0 | — |
| minor | 0 | — |
| **Total** | **1** | |

### C-01 — REQ-030 still says “both series” after the owner added a third series
- **Severity:** fix before verdict
- **Location:** `01-requirements/requirements.md` line 50, REQ-030 opening test sentence and disabled-access clause (3); compare REQ-004 at line 24.
- **What:** REQ-004 now defines three distinct series: German exchange price, configurable end-customer price and CO₂ intensity. REQ-030 clause (1) correctly requires all three in successful responses, but its opening still asks the client to retrieve “both series”, and disabled-access denial still covers only “both series”. Mechanical check: `REQ-030 all-three success True`, `stale both-series phrases 2`.
- **Why:** The two remaining phrases make the external-retrieval and disabled-access scope ambiguous. In particular, the denial clause no longer unambiguously covers every series that the API can expose, weakening the owner's controlled-access/disabled-access behaviour after the price-basis change.
- **Suggested fix:** Replace both occurrences of “both series” with “all three series”, without changing the owner's controlled-access policy or selecting an OQ-019 mechanism. Rebuild generated files and have the same Reviewer verify the correction. This is an editorial alignment with the already recorded three-series requirement, not a new scope decision.

No other finding was identified in the closure scope.

## 2. Per-decision verification

| Owner decision / closure item | Status | Actual-file evidence |
|---|---|---|
| **All 30 REQ owner verdicts PASS** | **VERIFIED** | Gate section 2 contains exactly 30 REQ blocks; mechanical count is `{'PASS': 30}`. The section explicitly preserves the pre-decision text snapshot and points to targeted post-decision criteria/addendum. |
| **Release-scope owner verdict PASS** | **VERIFIED** | Gate line 623 records PASS; lines 606–625 record R1=11, R2=18 and only REQ-023 unscheduled. Actual `RELEASES.md` matches mechanically with no omissions/overlaps. |
| **Four content criteria and final gate PASS** | **VERIFIED** | Gate lines 654–659 record Complete, Unambiguous, Testable, Owned + traceable and final gate all PASS. Line 663 says `Owner conditions/actions: None`; no owner condition was invented. |
| **OQ-001 / DEC-003 — recommendations now** | **VERIFIED** | Gate lines 480 and 670, OQ answer lines 157–158 and DEC-003 lines 69–75 preserve recommendations now with active control only as possible future scope. REQ-021/027 require immediate-charging recommendations and no active start/stop. |
| **OQ-002 / DEC-004 — distinct German exchange/end-customer prices and config** | **VERIFIED** | Gate line 497, OQ answer lines 160–161 and DEC-004 lines 61–67 match the custom owner choice. REQ-004 keeps three distinct series, config-file components/basis and exact initial 0.34 EUR/kWh = 34 ct/kWh; REQ-017/020 preserve basis selection and distinct labels. |
| **OQ-003 / DEC-005 — 15-minute product** | **VERIFIED** | Gate line 514, OQ answer lines 163–164 and DEC-005 lines 53–59 select 15 minutes, not hourly-first. REQ-004/014/019/028 each contain 672 quarter-hour intervals for seven days; REQ-004/028 honestly leave external 15-minute capability/conversion to OQ-007 and label derived values. |
| **OQ-014 / DEC-006 — warning only** | **VERIFIED** | Gate line 531, OQ answer lines 166–167 and DEC-006 lines 45–51 select only the warning. REQ-014/016/027 require a visible warning, no guaranteed/achieved infeasible target and no unselected earliest-plan/immediate-offer combination. |
| **OQ-015 — deferred/open, no A/B/C selection** | **VERIFIED** | Gate line 548 and addendum line 671 say deferred/open with no choice. OQ register line 28 is open for Phase 02/R2; answer/DEC registers add no OQ-015 resolution or decision. REQ-015 retains the unresolved OQ-015 branch and no intermediate-weighting claim can pass prematurely. |
| **OQ-016 / DEC-007 — full German mix, conditional imports/exports** | **VERIFIED** | Gate line 565, OQ answer lines 169–170 and DEC-007 lines 37–43 select A with source-supported imports/exports. REQ-002/003 make every required generation carrier mandatory while permitting omission of import/export only for a documented, verified OQ-007 source limitation and prohibiting fabricated/substituted data. |
| **OQ-017 / DEC-008 — controlled access only** | **VERIFIED** | Gate addendum line 669, OQ answer lines 172–173 and DEC-008 lines 29–35 select controlled access, not public unauthenticated access. Fixed API keys remain only a candidate. REQ-030 requires authorised success, unauthorised/disabled denial and non-disclosure, subject only to C-01's stale cardinality wording. |
| **OQ-019 — concrete mechanism only** | **VERIFIED** | OQ register line 32 is open for Phase 02 and affects only REQ-030/RISK-004. Lines 150–153 offer fixed API keys and alternative controlled authentication/authorisation with trade-offs; no mechanism is selected and OQ-017/DEC-008 remains the settled policy. |
| **OQ-018 / DEC-009 — option B** | **VERIFIED** | Gate line 582, OQ answer lines 175–176 and DEC-009 lines 20–27 add REQ-019 to R1 while keeping REQ-023 explicitly unscheduled but binding for Phases 02/04. DEC-009 correctly carries `Amends: DEC-002`; DEC-002's original forecast/API-first decision text remains unchanged. |
| **OQ-004..013 remain open for Phase 02** | **VERIFIED** | Mechanical OQ status check confirms the exact open set OQ-004..013 plus OQ-015/OQ-019 and exactly seven resolved OQs. Gate carried table lines 631–648 keeps all 12 open questions and A-01 visible without treating them as owner gate conditions. |

## 3. Requirement-change integrity

The current 30 requirement rows were compared mechanically against the gate's complete pre-decision snapshot:

```text
gate REQ sections 30 verdicts {'PASS': 30}
release-scope PASS True
four content PASS True
final gate PASS True conditions none True
statement diffs ['REQ-030'] expected only REQ-030 True
criterion diffs ['REQ-002', 'REQ-003', 'REQ-004', 'REQ-014', 'REQ-016', 'REQ-017', 'REQ-019', 'REQ-020', 'REQ-021', 'REQ-027', 'REQ-028', 'REQ-029', 'REQ-030']
criterion diff set exact True unexpected []
672 in intended REQs {'REQ-004': True, 'REQ-014': True, 'REQ-019': True, 'REQ-028': True}
config/default present True
warning only True
REQ-030 all-three success True stale both-series phrases 2
```

Thus all 30 requirements remain, only REQ-030's statement changed as required for controlled access, and criterion changes are confined to the expected owner-decision/dependency set. No unrelated statement or criterion was silently rewritten. The requirements header records APPROVED AND BASELINED with later CHG/review required and a separate approval still needed for the git tag.

## 4. OQ/DEC and release mechanical evidence

```text
OQ total 19 status {'resolved': 7, 'open': 12}
resolved ['OQ-001', 'OQ-002', 'OQ-003', 'OQ-014', 'OQ-016', 'OQ-017', 'OQ-018']
open exact phase02/R2 set True ['OQ-004', 'OQ-005', 'OQ-006', 'OQ-007', 'OQ-008', 'OQ-009', 'OQ-010', 'OQ-011', 'OQ-012', 'OQ-013', 'OQ-015', 'OQ-019']
OQ-015 deferred no gate choice True
OQ-019 mechanism only True
answer DEC map exact True {'OQ-001': 'DEC-003', 'OQ-002': 'DEC-004', 'OQ-003': 'DEC-005', 'OQ-014': 'DEC-006', 'OQ-016': 'DEC-007', 'OQ-017': 'DEC-008', 'OQ-018': 'DEC-009'}
DEC-003..009 accepted True
DEC decision snippets {3: True, 4: True, 5: True, 6: True, 7: True, 8: True, 9: True}
OQ-017 fixed keys not selected True
OQ-018 B architecture binding True
```

```text
R1 11 REQ-001,REQ-002,REQ-003,REQ-004,REQ-005,REQ-006,REQ-007,REQ-019,REQ-028,REQ-029,REQ-030 REQ-019 included True
R2 18 REQ-008,REQ-009,REQ-010,REQ-011,REQ-012,REQ-013,REQ-014,REQ-015,REQ-016,REQ-017,REQ-018,REQ-020,REQ-021,REQ-022,REQ-024,REQ-025,REQ-026,REQ-027
unscheduled 1 REQ-023 architecture binding True
union 30 missing [] overlaps []
ID-only dates [] MUST not MVP True
graph in_release 29 R1 11 R2 18 REQ-023 release edges 0
graph nodes 66 edges 132 types {'affects': 62, 'decides': 25, 'links': 3, 'amends': 1, 'closes': 12, 'in_release': 29}
```

The release plan remains ID-only and date-free, MUST does not imply MVP, and every requirement occurs exactly once across R1/R2/unscheduled treatment.

## 5. Gate, risk/glossary, CHG/STATE and generated consistency

- The gate's OQ-017 addendum faithfully records controlled access and the new mechanism-only OQ-019. Its custom-choice addendum preserves OQ-001/002/003/014/016/018 details and OQ-015 non-selection. No owner condition was added.
- RISK-004 now describes externally accessible rather than inherently public API exposure and correctly requires controlled access, OQ-019 mechanism resolution, authorised/unauthorised/disabled tests and non-disclosure. The Forecast API glossary entry is aligned with DEC-008/OQ-019.
- CHG-002 lines 17–23 records all seven new accepted DECs, targeted criteria, OQ statuses, 30/9/19/4 counts, release membership, gate/baseline status and the absence of tag/commit/push authorisation.
- STATE lines 9–19 records phase 01 gated PASS and approved/baselined documents, no baseline tag, 30 REQ / 9 DEC / 19 OQ (7 resolved, 12 open) / 4 RISK, R1=11/R2=18/REQ-023 unscheduled but architecture-binding, and carried A-01/OQ-004..013/015/019 for Phase 02.
- INDEX matches those counts and DEC links. TRACEABILITY retains all 30 rows. Generated graph has 66 nodes and 132 edges, including 29 release edges and the DEC-009 amends relation.

## 6. Exact required-command evidence

`python tools/build_index.py` — **exit 0**, exact output:

```text
graph: 66 nodes | 132 edges (affects 62, amends 1, closes 12, decides 25, in_release 29, links 3) | excerpts 64
IF 0 (pinned 0) | no integration test: none
REQ 30 | DEC 9 | OQ 19 | RISK 4 | CHG 2 | BKL 0 | covered 0 | allocated 0
uncovered (status open): REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029, REQ-030
```

`python tools/query_graph.py orphans` — **exit 0**, exact output:

```text
orphans: 0 node(s) without any edge
```

`git --no-pager diff --check` — **exit 0**, no whitespace errors; exact output consists only of these line-ending warnings:

```text
warning: in the working copy of 'CHANGELOG.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'DECISIONS.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'GLOSSARY.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'OPEN-QUESTIONS.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'RELEASES.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'RISKS.md', LF will be replaced by CRLF the next time Git touches it
```

The Phase-01 `covered 0 | allocated 0` rows remain expected and carried by A-01; they are not new findings.

## 7. Remaining owner approvals and follow-up

The owner's content and gate approvals are already recorded; this review issues no replacement verdict. A separate File-Holder should correct C-01 and return it for same-reviewer verification under the established change-control process. OQ-004..013, deferred OQ-015 and mechanism-only OQ-019 remain Phase-02 owner decisions, and A-01 remains Phase-02 coverage work. Any commit, push or baseline git tag still requires the established separate owner approval; none was performed or authorised by this review.
