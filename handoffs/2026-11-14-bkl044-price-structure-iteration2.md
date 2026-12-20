# Handoff: BKL-044 offline price structure features iteration 2

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner selected **Option 2** on
  2026-11-14 after CLOSED `BKL-043 / CHG-073`: refine the offline price
  structure features (addressing the `negative_price` and `high_price`
  overfitting caused by unregularized quadratic terms in `price_structure_v1`)
  and re-evaluate offline before considering any product integration.
- Current repo state: `HEAD = 57c7697` (pushed, CI green), plus uncommitted
  `CHG-072` and `CHG-073`. Preserve `CHG-072` and `CHG-073` artifacts, both
  excluded HTML files and Pi (`72a0d17`) untouched.
- Next-free IDs: `BKL-044 / BEH-025`, next CHG: `CHG-074`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Honesty & anti-snooping boundary:** Because the `4,395` holdout rows were
  already inspected in `BKL-043`, candidates MUST NOT be tuned on the holdout.
  Predeclare a small, fixed set of candidate variants, select solely via a
  strictly chronological inner train/validation split inside the `10,252`
  training window (e.g., earliest 70% inner-fit / latest 30% inner-validation),
  refit the selected candidate on the full `10,252` training rows, and evaluate
  once on the identical `4,395` holdout rows against the unchanged baseline.
  Keep the explicit **LATEST-REVISED offline historical ablation** disclaimer.

## Task
1. Extend or add a dedicated reproducible offline script
   `scripts/offline_price_iteration2.py` and focused tests
   `scripts/test_offline_price_iteration2.py` (reusing read-only helpers from
   `scripts/offline_price_co2_ablation.py` without altering `BKL-043` metrics or
   `research/2026-11-13-offline-price-co2-ablation.md`).
2. Predeclare at most three clean price candidates using ONLY the existing
   causal `[t-24h, t]` spread/ramp and 6-region north-south wind features
   (zero future target leakage):
   - `structure_linear_v2`: causal spread, 1h/3h ramps, north-south wind ratio
     + merit-order base, **without** `surplus_sq` / `scarcity_sq`;
   - `structure_ridge_v2`: same linear structure features with Ridge L2
     regularization (alpha grid selected strictly on inner validation);
   - optionally `structure_capped_hinge_v2`: piecewise/capped surplus & scarcity
     hinge without quadratic explosion (also fit/validated strictly inside the
     `10,252` training window).
3. Enforce a **strictly chronological inner split** inside `10,252` training
   rows for candidate/alpha selection, log inner-validation MAE/RMSE/regimes,
   then refit the chosen winner (and baseline) on all `10,252` training rows and
   evaluate on the exact same `4,395` holdout rows (`overall`,
   `negative_price < 0`, `high_price >= 14.447`, `evening_peak 17-20h Berlin`).
   Also measure local median/mean CPU runtime per 672-point inference.
4. Add fail-first tests in `scripts/test_offline_price_iteration2.py` covering:
   - inner train/validation chronological separation (zero holdout access during
     selection),
   - zero future leakage in features,
   - absence of unbounded quadratic extrapolation in `structure_linear_v2`,
   - deterministic reproducibility and read-only DB SHA256 preservation.
5. Write `research/2026-11-14-offline-price-iteration2.md` with exact inner-val
   selection evidence, final holdout comparison vs unchanged baseline (and vs
   `BKL-043` `price_structure_v1` for reference), Pi runtime footprint and a
   clear **recommend integrate / iterate further / reject** proposal. Include a
   concise German Owner summary in this handoff.
