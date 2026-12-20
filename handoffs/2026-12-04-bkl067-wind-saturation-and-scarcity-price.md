# Handoff: BKL-067 offline evaluation of wind saturation curve and scarcity price ramp

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-04
  evaluating two offline candidate improvements on immutable
  `src/backend/var/history-2024-2026.db` (`mode=ro`, `PRAGMA query_only=ON`,
  SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`):
  1. **Wind saturation curve:** Test whether replacing pure cubic `v^3` in
     `calibration.py` with a rated-wind saturation curve (capping/flattening
     growth above `v_rated`) reduces the live `+32.1%` (`+4.6 GW`) wind
     overestimation without degrading normal-wind accuracy.
  2. **Scarcity price curve (`> 30 ct/kWh`):** Test whether raising or
     smoothing the static `scarcity_price_ct_kwh = 30.0` cap in the Merit-Order
     stack / `three_regime_zero_anchor` improves high-price & spike accuracy
     without degrading 168h overall MAE/RMSE.
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..066` research/reviews, or the two excluded untracked HTML files
  (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi.
- Next-free markers: `BKL-067` -> `BKL-068` in `BACKLOG.md` (leave `BKL-067`
  `in-progress` for independent review); `BEH-036` remains unchanged; next CHG:
  `CHG-098`.
- **Artifact impact (expected):** `scripts/offline_wind_and_scarcity_eval.py`,
  `scripts/test_offline_wind_and_scarcity_eval.py`,
  `research/2026-12-04-bkl067-wind-saturation-and-scarcity-price.md`,
  `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Write fail-first tests in `scripts/test_offline_wind_and_scarcity_eval.py`
   BEFORE implementing `scripts/offline_wind_and_scarcity_eval.py`:**
   - Wind saturation curve monotonicity, boundedness above `v_rated`, and
     chronological `inner_train`/`inner_val` selection (zero holdout snooping);
   - Scarcity price curve behavior above stack capacity, strict causality, and
     `inner_val` selection;
   - RO-DB SHA256 preservation & determinism.
   Run `python -m pytest scripts/test_offline_wind_and_scarcity_eval.py -v` and
   record fail-first output.
2. **Part A — Wind saturation evaluation (`history-2024-2026.db`, `mode=ro`):**
   - Compare `unchanged_cubic_baseline` (`max(0, v)^3` fitted via
     `calibration.fit_candidate` on `27,082` train rows) against predeclared
     saturated curves (e.g., soft/piecewise cap `min(v, v_rated)^3` or
     smooth logistic/tanh saturation with `v_rated in {10.0, 11.0, 12.0, 13.0, 14.0}`
     m/s for `wind_onshore` and `wind_offshore`, `v_rated_offshore` optionally
     `+2.0` m/s), selected strictly on chronological `inner_val` inside the
     `27,082` train rows, then refitted on all `27,082` train rows and evaluated
     once on the `11,607`-row holdout (overall `MAE`, `RMSE`, `Bias`, plus
     high-wind `>= train P75` subset).
3. **Part B — Scarcity price evaluation (`history-2024-2026.db`, `mode=ro`):**
   - Compare `A1_zero_anchor_cap30` (current productive `fit_three_regime_price`
     with `scarcity_price_ct_kwh = 30.0`) against predeclared scarcity levels
     (`scarcity_price_ct_kwh in {45.0, 60.0, 80.0, 100.0}` and a piecewise
     linear scarcity ramp above stack capacity), selected strictly on
     `inner_val` (`17` daily 168h origins inside `10,252` train rows) under the
     Owner overall-integral criterion (`lowest inner_val overall MAE` with
     `overall RMSE <= baseline`), then evaluated once on the `39` daily 168h
     holdout origins (`26,208` pairs: overall `MAE`, `RMSE`, `Bias`,
     `sum(|e|*0.25h)`, `sum(e^2*0.25h)`, `high_price >= train_p90`, and
     `extreme_spike >= 30.0 ct/kWh`).
4. **Write `research/2026-12-04-bkl067-wind-saturation-and-scarcity-price.md`:**
   - Include explicit **LATEST-REVISED offline ablation** disclaimer and honest
     `GO` vs `KEEP BASELINE` recommendation for each of Part A (Wind) and
     Part B (Scarcity price).
5. **Register & validate:**
   - Claim `BKL-067` (`in-progress`, marker `BKL-068`), add `CHG-098`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`, run `python -m pytest scripts/test_offline_wind_and_scarcity_eval.py tools/ -v`,
     and update `workshop/WORKLOG.md` (`2026-12-04`).

## Done criterion
- Fail-first -> PASS on `scripts/test_offline_wind_and_scarcity_eval.py` +
  5 tooling tests PASS;
- Real RO-DB run complete with SHA256 unchanged;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-067` left `in-progress` for independent review.
