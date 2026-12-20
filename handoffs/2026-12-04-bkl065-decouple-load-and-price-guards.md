# Handoff: BKL-065 decouple load and price guards in guarded_load_price_recalibrate

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-04 decoupling
  the `load` and `price` activation guards in `src/backend/app/load_price.py`
  so improvements in `load` (`BKL-062` monthly recency-weighted winter load
  profiles, addressing the `-8.5 GW` live bias) can activate independently even
  when the `price` guard retains `previous` (and vice versa).
- Do NOT modify `BKL-040..064` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-065` -> `BKL-066` in `BACKLOG.md` (leave `BKL-065`
  `in-progress` for independent review), `BEH-035` -> `BEH-036` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-096`.
- **Artifact impact (expected):** `src/backend/app/load_price.py` (and
  `runtime.py` if `selected_target_versions` for `load_price` needs surfacing),
  `src/backend/tests/test_load_price.py`, `src/frontend/src/App.tsx` /
  `docs/BENUTZERHANDBUCH.md` (brief help/handbook sync if needed), `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/load_price.py` (`LoadPriceModel`, `guarded_load_price_recalibrate`, `model_from_evidence`) and `src/backend/app/runtime.py`:**
   - Preserve all existing contracts (`three_regime_zero_anchor`, `merit_order`,
     `legacy` deserialization, `StorageScenario`, `TradeScenario`, `plausible_nonconstant`,
     `BEH-020`, `BEH-024`, `BEH-026`, `BEH-033`).
2. **Write fail-first tests in `src/backend/tests/test_load_price.py` BEFORE editing `load_price.py`:**
   - **Load-only pass:** when `load` candidate beats/matches `previous` and
     `same_weekday_hour_baseline`, while `price` candidate is worse than
     `previous`, `guarded_load_price_recalibrate()` activates a composite
     `LoadPriceModel` containing the **new `load_profiles` & `recent_load`**
     while retaining **`previous`'s price parameters** (`model_type`, weights,
     intercept, offsets, quantiles, stack, etc.), sets `status="activated"`,
     and records per-target decisions (`target_decisions: {"load": "activated", "price": "retained"}`).
   - **Price-only pass:** when `price` candidate passes (`plausible_nonconstant`
     and `<= previous`, `linear_candidate`, `hour_baseline`) while `load`
     candidate is worse than `previous`, activates a composite containing the
     **new price parameters** while retaining **`previous`'s `load_profiles` &
     `recent_load`**.
   - **Both fail:** retains `previous` unchanged (`status="retained"`).
   - **Both pass:** activates full new candidate (`status="activated"`).
   Run `python -m pytest tests/test_load_price.py -v` and record fail-first output.
3. **Implement cleanly in `src/backend/app/load_price.py`:**
   - Separate `load_passed` and `price_passed` checks in
     `guarded_load_price_recalibrate()`.
   - Build composite `selected` `LoadPriceModel` cleanly from `candidate` /
     `previous` per target, record `target_decisions` and `target_versions` in
     `evidence`, and activate whenever `load_passed or price_passed`.
   - Ensure `model_from_evidence()` round-trips the composite cleanly.
4. **Register & validate:**
   - Claim `BKL-065` (`in-progress`, marker `BKL-066`), add `BEH-035` (marker
     `BEH-036`) with honest `Verified by` links, add `CHG-096`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend (`src/backend`), full frontend + build (`src/frontend`),
     and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-12-04`).

## Done criterion
- Fail-first -> PASS on `test_load_price.py`;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-065` left `in-progress` for independent review.
