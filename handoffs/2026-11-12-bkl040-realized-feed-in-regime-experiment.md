# Handoff: BKL-040 bounded realized-feed-in regime experiment

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner selected **Option A** on
  2026-11-12 after CLOSED BKL-039/CHG-069: prepare the bounded offline experiment
  for optimistic realized wind/PV feed-in. No production integration is approved.
- Preserve the complete uncommitted CHG-069 research bundle, untracked
  `graph.html` and the Owner-supplied interactive HTML. Do not modify or commit
  the supplied HTML. Current next-free IDs are BKL-041/BEH-025; next CHG is 071.
- Binding design: `research/2026-11-12-storage-trade-curtailment-review.md`,
  especially sections 5 and 6 and final independent review BKL039-01. The candidate
  estimates REALIZED FEED-IN only. It must not claim measured curtailment,
  available-generation potential, causal effects or production skill.
- BKL040-01 correction: direct shell inspection establishes
  `src/backend/var/history-2024-2026.db` (164,438,016 bytes, SHA256
  `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`)
  and `history-analysis-full.json` (24,287 bytes, SHA256
  `6f34bdc3e356b555fcdd24c85946b6cbe770acfe269b7f6dade128d9849a66f7`).
  The earlier file-tool `empty` display was false and supersedes the BKL-039
  local-readiness wording only; old research/review files remain unchanged.
  Local/Pi schemas still fail the as-issued/finality hard gate.

## Task
1. Establish actual data readiness before any fit or skill metric. Inventory the
   required realized-feed-in targets, original forecast issue/run/predictor
   availability, target publication/finality/revision metadata, forecast horizon
   and baseline lineage. If Pi metadata is needed, use at most three bounded
   read-only SQLite schema/metadata/coverage checks through the existing SSH
   access; no production HTTP refresh, DB write, full DB copy or bulk export.
2. Implement a small reproducible OFFLINE harness
   `scripts/realized_feed_in_regime_experiment.py` plus focused standard-library
   tests `scripts/test_realized_feed_in_regime_experiment.py`. It must execute the
   reviewed temporal contract:
   - predeclared target/origin/horizon family and frozen key
     `K=(target,family,issue_time,delivery_start,delivery_end,horizon)`;
   - delivery identity `D`; disjoint delivery intervals across training,
     validation and final holdout, with grouping/purge for multiple origins or
     horizons;
   - predictor availability no later than each issue time and fitting labels with
     actual `final_at <= fit_origin` (or an explicit validated publication rule);
   - publication-lag embargo or rolling-origin refits, with no later-origin
     coefficients, thresholds or clipping decisions;
   - unique keys, identical baseline/candidate manifests, input/key hashes and
     assertions that ABORT before fitting/metrics on any violation.
3. Add fail-first synthetic tests for late labels, unavailable predictors,
   cross-partition delivery overlap, multi-horizon duplicate targets, manifest
   mismatch and a valid minimal fixture. Synthetic PASS is contract evidence only,
   never forecast evidence. Do not weaken assertions to make real data pass.
4. Predeclare one small per-target realized-feed-in error-correction candidate and
   unchanged baseline. Fit correction and high-renewable threshold on training
   predictions/outcomes only; select on validation only; evaluate once on
   identical untouched later holdout rows. Report signed bias and MAE overall and
   for high-predicted-renewable and negative-price evaluation regimes with counts.
   Realized future prices/cbpf are not predictors. No hand-tuned m/s, curtailment
   percentage or blanket scale correction.
5. Run the real experiment ONLY if every data-readiness and temporal assertion
   passes on actual data. Otherwise do not fit and write an explicit BLOCKED data
   readiness record identifying the missing fields/archive and the smallest
   prospective data-collection step. No latest-revised weather may be relabeled
   as-issued; no retrieval time may be relabeled publication/finality time.
6. Write `research/2026-11-12-realized-feed-in-regime-experiment.md` with the
   executable contract, tests, readiness evidence, real metrics OR blocked finding,
   limitations and a retain/integrate/next-data recommendation. Include a concise
   German Owner summary in the unit handoff.
7. Register BKL-040 using marker BKL-040->BKL-041 in the same edit and CHG-070;
   update STATE/generated registers. No BEH for an offline script/research unit.
   If actual data is not ready, leave BKL-040 **blocked** after independent review
   with the precise gap. If a valid real experiment completes, close it after
   independent PASS. Do not create another implementation/data-collection BKL ID.

Done criterion: tested executable temporal harness plus either (a) reproducible
real baseline/candidate metrics satisfying every readiness assertion, or (b) an
honest BLOCKED readiness finding within the abort budget; independent strong
review PASS; focused tests, five tooling tests and graph 0 uncovered BEH/only
CHG-004. A blocked finding is completed preparation, NOT a successful forecast
experiment or permission to invent data/metrics.

**Artifact impact:** new offline experiment script/tests and research record;
BKL-040/CHG-070/STATE/generated registers, handoff/review/WORKLOG. No BEH, runtime
product code, active model, provider ingestion, scheduler, API/UI, configuration,
deployment or observable-production-behaviour change. Supplied HTML excluded.

Abort condition: <=3 targeted attempts per data-readiness question, external
source or failing test/check, then STOP that path with exact evidence. No bulk
history/provider pull, account/paid call, production refresh, DB mutation/copy,
background/nanny job, product model edit, commit/push/deploy or activation.

## Estimate
- Duration: M (harness/tests/readiness; real fit only if data already qualifies).
- Token cost: ~EUR 4-7 including independent strong review and one fix cycle.
- Server cost: EUR 0 incremental; bounded read-only metadata checks only.
- Uncertainty: original as-issued weather and realized-label publication/finality
  metadata are likely blockers. No real metric is promised.
