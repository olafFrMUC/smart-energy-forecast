# Handoff: BKL-039 storage, cross-border trade and renewable-curtailment model review

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner explicitly requested this review on
  2026-11-12. Research/recommendation only: no production model implementation is
  approved by this unit.
- Current deployed MVP is healthy at product `72a0d17`; project main is `a18c2cf`.
  Preserve untracked `graph.html` and the Owner-provided untracked
  `research/interactive_visual_im_f3e2b2d8ec119957.html` unchanged.
- Existing work already delivered: BKL-033 physical/storage/trade analysis;
  BKL-034 corrected quarter-hour storage SOC; BKL-035 exogenous incremental trade
  scenarios plus frozen sensitivity; BKL-037 latest-revised capacity evaluation.
  Do not repeat their implementation or claim their scenario outputs prove skill.
- Owner supplied a Gemini wind-curtailment analysis and interactive HTML. Treat all
  numeric thresholds and assumptions as hypotheses, not evidence or calibration
  parameters. The question is whether storage, cross-border trade and wind/PV
  curtailment should be represented in the forecast model, especially to diagnose
  optimistic renewable forecasts.

## Task
1. Verify the CURRENT implementation and evidence for each component:
   - storage: corrected `dt=0.25 h`, separate efficiencies, SOC/headroom, surplus
     heuristic, missing telemetry/dispatch/terminal-SOC semantics;
   - trade: aggregate `cbpf` ingestion versus synthetic import stack and exogenous
     incremental `F`; boundary, endogeneity, future-leakage and double-counting;
   - curtailment: observed-feed-in training targets, potential-surplus labels,
     current lack/presence of observed curtailment or available-generation data.
   Check whether historical observed feed-in already embeds average curtailment in
   fitted scales/monthly factors; avoid a second undocumented correction.
2. Audit the Gemini narrative and HTML formula/parameters. Distinguish a single
   turbine/fleet curve, hub-height/weather-grid wind, national balance, network
   transfer, Redispatch, Einspeisemanagement/market curtailment and storm shutdown.
   Identify unsupported or misleading quantitative claims and internal formula/
   table inconsistencies. Do not adopt 9-11 m/s, 45-55 GW, 52 GW or 20-45% as model
   constants without independent evidence. Record the provided HTML hash and leave
   the file untouched.
3. Use at most three targeted authoritative/public sources per unresolved source
   question (prefer BNetzA/SMARD, TSO/Netztransparenz, Energy-Charts documentation
   or primary technical literature). Establish what observed curtailment and
   point-in-time predictors are actually available, with timestamps/revisions and
   licensing/access boundaries. No bulk datasets, accounts, paid calls or Gemini.
4. Compare lean options separately for storage, trade and curtailment:
   current transparent scenario / no new feature; data-driven historical response;
   explicit physical/optimization approach. Give a per-component recommendation
   (`retain as scenario`, `run bounded offline experiment`, `integrate only after
   evidence`, or `not recommended`) with rationale, minimum data and expected
   limitation. Do not make the Owner's content decision.
5. For the optimistic-forecast hypothesis, define the smallest leakage-safe offline
   diagnostic/experiment. It must separate potential renewable generation from
   realized feed-in/curtailment, use only issue-time-available predictors, derive
   any correction on training data, evaluate on identical strictly later holdout
   rows against the unchanged baseline, and report high-renewable/negative-price
   regime bias plus MAE. If observed curtailment is unavailable, specify an honest
   realized-feed-in regime correction as a statistical candidate, NOT a measured
   curtailment estimate. No hand-tuned m/s or percentage correction.
6. Write `research/2026-11-12-storage-trade-curtailment-review.md` with an executive
   decision matrix, evidence versus speculation, exact current-state findings,
   source citations, recommended sequence and next-experiment done/abort criteria.
   Include a concise German Owner summary in the handoff execution record; the
   research document itself remains English.
7. Register BKL-039 using the current next-free marker and increment the marker in
   the same edit; register CHG-069 and update STATE/generated registers. Leave
   BKL-039 open/in-progress for independent review. No BEH change for research.
   After independent PASS, the same Author/Registrar closes BKL-039 under CHG-069,
   removes its open row and records final evidence. Do not create implementation
   follow-up IDs before the Owner selects an option.

Done criterion: current-code-accurate per-component recommendation, explicit audit
of Gemini claims, authoritative source boundaries, and an implementable leak-free
validation proposal; independent strong review PASS; five tooling tests and graph
0 uncovered BEH/only CHG-004. No unsupported curtailment, causal, measured-CO2 or
forecast-accuracy claim. A bounded source/data gap reported within the abort budget
is a completed research finding, not permission to invent values.

