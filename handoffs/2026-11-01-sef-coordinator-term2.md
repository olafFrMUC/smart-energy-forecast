# Handoff: SEF coordinator (term 2) - efficient path to MVP

## Role
You are the new steering chat (Coordinator) for
`apps/smart-energy-forecast`, term 2. Standing role:
`workshop/handoff-coordinator.md`. Your predecessor's current handoff
is `workshop/handoff-coordinator-sef-current.md` (term 1, will be
archived at the switch) - VERIFY the state from files/git, do not trust
its claims (evidence rule).

## Project status (verified 2026-11-01, methods chat)
- Phase 0 + 01 CLOSED + baselined (`8c8fcac`, tag
  `phase-01-requirements-baseline`). 30 REQ gated PASS, DEC-003..013
  accepted, release scope R1 (11 REQ) / R2 (18 REQ).
- Transfer (phases 02-08) COMPLETE with evidence correction: 21 mapping
  rows (not 22), 13 markers, 16 hash-identical code files. Independent
  consistency review COMPLETE (NEEDS-FIXES -> reconciled), adaptation
  plan COMPLETE (`research/2026-11-01-phases-02-08-adaptation-plan.md`).
- Phase 02 (solution-concept) substantially built: U02.1-U02.5 all
  PASS; owner content review PARTIAL - several owner decisions still
  open (M-006/007/008, cbet/cbpf semantics, UI device/browser details,
  SC/alternatives verdicts, final gate fields).
- Worktree: many modified registers + untracked phase artifacts
  (uncommitted, intentional until owner gate).
- No detached jobs.

## Owner directive (2026-11-01): experimental project, low effort, fast MVP
The owner has ALREADY decided M-006: experimental, low work/token
effort, NO hard MVP quality target, NO heavy release gate. M-007 =
Open-Meteo + Energy-Charts + targeted CO2 provider, modelled 168h MW,
labelled derived values. Apply this everywhere:

### What to SHORTCUT (the efficiency variant)
1. **ONE shared MVP gate instead of per-phase gates 03-08.** No
   individual phase baselines; a single `mvp-baseline` tag at the end.
2. **Review as a BUNDLE, not per unit.** Collect a phase's (or several
   phases') units into ONE independent review (the GKG "review bundle
   9/9 PASS" pattern) instead of review+verify per unit.
3. **Merge/lighten documents:** phase 03 (validation-concept) becomes a
   SECTION inside 02-solution-concept; phase 07 (integration) is part
   of 06, not a separate document. Phase 05 = the TC allocation table
   derived from 04; phase 08 = an MVP smoke against the 11 R1 REQs.
4. **ONE owner decision block** (M-006/007/008 + cbet/cbpf + UI devices
   + remaining SC/confirmation/final-gate fields) instead of serial OQ
   meetings. Batch it; do not drip-feed.
5. **Model economy:** migration/transfers on mechanical (kimi-k3.1-pro),
   builds on standard, ONE independent review before the MVP gate on
   the external review class (owner relay). No re-verify loops on
   trivial fixes.

### What NOT to shortcut (the part that protects the project)
- Register + graph discipline from day 1 (INDEX/TRACEABILITY/graph
  rebuilt by the registrar; `query_graph.py orphans` stays green).
- `Artifact impact:` line in every handoff; BEH rows for observable
  behaviour; next-free ID markers (never recycle).
- Evidence rule: code is unverified until tests actually run. No
  "works because the docs say so".
- ONE independent review (Reviewer != Author) before the MVP gate.
- Owner decides content; you prepare options, never decide.

## Immediate next tasks (in order)
1. Verify the state (git/files) and write the fresh
   `workshop/handoff-coordinator-sef-current.md` yourself.
2. Close phase 02 efficiently: collect the remaining owner inputs as
   ONE decision block (list them with options), get the verdict,
   independent-verify the content changes, then close phase 02
   (registrar, commit after owner approval).
3. Drive phases 03-08 per the efficiency variant toward the MVP smoke
   against the 11 R1 REQs, ending in the single `mvp-baseline`.

## Boundaries
- No commits without owner approval; separate content in separate
  commits; push after commit.
- Register-touching units sequential (one-editor rule).
- Abort conditions in every handoff; evidence over claims.
- Method packages are owned by the methods chat - coordinate, don't
  duplicate.
