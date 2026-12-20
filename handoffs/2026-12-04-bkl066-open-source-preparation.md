# Handoff: BKL-066 Open Source preparation (LICENSE, README.md, secret/history check)

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner instructed on 2026-12-04 to
  prepare the repository for Open Source publication (while leaving the actual
  public repository publishing / blueprint export to the Methods agent).
- Do NOT publish or change repository visibility (`gh repo edit`) in this unit.
- Do NOT modify `src/backend/`, `src/frontend/`, `BKL-040..065`
  scripts/research/reviews, or the two excluded untracked HTML files
  (`graph.html`, `research/interactive_visual_im_f3e2b2d8ec119957.html`).
- Do NOT commit, push, deploy, or contact the Pi in this unit.
- Next-free markers: `BKL-066` -> `BKL-067` in `BACKLOG.md` (leave `BKL-066`
  `in-progress` for independent review); `BEH-036` remains unchanged; next CHG:
  `CHG-097`.
- **Artifact impact (expected):** `LICENSE`, `README.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  `workshop/WORKLOG.md`.

## Task
1. **Add `LICENSE` (MIT):**
   - Create `LICENSE` in `apps/smart-energy-forecast` root (`MIT License`,
     copyright `2026 Olaf` / `your-github-user`).
2. **Update `README.md` for Open Source & AI-Workshop Demo:**
   - Read existing `README.md` first to preserve accurate project facts.
   - Present the project cleanly in English:
     - Overview: 168-hour (15-minute) German electricity price, renewable
       generation, load, and derived CO2-mix-proxy forecast built as an
       AI-Workshop engineering showcase;
     - Architecture & Stack: Python/FastAPI backend, React/Vite/TypeScript +
       ECharts bilingual (`EN`/`DE`) frontend, SQLite persistence, Docker
       Compose (`src/docker-compose.yml`);
     - Quickstart: local fixture mode (`docker compose up` / `pytest` / `npm test`)
       and optional live mode (`SEF_DATA_MODE=live`) with `src/.env.example` or
       env vars (no secrets committed);
     - Data Sources & Attribution: explicit **CC BY 4.0** attribution for
       **Open-Meteo** (weather) and **Energy-Charts** (market/generation), plus
       explicit honesty note that CO2 is a derived carrier-mix proxy (not
       measured grid carbon intensity) and forecasts are experimental;
     - License (`MIT`, link to `LICENSE`).
   - Do NOT include any private LAN IPs, hostnames, emails, or credentials in
     `README.md`.
3. **Read-only Secret & History Hygiene Check:**
   - Verify no `.env` files, API keys, tokens, or `*.db` files are tracked in
     `git ls-files` or present in `git log` diffs for secrets (report exact
     findings in `CHANGELOG.md` / response).
4. **Register & validate:**
   - Claim `BKL-066` (`in-progress`, marker `BKL-067`), add `CHG-097`, update
     `STATE.md`, run `python tools/build_index.py`, verify
     `query_graph.py uncovered --type behaviour` == 0 and `query_graph.py orphans`
     == only `CHG-004`, run `python -m pytest tools/`, and update
     `workshop/WORKLOG.md` (`2026-12-04`).

## Done criterion
- `LICENSE` (MIT) and clean Open Source `README.md` created/updated;
- Secret/tracked-file hygiene check passed;
- `5/5` tooling tests PASS, `0` uncovered BEH, only `CHG-004` orphan;
- `BKL-066` left `in-progress` for independent review.
