# Review: Independent Phase-02 Owner-Closure Verification

- Date: 2026-11-01
- Reviewer: Independent Reviewer; not the closure Author/Registrar
- Closure Author: session `05415399-c958-420f-bbf7-42c23e1611df`
- Binding handoff: `handoffs/2026-11-01-phase-02-owner-closure-verification.md`
- Overall verification verdict: **NEEDS-FIXES**
- Findings: **1** — **1 fix-before-verdict**, 0 should-fix, 0 minor

This verdict assesses closure consistency only. It does not change the recorded Owner gate verdict, make a content decision, or authorize a fix.

## 1. DEC-014..016 and Owner source decisions — PASS

The actual `DECISIONS.md` additions match the binding Owner verdicts:

- **DEC-014 / M-006:** accepted lightweight, measurement-based exploration of feasible forecast quality; no hard MVP quality target and no heavy release gate. Former numerical/weighting candidates are non-binding measurement candidates; REQ-007 behaviour retention remains acknowledged.
- **DEC-015 / M-007:** accepted Open-Meteo + Energy-Charts, internal 168-hour wind/solar MW modelling, labelled derived values, Energy-Charts prices and separate signed `cbpf` physical-flow imports/exports, explicitly not `cbet`.
- **DEC-016 / M-008=B:** accepted Electricity Maps evaluation for current/historical data only, with the entire 168-hour CO2 forecast produced internally.

The records do not claim unsupported access or rights. They explicitly leave provider access, tokens, usage rights, history, availability, fields and performance subject to bounded verification. RISK-002/RISK-003 remain visible.

Mechanical result:

```text
DEC_CLOSURE_CHECKS={'DEC014_ACCEPTED_M006': True, 'DEC015_ACCEPTED_M007_CBPF': True, 'DEC016_ACCEPTED_M008_INTERNAL': True, 'NO_ASSURED_AVAILABILITY': True} MISSING=[]
```

## 2. OQ resolutions — PASS

`OPEN-QUESTIONS.md` contains **19 rows, 19 resolved, 0 open**. The eight closure answers match every binding choice:

- OQ-004: M-006 measurement exploration without a hard MVP target/heavy gate.
- OQ-005: C direction, with concrete defaults and acceptance explicitly deferred until after MVP; no defaults invented.
- OQ-006=B: driver-set reserve without an invented numerical default.
- OQ-007: selected sources, internal forecasts and `cbpf`; Electricity Maps current/history only with internal 168-hour CO2 forecast.
- OQ-008=A with B fallback: direct CarConnectivity/WeConnect, TRONITY fallback and retained manual input.
- OQ-013=A: browser-based Windows/Linux PC and Android smartphone; no invented device models, browser names or versions.
- OQ-015=A: exactly three presets.
- OQ-019=A: fixed API keys for the selected remote and local-direct handling.

Mechanical result:

```text
OQ_ROWS=19 RESOLVED=19 OPEN=0
RESOLUTION_CHECKS={'OQ004_M006': True, 'OQ005_POST_MVP': True, 'OQ006_DRIVER_RESERVE': True, 'OQ007_CBPF_INTERNAL': True, 'OQ008_FALLBACKS': True, 'OQ013_SCOPE_NO_INVENTION': True, 'OQ015_THREE_PRESETS': True, 'OQ019_FIXED_KEYS_REMOTE_LOCAL': True} MISSING=[]
```

## 3. Owner gate record — PASS

The actual gate worksheet records:

- **10** evaluated-option groups and **20** `Owner verdict: OK` entries: ten option groups plus ten SC sections.
- **5** separate Owner confirmations, all `confirmed`.
- **4** Owner content assessments, all `PASS`.
- Final `Owner gate verdict: PASS`.
- `Owner conditions/actions: None.`

```text
EVALUATED_GROUPS=10 OWNER_OK_VERDICTS=20
OWNER_CONFIRMATIONS=5 OWNER_CONTENT_PASS=4 FINAL_GATE_PASS=True CONDITIONS_NONE=True
```

The original native-review-route disclosure is preserved.

## 4. Concept, markers and coverage — NEEDS-FIXES

The substantive SC and evaluated-option updates match the new decisions. Rejected alternatives, recommendation-only scope, unverified provider/code limitations and binding REQ-023 remain. Coverage remains **30/30 unique requirements**, and the actual `<UNRESOLVED: ...>` marker count is **0**.

However, the end of the same concept still describes the pre-closure state:

