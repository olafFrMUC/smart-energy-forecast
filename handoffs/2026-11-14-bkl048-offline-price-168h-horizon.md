# Handoff: BKL-048 offline 168h single-origin horizon check for A1+A2

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved the **168h single-origin
  horizon check for A1+A2** on 2026-11-14 after CLOSED `BKL-047 / CHG-077`
  (`0bbea11`, CI `43637937788` SUCCESS).
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/BENUTZERHANDBUCH.md`,
  `BEHAVIOUR.md`, `BKL-040..047` artifacts or the two excluded untracked HTML
  files.
- Next-free IDs: `BKL-048 / BEH-026`, next CHG: `CHG-078`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Honesty & anti-snooping boundary:** Keep the explicit **LATEST-REVISED
  offline historical ablation** disclaimer. Do NOT tune hyperparameters on the
  `4,395` holdout rows; either evaluate the predeclared `BKL-047` `A1+A2`
  configuration (`Q=(0.15, 0.85)`, `alpha_normal=1000.0`, `alpha_extreme=500.0`,
  `window_days=7`, `anchor_weight=0.75`) or select `anchor_weight` strictly on
  the inner `7,176 / 3,076` training split over 168h horizons before the single
  holdout evaluation.

## Task
1. Create reproducible script `scripts/offline_price_168h_horizon.py` and
   focused tests `scripts/test_offline_price_168h_horizon.py` (reusing
   read-only helpers from `offline_price_regime_anchor.py` /
   `offline_price_co2_ablation.py` without modifying them).
2. Implement **168h single-origin evaluation**:
   - Construct sequential 168h (672-interval) forecast horizons starting at
     each origin `origin_ts` (e.g., daily 00:00Z origins across the `4,395`
     holdout rows where full 168h targets exist, or non-overlapping / daily
     rolling origins with exact counts reported).
   - For EVERY interval `t` in `[origin_ts + 15m, origin_ts + 168h]`, compute
     the A2 rolling 7-day anchor **strictly from prices in
     `[origin_ts - 7d, origin_ts]`** (NEVER reading any realized price after
     `origin_ts`, even for horizons `> 24h`).
   - Compare `A1+A2` (`three_regime_anchored_v1`) against `unchanged_baseline`
     (`fit_merit_order`) fitted on the `10,252` training rows on identical
     origin-interval pairs:
     - overall (`MAE`, `RMSE`, `bias`),
     - by horizon bucket: `0-24h`, `24-72h`, `72-168h`,
     - by regime: `negative_price < 0`, `high_price >= 14.447`, `evening_peak`,
     - local CPU wall-clock runtime per 672-point single-origin run.
3. Add fail-first tests in `scripts/test_offline_price_168h_horizon.py`
   proving:
   - **strict origin-anchor causality:** mutating any realized price at
     `> origin_ts` leaves ALL 672 predicted values for that `origin_ts`
     bit-identical;
   - exact horizon-bucket partitioning (`0-24h` + `24-72h` + `72-168h` sums to
     total pairs);
   - identical joined pairs for baseline and `A1+A2`;
   - determinism and read-only DB SHA256 preservation.
4. Write `research/2026-11-14-offline-price-168h-horizon.md` and a concise
   German Owner summary in this handoff with an honest **GO for guarded
   product integration / ITERATE / KEEP BASELINE** recommendation.
5. Register `BKL-048` (marker `BKL-048 -> BKL-049`) and `CHG-078`, update
   `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json` and
   `workshop/WORKLOG.md`. Leave `BKL-048` `in-progress` for independent review;
   close only after independent PASS.

Done criterion: reproducible 168h single-origin holdout evaluation with anchor
clamped strictly to `<= origin_ts`, fail-first causality/horizon tests PASS, DB
SHA256 unchanged, honest recommendation, independent strong review PASS, 5
tooling tests PASS, graph 0 uncovered BEH / only `CHG-004` orphan.

**Artifact impact:** new offline script/tests and research record; `BKL-048`/
`CHG-078`/`STATE.md`/generated registers, handoff/review/WORKLOG. No `BEH`,
runtime product code, help/API/handbook, active model, provider ingestion,
scheduler, deployment or observable-production-behaviour change.

Abort condition: <=3 targeted attempts per script/test/data issue, then STOP
with exact evidence. No product code edits, Pi contact, provider calls, DB
writes/copies, commit/push or deployment.

## Estimate
- Duration: S/M (focused offline script, causality tests, DB run, review).
- Token cost: ~EUR 3-5 including independent strong review.
- Server cost: EUR 0 (local read-only DB only).
- Uncertainty: whether the 7d anchor remains effective at 72-168h horizons
  when clamped strictly to `<= origin_ts`.
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second; same Author/Registrar
  closes only after PASS. Reviewer != Author throughout.
- Author may write only `scripts/offline_price_168h_horizon.py`,
  `scripts/test_offline_price_168h_horizon.py`,
  `research/2026-11-14-offline-price-168h-horizon.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-14-bkl048-review.md`.
- No edits to `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..047` artifacts or supplied HTML.

## Closing
- Report exact 168h holdout metrics (overall, `0-24h`/`24-72h`/`72-168h`
  buckets, `negative_price`/`high_price`/`evening_peak`), Pi runtime, honest
  integration recommendation, review outcome, actual vs estimate and commit
  draft `Evaluate A1+A2 price model over 168h horizons`.

## Owner Summary (German, Author/Researcher/Registrar)

- **Scope & Integritaet:** Reiner Offline-168h-Single-Origin-Check (`LATEST-REVISED` auf lokaler read-only `src/backend/var/history-2024-2026.db`, `mode=ro`, `PRAGMA query_only=ON`, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` vor-/nachher identisch). Kein Holdout-Tuning (prädeklarierte `BKL-047`-Parameter `Q=(0.15, 0.85)`, `alpha_normal=1000.0`, `alpha_extreme=500.0`, `window_days=7`, `anchor_weight=0.75`).
- **Strikte Origin-Anker-Kausalitaet:** Fuer jeden 168h-Forecast (`672` Intervalle `[origin_ts + 15m, origin_ts + 168h]`) verwendet der 7d-Anker ausschliesslich realisierte Preise in `[origin_ts - 7d, origin_ts]`. Bewiesen durch fail-first Test `test_strict_origin_anchor_causality_168h_bit_identical` (Mutation aller Preise `> origin_ts` laesst alle 672 Vorhersagen bit-identisch).
- **168h-Holdout-Ergebnisse (`39` taegliche `00:00Z`-Origins `2025-10-25..2025-12-02`, `26.208` Paare):**
  - **Overall (`n=26.208`):** `unchanged_baseline` MAE `2.354563` (RMSE `3.270350`, Bias `-0.527080`) | `A1` **`1.852167`** (`-21.3%`) | `A2` `2.470539` (`+4.9%`) | `A1+A2` `2.024256` (`-14.0%`, RMSE `3.001839`, Bias `+0.109661`).
  - **Regimes overall:** `negative_price` (`n=96`): Baseline `3.014707` -> `A1` `2.358387` -> `A2` `1.915950` -> `A1+A2` **`1.574643`** (`-47.8%`). `high_price >= 14.447` (`n=2.688`): Baseline **`4.485442`** -> `A1` `4.646555` -> `A2` `4.641059` -> `A1+A2` `4.663498` (`+4.0%` Regression!). `evening_peak` (`n=4.368`): Baseline `2.654116` -> `A1` **`2.181666`** (`-17.8%`) -> `A2` `3.060970` -> `A1+A2` `2.504915` (`-5.6%`).
  - **Horizont-Buckets:**
    - `0-24h` (`n=3.744`): `A1+A2` dominiert (`1.762489` vs. Baseline `2.339158` `-24.7%`; neg `1.728161` vs `3.233346`; high `4.622292` vs `5.029981`; eve `2.212593` vs `2.585352`).
    - `24-72h` (`n=7.488`): `A1+A2` (`1.921006`) schlaegt Baseline (`2.400147`) in allen 4 Metriken, aber `A1` (`1.864471`) ist overall und bei `evening_peak` (`2.173350` vs `2.387807`) bereits besser.
    - `72-168h` (`n=14.976`, 57% des Horizonts): Der auf `<= origin_ts` geklemmte 7d-Anker wird zu einem veralteten Level-Shift (`+0.221..+0.328 ct/kWh` Bias) und verschlechtert `high_price` auf `4.751345` vs. Baseline `4.317078` (`+10.1%`).
