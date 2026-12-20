# Handoff: BKL-037 offline installed-capacity snapshot evaluation

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved beginning the recommended
  Energy-Charts offline entry on 2026-11-08. This is NOT production integration.
- Source contract verified in BKL-030 research: public
  `/v2/installed_power?country=de&time_step=monthly&installation_decommission=false`,
  national monthly wind_onshore/offshore and solar_dc/ac in GW, period_end,
  CC BY 4.0, default 2 req/min/IP/endpoint. Current month may be unfinalized.
- Preserve all uncommitted CHG-059..065. No backend/frontend/provider/model
  activation or capacity source decision. Revised-history sensitivity only.

## Task
1. Fetch ONLY the one bounded national monthly JSON endpoint above (retry max3
   on transport/rate errors honoring Retry-After). Store the raw response as an
   immutable research snapshot with retrieval time, URL, SHA256, licence and
   source metadata under `research/data/`. Do not download MaStR or unit lists.
2. Build a small reproducible offline script `scripts/capacity_snapshot_evaluation.py`
   using existing persisted weather/actual data and active/previous model evidence.
   Reject missing/nonfinite/negative/unit-mismatched values; convert GW->MW *1000.
   Exclude unfinalized current period and document available_until/update fields.
3. Evaluate time-varying national capacity on identical chronological rows:
   - solar_dc and solar_ac as SEPARATE alternatives, never summed or silently
     selected; physical capacity multiplier and cap per timestamp;
   - wind_onshore/offshore only as current cap, explicitly not a general
     capacity-responsive wind model. Report whether effects are clipping-only.
   Compare against identical fixed-capacity previous model and seasonal baseline
   where meaningful. Use no future source rows relative to each observation and
   label the whole study LATEST-REVISED, not point-in-time operational skill.
4. Write `research/2026-11-08-capacity-snapshot-evaluation.md` with exact data/
   model/cutoffs, results, limitations and a go/no-go recommendation for a later
   Owner point-in-time experiment. No candidate activation or production mapping.
5. Register BKL-037->BKL-038 and CHG-066. No BEH because offline research only.
   Close after independent review; graph 0 uncovered BEH/only CHG-004.

Done criterion: immutable cited snapshot + reproducible script/results for all
three targets and both solar semantics, no leakage/activation/source decision;
independent review PASS. If source/data semantics prevent metrics, report the
bounded gap instead of fabricating capacity effects.

**Artifact impact:** new immutable research snapshot, offline evaluation script/
record and BKL/CHG/STATE. No BEH/product/model/provider behavior changes.

Abort condition: <=3 source attempts and <=3 targeted analysis/test attempts per
hypothesis then STOP with exact unknowns. No bulk registry, account, paid calls,
current-month activation, production integration, commit/push/deploy.

## Estimate
- Duration: S/small M (<2 h).
- Token cost: ~EUR 2-4 including independent review (estimate).
- Server cost: EUR 0; one bounded public JSON response.
- Uncertainty: solar AC/DC meaning and revised-history alignment.
- Model class: standard Researcher; independent standard/strong review.

## Roles and write-scope
- Researcher/Registrar first; independent Reviewer second.
- Write only `research/data/2026-11-08-energy-charts-installed-power-de-monthly.json`,
  `scripts/capacity_snapshot_evaluation.py`, the research record, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated registers, this handoff,
  `reviews/2026-11-08-bkl037-review.md` (Reviewer only), WORKLOG.
- No backend/frontend/tools/production provider changes.

## Closing
- Report snapshot hash/metrics/limitations and commit draft
  `Evaluate installed capacity snapshots offline`.

## Execution record (2026-11-09, Researcher/Registrar)
- Exactly one bounded request succeeded with HTTP 200, 64,013 response bytes and no
  retry. Original-body SHA256 is
  `85f68087035078832ac4929b83425ebe301bb7884e8c7e471eb8b1fb80a46c6e`;
  immutable envelope SHA256 is
  `aa77859b68e93b5957ab9158364fe4d784dbcd1d18aa5bf936680f9c67db9f3a`.
  Source generation/update/availability, retrieval, URL and CC BY 4.0 are preserved.
- `scripts/capacity_snapshot_evaluation.py` runs offline/read-only. November 2026 is
  excluded; each monthly value becomes effective only at its next-local-month period
  end and never after the observation. The identical 9,673 joined rows split into
  6,771 train and 2,902 strictly later holdout rows. The DB hash is unchanged.
- Solar DC MAE is 2,496.265083 MW and solar AC 2,501.301171 MW versus fixed physical
  2,621.608508, previous 4,754.520300 and baseline 8,661.260770. Fits remain separate;
  no sum, mapping or selection. Same-fit fixed-capacity ablations are included.
- Wind changes only the cap: onshore MAE 3,735.179304 remains worse than previous
  3,637.522253; offshore 3,561.216388 remains worse than baseline 1,855.695630.
  Both have exactly zero non-clipping changed rows. No general wind model is claimed.
- `research/2026-11-08-capacity-snapshot-evaluation.md` records exact inputs, models,
  cutoffs, metrics, latest-revised limitations and GO only for a later Owner-approved
  prospective point-in-time experiment; production integration is NO-GO.
- Repeated offline execution reproduces all metrics and input hashes. Five register-
  tooling tests PASS; graph 210/1,289 has 0 uncovered BEH and only CHG-004 orphan.
  `git diff --check` PASS with existing LF/CRLF advisories. Product suites were not
  rerun because no product artifact changed.
- BKL-037 remains open for independent review; BKL-038 is next free, CHG-066 is
  registered, and no BEH/product/provider/model activation or source decision occurred.
  Commit draft: `Evaluate installed capacity snapshots offline`.

## Final registrar closure (2026-11-09)
- Independent review `23e3252e` is **PASS with no actionable findings**. The reviewer
  independently recomputed all controls, both solar alternatives and cap-only wind
  metrics, verified effective dating/current-month exclusion and confirmed byte-identical
  offline output plus unchanged input hashes.
- BKL-037 is **closed and removed** under CHG-066. Open backlog is exactly BKL-002
  (blocked) and BKL-003/005/023 (open). Next-free BKL-038 remains reserved for the
  handbook/help update; BEH stays at 24/next-free BEH-025.
- Final register validation: five tooling tests PASS; graph 209/1,282 has 0 uncovered
  BEH and only known CHG-004 orphan; backlog query returns exactly four items and
  `git diff --check` PASS with existing LF/CRLF advisories.
- This closure changes only STATE/CHANGELOG/BACKLOG/handoff/research/WORKLOG and generated
  registers. No product edit, new ID, activation, source decision, commit or push.

## CHG-068 deployment evidence (2026-11-09, Registrar)
- Clean Pi 72a0d17 serves `index-Dyedcuir.js` with `BKL-030 ist abgeschlossen`
  and `Die Produktionsintegration bleibt NO-GO` once each; BKL-037 remains closed.
- No production capacity mapping, source/model decision or accuracy claim follows.
  No product edit, new ID, provider call, deployment action, commit or push occurred.
