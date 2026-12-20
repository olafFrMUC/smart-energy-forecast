# Handoff: BKL-022 user-facing HTML API documentation

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner requested API HTML documentation
  and a frontend link on 2026-11-06. M-006: small, low-effort increment.
- Current committed/deployed product is `f56d361`; deployment evidence is
  `fee659a`/CHG-042. Current API verification on Pi: `/openapi.json` 200,
  `/api/v1/forecast` 200, controlled `/api/v1/external/forecast` without key
  401. No backend API redesign is requested.
- Read STATE.md then INDEX.md then only targeted service/tests/frontend files.

## Task
1. Add a standalone, responsive German HTML page
   `src/frontend/public/api-docs.html`, copied by the existing Vite build and
   directly available as `/api-docs.html`. Include a link back to the forecast.
2. Add a clearly labelled `API-Doku` link in the main frontend navigation to
   `/api-docs.html`.
3. Document the ACTUAL current contract, distinguishing:
   - unauthenticated UI/runtime endpoints `GET /health` and
     `GET /api/v1/forecast`, including optional `issued_at` and `ts` selection;
   - controlled `GET /api/v1/external/forecast` with `X-API-Key`, its three
     price/CO2 series, 168h/672x15-minute UTC shape and metadata;
   - exact error JSON plus relevant 401/403/404/422/429/503 cases; default
     60 calls/min/key and environment-based enable/revoke/key configuration at
     a conceptual level only, never actual/default secrets;
   - safe curl examples with placeholders, response-field table, units/origins,
     estimated CO2/no Electricity Maps and stale-last-good limitations;
   - links to interactive OpenAPI `/docs` and schema `/openapi.json`.
4. Expose FastAPI's existing `/docs` and `/openapi.json` through the frontend
   Nginx proxy so those relative links work on the normal frontend port. Do not
   add authentication/authorization changes or expose any credential.
5. Add focused regression coverage for the frontend link, standalone HTML and
   required truthful content/proxy routes. Update German user guide/help where
   useful. Do not change API response shapes, model code or unrelated UI.

Register BKL-022 from the current marker and increment to BKL-023 in the same
edit. Add BEH-018 from its marker and increment to BEH-019 in the same edit.
At successful local close delete BKL-022, create the next CHG and keep STATE,
INDEX, TRACEABILITY and graph current. No live-provider calls, Pi deployment,
commit/push, model-quality or physical-browser claim in this unit.

Done criterion: standalone HTML present in production build, frontend link and
Nginx OpenAPI routes tested, full backend/frontend suites and production build
PASS, 0 uncovered BEH and only known CHG-004 orphan, independent review PASS.

**Artifact impact:** new BEH-018 for direct HTML API documentation and frontend
navigation/OpenAPI access; updates affected existing BEH rows if applicable,
`src/frontend/public/api-docs.html`, App/navigation, Nginx/tests and German docs;
BKL/CHG/STATE. No backend API contract or forecasting behaviour change.

Abort condition: <=3 targeted attempts per test/build/tooling failure then STOP
with exact evidence. No external network calls are needed. Do not expand into
an API-versioning redesign, authentication redesign or generated docs framework.

## Estimate
- Duration: S (<1 h).
- Token cost: ~EUR 1-3 including independent review (estimate).
- Server cost: EUR 0.
- Uncertainty: minimal; static Vite asset and two exact Nginx proxy routes.
- Model class: standard implementation; independent standard review.

## Roles and write-scope
- Author/Registrar first; separate independent Reviewer second, reviewer != author.
- Write only `src/frontend/**`, `docs/BENUTZERHANDBUCH.md`, focused frontend/
  backend tests if needed, `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`, `TRACEABILITY.md`, `graph.json`, this
  handoff completion, `reviews/2026-11-06-bkl022-review.md` (Reviewer only),
  and `workshop/WORKLOG.md` at close.
- No `.env`, real keys, provider calls, deployment or unrelated files.

## Closing
- Author: exact changed files and test/build/graph results, actual vs estimate,
  gaps and commit draft. Reviewer: actual diff review plus filed PASS/findings.
- Coordinator verifies artifact impact and register currency, then requests
  Owner commit/push and deployment approval separately.

