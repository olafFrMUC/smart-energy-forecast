# Handoff: BKL-057 offline root-cause diagnosis of November solar bias

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-11-21
  investigating why the 1-week Pi prospective archive (`36` `FINAL` captures,
  `15` daytime points `2026-11-15..2026-11-20`) shows a systematic solar error:
  - `09:00` & `12:00 UTC` (10/10 cases): underestimated by `-1.8` to `-6.2 GW`
    (`DAY_MAE = 3,264.0 MW`, `DAY_BIAS = -2,869.0 MW`).
  - `15:00 UTC` (4/4 cases): overestimated by `+0.3` to `+1.5 GW`.
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..056` research/reviews, or the two excluded untracked HTML files
  (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi.
- Next-free markers: `BKL-057` -> `BKL-058` in `BACKLOG.md` (leave `BKL-057`
  `in-progress` for independent review); `BEH-029` remains unchanged; next CHG:
  `CHG-088`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Artifact impact (expected):** `scripts/offline_solar_november_diagnosis.py`,
  `scripts/test_offline_solar_november_diagnosis.py`,
  `research/2026-11-21-bkl057-solar-underestimation-diagnosis.md`,
  `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated
  `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. Inspect `src/backend/app/calibration.py` (`solar_raw`, `seasonal_factor`,
   `cloud_cover`, `monthly_weights`, `capacity_mw`, `fit_calibration`,
   `predict_solar`), `src/backend/app/adapters.py` (`OpenMeteoLiveAdapter`,
   timestamp alignment), and `src/backend/app/forecast.py` (how hourly weather
   samples map to 15-minute intervals).
2. Write fail-first tests in `scripts/test_offline_solar_november_diagnosis.py`
   BEFORE implementing `scripts/offline_solar_november_diagnosis.py` (test
   hypotheses, chronological split, RO-DB SHA256 preservation, determinism).
3. Run a bounded read-only diagnosis on `history-2024-2026.db` (`mode=ro`,
   `PRAGMA query_only=ON`), specifically testing:
   - **H1 (Double seasonal damping / `monthly_weights`):** how `jahresfaktor`
     (`seasonal_factor`) + `monthly_weights[10]` (November) + `performance`
     interact with Open-Meteo `shortwave_radiation` in November (2024 & 2025);
   - **H2 (Hourly timestamp alignment — trailing hour vs. instantaneous/nearest):**
     Open-Meteo `shortwave_radiation` is a preceding-hour mean (`t - 1h..t`);
     check whether shifting/interpolating vs. nearest-hour explains the
     `15:00 UTC` overestimation (`+0.3..+1.5 GW`) and morning/noon lag;
   - **H3 (`cloud_cover / 150` damping & regional weights):** whether
     `1 - cloud_cover / 150` over-damps or under-damps in November, and what
     the holdout November MAE/Bias looks like for each isolated factor.
4. Write `research/2026-11-21-bkl057-solar-underestimation-diagnosis.md` with
   exact numbers, root-cause ranking, and concrete candidate fix recommendations
   for a subsequent Owner-approved unit.
5. Register `BKL-057` (`in-progress`, marker `BKL-058`), `CHG-088`, update
   `STATE.md`, run `python tools/build_index.py`, verify
   `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
   == only `CHG-004`, run `pytest` on new tests + `tools/`, and update
   `workshop/WORKLOG.md` (`2026-11-21`).

## Done criterion
- Fail-first -> PASS on `scripts/test_offline_solar_november_diagnosis.py` +
  5 tooling tests PASS;
- Real RO-DB diagnosis complete with SHA256 unchanged;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-057` left `in-progress` for independent review.
