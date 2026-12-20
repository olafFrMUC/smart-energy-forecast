# Handoff: BKL-049 offline 168h evaluation of A1+A2 with horizon-decaying anchor

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Step 2 (`A1+A2` with
  horizon-decaying anchor `anchor_weight(h)`)** on 2026-11-14 after `2df42f2`
  (`CHG-078`, CI `43639930891` SUCCESS) and set an explicit **Owner acceptance
  metric directive**: do not discard an optimized approach because of isolated
  sub-regime regressions; **overall deviation is decisive** (integral of
  absolute error `sum(|e| * 0.25h)` / overall MAE and integral of squared error
  `sum(e^2 * 0.25h)` / overall RMSE).
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/BENUTZERHANDBUCH.md`,
  `BEHAVIOUR.md`, `BKL-040..048` artifacts or the two excluded untracked HTML
  files.
- Next-free IDs: `BKL-049 / BEH-026`, next CHG: `CHG-079`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Honesty & anti-snooping boundary:** Keep the explicit **LATEST-REVISED
  offline historical ablation** disclaimer. All decay schedules and initial
  weights MUST be predeclared and selected **strictly on 168h single-origin
  horizons inside the `10,252` training window (`inner_train` / `inner_val`)**
  — zero holdout access during selection.

## Task
1. Create reproducible script `scripts/offline_price_horizon_decay.py` and
   focused tests `scripts/test_offline_price_horizon_decay.py` (reusing
   read-only helpers from `offline_price_168h_horizon.py`,
   `offline_price_regime_anchor.py`, `offline_price_co2_ablation.py` without
   modifying them).
2. Predeclare a focused grid of horizon-decaying `A1+A2` candidates using the
   `BKL-047` base configuration (`Q=(0.15, 0.85)`, `alpha_normal=1000.0`,
   `alpha_extreme=500.0`, `window_days=7`), where the causal 7d anchor weight
   decays as a function of lead time `h = (t - origin_ts) / 3600` (clamped
   strictly to prices in `[origin_ts - 7d, origin_ts]`):
   - e.g., linear decay `w(h) = w0 * max(0.0, 1.0 - h / H_decay)` with
     `w0 in {0.5, 0.75, 1.0}` and `H_decay in {24.0, 48.0, 72.0, 96.0}` (plus
     `w(h) = 0.0` pure `A1` and constant `w0 = 0.75` as controls alongside
     `unchanged_baseline`).
3. **Owner-directed selection rule on `inner_val` (`168h` single-origin runs
   inside the `10,252` training rows):**
   - Select the candidate with the **lowest `inner_val` overall MAE** among
     candidates whose `inner_val` **overall RMSE is also <= `unchanged_baseline`
     overall RMSE** (directly honoring both the `|e|` integral and `e^2`
     integral criteria without a sub-regime veto).
4. Refit the selected winner on all `10,252` training rows and evaluate once on
   the identical `39` daily `00:00Z` 168h holdout origins (`26,208` pairs):
   - Report **overall MAE, overall RMSE, integrated absolute error (`ct/kWh * h`),
     integrated squared error (`(ct/kWh)^2 * h`), overall bias**,
   - Report `0-24h`, `24-72h`, `72-168h` buckets and `negative_price < 0`,
     `high_price >= 14.447`, `evening_peak` regimes transparently,
   - Report `unchanged_baseline`, `A1` (0-anchor control), constant `A1+A2`
     control and the selected `A1+A2 (horizon decay)` winner, plus 672-point
     CPU median/mean runtime.
5. Add fail-first tests in `scripts/test_offline_price_horizon_decay.py`
   covering:
   - strict `<= origin_ts` causality (mutating prices `> origin_ts` leaves all
     672 predictions bit-identical),
   - exact horizon-decay schedule behavior (`w(0) == w0`, `w(h >= H_decay) == 0`
     matching pure `A1` bit-for-bit after decay),
   - anti-snooping inner-val selection (only `train` origins passed),
   - exact integral consistency (`MAE * N * 0.25h == sum(|e| * 0.25h)`),
   - determinism and read-only DB SHA256 preservation.
6. Write `research/2026-11-14-offline-price-horizon-decay.md` and a concise
   German Owner summary in this handoff with a clear **GO for guarded product
   integration / KEEP BASELINE** recommendation.
7. Register `BKL-049` (marker `BKL-049 -> BKL-050`) and `CHG-079`, update
   `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json` and
   `workshop/WORKLOG.md`. Leave `BKL-049` `in-progress` for independent review;
   close only after independent PASS.

Done criterion: reproducible 168h inner-val selection + single untouched holdout
run on `26,208` pairs, fail-first causality/decay/integral tests PASS, DB
SHA256 unchanged, honest recommendation under the Owner's overall-integral
criterion, independent strong review PASS, 5 tooling tests PASS, graph
0 uncovered BEH / only `CHG-004` orphan.

**Artifact impact:** new offline script/tests and research record; `BKL-049`/
`CHG-079`/`STATE.md`/generated registers, handoff/review/WORKLOG. No `BEH`,
runtime product code, help/API/handbook, active model, provider ingestion,
scheduler, deployment or observable-production-behaviour change.

Abort condition: <=3 targeted attempts per script/test/data issue, then STOP
with exact evidence. No product code edits, Pi contact, provider calls, DB
writes/copies, commit/push or deployment.

## Estimate
- Duration: S/M (focused offline script, tests, DB run, independent review).
- Token cost: ~EUR 3-5 including independent strong review.
- Server cost: EUR 0 (local read-only DB only).
- Uncertainty: which decay horizon (`24h`/`48h`/`72h`/`96h` vs pure `A1`)
  minimizes overall 168h MAE and RMSE on `inner_val` and holdout.
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second; same Author/Registrar
  closes only after PASS. Reviewer != Author throughout.
- Author may write only `scripts/offline_price_horizon_decay.py`,
  `scripts/test_offline_price_horizon_decay.py`,
  `research/2026-11-14-offline-price-horizon-decay.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-14-bkl049-review.md`.
- No edits to `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..048` artifacts or supplied HTML.

## Closing
- Report inner-val winner, exact 168h holdout overall MAE/RMSE and error
  integrals (`|e|*dt`, `e^2*dt`), buckets/regimes, Pi runtime, recommendation,
  review outcome, actual vs estimate and commit draft
  `Evaluate A1+A2 horizon-decay price model offline`.

## Kurze Owner-Zusammenfassung (2026-11-14)
- **Disclaimer:** Ausschliesslich **LATEST-REVISED** Offline-Historienablation auf `src/backend/var/history-2024-2026.db` (`mode=ro`, `PRAGMA query_only=ON`, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` unveraendert) — kein Point-in-Time-Skill-Nachweis.
- **Inner-Val-Auswahl (`17` 168h-Origins / `11.424` Paare im `3.076`-Zeilen-`inner_val`, 0 Holdout-Zugriff):** Gewinner nach Owner-Regel (niedrigster Overall-MAE bei Overall-RMSE <= Baseline) ist **`A1_zero_anchor` (`w0=0.0`)** mit Overall-MAE **`1.892519`** und Overall-RMSE **`3.054912`** (vs. Baseline `2.507120` / `3.503550`). Alle 12 Abkling-Kandidaten (`1.892570` bis `1.902367`) sowie konstantes `w=0.75` (`1.938260`) verschlechtern Overall-MAE und Overall-RMSE monoton mit groesserem `w0` oder `H_decay`.
- **168h-Holdout (`39` Origins, `26.208` Paare, einmalig nach Refit auf `10.252` Train-Zeilen):**
  - `unchanged_baseline`: MAE `2.354563`, RMSE `3.270350`, `sum(|e|*0.25h)` `15427.094`, `sum(e^2*0.25h)` `70074.869`, `16.019 ms` Median.
  - **`A1_zero_anchor` (`w=0.0`, Gewinner):** MAE **`1.863112` (`-20.9%`)**, RMSE **`2.906360` (`-11.1%`)**, `sum(|e|*0.25h)` **`12207.108` (`-20.9%`)**, `sum(e^2*0.25h)` **`55344.280` (`-21.0%`)**, Neg `2.426448` (`-19.5%`), High `4.621315` (`+3.0%`), Eve `2.289576` (`-13.7%`), `33.028 ms` Median / `33.699 ms` Mean.
  - `A1_A2_constant_0.75`: MAE `2.024256` (`-14.0%`), RMSE `3.001839` (`-8.2%`), `sum(|e|*0.25h)` `13262.928`, `sum(e^2*0.25h)` `59040.319`, `69.996 ms` Median.
- **Empfehlung nach Owner-Gesamtmetrik:** **GO fuer guarded Produktintegration von `A1_zero_anchor` (`w=0.0`, reines `A1`-3-Regime-Strukturmodell ohne 7d-Anker)** in einem separaten Owner-freigegebenen Task — kein 7d-Anker (weder konstant noch linear abklingend) fuer 168h noetig.
- **Tests:** 5/5 fail-first Tests in `scripts/test_offline_price_horizon_decay.py` PASS.

## Final Closure (2026-11-14)
- **Independent Strong Review (`reviews/2026-11-14-bkl049-review.md`):** **PASS** (0 actionable findings).
- **Status:** `BKL-049` unter `CHG-079` geschlossen und aus `BACKLOG.md` entfernt (Marker `BKL-050` unveraendert; offene Rows exakt 6: `BKL-002/040/042` blocked + `BKL-003/005/023` open). Keine neue Folge-ID oder `BEH`.
- **Actual vs. Estimate:** Dauer S/M (= Estimate S/M), Server EUR 0 (= Estimate EUR 0), Token nicht metered.
- **Commit-Entwurf:** `Evaluate A1+A2 horizon-decay price model offline`
