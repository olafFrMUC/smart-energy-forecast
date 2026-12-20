# Handoff: BKL-030 installed-capacity data source research

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested BKL-030 on 2026-11-08.
- Goal is RESEARCH ONLY for later time-varying installed solar/onshore/offshore
  capacity. Current capacity_mw values are fixed planning parameters; scale and
  monthly calibration adapt indirectly but do not learn physical capacity.
- Preserve uncommitted BKL-023 diagnostics. No model/docs/help/provider changes,
  no source commitment, paid use, credentials or production integration.

## Task
1. Compare a small bounded set of authoritative candidates, prioritizing German
   official sources: Bundesnetzagentur MaStR, SMARD, and one useful alternative
   such as ENTSO-E Transparency or the existing Energy-Charts public source.
   OPSD is acceptable as packaging evidence, not as a replacement for provenance.
2. For each viable source record with direct official citations/URLs and access
   dates: timestamped installed-capacity semantics, solar/onshore/offshore
   coverage, regional granularity, temporal resolution/publication lag,
   historical revisions and ability to reconstruct time-varying capacity,
   licence/reuse terms, API/download access/rate limits/cost and operational
   complexity. Distinguish observed evidence from inference.
3. Recommend a minimal source/integration path (or no-go) for BKL follow-up:
   source-of-truth mapping to `capacity_mw`, regional allocation, versioned
   snapshots, fallback on stale/missing/revised data, and guarded chronological
   holdout against previous capacity. Do not activate or choose for the Owner.
4. Write `research/2026-11-08-installed-capacity-sources.md` with a compact
   comparison and explicit unknowns. Close BKL-030 after independent review;
   record CHG-060 and any concrete follow-up as a NEW BKL row only if needed
   using the current marker (never recycle IDs). No BEH: research only.

Done criterion: enough direct evidence for an Owner source decision, comparison
and recommended guarded path, no unsupported API/licence/granularity claims;
independent review PASS; graph 0 uncovered BEH/only CHG-004.

**Artifact impact:** new research record and BKL/CHG/STATE only. No BEH/product
behavior, model, provider or capacity changes.

Abort condition: <=3 targeted official-document/endpoint attempts per source;
then STOP that source and mark unknown. Never fetch full unit lists or bulk
registries when documentation answers the question. No account creation, token
request, paid call, whole-list download or unbounded reformulation.

## Estimate
- Duration: S/small M (<2 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: EUR 0; public bounded documentation only.
- Uncertainty: access/licence details and timestamped regional history.
- Model class: standard Researcher; independent standard review.

## Roles and write-scope
- Researcher/Registrar first; independent Reviewer second.
- Write only the research record, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`,
  generated registers, this handoff, `reviews/2026-11-08-bkl030-review.md`
  (Reviewer only), WORKLOG. No backend/frontend/tools changes.

## Closing
- Report comparison/recommendation/unknowns, citations and commit draft
  `Research installed capacity data sources`. Actual Pi integration is out of scope.

## Final Registrar closure (2026-11-08)
- **CLOSED under CHG-060.** Independent review `8e35c2da` is PASS with no
  actionable findings in `reviews/2026-11-08-bkl030-review.md`. The review
  approves only the bounded research and conditional follow-up recommendation;
  it makes no Owner source/provider/model or production-integration decision.
- BKL-030 is removed from BACKLOG. Open items are exactly BKL-002 (blocked)
  and BKL-003/005/023 (open). Next-free BKL-032/BEH-023 remains unchanged for
  new Owner-requested research units; no follow-up BKL or BEH row was created.
- Five register-tooling tests PASS; final graph 201/1,206 has 0 uncovered BEH
  and only the known CHG-004 orphan. BKL-023 files, diagnostics and open status
  are untouched. No further source calls, product/model/docs/help/provider
  changes, commit, push or deployment. Commit draft:
  `Research installed capacity data sources`.

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Pi is clean at 72a0d17 and frontend `index-Dyedcuir.js` contains once each
  `BKL-030 ist abgeschlossen` and `Die Produktionsintegration bleibt NO-GO`.
- This confirms the deployed documentation only, not a source decision or capacity
  integration. No product edit, provider call, new ID, commit or push occurred.
