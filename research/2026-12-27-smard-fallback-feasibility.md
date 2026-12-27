# SMARD.de Fallback Feasibility Note (BKL-089)

**Date:** 2026-12-27  
**Status:** Feasible (live-verified read-only; no product code changed)  
**Trigger:** `api.energy-charts.info` outage since 2026-12-23 (`503` followed by `Connection timed out` on `signal`, `public_power` v1/v2, and `price` v1).  
**Artifact impact:** Research note & backlog registration only (`BKL-089`); no product code, configuration, model, deployment, or observable behaviour change.

## Verdict

**Yes — feasible and recommended.** The public, token-free SMARD.de API (Bundesnetzagentur, CC BY 4.0) responded in `~0.24s` per request on 2026-12-27 and provides all core German (`DE`/`DE-LU`) market and generation series required by `IF-002`.

## Verified Live Endpoints (2026-12-27)

Index pattern: `https://www.smard.de/app/chart_data/{filter_id}/DE/index_quarterhour.json`  
Chunk pattern: `https://www.smard.de/app/chart_data/{filter_id}/DE/{filter_id}_DE_quarterhour_{ts_ms}.json`

| SEF series | SMARD filter ID | Non-null points in latest chunk | Latest UTC timestamp | Sample raw value | Unit trap / conversion |
|---|---:|---:|---|---:|---|
| `load` | `410` | `580` | `2026-12-26T23:45:00Z` | `8,571.73` | **MWh per 15 min → `× 4` for MW** (`~34.3 GW`) |
| `wind_onshore` | `4067` | `581` | `2026-12-27T00:00:00Z` | `9,608.55` | **MWh per 15 min → `× 4` for MW** (`~38.4 GW`) |
| `wind_offshore` | `1225` | `581` | `2026-12-27T00:00:00Z` | `1,574.71` | **MWh per 15 min → `× 4` for MW** (`~6.3 GW`) |
| `solar` | `4068` | `480` | `2026-12-25T22:45:00Z` | `0.0` | **MWh per 15 min → `× 4` for MW** *(note ~1-day lag observed)* |
| `biomass` | `4066` | `581` | `2026-12-27T00:00:00Z` | `983.75` | **MWh per 15 min → `× 4` for MW** (`~3.9 GW`) |
| `hydro` | `1226` | `581` | `2026-12-27T00:00:00Z` | `398.77` | **MWh per 15 min → `× 4` for MW** (`~1.6 GW`) |
| `gas` | `4071` | `581` | `2026-12-27T00:00:00Z` | `874.66` | **MWh per 15 min → `× 4` for MW** (`~3.5 GW`) |
| `coal` | `4069` | `581` | `2026-12-27T00:00:00Z` | `542.48` | **MWh per 15 min → `× 4` for MW** (`~2.2 GW`) |
| `lignite` | `1223` | `581` | `2026-12-27T00:00:00Z` | `644.82` | **MWh per 15 min → `× 4` for MW** (`~2.6 GW`) |
| `day_ahead_price` | `4169` | `672` | `2026-12-27T22:45:00Z` | `5.3` | **EUR/MWh** (no `× 4`; SEF converts `× 0.1` to `ct/kWh`) |

## Key Risks & Design Notes for Implementation

1. **Energy vs. power unit trap (critical):** SMARD quarter-hour generation/load series report **MWh per 15-minute interval**, whereas `MarketPoint` expects **MW**. Multiply by `4.0` for all generation/load series; do **not** multiply `day_ahead_price` (`4169`, already `EUR/MWh`).
2. **Solar publication lag:** In the live probe, `solar` (`4068`) lagged other carriers by ~25 hours. Implementation should check whether SMARD's `index_hour.json` or forecast filters are fresher, or handle partial tail cleanly without fabricating zeros.
3. **Architecture fit:** Fits cleanly behind `IF-002` as `SmardLiveAdapter` + `FallbackMarketAdapter(primary=EnergyChartsLiveAdapter, fallback=SmardLiveAdapter)`, preserving `MarketPoint` shape and honest `source_field` / `source_limitations` attribution (`SMARD.de / Bundesnetzagentur, CC BY 4.0`).
4. **Optional series:** `nuclear` is `0 MW` in Germany (optional since `BKL-075`); cross-border `cbpf` import/export filter IDs should be verified separately or honestly omitted with documented limitation.
5. **Effort estimate:** Small, self-contained backend unit (~1 focused session + independent review + unit tests using recorded SMARD JSON fixtures, zero new dependencies).
