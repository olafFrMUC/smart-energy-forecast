# Handoff: BKL-002 bounded live-provider verification and integration

## Completion note (Coordinator, 2026-11-01)
- **COMPLETED WITH BLOCKED REMAINDER.** Author/Researcher/Registrar session `ca1ac089-a6f7-4684-b415-1d52d89f190f`; Open-Meteo and Energy-Charts verified live, fixture/live runtime and refresh implemented, Electricity Maps token/rights and continuous 24-month history remain blocked in BKL-002.
- Actual live uvicorn smoke PASS on second bounded attempt after a naive-UTC adapter fix: health ready and all five series 672 values in `live_weather_market_derived_co2` mode. Final 21 backend + 5 frontend tests and production build PASS. CHG-014, BEH links, evidence and corrected Pi operation docs current.
- Coordinator verified 141 nodes/660 edges, 4 BKL (BKL-002 blocked), 0 uncovered BEH, only known CHG-004 orphan and clean diff-check. Actual about 1 h (M), server EUR 0, token actual unavailable (estimate ~EUR 3-6). No secrets, bulk/paid calls, commit, push or deployment.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Read `STATE.md`, `INDEX.md`, BKL-002, current `src/`, and the prior bounded
  research `research/2026-11-01-oq-007-source-capability-verification.md` plus
  `research/2026-11-01-co2-provider-verification.md`. Use the documented API
  endpoints; do not invent provider fields or rights.

## Task
Resolve as much of BKL-002 as evidence permits and make the MVP genuinely
usable with live weather/market data without hiding remaining CO2 limitations.
Keep fixture mode as the deterministic test/default path. No R2 scope.

1. **Bounded live verification:** verify Open-Meteo 168-hour weather fields and
   Energy-Charts current/history/price/carrier/`cbpf` capabilities with targeted
   real requests and exact timestamp/unit/source evidence. Check public usage
   terms only to the extent publicly verifiable. Do not fetch a whole multi-year
   corpus if a bounded start/end response plus documented pagination/capability
   answers the contract; if 24-month coverage cannot be proven cheaply, record
   the gap.
2. **Electricity Maps boundary:** use an existing environment token only if one
   is already configured; never print/persist secrets. If no token or explicit
   ML/ETL/external-API/24-month rights are available, STOP that provider check
   and record BKL-002 blocked on Owner token/rights. Do not claim live CO2.
3. **Live integration:** where verified, implement replaceable live Open-Meteo
   and Energy-Charts adapters with UTC/unit/schema/error/gap handling and typed
   tests using recorded payloads. Add an explicit `SEF_DATA_MODE=fixture|live`
   runtime path. Live mode must use actual weather/market data; internal 168-hour
   CO2 may use clearly labelled derived development data when Electricity Maps
   is unavailable, never an Electricity Maps claim. Preserve fixture tests and
   all 672-interval/source/derived/`cbpf` contracts.
4. **Refresh/runtime:** implement or document with test evidence the configured
   refresh behaviour for weather, hourly market/carbon and 13:15 next-day price.
   Missing/failed refreshes must not silently replace good data with fabricated
   live values. If scheduling is not completed, leave BKL-002 open with that
   precise gap rather than claiming it.
5. **Observable honesty:** UI and `/health` must display the actual configured
   data mode/source limitations rather than hardcoded fixture text. Update
   existing BEH rows/tests as needed; no new behaviour without a verifying test.
6. **Evidence/docs:** write a compact
   `research/2026-11-01-bkl002-live-provider-verification.md` report, update
   Phase06/08 actual evidence, and document exact local/Pi configuration and
   operation in `src/README.md`. Keep root README status current.
7. **Close/register:** add CHG-014 and update STATE. Close BKL-002 only if every
   part is actually verified; otherwise keep it `blocked` or `open` with the
   precise remaining token/rights/schedule/history gap. Register any separate
   newly discovered work using next-free BKL IDs. Rebuild generated files.

Done criterion: targeted live evidence and a working tested live/fixture runtime
path for verified sources, or a bounded STOP with exact provider gaps; all new
code paths tested without real calls in the normal suite; actual live smoke
commands/results recorded separately; UI/health labels honest; BEH/BKL/CHG/STATE
current; full backend/frontend tests and production build run; graph/orphans/
behaviour/diff checks run. No unsupported provider, rights, history or schedule
claim.

**Artifact impact:** `updates: src live adapters/runtime/refresh/UI data-mode
labels and tests; research live verification; 06/08 evidence; BEH/BKL as
applicable; local/Pi operation docs`.

Abort condition: <=3 targeted attempts per provider/endpoint/setup check, then
STOP that check and report the exact gap; do not reformulate or loop. No paid
calls. No Electricity Maps call without an already configured token and rights.
A completed bounded unit may leave BKL-002 blocked with evidence.

## Estimate
- Duration: M (hours).
- Token cost: ~EUR 3-6 estimate.
- Server cost: EUR 0 expected; public bounded API calls only, no paid provider.
- Uncertainty: provider schemas/network/access and Electricity Maps token/rights.
- Model class: standard.

## Your role(s)
Author/File-Holder for live runtime/tests/docs; Researcher for bounded provider
evidence; Registrar for BEH/BKL/CHG/STATE/generated files. One editor for all
write-scope files. No separate review loop; Coordinator checks evidence.

## Write-scope (only these files)
- `src/backend/app/`, `src/backend/tests/`, `src/backend/pyproject.toml`
- `src/frontend/src/`
- `src/docker-compose.yml`, `src/README.md`
- `research/2026-11-01-bkl002-live-provider-verification.md`
- `06-module-design-and-test/module-design-and-test.md`
- `08-system-validation/system-validation.md`
- `BEHAVIOUR.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, `README.md`
- `INDEX.md`, `TRACEABILITY.md`, `graph.json` (generated only)

Everything else read-only. No `.env` or secret files, commits, pushes, tags,
deployments, R2 work or paid/live bulk backfill.

## Rules
- Evidence over documentation claims; label every live request with URL class,
  bounded range and result, but never secrets/query credentials.
- Preserve deterministic fixture default and prior BKL-006..008 fixes.
- No hard quality target or heavyweight framework/scheduler additions.
- Project documents English; closing report German, concise.

## Closing report
Return live results per provider, implemented runtime/refresh behaviour, test/
build counts, exact remaining BKL-002 blocker(s), Pi configuration doc location,
check outputs, actual duration/token/server cost vs estimate. No commit.