- Model class: strong Author/Researcher; independent strong Reviewer.

## Roles and write-scope
- Author/Researcher/Registrar first; independent Reviewer second; same Author/
  Registrar records final status only after PASS. Reviewer != Author throughout.
- Author may write only the two named script/test files, named research record,
  `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/
  `graph.json`, this handoff and `workshop/WORKLOG.md`. Reviewer writes only
  `reviews/2026-11-12-bkl040-review.md`. Coordinator maintains current handoff.
- No edits to `src/backend/app`, existing backend/frontend tests, BEHAVIOUR,
  requirements, architecture, deployment, providers or Owner HTML. Any actual
  dataset used must remain an immutable research input with hash/provenance; do
  not add a production DB or bulk data export.

## Closing
- Report readiness verdict, temporal tests, real metrics OR precise blocker,
  recommendation, review outcome, actual versus estimate and commit draft
  `Prepare realized feed-in regime experiment`.

## Owner-Summary (Author/Researcher/Registrar, 2026-11-12)

**Readiness: BLOCKED; kein reales Experiment und keine Skillmetrik.** Der
direkte Shell-Befund korrigiert die falsche file-tool-Anzeige `var is empty`:
`history-2024-2026.db` hat 164.438.016 Bytes und SHA256
`a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`;
`history-analysis-full.json` hat 24.287 Bytes und SHA256
`6f34bdc3e356b555fcdd24c85946b6cbe770acfe269b7f6dade128d9849a66f7`.
Read-only SQLite weist 943.753 Raw-Rows, sechs Energy-Charts-Runs, null lokale
Forecasts, je 38.689 Zielzeilen und 14.647 Preiszeilen/743 negative aus. Damit
ist die BKL039-Formulierung fuer lokale Readiness superseded; alte Research-/
Review-Dateien bleiben unveraendert. Die Schemas fehlen weiterhin
`published_at`, `final_at`, `revision_id`, predictor `available_time` und eine
vollstaendige originale Issue-/Run-/Horizon-Lineage. `started_at` bleibt
Capture-/Retrieval-Zeit; `source_copy` ist kein as-issued-Nachweis.

Der neue Offline-Harness und die Standardlibrary-Tests stehen in
`scripts/realized_feed_in_regime_experiment.py` und
`scripts/test_realized_feed_in_regime_experiment.py`. Nach dem ersten Review
wurden BKL040-01..03 korrigiert. Vier neue Regressionen fuer fehlende Baseline-
Availability, zusaetzliche mehrdeutige Predictor-Metadaten sowie sparse high/
not-high scheiterten fail-first (`E...E.EE..`), weil beide Fits erreicht
wurden. Nun bestehen **10 synthetische Tests**; bei allen neun Negativfaellen
bleiben `fit_error_mean` und `fit_affine` nachweislich unaufgerufen. Das
Required-Schema ist exakt `baseline`+`weather` mit Baseline-/Run-Lineage; der
Training-only-Threshold und saemtliche fuenf Holdout-Regime-Counts werden vor
beiden Fits geprueft. Das ist nur Vertragsevidenz, keine Prognoseevidenz.

Der Research-Record `research/2026-11-12-realized-feed-in-regime-experiment.md`
fixiert den Single-fit-Embargo, identische gehashte Baseline-/Kandidaten-
Manifeste, Training-only-Korrektur und -Schwelle, Validation-only-Auswahl sowie
einmalige Holdout-Regimeauswertung für später geeignete Daten. Empfehlung:
**aktives Modell unverändert behalten, nichts integrieren**. Kleinster nächster
Daten-Schritt ist die prospektive immutable Erfassung eines Ziels und einer
Origin-/Horizon-Familie mit echten Issue-/Run-/Availability- und
Published-/Final-/Revision-Feldern; keine neue BKL-/BEH-ID.

BKL-040 ist unter CHG-070 final **blocked**, Marker BKL-041. Der selbst gelesene
Final-Abschnitt desselben Reviewers ist **PASS**, schliesst BKL040-01..03
explizit und meldet keine actionable findings; die Review-Datei blieb
unveraendert. Die getestete Vorbereitung ist damit abgeschlossen, aber kein
erfolgreiches Modellexperiment: BKL-040 bleibt im BACKLOG und wechselt von
in-progress auf blocked. Offene Rows sind BKL-002/040 blocked und
BKL-003/005/023 open. Empfehlung bleibt retain/no integration. Kleinste
Owner-Option ohne neue ID ist die prospektive immutable Erfassung eines Ziels
und einer festen Origin-/Horizon-Familie mit originalen Baseline-/Weather-
Run-IDs und Availability sowie target published_at/final_at/revision_id; dies
ist keine Implementation- oder Datensammlungsfreigabe. Zusaetzlich bestehen die fuenf Register-Tooling-Tests; der
regenerierte Graph hat 214 Knoten/1.341 Kanten, 0 uncovered BEH, nur CHG-004
als Orphan und fuenf Backlog-Rows inklusive BKL-040. `git diff --check` ist
PASS mit dem bekannten LF/CRLF-Hinweis. Actual Dauer bisher M wie geschaetzt,
Serverkosten EUR 0;
Token-/EUR-Actual nicht metered. Kein Produktcode, aktives Modell,
Provider-Bulk, Produktions-HTTP-Refresh, DB-Mutation/Kopie, Deploy, Commit,
Push oder Scheduler. CHG-069-Bundle und beide untracked HTMLs bleiben
unverändert. Commit-Entwurf: `Prepare realized feed-in regime experiment`.