- `02-solution-concept/solution-concept.md:381` retains the heading `Open questions carried forward`.
- Lines 383-390 still list all eight now-resolved OQs as carried-forward questions.
- Line 393 still states `Final UNRESOLVED marker count: 8, one for each open OQ` and says the artifact is ready for U02.5 rather than recording the closure state.

This contradicts the concept's own lines 7-9, the resolved OQ register and the actual zero markers.

### V-01 — Stale pre-closure OQ/status section contradicts the closed concept

- Severity: **fix-before-verdict**
- Location: `02-solution-concept/solution-concept.md:381-393`
- Why it matters: The closure's current concept simultaneously claims all 19 OQs are resolved and presents eight as open/carried forward. It also reports eight current markers when none exist. This violates the requirement that concept text match the decisions and can mislead Phase 03 into reopening settled choices or relying on a false open status.
- Suggested fix: The closure File-Holder should update section 5 to the resolved outcomes and explicitly deferred follow-up work, state the current marker count as zero, and preserve the U02.4 counts only as clearly labelled historical checkpoint evidence. Rerun the focused concept/OQ/marker/coverage checks and have the same independent Reviewer verify the correction. No decision change is needed.

Evidence:

```text
COVERAGE_ROWS=30 UNIQUE_REQ=30 REQ023=True ACTUAL_UNRESOLVED_MARKERS=0
SECTION5_OQ_ITEMS=8 SECTION5_SAYS_8_MARKERS=True SECTION5_PENDING_U025=True
```

## 5. Working-tree scope, CHG-008, STATE and generated files — PASS

The actual tracked working diff names exactly the expected closure/generated files:

```text
02-solution-concept/solution-concept.md
CHANGELOG.md
DECISIONS.md
INDEX.md
OPEN-QUESTIONS.md
STATE.md
decision-meetings/2026-11-01-research-followup.md
graph.json
reviews/2026-11-01-phase-02-owner-gate.md
```

The two additional untracked files are the closure and verification handoffs. No requirements, RELEASES, product-code or BEH file is modified. The `DECISIONS.md` diff adds DEC-014..016 without editing DEC-003 or DEC-010..013. Requirements and RELEASES are absent from the diff.

CHG-008 has machine-readable affected IDs and accurately records the decision/documentation scope. STATE and generated INDEX report 16 DEC and 19/19 resolved OQs. The research-follow-up record is marked processed and adds the `cbpf` closure addendum without rewriting the original verdict history. No BEH row is needed for these documentation-only changes.

V-01 is a completeness/consistency gap within the declared concept edit, not evidence of an out-of-scope file change.

## 6. Required command results

All commands ran from `apps/smart-energy-forecast`. No external calls or application tests were made.

### Build

```sh
python tools/build_index.py
```

Output (exit code 0):

```text
graph: 89 nodes | 402 edges (affects 245, amends 1, closes 19, covers 42, decides 58, in_release 29, links 8) | excerpts 77
IF 0 (pinned 0) | no integration test: none
REQ 30 | DEC 16 | OQ 19 | RISK 4 | CHG 8 | BKL 0 | covered 30 | allocated 0
uncovered (status open): none
```

### Orphans

```sh
python tools/query_graph.py orphans
```

Output (exit code 0):

```text
orphans: 1 node(s) without any edge
  change (1): CHG-004
```

The known CHG-004 orphan remains the previously verified truthful mapping-only node; CHG-008 is not an orphan. No artificial edge is needed.

### Diff check

```sh
git --no-pager diff --check
```

Output (exit code 0; no whitespace errors):

```text
warning: in the working copy of 'CHANGELOG.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'DECISIONS.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'OPEN-QUESTIONS.md', LF will be replaced by CRLF the next time Git touches it
```

## 7. Actual versus estimate

| Item | Estimate | Actual |
|---|---|---|
| Duration | S (<1 h) | Not verifiable; no session start timestamp was recorded. |
| Token cost | ~EUR 1 | Actual token billing unavailable. |
| Server cost | EUR 0 | EUR 0; local read-only checks and the required local build only. |
| Model | Standard independent reviewer | Independent native Reviewer; not the closure Author. |

## Deferred items and review boundary

- **Required before closure verification can pass:** correct and independently reverify V-01.
- **Intentional follow-up, not findings:** bounded provider access/rights/capability verification, post-MVP mobility/consumption defaults and acceptance, API-key lifecycle/abuse-control design, and later implementation measurement.
- Only this verification record was authored. Generated outputs changed solely through the required build. No fixes, commits, pushes, tags, deployments, content decisions or gate changes were made.
