# Handoff: BKL-081 add restart: unless-stopped to docker-compose services

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved on 2026-12-22 after a ~10-minute power outage on 2026-12-21 caused the Raspberry Pi to reboot and left both `src-backend-1` and `src-frontend-1` in `Exited (255)` (while ioBroker auto-started via systemd).
- Roles: Author/Registrar for this unit (independent Reviewer will review afterwards).
- Do NOT modify `src/backend/`, `src/frontend/`, `scripts/`, `tools/`, or the two excluded untracked HTML files (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact any server in this unit.
- Next-free markers: `BKL-081` -> `BKL-082` in `BACKLOG.md` (add `BKL-081` as `in-progress`), `BEH-046` unchanged in `BEHAVIOUR.md`; next CHG: `CHG-113`.
- **Artifact impact (expected):** `src/docker-compose.yml`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, `workshop/WORKLOG.md`.

## Task
1. Update `src/docker-compose.yml`:
   - Add `restart: unless-stopped` to `services.backend`.
   - Add `restart: unless-stopped` to `services.frontend`.
   - Preserve all existing environment variables, ports, volumes, and `depends_on` settings unchanged.
2. Validate YAML syntax (`python -c "import yaml; ..."` asserting both services have `restart == "unless-stopped"`).
3. Claim `BKL-081` (`in-progress`, marker `BKL-082`), add `CHG-113` in `CHANGELOG.md` (with `Affected artifacts: BKL-081, REQ-023, REQ-027, TC-014` so graph stays healthy after closure), update `STATE.md`, run `python tools/build_index.py`, verify `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans` == only `CHG-004`, and run `python -m pytest tools/`.
4. Update `workshop/WORKLOG.md` under `## 2026-12-22`.

## Done criterion
- Both services in `src/docker-compose.yml` declare `restart: unless-stopped`;
- YAML check and `9/9` tooling tests PASS;
- `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-081` left `in-progress` for independent review.