**Artifact impact:** new research record and BKL-039/CHG-069/STATE/generated
register updates; handoff/review/WORKLOG. No BEH, product code, model, provider,
scheduler, configuration, deployment or observable-behaviour change. The supplied
interactive HTML remains unchanged and excluded from any proposed commit.

Abort condition: <=3 targeted attempts per source question or local check, then
STOP that line and report the exact gap; no reformulation to force a result. No
bulk/provider history pull, production HTTP refresh, DB write/copy, background job,
product edit, commit/push/deploy or scheduler activation.

## Estimate
- Duration: M (research plus independent strong review).
- Token cost: ~EUR 4-7 including review and one bounded correction cycle.
- Server cost: EUR 0 incremental; targeted public documentation only.
- Uncertainty: authoritative curtailment semantics/access and current data
  readiness; no empirical skill metric is promised by this research unit.
- Model class: strong Researcher; independent strong Reviewer.

## Roles and write-scope
- Researcher/Author/Registrar first; independent Reviewer second; same Researcher/
  Registrar closes only after PASS. Reviewer != Author throughout.
- Author may write only the named research document, `BACKLOG.md`, `CHANGELOG.md`,
  `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/`graph.json`, this handoff and
  `workshop/WORKLOG.md`. Reviewer writes only
  `reviews/2026-11-12-bkl039-review.md`. Coordinator maintains the coordinator
  current handoff/session registry.
- Read-only inspection of current backend/scripts/tests/research and the supplied
  HTML is required. No edits to product, test, script, BEHAVIOUR, requirements,
  architecture, frontend, deployment or the supplied HTML.

## Author/Registrar execution record (2026-11-12)
- English research report: `research/2026-11-12-storage-trade-curtailment-review.md`.
  CHG-069 and STATE are registered; BKL-039 is **open**, next-free is BKL-040,
  BEH remains 24/next-free BEH-025, and no implementation follow-up ID exists.
- The HTML remains unchanged at SHA256
  `89ce7ffd93e28ceaa32ba118d0be1a7f4ce82d5dd65719ffdab6a7ae2b308e16`;
  it and `graph.html` are untracked and excluded from any commit bundle.
- `python -m unittest tools/test_build_index.py`: **5 tests PASS**.
  `python tools/build_index.py`: **213 nodes/1,342 edges**, 30 covered REQ,
  no open uncovered requirement. `uncovered --type behaviour`: **0**.
  `orphans`: only **CHG-004**. Backlog: BKL-002 blocked plus
  BKL-003/005/023/039 open. `git diff --check`: PASS with only the existing
  LF/CRLF advisory.
- No product suite was run because no product/model/test/script artifact
  changed. No provider time series, production HTTP, DB/Pi write, scheduler,
  deployment, commit or push occurred. Independent review is still required;
  the Reviewer writes only `reviews/2026-11-12-bkl039-review.md`.

## Review correction BKL039-01 (2026-11-12, Author/Registrar)
- Independent review withheld PASS for exactly **BKL039-01**: chronological
  delivery rows and issue-time predictors alone did not prove label availability
  at each fitting/evaluation origin. The review file was not edited.
- Research section 5.1 now predeclares the origin/horizon family and frozen
  `K=(target,family,issue_time,delivery_start,delivery_end,horizon)` plus
  delivery identity `D`. Delivery intervals are disjoint across training,
  validation and final holdout; multiple origins/horizons are grouped or purged
  by `D`. Every fit admits only target revisions with actual
  `final_at <= fit_origin` (or a frozen publication/finality rule), with an
  explicit publication-lag embargo or predeclared rolling-origin refits.
- Frozen manifests carry predictor availability and target publication/finality
  metadata. Assertions require unique/matching keys, empty cross-partition
  delivery intersections, issue-time predictor availability and origin-eligible
  labels. Sections 5.1 and 5.4 require abort before fitting/metrics on any
  violation. BKL-039 remains **open for same-reviewer follow-up**, with no new
  ID and no product/model/test/script/reviewer edit.
- Correction checks: five register-tooling tests PASS; regenerated graph remains
  **213 nodes/1,342 edges**, with zero uncovered BEH and only CHG-004 orphaned.
  Backlog remains BKL-002 blocked plus BKL-003/005/023/039 open; next-free is
  BKL-040. Project and WORKLOG `git diff --check` PASS with only the existing
  LF/CRLF advisories. Research diagnostics report no errors or warnings.

### Owner-Zusammenfassung (Deutsch)
- **Empfehlung:** Speicher und grenzueberschreitenden Handel vorerst als
  transparente Szenarien behalten. Fuer Wind/PV nur ein begrenztes Offline-
  Experiment zur Korrektur realisierter Einspeisung; keine Produktionsintegration
  und keine physikalische Abregelungsaussage ohne beobachtete Daten.
- Die aktuellen Renewable-Fits lernen bereits aus realisierter Nettoeinspeisung.
  Durchschnittliche Abregelung und andere Verluste stecken damit implizit in
  Skalen/Monatsfaktoren; eine zusaetzliche pauschale Prozent- oder
  m/s-Korrektur wuerde Effekte moeglicherweise doppelt abziehen.
- **Gemini:** 52 GW ist ein Slider-Standard und 35% nur `(80-52)/80`, keine
  Messung. 9-11 m/s, 45-55 GW und 20-45% sind unbelegte Hypothesen. Der Rechner
  vermischt nationale Bilanz, Netzengpass, Speicher/Export und Sturm; bei 26 m/s
  zeigt er 12 GW Netz/Bilanz, aber 35% inklusive 16 GW Sturm mit anderem
  Nenner. Sturm, Redispatch, Einspeisemanagement und negative Preise sind
  getrennt zu behandeln.
- **Datenluecken:** `src/backend/var` ist leer. Fuer das Experiment werden
  realisierte Einspeisung und originaldatige Wetter-/Modellvorhersagen benoetigt.
  Fuer echte Abregelungsziele zusaetzlich beobachtete abgeregelte Energie oder
  verfuegbare Erzeugung. TSO-Aufloesung, Revisionen, Gegenfaktual und Lizenz
  blieben im begrenzten Quellenzugriff ungeklaert; das ist ein ehrliches
  Ergebnis, kein Freifahrtschein fuer Schaetzwerte.
- **Mindestexperiment:** Origin-/Horizon-Familie und Partition Keys vorab
  einfrieren; Delivery-Intervalle zwischen Training/Validation/finalem Holdout
  muessen disjunkt sein, auch ueber mehrere Origins/Horizonte. Jeder Fit darf
  nur Labels verwenden, deren tatsaechliche Publikations-/Finalitaetszeit <=
  Fit-Origin ist; Publication-lag-Embargo oder Rolling-origin-Refits sind
  verbindlich. `issue_time`, Delivery-Intervall und `horizon` gehoeren zu den
  Join Keys. Assertions auf Key-Gleichheit, keine Partitionsueberlappung und
  Label-Verfuegbarkeit brechen bei jeder Verletzung vor Fit/Metriken ab.
  Bias/MAE werden insgesamt, bei hoher prognostizierter Erneuerbarenleistung
  und bei negativen Preisen berichten. Reale zukuenftige `cbpf`- oder
  Preiswerte sind als Praediktoren verboten.
- **Status nach Review:** BKL039-01 und BKL-039 sind nach Same-Reviewer-Final-
  PASS unter CHG-069 geschlossen. Eine Implementierung benoetigt weiterhin eine
  separate Owner-Auswahl und Unit.

## Final Registrar closure (2026-11-12)
- **CLOSED under CHG-069.** The appended final verification in
  `reviews/2026-11-12-bkl039-review.md` is **PASS**, closes **BKL039-01** and
  leaves **no actionable findings**. It verifies disjoint delivery partitions,
  per-origin publication/finality cutoffs, embargo/rolling-origin refits,
  frozen issue/delivery/horizon keys and aborting assertions. The PASS permits
  only this research closure, not implementation.
- BKL-039 is removed from BACKLOG; next-free **BKL-040** and **BEH-025** are
  unchanged. Open items are exactly BKL-002 blocked plus BKL-003/005/023 open.
  No new BEH/BKL ID or implementation follow-up was created.
- Artifact impact matches the actual files: new English research and independent
  review, this handoff, BACKLOG/CHANGELOG/STATE, generated INDEX/graph and
  workshop WORKLOG. TRACEABILITY regeneration produces no content change. No
  product/model/test/script/provider/configuration/scheduler/deployment file
  changed. The supplied HTML and `graph.html` remain unchanged, untracked and
  excluded; HTML SHA256 remains
  `89ce7ffd93e28ceaa32ba118d0be1a7f4ce82d5dd65719ffdab6a7ae2b308e16`.
- Final checks: five register-tooling tests PASS; generated graph
  **212 nodes/1,326 edges**; zero uncovered BEH; only **CHG-004** orphaned;
  backlog exactly BKL-002 blocked plus BKL-003/005/023 open; project and
  WORKLOG `git diff --check` PASS with only existing LF/CRLF advisories.
- Actual versus estimate: duration **M** (within the estimated M class).
  Incremental server cost **EUR 0** as estimated. Token/EUR actual is **not
  metered** in this workspace, so no actual monetary amount is claimed. No
  provider time-series request, production HTTP refresh, DB/Pi mutation,
  commit, push, deployment or scheduler action occurred. Commit draft:
  `Evaluate storage trade and renewable curtailment`.

## Closing
- Report per-component recommendation, key Gemini corrections, sources/data gaps,
  proposed next experiment, review outcome and commit draft
  `Evaluate storage trade and renewable curtailment`.
