# Handoff: BKL-043 offline evaluation of price structure features and CO2 residual mix

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved preparing and running an
  offline evaluation unit for both top cost/benefit candidates on 2026-11-13:
  1. **Price structure & bottleneck features** (24h predicted/causal residual-load
     spread & ramps, 6-region north-south wind distribution, and refined
     surplus/merit-order curvature) evaluated against the current `load_price` /
     `merit_order` baseline.
  2. **Data-driven fossil residual mix for CO2/kWh** (including `lignite` in the
     observed carrier accounting and replacing the fixed `80% gas / 20% coal`
     positive-residual split with a merit-order / residual-dependent fossil mix)
     evaluated against the current `co2.py` baseline.
- Current repo state: `HEAD = 57c7697` (pushed, CI green), plus uncommitted
  CHG-072 (`BKL-042` blocked). Preserve CHG-072 artifacts, both excluded HTML
  files and Pi (`72a0d17`) untouched. Next-free IDs: `BKL-043 / BEH-025`, next
  CHG: `CHG-073`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Honesty boundary:** Because `history-2024-2026.db` lacks `published_at` /
  `final_at` / `revision_id` and original as-issued `available_time` lineage,
  this unit is explicitly a **LATEST-REVISED offline historical ablation** (same
  honesty class as BKL-037), NOT a point-in-time operational skill proof and NOT
  a measured-CO2 proof (`BKL-002` remains blocked).

## Task
1. Inspect the exact current baselines read-only (`src/backend/app/load_price.py`,
   `merit_order.py`, `co2.py`, `calibration.py`, `forecast.py`) and inventory the
   joined rows available in `src/backend/var/history-2024-2026.db` (timestamps,
   targets, 6 weather regions, `public_power` carriers including `lignite`,
   `hard_coal`, `gas`, prices). Verify the DB SHA256 before and after execution.
2. Build a reproducible offline script `scripts/offline_price_co2_ablation.py` and
   focused unit tests `scripts/test_offline_price_co2_ablation.py`:
   - Enforce a **strictly chronological split** (e.g., 70% earliest training,
     strictly later 30% untouched holdout — or train / val / strictly later
     holdout — with zero future target leakage in features).
   - **No future target leakage in price features:** 24h spread/ramp features
     must use ONLY causal past (`<= t`) or predicted weather/baseline-renewable/
     calendar-load quantities, never realized future load or realized future
     prices. Verify via an explicit leakage test.
   - **Price ablation:** evaluate on identical joined holdout rows:
     (a) unchanged current baseline (`load_price` / `merit_order` fit on train),
     (b) candidate with 24h spread/ramps + north-south wind ratio + refined
     negative/surplus curvature (fit on train only). Report overall MAE, RMSE,
     signed bias, plus **negative-price** and **high-price / evening-peak**
     regimes with exact counts. Also measure local CPU wall-clock runtime per
     672-point forecast inference to confirm Pi-lightweight feasibility.
   - **CO2 proxy ablation:** evaluate on identical joined holdout rows with
     complete observed `public_power` fossil carriers:
     (a) explicit carrier-accounting check showing the impact of including
     `lignite` in the observed carrier sum,
     (b) unchanged current forecast-residual baseline (`80% gas / 20% hard_coal`),
     (c) candidate using the merit-order / residual-tier fossil mix (fit/calibrated
     on train only, no future `cbpf` leakage). Report proxy-CO2 MAE/RMSE/bias
     against the observed `public_power` carrier-mix proxy (with `lignite`
     included) and clearly label this as **carrier-mix proxy consistency**, NOT
     measured grid carbon intensity.
3. Write fail-first tests in `scripts/test_offline_price_co2_ablation.py` covering
   chronological split non-overlap, no-future-leakage in spread/ramp features,
   lignite inclusion vs baseline omission, deterministic reproducibility and
   read-only DB hash preservation.
4. Write `research/2026-11-13-offline-price-co2-ablation.md` documenting exact
   DB hash, row counts, split cutoffs, feature definitions, baseline vs candidate
   metrics (honestly reporting if any candidate is worse or flat!), Pi runtime
   footprint, limitations and a clear **recommend integrate / iterate / reject**
   proposal per candidate. Include a concise German Owner summary in this handoff.
