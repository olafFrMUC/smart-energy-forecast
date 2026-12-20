# Handoff: BKL-042 initial Pi prospective archive operation

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner explicitly approved **Pi-Betrieb**
  and the separate CHG-071 commit on 2026-11-13. CHG-071 `57c7697` is pushed and
  CI `43367248159` is SUCCESS. This unit covers ONLY an initial manually triggered
  real capture using the published collector. No new capture daemon/timer or new
  product implementation is approved.
- Current local/Pi production product is healthy. Preserve `.env`, `src_sef-data`,
  active models and `SEF_CALIBRATION_SCHEDULE_ENABLED=false`. Production checkout
  must remain a real clean clone. Deployment, if all preflight gates pass, is a
  fast-forward `git pull` to reviewed `57c7697`; no container rebuild is needed for
  these offline scripts. Any different SHA or file-copy deployment is forbidden.
- BKL-040 remains blocked on actual data. BKL-041 collector/review is CLOSED.
  Next-free BKL-042/BEH-025; next CHG-072. Owner has NOT approved a CHG-072 commit
  or push; deployment evidence registration remains uncommitted for later approval.

## Phase A — read-only compatibility and operations plan
1. Inspect actual Open-Meteo Single-Runs and baseline compatibility. The archived
   weather model/run/initialization and available_time MUST describe the predictor
   lineage actually used by the frozen baseline, not an unrelated model/run. If the
   current production baseline uses an incompatible/default weather blend or cannot
   be captured without fitting, STOP with a precise blocker. No synthetic value may
   be relabeled real.
2. Define one bounded baseline capture that cannot trigger model fitting. Use the
   durable recalibration ledger/active-version evidence to prove no fit can occur,
   or do not call production forecast/health endpoints. At most one forecast and
   one health capture attempt is permitted during Phase C and only after this proof.
   No repeated polling. Source/label calls are limited to one selected 15-minute
   interval and documented public endpoints; no backfill/bulk/account/paid calls.
3. Verify Energy-Charts label source/licence/rate semantics for that one interval.
   Keep label PENDING unless actual published/final/revision evidence exists.
   Retrieval/generated/source_copy times are not finality. PENDING archival is the
   expected outcome; READY/export is forbidden without genuine finality.
4. First Pi contact this unit: `git remote -v`, `git log -1`, `git status`.
   Additionally inspect current scheduler/health only through existing persisted or
   previously captured evidence unless the bounded Phase-C capture is authorized by
   the no-fit proof. Do not alter containers/config/data.
5. Write an exact Phase-C command/capture plan into
   `research/2026-11-13-pi-feed-in-archive-activation.md`, including paths,
   atomic ledger procedure, no-fit proof, source payloads, expected PENDING result,
   rollback and abort. Independent Reviewer must PASS this plan before any pull,
   directory creation or capture.

## Phase B — independent plan review
- Reviewer writes only `reviews/2026-11-13-bkl042-review.md`, verdict PLAN PASS or
  findings. Check source/baseline lineage, no-fit argument, request budget, ledger
  trust/access, POSIX gate and rollback. No production action by Reviewer.
- If the plan cannot meet a hard gate, record BKL-042 blocked after review; do not
  deploy or improvise a workaround.

## Phase C — bounded initial operation after PLAN PASS
1. Fast-forward the real clone to `57c7697`; verify HEAD/status/remote, `.env`
   mode and `src_sef-data`. Do not rebuild/restart containers for offline scripts.
2. Run the focused collector suite and REAL target-POSIX symlink regression on the
   Pi. Any failure/reparse escape stops activation. Also rerun BKL-040 boundary
   tests and five tooling tests; no generated register rewrite on Pi.
3. Create independent root-controlled archive and operation-ledger directories
   outside the product clone/SQLite/model paths, proposal:
   `/var/lib/sef-research/prospective-feed-in-archive` and
   `/var/lib/sef-research-operation-ledger/`. Restrictive permissions, no symlink/
   reparse components. The ledger must not be writable by the ordinary capture
   operator. Record its access-control/authenticity boundary honestly.
4. Execute exactly one manual real capture for `solar` and
   `de-solar-utc-15m-fixed-1h-v1`, preserving raw baseline/weather/label payloads
   and their hashes. Record the operation anchor in the independent ledger and
   perform anchored verify. Expected success is immutable `NOT_READY` PENDING
   capture, NOT READY/export. No old envelope edits or finality inference.
5. Verify backend healthy/frontend up, scheduler still disabled, active models and
   named volume unchanged, no new worker/timer/daemon. Preserve the archive and
   ledger on any later failure. Rollback means stop the manual trigger; no model or
   database rollback is involved. No recurring capture is installed.
6. Independent Reviewer performs final read-only live verification and appends
   FINAL PASS/findings. Registrar then records CHG-072/STATE/handoff/WORKLOG and
   BKL-042 closed for initial operation OR blocked with exact gap. BKL-040 remains
   blocked until enough FINAL data exists. No new operations ID/BEH.

