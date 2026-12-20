# Handoff: BKL-062 fix day-ahead biomass/hydro 0.0 fallback and monthly load profiles

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-11-27 fixing
  two root causes diagnosed from live Pi evidence:
  1. **Day-ahead `biomass=0.0` / `hydro=0.0` bug (`src/backend/app/forecast.py`):**
     For tomorrow's published Day-ahead hours (`24h` / `96` intervals),
     `data.history` contains `day_ahead_price` so `bool(carriers)` is `True`
     and `if not carriers:` is skipped, causing `carriers.get("biomass", 0.0)`
     and `carriers.get("hydro", 0.0)` to collapse to `0.0` instead of using
     the historical/model fallback averages.
  2. **Winter load underestimation (`-8.1 GW` live bias, `src/backend/app/load_price.py`):**
     `LoadPriceModel.predict_load()` already checks
     `month:{local.month}:weekday:{local.weekday()}:hour:{local.hour}:holiday:{holiday}`
     first, but `fit_load_price()` only populates `profile_key(row, False)`
     (without month!) as an unweighted multi-year average.
- Do NOT modify `BKL-040..061` scripts/research/reviews or the two excluded
  untracked HTML files (`graph.html`,
  `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-062` -> `BKL-063` in `BACKLOG.md` (leave `BKL-062`
  `in-progress` for independent review), `BEH-033` -> `BEH-034` in
  `BEHAVIOUR.md` (increment both in the same edit); next CHG: `CHG-093`.
- **Artifact impact (expected):** `src/backend/app/forecast.py`,
  `src/backend/app/load_price.py`, `src/backend/tests/test_load_price.py`,
  `src/backend/tests/test_forecast_learning.py`, `src/frontend/src/App.tsx` /
  `docs/BENUTZERHANDBUCH.md` (if help text needs brief sync), `BACKLOG.md`,
  `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Write fail-first tests BEFORE editing production code:**
   - `src/backend/tests/test_forecast_learning.py` (or `test_load_price.py`):
     - When `data.history` has a future hour containing **only** `day_ahead_price`
       (no realized `biomass` / `hydro` / `coal` / `gas`), `WeeklyForecaster.generate()`
       MUST fill `biomass_mw` and `hydro_mw` from historical/model fallback
       averages (`> 0` when history has positive biomass/hydro) and maintain
       exact `residual + biomass + hydro + wind + solar == load` identity,
       without falsely setting `actual_carriers=True`.
   - `src/backend/tests/test_load_price.py`:
     - `fit_load_price()` populates both `month:M:weekday:W:hour:H:holiday:B`
       and fallback `weekday:W:hour:H:holiday:B` keys in `load_profiles` (with
       recency weighting or clean monthly separation so higher winter load
       in November/December is not pulled down by summer months), and
       `predict_load()` uses the monthly profile when available while preserving
       fallback compatibility for older/sparse profiles.
   Run the new tests first and record the fail-first failure output.
2. **Implement cleanly:**
   - `src/backend/app/forecast.py`: in `conditions(ts)`, when `carriers` has
     only price/partial keys (missing `biomass` or `hydro` while history has
     them), fill missing `biomass` and `hydro` from historical mean (or
     `data.price_model.mean_biomass` / `mean_hydro`), keeping `actual_carriers`
     strictly `False` unless `CO2_REQUIRED` is actually present, and preserving
     `fossil` = `0.0` when `actual_carriers` is `False`.
   - `src/backend/app/load_price.py`: update `fit_load_price()` (and
     `baseline_load()` if appropriate, or keep `same_weekday_hour_baseline`
     honest as the baseline!) to populate `profile_key(row, True)`
     (`month:M:weekday:W:hour:H:holiday:B`) in addition to `profile_key(row, False)`
     and `hour:H`, using recency weighting (e.g. `exp(-age_days / 90)` or
     similarly bounded causal weights on training rows) so seasonal/recent
     load shifts are captured cleanly without future leakage.
3. **Register & validate:**
   - Claim `BKL-062` (`in-progress`, marker `BKL-063`), add `BEH-033` (marker
     `BEH-034`) with honest `Verified by` test links, add `CHG-093`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`.
   - Run full backend tests (`src/backend`), full frontend tests + build
     (`src/frontend`), and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` (`2026-11-27`).

## Done criterion
- Fail-first -> PASS on all new `BKL-062` / `BEH-033` tests;
- Full backend, full frontend, production build, and 5 tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-062` left `in-progress` for independent review.