## Author/Registrar completion - 2026-11-07
- Implemented standalone German `src/frontend/public/api-docs.html`, prominent
  `API-Doku` navigation, exact Nginx `/docs` -> `/openapi` and `/openapi.json`
  proxy routes, semantic contract/malformed-markup/proxy tests and German guide.
  No backend API/model or authentication behaviour changed and no real/default
  secret was added.
- Focused `npm test -- --run src/App.test.tsx`: 13/13 PASS. Full
  `python -m pytest -q`: 48 PASS (48 collected). Full `npm test -- --run`:
  13/13 PASS. `npm run build`: PASS; only the existing chunk-size warning.
- Built `dist/api-docs.html`: present, 8259 bytes, byte-identical to source,
  SHA256 `508bdb71105a0a91f6cb9c2663ce0f8d79c33868fc6e0633a3927c26407b264d`;
  no duplicated closing tags or broken `<</code>` and semantic rate-limit text
  present. Coordinator-reported malformed HTML was replaced completely and the
  resulting file was parser-validated before the green test run.
- `python tools/build_index.py`: 179 nodes, 1008 edges; 43 CHG, 18 BEH,
  3 open BKL. `uncovered --type behaviour`: 0. `orphans`: only known CHG-004.
  BKL-022 removed after green close; next-free BKL-023/BEH-019.
- Actual Author/Registrar effort about 23 minutes versus estimate S (<1 h);
  token cost not measured, server cost EUR 0. Final independent review PASS
  is recorded on 2026-11-07 in `reviews/2026-11-06-bkl022-review.md`.
  Physical browser, live provider/deployment verification and quality claims
  remain outside this unit. No deployment, commit or push.
- Commit draft: `Add German HTML API documentation`.

## Coordinator completion (2026-11-07)
- **COMPLETED LOCALLY.** Independent final PASS; full 48 backend + 13 frontend
  tests/build PASS; built standalone HTML verified. Fresh coordinator graph:
  0 uncovered BEH, only known CHG-004 orphan, BKL-002/003/005 only.
- Artifact impact verified: BEH-018, direct HTML page, frontend navigation,
  OpenAPI proxy configuration and honest tests exist; CHG-043/STATE/INDEX current,
  next-free BKL-023/BEH-019. No API/model/auth contract changed.
- Project commit/push and Pi deployment require explicit Owner approval.

## Deployment-verification fix (2026-11-07, CHG-044)
- Coordinator found `/health` on frontend port 3000 returning SPA HTML. Added
  exact Nginx `/health` -> `http://backend:8000` proxying and a regression
  alongside `/docs` and `/openapi.json`; BEH-018 now explicitly includes
  runtime health. No backend/model/auth change and no new BKL/BEH IDs.
- Focused `npm test -- --run src/App.test.tsx`: 13/13 PASS. Full
  `npm test -- --run`: 13/13 PASS. `npm run build`: PASS, 608 modules; only
  the existing chunk-size warning. Backend untouched and not rerun.
- `python tools/build_index.py`: 180 nodes, 1015 edges; 44 CHG, 18 BEH,
  3 open BKL. `uncovered --type behaviour`: 0; `orphans`: only known CHG-004.
- Coordinator will commit/push/deploy under the current Owner go. This entry
  does not claim corrected-route live verification.

## Actual Pi verification closure (2026-11-07, CHG-045)
- Deployed commits `3b95534` (HTML docs) and `0e9bb36` (health proxy). Pi clone
  is clean at `0e9bb36`, backend healthy and frontend up. `.env` and named
  volume `src_sef-data` are preserved.
- Through frontend port 3000: `/api-docs.html` 200 with title
  `API-Dokumentation | Smart Energy Forecast`; `/docs` 200; `/openapi.json`
  200; `/api/v1/forecast` 200; external forecast without key 401; `/health`
  now returns JSON `status=ready`, not SPA HTML.
- Health explicitly reports `stale_last_good` after a refresh failure; active
  model is `merit-order-20261106T220000Z`. No physical-browser, accuracy,
  live-CO2 or continuous 24-month claim. No new BKL/BEH IDs.
- This is Coordinator-supplied actual Pi deployment/HTTP evidence under the
  current Owner go; Registrar records CHG-045 and regenerates derived files.
- Graph rebuilt: 181 nodes, 1022 edges; 45 CHG, 18 BEH, 3 open BKL.
  `uncovered --type behaviour`: 0; `orphans`: only known CHG-004.
