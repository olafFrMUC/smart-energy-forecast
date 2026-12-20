# Handoff: BKL-046 offline price structure features iteration 3

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Price Iteration 3
  offline** as step 3 of the 2026-11-14 work sequence (after `CHG-072..074`
  release and `BKL-045 / CHG-075` CO2 implementation).
- Preserve all uncommitted `BKL-045 / CHG-075` product/register artifacts, both
  excluded HTML files and Pi (`72a0d17`) untouched. Do NOT edit `src/backend/`,
  `BEHAVIOUR.md`, `BKL-043` or `BKL-044` files.
- Next-free IDs: `BKL-046 / BEH-026`, next CHG: `CHG-076`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Honesty & anti-snooping boundary:** Keep the explicit **LATEST-REVISED
  offline historical ablation** disclaimer. All candidate variants, regime
  gates and clipping thresholds MUST be predeclared and selected strictly on
  the inner `7,176 / 3,076` split inside the `10,252` training rows — zero
  holdout access during selection.

## Task
1. Create reproducible script `scripts/offline_price_iteration3.py` and focused
   tests `scripts/test_offline_price_iteration3.py` (reusing read-only helpers
   from `offline_price_co2_ablation.py` / `offline_price_iteration2.py` without
   modifying them).
2. Predeclare a small, focused set of regime-gated / bounded-delta candidates
   that preserve the `BKL-044` overall/evening gains without degrading
   `negative_price` or `high_price`:
   - `regime_gated_structure_v3`: applies the regularized linear/capped-hinge
     structure adjustment only inside a training-quantile normal regime (e.g.,
     baseline prediction / residual between training lower & upper cutoffs) and
     falls back cleanly to the unchanged `fit_merit_order` baseline in the
     extreme tails;
   - `bounded_delta_structure_v3`: applies a training-selected symmetric cap
     `[-delta_max, +delta_max]` (and optional zero-weight in extreme tails) on
     the structure correction `candidate - baseline`;
   - `unchanged_baseline`: control.
   Selection rule on `inner_val` (`3,076` rows): prefer the candidate with
   lowest `inner_val` overall MAE among those that do **not** worsen
   `inner_val` `negative_price` or `high_price` MAE vs baseline (with explicit
   predeclared fallback if none qualifies).
3. Refit the selected winner on all `10,252` training rows and evaluate once on
   the identical `4,395` holdout rows (`overall`, `negative_price < 0`,
   `high_price >= 14.447`, `evening_peak 17-20h Berlin`), plus local CPU
   wall-clock runtime per 672-point inference.
4. Add fail-first tests in `scripts/test_offline_price_iteration3.py` covering
   anti-snooping inner-val selection, extreme-tail baseline fallback invariance,
   no-future-leakage, determinism and DB SHA256 preservation.
5. Write `research/2026-11-14-offline-price-iteration3.md` and a concise German
   Owner summary in this handoff with an honest **integrate / keep baseline**
   recommendation.
6. Register `BKL-046` (marker `BKL-046 -> BKL-047`) and `CHG-076`, update
   `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json` and
   `workshop/WORKLOG.md`. Leave `BKL-046` `in-progress` for independent review;
   close only after independent PASS.

Done criterion: reproducible inner-val selection + single untouched holdout run
on `4,395` rows, fail-first tests PASS, DB SHA256 unchanged, honest
recommendation, independent strong review PASS, 5 tooling tests PASS, graph
0 uncovered BEH / only `CHG-004` orphan.

**Artifact impact:** new offline price iteration-3 script/tests and research
record; `BKL-046`/`CHG-076`/`STATE.md`/generated registers, handoff/review/
WORKLOG. No `BEH`, runtime product code, active model, provider ingestion,
scheduler, API/UI, deployment or observable-production-behaviour change.

Abort condition: <=3 targeted attempts per script/test/data issue, then STOP
with exact evidence. No product code edits, Pi contact, provider calls, DB
writes/copies, commit/push or deployment.

## Estimate
- Duration: S/M (focused offline script, tests, DB run, independent review).
- Token cost: ~EUR 3-5 including independent strong review.
- Server cost: EUR 0 (local read-only DB only).
- Uncertainty: whether regime-gating/delta-capping preserves the ~20% overall
  improvement while matching or beating baseline in both extreme regimes.
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second; same Author/Registrar
  closes only after PASS. Reviewer != Author throughout.
