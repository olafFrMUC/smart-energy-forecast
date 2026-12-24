# Handoff: BKL-080 backport README/screenshot and add one-way public export tool

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner & Methods Agent approved on 2026-12-20:
  - One-way export from private repo (Single Source of Truth) to public copy (`https://github.com/olafFrMUC/smart-energy-forecast`).
  - Backport the improved `README.md` (CI badge, workshop link, demo URL `https://sef-demo.geo-knowledge.de` without password, screenshot link) and `docs/screenshot.png` from `_export/smart-energy-forecast-public/` into `apps/smart-energy-forecast/`.
  - **Access-policy separation (binding note):** `sef-demo.geo-knowledge.de` has its **own separate subdomain and access policy** (HTTP Basic Auth proxy at `127.0.0.1:13001`, **not** Cloudflare Access OTP), strictly separated from GKG (`app.geo-knowledge.de` → `127.0.0.1:8080`, Cloudflare Access OTP).
  - Create external scrub table `tools/public-scrub-table.json` (easy to extend on future releases — do NOT hardcode secrets/passwords in this table).
  - Create `tools/export_public.py`: copies tracked files (`git ls-files`) excluding forbidden paths, applies replacements from `tools/public-scrub-table.json` (contents + filenames), runs `python tools/build_index.py` **AFTER** scrubbing, runs a **hard zero-hit scan** exiting with code **`1`** on ANY hit (never warning-only), and **never pushes automatically** (explicit Owner GO required per release).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/`, `scripts/`, `_export/smart-energy-forecast-public/` (read-only source for `README.md` and `docs/screenshot.png`), or the two excluded untracked HTML files.
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-080` -> `BKL-081` in `BACKLOG.md` (add `BKL-080` as `in-progress`), `BEH-046` unchanged in `BEHAVIOUR.md`; next CHG: `CHG-112`.
- **Artifact impact (expected):** `README.md`, `docs/screenshot.png`, `tools/public-scrub-table.json`, `tools/export_public.py`, `tools/test_export_public.py`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. Copy `README.md` and `docs/screenshot.png` from `C:\Users\Olaf\dev\ZED\_export\smart-energy-forecast-public\` into `C:\Users\Olaf\dev\ZED\apps\smart-energy-forecast\`.
2. Create `tools/public-scrub-table.json` containing:
   - `replacements`: literal find/replace pairs (`raspberrypi.local` -> `raspberrypi.local`, `your-user` -> `your-user`, `your-email` -> `your-email`, `your-github-user` -> `your-github-user`, `your-city` -> `your-city`, `your-cloud-host` -> `your-cloud-host`, `your-ssh-key` -> `your-ssh-key`, `private-LAN-*` -> `private-LAN-*`). Never store any actual password in this JSON.
   - `exclude_prefixes` / `exclude_patterns`: `geminiPrework/`, `graph.html`, `research/interactive_visual_im_`, `.env`, `*.db`, `*.sqlite`, `var/`, `node_modules/`, `dist/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/`.
   - `forbidden_regexes`: patterns for hard zero-hit scan (including `192\.168\.\d+\.\d+`, `10\.\d+\.\d+\.\d+`, `BEGIN [A-Z0-9 ]*PRIVATE KEY`, `ghp_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`, `AKIA[0-9A-Z]{16}`, and literal check for every `find` string in `replacements` — note: `your-user` must be matched case-sensitively so `olafFrMUC` is allowed).
3. Create `tools/export_public.py` (standard library only, CLI: `--source`, `--dest`, `--table`, `--skip-build-index` optional flag defaulting to False):
   - Reads `tools/public-scrub-table.json`.
   - Exports tracked files via `git ls-files` (skipping excluded paths).
   - Applies literal replacements to text file contents and destination relative paths.
   - Runs `sys.executable tools/build_index.py` in `--dest` **after** scrubbing (when `tools/build_index.py` exists in `--dest` and `--skip-build-index` is False).
   - Runs the hard zero-hit scan across all files (contents + paths) in `--dest`; prints exact hits and exits with code **`1`** if ANY hit is found; exits `0` only on zero hits.
   - Does NOT run `git push` or modify `--source`.
4. Write `tools/test_export_public.py` covering:
   - Excluded paths (`geminiPrework/`, `.env`, `*.db`) are omitted.
   - Literal replacements apply to both file contents and filenames.
   - `build_index.py` is invoked AFTER scrub (verifying generated output matches scrubbed text lengths).
   - Hard failure (`exit code == 1`) when a forbidden string/regex remains in the output tree.
5. Register & validate:
   - Claim `BKL-080` (`in-progress`, marker `BKL-081`), add `CHG-112`, update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Run `python -m pytest tools/` (all existing + new `test_export_public.py` tests MUST pass).
   - Update `workshop/WORKLOG.md` (`## 2026-12-20`).

## Done criterion
- `README.md` + `docs/screenshot.png` backported into private repo;
- `tools/public-scrub-table.json`, `tools/export_public.py`, and `tools/test_export_public.py` created and passing;
- Hard exit code `1` verified on simulated leak;
- `python -m pytest tools/` PASS, `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-080` left `in-progress` for independent review.
