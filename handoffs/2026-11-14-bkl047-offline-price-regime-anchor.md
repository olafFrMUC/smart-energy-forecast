# Handoff: BKL-047 offline evaluation of 3-regime price model and 7d/14d causal anchor (A1 + A2)

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner approved **Offline-Test von Ansatz
  A1 + A2** on 2026-11-14 after `BKL-046 / CHG-076` (and after pushing `268d0e5`
  + `b987f31` with CI `43631812608` SUCCESS).
- Do NOT modify `src/backend/`, `src/frontend/`, `docs/BENUTZERHANDBUCH.md`,
  `BEHAVIOUR.md`, `BKL-043`/`044`/`046` artifacts or the two excluded untracked
  HTML files. Help/API/handbook updates belong ONLY to a later product-integration
  unit if A1/A2 proves out-of-sample superiority.
- Next-free IDs: `BKL-047 / BEH-026`, next CHG: `CHG-077`.
- **Immutable local data input:** `src/backend/var/history-2024-2026.db`
  (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`), opened
  strictly with `mode=ro` and `PRAGMA query_only=ON`.
- **Honesty & anti-snooping boundary:** Keep the explicit **LATEST-REVISED
  offline historical ablation** disclaimer. All candidate variants, regime
  thresholds, rolling-anchor windows (7d/14d) and regularization alphas MUST be
  predeclared and selected strictly on the inner `7,176 / 3,076` chronological
  split inside the `10,252` training rows — zero holdout access during
  selection.

## Task
1. Create reproducible script `scripts/offline_price_regime_anchor.py` and
   focused tests `scripts/test_offline_price_regime_anchor.py` (reusing
   read-only helpers from `offline_price_co2_ablation.py` /
   `offline_price_iteration2.py` without modifying them).
2. Implement and predeclare clean, Pi-lightweight candidates using ONLY causal
   information (`<= t` for rolling anchors / `[t-24h, t]` spread & ramps):
   - **A1 (`three_regime_structure_v1`):** splits rows into three disjoint
     regimes using training residual-load quantiles (e.g. `low_surplus <= Q15`,
     `normal (Q15..Q85]`, `high_scarcity > Q85`) and fits separate Ridge-
     regularized models per regime (conservative/merit-order-near in extremes,
     full causal spread/ramp/north-south features in `normal`), avoiding cross-
     regime interference;
   - **A2 (`causal_anchor_calendar_v1`):** adds a **strictly causal** rolling
     7-day (or 14-day, selected on `inner_val`) residual-adjusted market-level
     anchor computed ONLY from prices strictly before `t` (with realistic
     horizon lag, e.g., simulating day-ahead publication / `[t-7d..t-24h]` or
     `[t-14d..t-24h]` so no realized target at `t` leaks!) + separate
     `Europe/Berlin` **weekday vs. weekend** hour offsets;
   - **A1 + A2 (`three_regime_anchored_v1`):** combines A1 and A2;
   - **`unchanged_baseline`:** control (`fit_merit_order`).
   Selection rule on `inner_val` (`3,076` rows): select the candidate with
   lowest `inner_val` overall MAE among those that do **not** degrade
   `inner_val` `negative_price` or `high_price` MAE vs baseline (with explicit
   predeclared fallback if none qualifies, plus full reporting of A1, A2, and
   A1+A2 on holdout for scientific transparency while clearly flagging which
   candidate won `inner_val`).
3. Refit on all `10,252` training rows and evaluate once on the identical `4,395`
   holdout rows (`overall`, `negative_price < 0`, `high_price >= 14.447`,
   `evening_peak 17-20h Berlin`), plus local CPU wall-clock runtime per
   672-point forecast inference.
4. Add fail-first tests in `scripts/test_offline_price_regime_anchor.py` covering
   anti-snooping inner-val selection, **strict causality of the rolling 7d/14d
   anchor (proving future prices at `>= t` cannot affect prediction at `t`)**,
   weekday/weekend offset separation, 3-regime isolation, determinism and DB
   SHA256 preservation.
5. Write `research/2026-11-14-offline-price-regime-anchor.md` and a concise
   German Owner summary in this handoff with an honest **integrate / iterate /
   keep baseline** recommendation.
6. Register `BKL-047` (marker `BKL-047 -> BKL-048`) and `CHG-077`, update
   `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json` and
   `workshop/WORKLOG.md`. Leave `BKL-047` `in-progress` for independent review;
   close only after independent PASS.

Done criterion: reproducible inner-val selection + single untouched holdout run
on `4,395` rows, fail-first tests PASS, DB SHA256 unchanged, zero future leakage
in rolling anchor, honest recommendation, independent strong review PASS, 5
tooling tests PASS, graph 0 uncovered BEH / only `CHG-004` orphan.

**Artifact impact:** new offline script/tests and research record; `BKL-047`/
`CHG-077`/`STATE.md`/generated registers, handoff/review/WORKLOG. No `BEH`,
runtime product code, help/API/handbook, active model, provider ingestion,
scheduler, deployment or observable-production-behaviour change.

Abort condition: <=3 targeted attempts per script/test/data issue, then STOP
with exact evidence. No product code edits, Pi contact, provider calls, DB
writes/copies, commit/push or deployment.

## Estimate
- Duration: M (offline script, causality tests, DB run, independent review).
- Token cost: ~EUR 4-6 including independent strong review.
- Server cost: EUR 0 (local read-only DB only).
- Uncertainty: whether separating the 3 regimes + causal rolling level anchor
  overcomes the `negative_price` vs `high_price` trade-off seen in `BKL-046`.
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second; same Author/Registrar
  closes only after PASS. Reviewer != Author throughout.
- Author may write only `scripts/offline_price_regime_anchor.py`,
  `scripts/test_offline_price_regime_anchor.py`,
  `research/2026-11-14-offline-price-regime-anchor.md`, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`,
  this handoff and `workshop/WORKLOG.md`.
- Reviewer writes only `reviews/2026-11-14-bkl047-review.md`.
- No edits to `src/backend/`, `src/frontend/`, `docs/`, `BEHAVIOUR.md`,
  `BKL-040..046` artifacts or supplied HTML.

## Closing
- Report inner-val selection, exact holdout metrics for `unchanged_baseline`,
  `A1`, `A2` and `A1+A2` (overall and all three regimes), Pi runtime, honest
  recommendation, review outcome, actual vs estimate and commit draft
  `Evaluate 3-regime price model and causal anchor offline`.

## German Owner Summary (BKL-047 / CHG-077, 2026-11-14)
- **Hinweis:** Reine **LATEST-REVISED Offline-Historien-Ablation** auf `src/backend/var/history-2024-2026.db` (`mode=ro`, `PRAGMA query_only=ON`; SHA256 `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` unverändert) — kein Point-in-time-Beweis.
- **Inner-Validation (`7.176 / 3.076` Split, kein Holdout-Zugriff):** `0/54` Nicht-Baseline-Kandidaten schafften die strikte Doppel-Bedingung (`negative_price <= 1.155607` UND `high_price <= 4.958560 ct/kWh` gleichzeitig). Formaler Gewinner der Vorab-Regel ist **`unchanged_baseline`**. Bestes `A1+A2` (`Q=(0.15, 0.85)`, `alpha_norm=1000`, `alpha_ext=500`, `7d`-Anker, Gewicht `0.75`) senkte `inner_val` overall MAE auf `1.824655` vs `2.360682`, verfehlte aber `negative_price` um `+0.038` (`1.193252`) und `high_price` um `+0.140` (`5.098602`).
- **Holdout (`4.395` Zeilen, einmalige Auswertung):**
  - `unchanged_baseline`: Overall `2.384084` | Neg (`n=50`) `3.113627` | High (`n=420`) `4.317078` | Evening (`n=736`) `2.618674` | `15.760 ms`
  - `A1`: Overall `1.900026` | Neg `3.141602` | High `4.715152` | Evening `2.174884` | `32.643 ms`
  - `A2`: Overall `2.280800` | Neg `2.037991` | High `4.073407` | Evening `2.790213` | `48.252 ms`
  - **`A1+A2`**: Overall **`1.866119` (-21.7%)** | Neg **`1.700209` (-45.4%)** | High **`4.265064` (-1.2%)** | Evening **`2.320688` (-11.4%)** | Bias `-0.050832` | `87.298 ms`
- **Ehrliche Empfehlung:** Formal **Baseline behalten** (strikte `inner_val`-Regel). Wissenschaftlich ist **`A1+A2` der erste Kandidat aus BKL-043..047, der alle 4 Holdout-Regime gleichzeitig schlägt** — dank Beseitigung des Saison-/Niveau-Bias durch den kausalen 7d-Anker (`-0.69 -> -0.05 ct/kWh`). Nächster sinnvoller Schritt vor Produktintegration wäre ein kurzer Check auf Single-Origin-672-Punkte-Horizonten (`<= origin_issue_time`).
- **Status:** Independent Strong Review (`reviews/2026-11-14-bkl047-review.md`) **PASS** mit 0 actionable findings. `BKL-047` unter `CHG-077` geschlossen und aus `BACKLOG.md` entfernt (Marker `BKL-048` unveraendert; offen exakt 6: `BKL-002/040/042` blocked + `BKL-003/005/023` open).
- **Actual vs. Estimate:** Dauer M (= Estimate M), Server EUR 0 (= Estimate EUR 0), Token/EUR nicht metered. Keine neue Folge-ID/BEH, kein Produktcode-/Help-/API-/Handbuch-Edit, kein Commit/Push/Deploy; Review-Datei unveraendert.