6. Register `BKL-044` using marker `BKL-044 -> BKL-045` in the same edit and
   `CHG-074`; update `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/
   `graph.json` and `workshop/WORKLOG.md`. Leave `BKL-044` `in-progress` for
   independent review; close only after independent PASS. Do not modify
   `src/backend/app` or `BEHAVIOUR.md`.

Done criterion: predeclared inner-validation selection + single untouched
holdout evaluation on identical `4,395` rows, fail-first tests PASS, DB SHA256
unchanged, honest recommendation (only recommend integration if both overall
AND extreme regimes are acceptable/improved without regression, otherwise honest
iterate/reject), independent strong review PASS, 5 tooling tests PASS, graph
0 uncovered BEH / only `CHG-004` orphan.

**Artifact impact:** new offline price iteration-2 script/tests and research
record; `BKL-044`/`CHG-074`/`STATE.md`/generated registers, handoff/review/
WORKLOG. No `BEH`, runtime product code, active model, provider ingestion,
scheduler, API/UI, deployment or observable-production-behaviour change.

Abort condition: <=3 targeted attempts per script/test/data issue, then STOP
with exact evidence. No product code edits, Pi contact, provider calls, DB
writes/copies, model activation, commit/push or deployment.

## Estimate
- Duration: S/M (focused offline script, tests, DB run, independent review).
- Token cost: ~EUR 3-5 including independent strong review.
- Server cost: EUR 0 (local read-only DB only).
- Uncertainty: whether linear/regularized structure features preserve the
  overall/evening gains while fixing `negative_price` and `high_price`.
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Researcher/Registrar first; independent Reviewer second; same
  Author/Registrar closes only after PASS. Reviewer != Author throughout.
- Author may write only `scripts/offline_price_iteration2.py`,
  `scripts/test_offline_price_iteration2.py`,
  `research/2026-11-14-offline-price-iteration2.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-14-bkl044-review.md`.
- No edits to `src/backend/`, frontend, `BKL-040`/`041`/`042`/`043` artifacts,
  `BEHAVIOUR.md`, requirements, architecture, deployment or supplied HTML.

## Closing
- Report inner-validation selection, exact holdout metrics vs baseline (overall
  and all three regimes), Pi runtime, honest recommendation, review outcome,
  actual vs estimate and commit draft `Evaluate price structure iteration 2 offline`.

## German Owner Summary (Author/Researcher, 2026-11-14, vor Independent Review)
- **Datensatz & Anti-Snooping:** Unveraenderte `src/backend/var/history-2024-2026.db` (`mode=ro`, `PRAGMA query_only=ON`, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` vorher/nachher identisch). Aus den `10.252` Trainingszeilen wurde strikt chronologisch ein innerer Split (`7.176` Inner-Train / `3.076` Inner-Val) gebildet; der `4.395`-Holdout blieb bei der Kandidaten- und Alpha-Auswahl komplett unberuehrt (**LATEST-REVISED** offline Ablation, kein Point-in-Time-Skill-Nachweis).
- **Inner-Validation-Auswahl:** Kein einziger der 16 vordefinierten `(Variante, Alpha)`-Kandidaten schlug auf `inner_val` die Baseline im Regime `negative_price` (`1.155607 ct/kWh`, `n=217`). Gemaess vordefiniertem Fallback (niedrigster `inner_val` Overall-MAE) gewann **`structure_capped_hinge_v2` (`alpha=1000.0`)** mit `1.888414` vs. Baseline `2.360682 ct/kWh`.
- **Holdout-Ergebnis (`4.395` Zeilen, Refit auf allen `10.252` Train-Zeilen):**
  - `overall` (`n=4.395`): Baseline `2.384084` -> Gewinner **`1.890719 ct/kWh`** (-20,7 %, auch besser als `v1` `2.055063`).
  - `evening_peak` (`n=736`): Baseline `2.618674` -> Gewinner **`2.119111 ct/kWh`** (-19,1 %, besser als `v1` `2.207748`).
  - `negative_price` (`n=50`): Baseline **`3.113627`** -> Gewinner `3.867651 ct/kWh` (zwar `-0,98 ct/kWh` besser als `v1` `4.846731`, aber weiterhin `+0,754 ct/kWh` schlechter als Baseline).
  - `high_price` (`n=420`): Baseline **`4.317078`** -> Gewinner `4.543732 ct/kWh` (besser als `v1` `4.666375`, aber weiterhin `+0,227 ct/kWh` schlechter als Baseline).
  - Laufzeit (50 x 672 Punkte, lokale CPU): `33,790 ms` Median (`34,614 ms` Mean) vs. Baseline `15,850 ms`.
- **Ehrliche Empfehlung:** **ITERATE / NICHT INTEGRIEREN.** Obwohl Overall- und Abend-Peak-MAE um ~20 % sinken und die quadratische Explosion von `v1` entschaerft ist, verschlechtern sich beide Extrem-Regimes gegenueber der produktiven Baseline noch immer. Produktcode (`src/backend/app`) bleibt unveraendert.

## Final Closure (Author/Registrar, 2026-11-14)
- **Independent Strong Review:** `reviews/2026-11-14-bkl044-review.md` vollstaendig gelesen: **PASS** mit 0 actionable findings.
- **Abschluss:** `BKL-044` unter `CHG-074` geschlossen und aus `BACKLOG.md` entfernt (Marker `BKL-045` unveraendert); offene Rows wieder exakt 6 (`BKL-002/040/042` blocked + `BKL-003/005/023` open).
- **Actual vs. Estimate:** Dauer S/M (wie geschaetzt), Serverkosten EUR 0 (wie geschaetzt), Token/EUR nicht metered.
- **Commit-Entwurf:** `Evaluate price structure iteration 2 offline`
