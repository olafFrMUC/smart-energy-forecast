# Handoff: BKL-051 offline 4-quadrant weather evaluation of productive A1_zero_anchor

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Option A** (offline
  4-quadrant weather evaluation of the now-productive `A1_zero_anchor` /
  `fit_three_regime_price` model vs. `fit_merit_order` baseline) on 2026-11-14
  after `CHG-080` (`546d8bc`, CI `43647716279` SUCCESS) was deployed to Pi.
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..050` scripts/research/reviews, or the two excluded untracked HTML
  files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi.
- Next-free markers: `BKL-051` -> `BKL-052` in `BACKLOG.md` (increment in the
  same edit that claims `BKL-051`; leave `BKL-051` `in-progress` for
  independent review); `BEH-027` remains unchanged; next CHG: `CHG-081`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Artifact impact (expected):** `scripts/offline_price_weather_quadrants.py`,
  `scripts/test_offline_price_weather_quadrants.py`,
  `research/2026-11-14-offline-price-weather-quadrants.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. Create reproducible script `scripts/offline_price_weather_quadrants.py` and
   fail-first unit tests `scripts/test_offline_price_weather_quadrants.py`
   (write tests first, run to confirm fail-first, then implement).
2. Evaluate the **actual productive functions** in `src/backend/app/load_price.py`
   (`fit_three_regime_price` + `compute_causal_regime_contexts` +
   `predict_price_with_context`) against `fit_merit_order` (`unchanged_baseline`)
   on the exact `BKL-048`/`BKL-049` split (`10,252` train rows, `39` daily
   `00:00Z` 168h origins / `26,208` pairs in the `4,395`-row holdout, using
   strictly causal `predict_load(ts)` and `<= origin_ts` context — zero future
   leakage).
3. Define a **mutually exclusive, collectively exhaustive 2x2 weather-quadrant
   partition** using **training-only** thresholds (zero holdout snooping):
   - `wind_total = wind_onshore + wind_offshore`; threshold = training `P50`
     (median) of `wind_total`.
   - `solar`; threshold = training `P50` (median) of positive-solar training rows
     (`solar > 0`, so nighttime `0.0` does not collapse the solar threshold).
   - Four disjoint quadrants covering 100% of pairs:
     1. `low_wind_low_solar` (wenig Wind, wenig Sonne / Dunkelflaute & Nacht)
     2. `high_wind_low_solar` (viel Wind, wenig Sonne)
     3. `low_wind_high_solar` (wenig Wind, viel Sonne / PV-Mittag)
     4. `high_wind_high_solar` (viel Wind, viel Sonne / Überschuss)
4. Report per quadrant (overall 168h AND by horizon bucket `0-24h`, `24-72h`,
   `72-168h`): `n`, `MAE`, `RMSE`, `Bias`, `sum(|e|*0.25h)`, `sum(e^2*0.25h)`,
   and `%` delta vs `fit_merit_order` baseline. Include an explicit
   **LATEST-REVISED offline ablation** disclaimer.
5. Write `research/2026-11-14-offline-price-weather-quadrants.md`, register
   `BKL-051` (`in-progress`, marker `BKL-052`), `CHG-081`, update `STATE.md`,
   run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour`
   = 0 and `query_graph.py orphans` = only `CHG-004`, run `pytest tools/` and
   focused tests, and update `workshop/WORKLOG.md`.

## Done criterion
- Fail-first -> PASS on `scripts/test_offline_price_weather_quadrants.py`
  (including disjoint/exhaustive partition, training-only threshold causality,
  productive `fit_three_regime_price` vs `fit_merit_order` comparison,
  determinism, and RO-DB SHA256 preservation);
- Real read-only DB run complete and documented in
  `research/2026-11-14-offline-price-weather-quadrants.md`;
- 5 tooling tests PASS, `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-051` left `in-progress` for independent review.
