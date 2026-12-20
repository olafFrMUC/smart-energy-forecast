# Handoff: BKL-073 parameterize docker-compose bind addresses and archive mount

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved `BKL-005` (Scaleway x86_64 co-hosted demo on `127.0.0.1:13000` / `127.0.0.1:18000`).
- Prerequisite unit `BKL-073`: parameterize `src/docker-compose.yml` (`SEF_BACKEND_BIND`, `SEF_FRONTEND_BIND`, `SEF_PROSPECTIVE_ARCHIVE_HOST_DIR`) while keeping all Raspberry Pi defaults (`8000:8000`, `3000:80`, `/home/your-user/sef-prospective-archive`) 100% unchanged.
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/.env.example`, `src/backend/`, `src/frontend/`, `scripts/`, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-073` -> `BKL-074` in `BACKLOG.md` (add `BKL-073` as `in-progress` for independent review), `BEH-041` unchanged in `BEHAVIOUR.md`; next CHG: `CHG-104`.
- **Artifact impact (expected):** `src/docker-compose.yml`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. **Update `src/docker-compose.yml`:**
   - Replace `"8000:8000"` with `"${SEF_BACKEND_BIND:-8000}:8000"`.
   - Replace `"3000:80"` with `"${SEF_FRONTEND_BIND:-3000}:80"`.
   - Replace `/home/your-user/sef-prospective-archive:/app/prospective-archive:ro` with `${SEF_PROSPECTIVE_ARCHIVE_HOST_DIR:-/home/your-user/sef-prospective-archive}:/app/prospective-archive:ro`.
2. **Validate & register:**
   - Validate Compose syntax (`yaml.safe_load` / `docker compose -f src/docker-compose.yml config` if available).
   - Run `python -m pytest tools/` and `python tools/build_index.py`; verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`.
   - Claim `BKL-073` (`in-progress`, marker `BKL-074`), add `CHG-104` in `CHANGELOG.md`, update `STATE.md`, and update `workshop/WORKLOG.md` (`2026-12-06`).

## Done criterion
- `src/docker-compose.yml` and `src/.env.example` preserve Pi defaults and allow loopback cloud binds;
- `5/5` tooling tests PASS, `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-073` left `in-progress` for independent review.