- Author may write only `scripts/offline_price_iteration3.py`,
  `scripts/test_offline_price_iteration3.py`,
  `research/2026-11-14-offline-price-iteration3.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-14-bkl046-review.md`.
- No edits to `src/backend/`, frontend, `BKL-040..045` artifacts, `BEHAVIOUR.md`,
  requirements, architecture, deployment or supplied HTML.

## Closing
- Report inner-val selection, exact holdout metrics vs baseline (overall and
  all three regimes), Pi runtime, honest recommendation, review outcome, actual
  vs estimate and commit draft `Evaluate price structure iteration 3 offline`.

## German Owner Summary (Author/Researcher/Registrar, 2026-11-14)
- **Status & Disziplin:** **LATEST-REVISED offline historical ablation** auf unveraenderter read-only SQLite-DB (`src/backend/var/history-2024-2026.db`, `mode=ro` + `PRAGMA query_only=ON`, SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` vor/nach Lauf identisch). Strikter chronologischer Inner-Split (`7.176 / 3.076` innerhalb der `10.252` Trainingszeilen), null Holdout-Zugriff bei der Auswahl; 5/5 Fail-First-Unit-Tests in `scripts/test_offline_price_iteration3.py` PASS.
- **Inner-Validation-Auswahl (`N = 3.076`):** Kein einziger `regime_gated_structure_v3`- oder `bounded_delta_structure_v3`-Kandidat (`0/12`) konnte gleichzeitig beide Extrem-Regimes gegenueber der `inner_val`-Baseline (`negative_price` `1.155607`, `high_price` `4.958560 ct/kWh`) nicht verschlechtern (`qualified_non_baseline_count = 0`). Tail-Gating `(0.15, 0.85)` senkte zwar `negative_price` auf `1.164740`, verfehlte aber `high_price` knapp (`4.990857`); ungedrosseltes `bounded_delta_structure_v3` (`delta_max=3.0`) schlug `high_price` (`4.727146`) und `overall` (`1.885567`), verschlechterte aber `negative_price` (`1.978304`). Nach vorab festgelegter Regel gewann daher die Kontroll-Baseline **`unchanged_baseline`**.
- **Holdout-Auswertung (`N = 4.395`, einmalig):** Da `unchanged_baseline` ausgewaehlt wurde, sind alle Holdout-Metriken exakt identisch zur unveraenderten Baseline: `Overall` MAE `2.384084 ct/kWh` (RMSE `3.243088`, Bias `-0.689809`), `Negative price (< 0, n=50)` MAE `3.113627`, `High price (>= 14.447, n=420)` MAE `4.317078`, `Evening peak (17-20h Berlin, n=736)` MAE `2.618674`.
- **Lokale CPU-Laufzeit (672 Punkte, 50 Runs):** Baseline Median `34.223 ms` (Mittel `42.171 ms`), Gewinner (`unchanged_baseline`) Median `35.527 ms` (Mittel `40.194 ms`).
- **Ehrliche Empfehlung:** **Keep baseline** (`src/backend/app/load_price.py` und `merit_order.py` unveraendert lassen).

## Final Closure (Author/Registrar, 2026-11-14)
- **Independent Strong Review (`reviews/2026-11-14-bkl046-review.md`):** **PASS** mit 0 actionable findings (DB-SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`, Splits, Inner-Val-Auswahl, Holdout-Metriken, Anti-Snooping, Tail-Fallback und 5/5 Tests unabhaengig reproduziert).
- **Abschluss:** `BKL-046` unter `CHG-076` geschlossen und aus `BACKLOG.md` entfernt (Marker `BKL-047` unveraendert, offene Rows exakt 6: `BKL-002/040/042` blocked + `BKL-003/005/023` open). Keine neue Folge-ID/BEH, kein Produktcode-Edit, kein Commit/Push/Deploy; Review-Datei unveraendert.
- **Actual vs. Estimate:** Dauer S/M (= Estimate S/M), Server EUR 0 (= Estimate EUR 0), Token/EUR nicht metered.
- **Commit-Entwurf:** `Evaluate price structure iteration 3 offline`.