Done criterion: plan and final independent PASS; real POSIX security regression;
FF clone `57c7697`; independent ledger/access evidence; exactly one genuine
anchored PENDING capture with compatible lineage and raw hashes; no fit, READY,
recurring timer or product change; healthy unchanged runtime and graph 0 uncovered
BEH/only CHG-004. A compatibility gap within budget is a blocked finding, not a
fake capture or successful readiness claim.

**Artifact impact:** new Pi activation evidence/runbook and CHG-072/BKL-042/
STATE/generated registers/handoff/review/WORKLOG; external immutable Pi archive and
root-controlled ledger. No BEH, runtime code, active model, provider code, API/UI,
scheduler, container configuration or recurring-production-behaviour change.
No CHG-072 commit/push without separate Owner approval.

Abort condition: <=3 targeted attempts per compatibility/source/POSIX/capture
check; on hard gate failure STOP before the next phase. No repeated endpoint
polling, bulk/backfill, DB write/copy, finality fabrication, unreviewed deploy,
timer/daemon, model activation, scheduler change, commit/push or secret output.

## Estimate
- Duration: M (compatibility proof, review and one bounded live capture).
- Token cost: ~EUR 4-7 including plan/final independent review.
- Server cost: existing Pi, ~EUR 0 incremental; bounded public requests only.
- Uncertainty: actual baseline/weather lineage and no-fit capture may block the
  operation; no READY label or recurring dataset is promised.
- Model class: strong Ops Author; independent strong Reviewer.

## Roles and write-scope
- Ops Author/Registrar executes phases; independent Reviewer plan+final; reviewer
  != author. Coordinator controls approvals and session registry.
- Author may write only the named research/runbook, this handoff, `BACKLOG.md`,
  `CHANGELOG.md`, `STATE.md`, generated INDEX/TRACEABILITY/graph and WORKLOG, plus
  the approved external Pi archive/ledger during Phase C. Reviewer writes only
  `reviews/2026-11-13-bkl042-review.md`.
- No edits to backend/frontend/product scripts, BKL-040/041 artifacts, BEHAVIOUR,
  deployment config, systemd, provider runtime or supplied HTML. No CHG-072 commit
  without a separate Owner GO.

## Closing
- Report plan/live review, POSIX evidence, clone/health, capture ID/hash/anchor and
  PENDING status, ledger controls, remaining recurrence/finality gaps, actual vs
  estimate and commit draft `Record initial Pi feed-in archive capture`.

## Phase-A Author/Registrar status (2026-11-13)

**PHASE A COMPLETE — ACTIVATION BLOCKED before Phase C; independent plan review
pending in a separate session.** BKL-042 remains `in-progress`; BKL-040 remains
`blocked`. CHG-072 and marker BKL-043 are registered locally; no BEH or new
operations ID, no CHG-072 commit/push.

### Deutsche Kurzsummary

**Die Aktivierung ist an zwei unabhaengigen harten Gates gestoppt.** Die
produktive Solar-Baseline verwendet den normalen Open-Meteo-Forecast fuer sechs
Regionen ohne `models`/`run` und gewichtet Radiation/Cloud-Werte. Der Collector
akzeptiert dagegen genau einen `icon_d2`-Single-Runs-Shortwave-Payload. Eine
unrelated Single-Runs-ID wäre keine echte Baseline-Lineage und wurde nicht
verwendet. Zusaetzlich kann `LiveForecastRuntime.get()` bei einem Refresh
`recalibration.run()` ausfuehren, unabhaengig vom deaktivierten Scheduler. Da
sowohl `/health` als auch `/api/v1/forecast` diesen Pfad erreichen koennen,
existiert kein belastbarer No-Fit-Beweis. **Es gab deshalb kein Baseline-,
Health-, Forecast-, Weather- oder Label-Capture und keinen Fit.**

Der erste Pi-Kontakt bestand ausschliesslich aus read-only `git remote -v`,
`git log -1` und `git status`: echter sauberer Klon auf
`72a0d174008f89312daf70be27b352d9ce779318`, `main...origin/main`. Lokal/origin
ist `57c76976e7869eb852feaf4a0b1ce96a05fbdd5d`; der produktive App-Code ist
zwischen beiden SHAs identisch. Kein Pull, keine Pi-Verzeichnis-/Datei-Erzeugung,
kein Produktions-HTTP und keine aktuelle Health-Behauptung.

Das Quellenbudget blieb klein: null neue Open-Meteo-Aufrufe, genau ein offizieller
Energy-Charts-OpenAPI-Abruf, null Produktions-/Label-Captures. Belegt sind public
net solar MW, Intervallbeginn, CC BY 4.0 sowie standardmaessig 2 Requests/Minute
und Burst 4 je Client-IP+Endpunkt, dynamisch niedriger und 429 mit `Retry-After`.
Publication/Finality/Revision fehlen weiterhin; ein reales Label bliebe daher
PENDING mit `published_at=null`, `final_at=null`, ohne READY/Export.