- **Laufzeit pro 672-Punkt-Single-Origin-Run (lokal, 50 Runs):** Baseline `15.643 ms` | `A1` `32.204 ms` | `A2` `35.595 ms` | `A1+A2` `66.760 ms` Median (`68.663 ms` Mean).
- **Ehrliche Empfehlung:** **KEEP BASELINE / ITERATE (KEIN GO fuer guarded Produktintegration von konstantem `A1+A2` ueber 168h).** Fuer `0-24h` ist `A1+A2` stark, aber ueber 168h verursacht der konstante `0.75`-Anker bei `72-168h` eine `+10.1%`-Hochpreis-Regression (`+4.0%` ueber 168h gesamt). Naechster sinnvoller Offline-Schritt waere ein **horizont-abklingendes `anchor_weight(h)`** (stark in `0-24h`, abklingend auf `0` bis `48-72h`).
- **Status:** `BKL-048` als `in-progress` registriert (Marker `BKL-049`), `CHG-078` angelegt; wartet auf Independent Strong Review.

## Final Closure (Author/Registrar, after Independent Strong Review PASS)

- **Review-Ergebnis:** `reviews/2026-11-14-bkl048-review.md` vollstaendig gelesen — **PASS** mit 0 actionable findings (alle 168h-Metriken, `<= origin_ts`-Kausalitaet, `5` fokussierte + `5` Tooling-Tests und RO-DB-SHA256 unabhaengig reproduziert).
- **Register-Abschluss:** `BKL-048` unter `CHG-078` geschlossen und aus `BACKLOG.md` entfernt (Marker `BKL-049` unveraendert, offene Rows exakt wieder 6: `BKL-002/040/042` blocked + `BKL-003/005/023` open).
- **Actual vs. Estimate:** Dauer `S/M` (= Estimate `S/M`), Serverkosten `EUR 0` (= Estimate `EUR 0`), Token/EUR actual nicht metered.
- **Unveraendert:** `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`, `BKL-040..047`, beide HTMLs und Review-Datei. Keine neue Folge-ID/BEH, kein Commit/Push/Deploy. Commit-Entwurf: `Evaluate A1+A2 price model over 168h horizons`.
