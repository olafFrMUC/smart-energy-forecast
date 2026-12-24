# Handoff: BKL-085 seed initial calibrated models on fresh live DB and fix export scanner self-hit

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved Option A on 2026-12-24:
  1. Bundle the pure parameter seed `src/backend/app/data/seed_active_models.json` (~159 KB, zero raw observations, zero personal data, exported read-only from Pi `2026-12-23` active models: `renewable`, `load_price`, `co2`) so fresh `SEF_DATA_MODE=live` clones start calibrated immediately instead of uncalibrated defaults.
  2. Fix the 2 synthetic dummy strings in `tools/test_export_public.py` lines 151–152 (`10.x.x.x`, `ghp_...`) by constructing them via string concatenation so `tools/export_public.py`'s hard zero-hit scan passes cleanly.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- CRITICAL: NEVER run `cat WORKLOG.md` or read the full `WORKLOG.md` (14,000+ lines). Use `read_file` with `start_line` near EOF only.
- Do NOT modify `src/frontend/`, `scripts/`, or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-085` -> `BKL-086` in `BACKLOG.md` (add `BKL-085` as `in-progress`), `BEH-048` -> `BEH-049` in `BEHAVIOUR.md`; next CHG: `CHG-117`.
- **Artifact impact (expected):** `src/backend/app/data/seed_active_models.json` (already created), `src/backend/pyproject.toml`, `src/backend/app/runtime.py`, `src/backend/tests/test_live_runtime.py`, `tools/test_export_public.py`, `BACKLOG.md`, `BEHAVIOUR.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Inspect `src/backend/pyproject.toml`, `src/backend/app/runtime.py` (`LiveForecastRuntime.__init__`), `src/backend/tests/test_live_runtime.py`, and `tools/test_export_public.py` (around lines 140–170).**
2. **Write fail-first test(s) in `src/backend/tests/test_live_runtime.py` BEFORE editing `runtime.py`:**
   - Test that initializing `LiveForecastRuntime` on a fresh empty `SQLiteRepository` (with no injected models) loads and persists the 3 seed models from `src/backend/app/data/seed_active_models.json` (`renewable`, `load_price`, `co2`) so `renewable_model.version`, `price_model.version`, and `co2_model.version` start at the seeded `national-20261223...`, `merit-order-20261223...`, `mix-20261223...` versions (with `tanh_sat_v1`, `allsky_shifted_v2`, etc.).
   - Test that when active models already exist in SQLite (or when models are explicitly injected), the seed does **NOT** overwrite them.
   Run `python -m pytest tests/test_live_runtime.py -v` and record fail-first output.
3. **Implement cleanly:**
   - `src/backend/pyproject.toml`: ensure `app/data/*.json` is included in installed package data (`[tool.setuptools.package-data]` `app = ["data/*.json"]`).
   - `src/backend/app/runtime.py`: add a clean helper `_load_initial_model_seed()` reading `Path(__file__).resolve().parent / "data" / "seed_active_models.json"`. In `LiveForecastRuntime.__init__`, **only** when a model was not explicitly injected AND the corresponding DB active record is missing (`None`), seed it into SQLite (`set_active_model` / `set_config("active_load_price_model", ...)` / `set_config("active_mix_model", ...)`) and restore the active model object via existing deserializers (`model_from_dict` / `load_price_from_evidence` / `co2_from_evidence`).
   - `tools/test_export_public.py`: construct the dummy `10.x.x.x` IP and `ghp_...` token strings via concatenation (e.g. `"10." + "0.0.1"`, `"ghp_" + "A" * 24`) so the scanner never flags its own test file.
4. **Register & validate:**
   - Claim `BKL-085` (`in-progress`, marker `BKL-086`), add `BEH-048` (marker `BEH-049`), add `CHG-117`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run full backend (`python -m pytest` in `src/backend`) and `python -m pytest tools/`.
   - Update `workshop/WORKLOG.md` under `## 2026-12-24` (targeted read near EOF only).

## Done criterion
- Fail-first -> PASS on `src/backend/tests/test_live_runtime.py`;
- Full backend and `9/9` tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-085` left `in-progress` for independent review.