5. Register `BKL-043` using marker `BKL-043 -> BKL-044` in the same edit, and
   `CHG-073`; update `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/
   `graph.json` and `workshop/WORKLOG.md`. Leave `BKL-043` open/in-progress for
   independent review; close only after independent PASS. Do not modify any
   product code in `src/backend/app` or `BEHAVIOUR.md`.

Done criterion: reproducible offline ablation script + fail-first tests PASS,
actual read-only metrics on identical strictly later holdout rows for both price
and CO2-proxy candidates vs unchanged baselines, explicit latest-revised/proxy
disclaimers, independent strong review PASS, 5 tooling tests PASS, graph
0 uncovered BEH / only CHG-004 orphan, DB SHA256 unchanged.

**Artifact impact:** new offline ablation script/tests and research record;
BKL-043/CHG-073/STATE/generated registers, handoff/review/WORKLOG. No BEH,
runtime product code, active model, provider ingestion, scheduler, API/UI,
deployment or observable-production-behaviour change.

Abort condition: <=3 targeted attempts per data/script/test issue, then STOP
with exact evidence. No product code edits, Pi contact, provider calls, DB
writes/copies, model activation, commit/push or deployment.

## Estimate
- Duration: M (offline script, tests, real DB run, independent review).
- Token cost: ~EUR 4-7 including independent strong review.
- Server cost: EUR 0 (local read-only DB only).
- Uncertainty: whether the added price features actually beat the linear
  merit-order baseline on out-of-sample holdout rows (an honest negative or
  mixed result is a valid finding).
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Researcher/Registrar first; independent Reviewer second; same
  Author/Registrar closes only after PASS. Reviewer != Author throughout.
- Author may write only `scripts/offline_price_co2_ablation.py`,
  `scripts/test_offline_price_co2_ablation.py`,
  `research/2026-11-13-offline-price-co2-ablation.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-13-bkl043-review.md`.
- No edits to `src/backend/`, frontend, BKL-040/041/042 artifacts, BEHAVIOUR,
  requirements, architecture, deployment or supplied HTML.

## Closing
- Report exact holdout metrics (baseline vs candidate for price and CO2 proxy),
  Pi runtime footprint, honest recommendation, review outcome, actual vs estimate
  and commit draft `Evaluate price features and CO2 mix offline`.

## Owner-Zusammenfassung (DE, 2026-11-13, BKL-043 / CHG-073)
- **Datenbasis & Ehrlichkeit:** Strikt schreibgeschützte Offline-Ablation (`mode=ro`, `PRAGMA query_only=ON`, DB-SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` vor- und nachher unverändert). Explizit **LATEST-REVISED** (kein operativer Point-in-Time-Skill-Nachweis) und für CO2 **Carrier-Mix-Proxy-Konsistenz** gegen `public_power` + IPCC-Faktoren (kein Ersatz für `BKL-002` / keine gemessene Netz-CO2-Intensität).
- **Preis-Kandidat (`price_structure_v1` vs. `fit_merit_order`, 10.252 Train / 4.395 Holdout):**
  - Gesamt-MAE sinkt um **-13,8 %** (`2,384 -> 2,055 ct/kWh`), Abendspitze (17–20 Uhr) um **-15,7 %** (`2,619 -> 2,208 ct/kWh`).
  - Extrem-Regimes verschlechtern sich out-of-sample durch unregularisierte quadratische Terme: negative Preise (`N=50`: MAE `3,114 -> 4,847 ct/kWh`), Hochpreise (`N=420`: MAE `4,317 -> 4,666 ct/kWh`).
  - Rechenzeit pro 672-Punkte-Run: `29,744 ms` Median (Baseline `14,251 ms`) – problemlos Pi-tauglich.
  - **Empfehlung:** **ITERATE** (kausale 24h-Spread-/Ramp- und Nord-Süd-Wind-Features behalten, quadratische Extrapolation entfernen/regularisieren).
- **CO2-Proxy-Kandidat (27.082 Train / 11.607 Holdout):**
  - **Braunkohle-Accounting:** Das Fehlen von `lignite` (Ø 8.040 MW) in `co2.py` verursacht im Holdout einen systematischen Unterschätzungs-Bias von **`-131,44 g/kWh`** (`138,74` vs. `270,18 g/kWh`).
  - **Residual-Mix:** Ein naiver 1:1-Ersatz von `80/20` (`556 g/kWh`) durch den echten deutschen Fossil-Mix (`745,42 g/kWh` bzw. `763,9..710,6 g/kWh` pro Tier) **verschlechtert** den MAE massiv (`57,16 -> 133,05 g/kWh`, Bias `+114,95 g/kWh`), weil die Residuallast im Schnitt nur zu ~68,8 % durch heimische Fossile gedeckt wird (Rest: Netto-Importe, Pumpspeicher, Abfall/Sonstige). Kalibriert man hingegen pro Residual-Tier die effektive Intensität inkl. Deckungsgrad (`residual_tier_covered_candidate`), sinkt der MAE um **-38,2 %** (`57,16 -> 35,34 g/kWh`, Bias `-5,83 g/kWh`).
  - **Empfehlung:** **INTEGRATE** (Braunkohle-Accounting + Residual-Tier-Mix *mit* Deckungsgrad); naiven unskalierten Mix **REJECT**.
- **Status:** `BKL-043` bleibt `in-progress` bis zum Independent Strong Review. Keine Produktdateien, `BEHAVIOUR.md`, CHG-072-Artefakte oder untracked HTMLs verändert.

## Final Closure (2026-11-14, BKL-043 / CHG-073)
- Independent Strong Review (`reviews/2026-11-13-bkl043-review.md`) gelesen: **PASS** mit 0 actionable findings (DB-SHA256, Split, Metriken, Zero-Leakage-Audit, Scope-Integrität unabhängig bestätigt).
- `BKL-043` unter `CHG-073` geschlossen und aus `BACKLOG.md` entfernt; Marker `BKL-044` unverändert, offene Rows exakt 6 (`BKL-002/040/042` blocked + `BKL-003/005/023` open).
- Actual vs. Estimate: Dauer M (= Estimate M), Serverkosten EUR 0 (= Estimate EUR 0), Token/EUR nicht metered.
- Commit-Entwurf: `Evaluate price features and CO2 mix offline`.
