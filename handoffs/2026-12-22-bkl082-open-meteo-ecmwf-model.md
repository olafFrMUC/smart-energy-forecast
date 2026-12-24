# Handoff: BKL-082 use unified Open-Meteo ecmwf_ifs025 model to eliminate ~120h ICON wind seam jump

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-22 fixing the root cause of the unphysical `+26.8 GW` wind jump on `2026-12-27T06:45Z` (`14,272 -> 41,028 MW`) — **without** any cosmetic smoothing or interpolation of wind values.
- Evidenced root cause (live Open-Meteo check 2026-12-22):
  - Default Open-Meteo `/v1/forecast` (`best_match`) and `icon_global` show a hard seam jump at `2026-12-27T06:00 -> 07:00Z` (~116–120 h horizon): `de_coast 4.67 -> 10.97 m/s (+135%)`, `de_south 4.76 -> 12.58 m/s (+164%)`, `offshore 8.36 -> 13.63 m/s (+63%)`, `icon_global 5.02 -> 10.22 m/s`.
  - **`ecmwf_ifs025`** is completely smooth (`9.31 -> 9.53 m/s`) and verified `168/168` non-null across all 6 `REGION_COORDINATES` for all 4 hourly variables (`shortwave_radiation`, `wind_speed_100m`, `temperature_2m`, `cloud_cover`) plus `daily=sunrise,sunset` (`8` days).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/frontend/`, `scripts/`, `src/backend/app/forecast.py`, `src/backend/app/calibration.py`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-082` -> `BKL-083` in `BACKLOG.md` (add `BKL-082` as `in-progress`), `BEH-046` -> `BEH-047` in `BEHAVIOUR.md`; next CHG: `CHG-114`.
- **Artifact impact (expected):** `src/backend/app/adapters.py`, `src/backend/tests/test_live_runtime.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/app/adapters.py` (`OpenMeteoLiveAdapter`) and `src/backend/tests/test_live_runtime.py`.**
2. **Write fail-first test(s) in `src/backend/tests/test_live_runtime.py` BEFORE editing `adapters.py`:**
   - Verify `OpenMeteoLiveAdapter` requests `models=ecmwf_ifs025` by default across all 6 region URLs.
   - Verify explicit `model` argument or `SEF_OPEN_METEO_MODEL` env var overrides it, and empty/whitespace env var or `model=""` omits the `models` query parameter.
   Run `python -m pytest tests/test_live_runtime.py -v` and record fail-first output.
3. **Implement cleanly in `src/backend/app/adapters.py`:**
   - In `OpenMeteoLiveAdapter.__init__`, add optional `model: str | None = None` (when `model is None`, read `os.getenv("SEF_OPEN_METEO_MODEL", "ecmwf_ifs025")`; strip whitespace, normalize empty string to `None`).
   - In `OpenMeteoLiveAdapter.read()`, include `"models": self.model` in the `urlencode(...)` query dict when `self.model` is set.
   - Do **not** alter `WeatherSample` values, interpolation, or forecast math.
4. **Register & validate:**
   - Claim `BKL-082` (`in-progress`, marker `BKL-083`), add `BEH-046` (marker `BEH-047`), add `CHG-114`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full backend (`python -m pytest` in `src/backend`) and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-22`.

## Done criterion
- Fail-first -> PASS on `src/backend/tests/test_live_runtime.py`;
- Full backend and `9/9` tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-082` left `in-progress` for independent review.
