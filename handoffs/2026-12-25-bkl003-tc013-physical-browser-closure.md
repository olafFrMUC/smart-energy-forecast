# Handoff: BKL-003 / TC-013 physical-browser verification closure (CHG-118)

## Project & entry
- Project: `apps/smart-energy-forecast`
- Date: `2026-12-25`
- Role: Registrar (closure on Owner-provided physical-browser evidence)
- Next-free markers: `Next free BKL id: BKL-086` (unchanged), `Next free BEH id: BEH-049` (unchanged); new CHG: `CHG-118`.
- **Artifact impact:** Register/traceability closure only (`handoffs/2026-12-25-bkl003-tc013-physical-browser-closure.md`, `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, and generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`). No product code (`src/`), config, model, deployment, `BEHAVIOUR.md`, or observable behaviour change.

## Evidence (Owner, 2026-12-25)
Physical desktop browser screenshots and Owner confirmation covering all 6 checklist items (including Archive & Accuracy and mobile/responsive layout with no horizontal page scroll):

- Environments tested:
  - `https://sef-demo.geo-knowledge.de` (Scaleway `d7935af`, HTTP Basic Auth demo)
  - `http://raspberrypi.local:3000` (Raspberry Pi `d7935af`)

1. **Start & loading (`BEH-001`) — PASS:** Loads cleanly with no blank screen, console, or load errors; shows demo banner with workshop/project repo links, `168 hours · 672 intervals · live_weather_market_derived_co2`, CO2 proxy disclaimer, 24-month history note, expected upstream `Latest refresh failed; showing last good live weather/market forecast.` (`api.energy-charts.info` HTTP 503), and persisted forecast note.
2. **Charts / axes / markers (`BEH-001`, `BEH-010`, `BEH-037`) — PASS:** All 9 series visible across linked charts, UTC axis, three unit-correct axes (`Price (ct/kWh)`, `CO₂ (g/kWh)`, `Generation (MW)`), `Estimated from` & `Current time` markers, recommendation-only windows (`2026-12-29T02:00:00Z–02:15:00Z`, `03:00:00Z–03:45:00Z`).
3. **Exact interval inspection (`BEH-002`) — PASS:** Clicked intervals verified on both systems (`2026-12-23T22:15:00Z` on Pi; `2026-12-24T08:15:00Z` and `2026-12-24T09:00:00Z` on Scaleway) with unchanged values, origin labels (`source_copy`, `derived`, `estimated`), and retail price breakdown.
4. **Archive view (`BEH-038`, `BEH-047`) — PASS:** Owner-confirmed on Archive & Accuracy page.
5. **Help & API docs (`BEH-009`, `BEH-040`, `BEH-041`) — PASS:** German help (`Hilfe zur Wochenprognose`) and bilingual `/api-docs.html` verified cleanly.
6. **Responsive layout / Android (`REQ-019`) — PASS:** Owner-confirmed — no horizontal page scroll, controls usable on smartphone.

## Non-blocking cosmetic observations (from screenshots)
- The `Estimated from` label slightly overlaps the top axis label (`Price (ct/kWh)` / `Generation (MW)`).
- A small `Forecast` label sits above the top demo banner.
- Both are non-blocking cosmetic notes; no new BKL item is created.

## Done criterion
- `BKL-003` removed from `BACKLOG.md`; remaining open rows are exactly `BKL-040`, `BKL-023`, `BKL-002`.
- `CHG-118` added to `CHANGELOG.md`; `STATE.md` updated to `Latest CHG: CHG-118`, `BKL open: 3`, `18/18 TC PASS`.
- `python tools/build_index.py`, graph queries (`uncovered`, `orphans`, `backlog`), tooling tests, and `git diff --check` pass.
- No commit, push, or edits to `src/`, `BEHAVIOUR.md`, or excluded untracked files.