`research/2026-11-13-pi-feed-in-archive-activation.md` enthaelt den exakten
Phase-C-Stop sowie die derzeit nicht erreichbare Nachunblock-Referenz: FF-only
und echte POSIX-Symlink-Regression ohne Skip, root-kontrollierte Archive /
Ledger-Pfade, atomare create-only Ledger-Event-Publikation mit Root-Rehash,
`flock`, Datei-/Verzeichnis-`fsync` und No-Clobber-Hardlink, genau begrenzte
Payloads, anchored NOT_READY-Verify, Rollback/Abort. Kein Workaround und kein
ausfuehrbarer Capture-Plan unter den aktuellen Blockern.

Lokal PASS: **15 Collector-, 10 unveraenderte BKL-040- und 5 Tooling-Tests**.
Frischer Graph **217 Knoten/1.365 Kanten**, **0 uncovered BEH**, nur bekannter
CHG-004-Orphan; Backlog **6**. Projekt-/Workshop-`git diff --check` PASS mit
bekanntem LF/CRLF-Hinweis. Fremde Workshop-Aenderungen und beide untracked HTMLs
blieben unangetastet. Actual Phase A Dauer M wie Estimate, Server EUR 0
incremental; Token/EUR nicht metered. **Independent Plan Review folgt separat;
kein PLAN PASS oder Abschluss durch den Author.**

## Final Registrar disposition after independent review (2026-11-13)

Das Independent Review wurde vom Author vollstaendig gelesen:
`reviews/2026-11-13-bkl042-review.md`. **PLAN PASS bestaetigt ausschliesslich
den korrekten BLOCKED-Befund und Stopplan; es ist kein Aktivierungs-PASS.**
BKL-042 ist final fuer diese Unit von `in-progress` auf **blocked** gesetzt,
nicht geschlossen. BKL-040 bleibt blocked; offene Rows sind exakt
BKL-002/040/042 blocked plus BKL-003/005/023 open. Marker BKL-043 und BEH-025
bleiben unveraendert, keine neue ID/BEH/Unit.

Die zwei Root-Blocker sind unabhaengig bestaetigt: (1) Die sechsregionale
produktive Default-/Stitched-Open-Meteo-Baseline mit Radiation/Cloud-Gewichtung
passt nicht zum Single-Runs-Einzelpayload des Collectors; ein Stub reproduzierte
sechs Default-Requests ohne Model/Run und der Collector lehnte den Normal-
Endpoint ab. (2) Stubbed Service-/Runtime-Probes erreichten ueber Health /
Forecast `runtime.get()` und bei Refresh den Recalibration-Spy trotz disabled
Scheduler. Das ist kein Live-/Fit-Erfolg, sondern Beleg des No-Fit-Gate-Fails.
C3-C6 blieben unerreicht: **kein Pull, kein Pi-Create, kein Produktions-HTTP,
kein Provider-/Baseline-/Label-Capture, kein realer Fit, kein target-POSIX-,
Ledger-, Live- oder Health-Erfolg, kein Deploy/Commit/Push.**

Fuer eine spaetere neue Owner-Entscheidung sind minimal erforderlich: eine
exakt gemeinsame Baseline-/Weather-Lineage fuer alle tatsaechlich verwendeten
regionalen Inputs inklusive echter Run-/Initialisierungs-/Availability-Evidenz
sowie ein reviewter read-only Capture-Pfad, der nachweislich weder Refresh-
Recalibration noch einen Fit ausloesen kann. Ohne beides kein Capture. Eine
spaetere Aktivierung muesste ausserdem erneut Plan-Review, target-POSIX und
Root-Ledger-Gates durchlaufen; Labels bleiben ohne echte Finalitaet PENDING.
Diese Voraussetzungen sind keine gestartete Folge-Unit.

Artifact-impact bleibt auf Research, unabhaengiges Review, Handoff, BACKLOG /
CHANGELOG/STATE, Generated und WORKLOG begrenzt; kein Produkt- oder HTML-Edit.
Final lokal: 15 Collector + 10 unveraenderte BKL-040 + 5 Tooling PASS,
Graph 217/1.365, 0 uncovered BEH, nur CHG-004, Backlog 6, Impact-Query 0,
beide diff-checks PASS mit LF/CRLF-Hinweis. Actual Dauer **M wie Estimate M**,
Serverkosten **EUR 0 incremental**; Token/EUR actual nicht metered, daher keine
Erfuellung der Schaetzung EUR 4-7 behauptet. CHG-072 bleibt uncommitted.
Commit-Entwurf: `Record blocked Pi feed-in archive activation`.
