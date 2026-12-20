# Owner-added forecast module/API requirements — independent formal review

- **Date:** 2026-11-01
- **Reviewer:** same independent phase-01 Reviewer; not the addition's Author
- **Scope:** owner quote, REQ-029/REQ-030, OQ-017, RISK-004, Forecast API glossary entry, owner-source note, preservation of prior REQ/Gemini mappings, CHG-002/STATE/generated registers
- **Overall formal-review verdict:** **PASS**

This is not an owner item verdict, content verdict, final gate verdict or approval to deploy/baseline. No reviewed file, gate worksheet or prior review record was edited.

## 1. Findings

**No findings.** Severity counts: 0 `fix before verdict` | 0 `should fix` | 0 `minor`.

REQ-029 and REQ-030 faithfully cover the owner's two separate intents and have decidable acceptance criteria. The linked decision, risk, provenance and register artifacts are consistent with the actual files.

## 2. Owner-intent and requirement verification

The owner-addition handoff line 6 and `requirements.md` line 73 contain the exact same German owner quote. A mechanical substring check returned `owner quote exact True`.

### REQ-029 — separate forecast module: sound

- **Fidelity and statement:** `requirements.md` line 49 gives the owner a separately runnable electricity-price/CO₂-intensity forecasting module without the UI, charging optimizer or vehicle connector. This directly represents “in einem separatem SW-Modul” without prescribing language, framework, packaging or provider. The statement is plain-domain WHAT/WHOM and contains no fixtures, metrics, thresholds or test IDs.
- **Module-boundary strength:** its criterion requires an observable start/stop/restart cycle through documented operating controls with all three other components not running, followed by a known-input invocation through the documented module boundary. It expressly fails a mere folder or naming convention.
- **Testability:** the returned fixture output must satisfy the applicable REQ-004 values for both series, timestamps, horizon and units without gaps. Measurement, isolation conditions and pass/fail line are all in the criterion.
- **Scope:** no unrequested vehicle-control capability or deployment choice is introduced.

### REQ-030 — external/shareable forecast API: sound

- **Fidelity and statement:** `requirements.md` line 50 lets external consumers retrieve both forecast series through a documented API that the owner can make available to selected others or publicly. This covers “Daten abrufen” and “anderen oder öffentlich” while leaving the access policy open. The statement is plain language and technology-neutral.
- **External-client and content checks:** an external client outside REQ-029 must retrieve both series solely from the API documentation and match the known fixture's REQ-004 values, timestamps, horizon and units.
- **Sharing/access checks:** each OQ-017-selected mode has explicit behaviour: authorised acceptance and unauthorised denial for controlled access, credential-free retrieval for public access, and denial of both series in every selected mode when the owner disables sharing. The unselected policy portion remains explicitly unverified rather than being pre-decided.
- **Non-disclosure:** both success and denial responses must contain no credentials and no private vehicle movement or consumption payload.
- **No stealth decision/deployment:** the criterion explicitly neither chooses a policy nor claims an already deployed public service. No protocol implementation, framework, cloud provider or vehicle-control scope appears.

## 3. Linked artifact review

### OQ-017: sound

`OPEN-QUESTIONS.md` line 31 assigns OQ-017 to **phase 02**, status open, and links REQ-023, REQ-025, REQ-026, REQ-030 and RISK-004. Lines 135–139 provide three owner-decidable options with genuine trade-offs:

1. controlled access for selected others, with access-administration burden and no anonymous public mode;
2. public unauthenticated access, with simpler public sharing but greater abuse/availability/cost and non-disclosure exposure;
3. configurable controlled/public modes plus disabled sharing, matching both owner intents at the cost of more implementation/configuration/per-mode testing.

C is labelled only a candidate proposal; the text expressly says no option is selected and the owner retains the phase-02 decision. Disabled-sharing and non-disclosure behaviour applies to every option.

### RISK-004: sound

`RISKS.md` line 8 records an owner-added external/public API risk covering abuse-driven availability/cost impact and accidental credential/private-vehicle-data disclosure. It has M likelihood, H impact, owner accountability and open status. Mitigation links OQ-017, REQ-030 mode/denial/non-disclosure tests, REQ-025/026 protections, and operational responsibility for monitoring, usage limits and alerts before exposure. It does not assume deployment.

### Glossary and separate owner provenance: sound

- `GLOSSARY.md` line 11 defines “Forecast API” as the documented external retrieval boundary for the two forecast series and assigns its sharing policy to OQ-017. This is a genuine new domain term, not an architecture decision.
- `requirements.md` lines 71–73 records the exact owner quote separately under “Owner addition (not Gemini source material)”, maps it to REQ-029/030, links OQ-017/RISK-004 and expressly denies any inference of approval, implementation or public deployment.
- All 14 original Gemini FR/NFR rows remain intact and map exactly the prior REQ-001..028 set. REQ-029/030 were not misattributed to Gemini.

## 4. CHG, STATE and generated-register consistency

- CHG-002 (`CHANGELOG.md` lines 17–23) accurately records the owner module/API addition, actual 30 REQ (28 MUST, 2 SHOULD) / 17 OQ / 4 RISK counts, OQ-017's phase-02 assignment, RISK-004/glossary/provenance changes, affected ranges REQ-001..030 / OQ-001..017 / RISK-001..004 and no implementation/deployed BEH change.
- `STATE.md` lines 9–19 remains DRAFT/in review, reports 30 REQ / 17 OQ / 4 RISK / 0 real BKL, places this independent addition review before owner content/gate and leaves OQ-017 in phase 02.
- `INDEX.md` reports the same counts. `TRACEABILITY.md` contains all 30 REQ rows. The graph contains 56 nodes and 52 CHG `affects` edges: one from CHG-001 and 51 from CHG-002 (30 REQ + 17 OQ + 4 RISK).

## 5. Exact command and mechanical evidence

`python tools/build_index.py` — **exit 0**, exact output:

```text
graph: 56 nodes | 52 edges (affects 52) | excerpts 54
IF 0 (pinned 0) | no integration test: none
REQ 30 | DEC 1 | OQ 17 | RISK 4 | CHG 2 | BKL 0 | covered 0 | allocated 0
uncovered (status open): REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029, REQ-030
```

`python tools/query_graph.py orphans` — **exit 0**, exact output:

```text
orphans: 2 node(s) without any edge
  release (2): R0, R1
```

The 30 uncovered REQ rows are expected before the phase-02 coverage table. R0/R1 remain template release placeholders, not orphaned requirements.

The independent register/provenance parser confirmed:

```text
REQ 30 REQ-001 REQ-030 sequential True
priorities {'MUST': 28, 'SHOULD': 2}
Gemini rows 14 FR 10 NFR 4 mapped 28 preserved prior True new leaked into Gemini []
owner quote exact True
OQ 17 open 17 OQ-017 phase02 True
OQ-017 affects True
RISK-004 owner open True
TRACE REQ rows 30
graph nodes 56 edges 52 affects 52
```

A second word-bounded check avoided confusing the “rest” substring in “restart” with a REST technology choice and produced:

```text
unrequested technology/control tokens []
REQ-029 independent components True
REQ-030 safety branches True
```

## 6. Remaining owner items

OQ-017 remains an owner phase-02 access/sharing decision; this review does not select controlled, public or configurable access. The phase-01 OQ-001/002/003/014/015/016 and phase-02 OQ-004..013 also remain open. The owner still performs the mandatory content/item review and later final gate verdict. Coordinator refresh of the gate worksheet after this formal PASS is a separate follow-up, not part of this Reviewer's write-scope.
