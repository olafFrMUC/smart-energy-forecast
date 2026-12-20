# Handoff: BKL-041 minimal prospective realized-feed-in archive

## Project & entry
- Project: `apps/smart-energy-forecast`; Owner gave an explicit `go` on
  2026-11-12 for the minimal prospective archive needed to unblock BKL-040.
  This unit implements and validates the LOCAL collector/archive contract and an
  activation proposal. Production deployment, a timer/daemon and Pi capture are
  NOT part of this approval and remain a separate operations decision.
- Current main is clean at `16ac8ec` except excluded untracked `graph.html` and
  Owner-supplied interactive HTML; CI `43322777910` is SUCCESS. Preserve both HTML
  files and all published CHG-069/070 artifacts unchanged.
- BKL-040 is blocked because actual local/Pi archives lack original predictor
  issue/run/availability lineage and target published/final/revision metadata.
  Its temporal harness is reviewed and must remain unchanged. Next-free IDs:
  BKL-041/BEH-025; next CHG-071.
- Choose ONE renewable target and ONE fixed origin/horizon family. Do not build a
  general multi-source platform, backfill history, activate a scheduler or fit a
  model in this unit.

## Task
1. Establish bounded source contracts before claiming capturable fields. Use at
   most three targeted official documentation/API attempts per provider for
   Open-Meteo original model/run/initialization and predictor availability, and
   Energy-Charts realized-label publication/revision/finality semantics. Record
   exact supported fields and unresolved gaps. Retrieval time is availability
   evidence only, not original model issue or target finality. `source_copy` is
   not finality. No paid/account/bulk calls.
2. Implement a small standard-library manual one-shot collector
   `scripts/prospective_feed_in_archive.py` and focused tests
   `scripts/test_prospective_feed_in_archive.py`. Use a versioned append-only
   archive under `research/data/prospective-feed-in-archive/` with atomic
   create-only writes, raw-payload and manifest SHA256, UTC timestamps and no
   overwrite/delete/reordering of prior captures. No DB or daemon is needed.
3. Freeze a narrow manifest schema for one target/family containing at least:
   target, issue_time, delivery start/end, horizon, origin/horizon family;
   baseline version, baseline input hash, prediction/raw-response hash;
   weather model/run/initialization identifiers and actual predictor
   `available_time`; target `published_at`, actual `final_at` or explicit PENDING
   finality status, `revision_id`, first/last-seen times and raw-label hash;
   source/licence/provenance. Missing required issue/availability metadata must
   reject a ready-for-experiment record. Never invent `final_at`; pending labels
   must remain ineligible for the BKL-040 harness.
4. Include adapters/parsing for the selected source payloads and a future manual
   baseline-capture input file, but do NOT contact the Pi or invoke production
   forecast/health endpoints. Validate the complete path with recorded/synthetic
   payloads. A real public-source contract capture is allowed only when bounded
   and necessary to verify fields; label it source-contract evidence, not a
   forecast experiment. Do not commit large payloads or secrets.
5. Fail-first tests must cover duplicate/overwrite refusal, atomic failure,
   missing original run/availability, pending versus final labels, immutable
   revision chains, manifest/raw hash mismatch and one valid minimal fixture.
   Prove that pending/finality-less labels are rejected by the existing BKL-040
   readiness boundary without modifying that harness.
6. Write `research/2026-11-12-prospective-feed-in-archive.md` containing the
   schema, source evidence/gaps, test results, exact manual capture/runbook and a
   separate Pi operations proposal (capture cadence, storage location, atomic
   sync/rotation, no calibration scheduler change, rollback). Include a concise
   German Owner summary in the handoff. No production action in this unit.
7. Register BKL-041 with marker BKL-041->BKL-042 in the same edit and CHG-071;
   update STATE/generated registers. BKL-040 remains blocked. No BEH for local
   offline archive tooling. After independent PASS, close BKL-041 only if the
   local collector+runbook done criterion is met; otherwise leave it blocked with
   the exact source gap. Do not register an operations follow-up ID.

Done criterion: tested create-only collector and schema, explicit source/finality
boundaries, executable manual runbook and separate activation proposal; pending
labels cannot leak into fitting; independent strong review PASS; focused tests,
five tooling tests and graph 0 uncovered BEH/only CHG-004. No production capture,
forecast fit or data-readiness claim is required from synthetic fixtures.

**Artifact impact:** new offline collector/tests, versioned archive schema and
research/runbook; BKL-041/CHG-071/STATE/generated registers, handoff/review/
WORKLOG. No BEH, runtime product code, provider ingestion, scheduler, API/UI,
configuration, deployment or observable-production-behaviour change. No large
raw archive or supplied HTML in the commit.

Abort condition: <=3 targeted attempts per provider question or failing test,
then STOP that path with exact evidence. No Pi/production HTTP, DB write/copy,
bulk/backfill, paid/account call, background job/timer, model fit/activation,
commit/push/deploy or calibration-scheduler change.

## Estimate
- Duration: M (schema/collector/tests and independent review).
- Token cost: ~EUR 4-7 including independent strong review and one fix cycle.
- Server cost: EUR 0 incremental; bounded public documentation/contract calls.
- Uncertainty: providers may not expose actual model initialization or label
  finality; pending revision tracking is acceptable, fabricated finality is not.
- Model class: strong Author; independent strong Reviewer.

## Roles and write-scope
- Author/Registrar first; independent Reviewer second; same Author/Registrar
  records final status only after PASS. Reviewer != Author throughout.
- Author may write only the two named scripts/tests, the named research record,
  small bounded contract fixtures under `research/data/prospective-feed-in-archive/`,
  `BACKLOG.md`, `CHANGELOG.md`, `STATE.md`, generated `INDEX.md`/`TRACEABILITY.md`/
  `graph.json`, this handoff and `workshop/WORKLOG.md`. Reviewer writes only
  `reviews/2026-11-12-bkl041-review.md`. Coordinator maintains current handoff.
- No edits to `src/backend`, frontend, BKL-040 harness/tests, BEHAVIOUR,
  requirements, architecture, deployment, provider runtime or supplied HTML.

## Closing
- Report source-supported fields/gaps, collector/tests, manual runbook and Pi
  activation proposal, review outcome, actual versus estimate and commit draft
  `Add prospective feed-in archive collector`.

## Owner-Summary (Author/Registrar, 2026-11-12)

**BKL-041 ist review-ready, bleibt aber bis zum Independent Strong Review
`in-progress`; BKL-040 bleibt `blocked`.** Der lokale Collector in
`scripts/prospective_feed_in_archive.py` erfasst genau `solar` und die Familie
`de-solar-utc-15m-fixed-1h-v1`. Er schreibt pro Capture genau eine atomare,
create-only JSON-Einfriedung unter `v1/captures`, ohne Netzwerk, Datenbank,
Timer oder Produktimport. Rohtexte und Manifest sind SHA256-gehasht; Duplikate
und Overwrite werden verweigert, Revisionen nur angehaengt. Original-Run und
`final_at` werden nicht erfunden. PENDING ist archivierbar, aber der Export und
das unveraenderte BKL-040-Gate verweigern solche Labels vor jedem Fit.

Die exakt drei offiziellen Versuche je Provider belegen: Open-Meteo Single Runs
unterstuetzt Modell und UTC-Initialisierung per `run`; ein eigenes
Availability-Feld ist nicht belegt. Tatsaechlich beobachtete Retrieval-Zeit ist
nur Availability-Evidenz. Energy-Charts v2 liefert public net solar MW,
15-Minuten-Intervallstarts, `generated_at`, Availability-Coverage und CC BY 4.0;
`published_at`, `final_at`, Provider-Revision und Finalitaetsregel fehlen.
`generated_at`/Retrieval werden nicht umgedeutet. Reale Labels bleiben daher
zunaechst PENDING und die tatsaechliche Datenreadiness offen.

Fail-first zunaechst `ModuleNotFoundError`; final bestehen **8 Collector-/
Boundary-Tests**, die unveraenderten **10 BKL-040-Tests** und **5 Tooling-Tests**.
Overwrite, Atomic-Failure, fehlende Run-/Availability-Metadaten, Pending/Final,
immutable Revisionskette, Raw-/Manifest-Hash und valide Fixture sind abgedeckt.
CLI `capture`/`verify`/`export-row` Smoke PASS; die Smoke-Capture wurde entfernt.
Research und exaktes manuelles Runbook stehen in
`research/2026-11-12-prospective-feed-in-archive.md`. Der separate Pi-Vorschlag
enthaelt Cadence, unabhaengigen Speicher, atomare Sync-/Rotationsregeln und
Rollback; er ist weder freigegeben noch aktiviert und aendert den
Kalibrierungs-Scheduler nicht.

Registriert sind CHG-071, BKL-041 `in-progress` und Marker **BKL-042** im selben
Backlog-Edit; kein BEH und keine Operations-Folge-ID. Der frische Graph hat
**216 Knoten/1.357 Kanten**, **0 uncovered BEH**, nur bekannten CHG-004-Orphan;
die Backlog-Query zeigt sechs Rows einschliesslich BKL-040 blocked; Projekt-/
WORKLOG-`git diff --check` PASS mit bekanntem LF/CRLF-Hinweis. Beide
untracked HTMLs und saemtliche CHG-069/070-Artefakte bleiben unveraendert. Kein
Pi-/Produktions-HTTP, Fit, Bulk/Account/Paid, Produkt-/Scheduler-Edit, Deploy,
Commit oder Push. Actual Dauer M wie geschaetzt, Serverkosten EUR 0; Token/EUR
actual nicht metered. **Review-Ergebnis: Independent Strong Review steht noch
aus; kein Abschluss vor PASS.** Commit-Entwurf:
`Add prospective feed-in archive collector`.

## Owner-Summary Nachtrag BKL041-01/02 (Author/Registrar, 2026-11-13)

Das Independent Review hat PASS mit zwei Findings zurueckgehalten; die
Review-Datei bleibt unveraendert und BKL-041 weiter `in-progress`. Sechs neue
Regressionen scheiterten zunaechst als `.........FFFFFF` und reproduzierten
rehashed PENDING->FINAL/forged-run, fehlenden Parent, raw-derived Hash,
fehlende Anchor-/Filename-Bindung, Windows-Junction und geloeschten
Predecessor. Der Competitor-Destination-Race war bereits korrekt.

Die Root Causes sind im Author-Scope korrigiert. `verify_capture` wiederholt nun
das vollstaendige v1-Schema und saemtliche Creation-Invarianten, rekonstruiert
alle raw-abgeleiteten Felder, verlangt Filename==capture_id und prueft jede
Predecessor-Existenz, jeden Key und jede Chain-Regel erneut. Intrinsic
`ELIGIBLE` wird nur mit einem extern uebergebenen Manifest-SHA256 aus einem
separaten Operation Ledger `READY`; Export und jede Chain-Parent-Pruefung
verlangen gueltige Anchors. Selbsthashes sind nur Self-Consistency, keine
Tamper-Resistance. PENDING->FINAL ist nur eine neue Capture mit echter
Finalitaet und neuem Anchor, niemals ein Edit alter Daten.

POSIX nutzt dir-fd/no-follow; Windows nutzt handle-relative NT-Open-/Link-
Operationen mit Reparse-Ablehnung und ohne unsicheren Fallback. Der erste
Windows-Ansatz scheiterte mit `WinError 32`; der zweite, handle-relative Ansatz
besteht. **15 Collector-Tests PASS** decken Rehash-/Schema-/Hash-Manipulation,
externe Anchors, fehlende Parents, Windows-Junction Read/Write und
Competitor-Preservation ab. Die POSIX-Symlink-Regression ist implementiert,
auf diesem Windows-Host aber nicht ausgefuehrt und vor Pi-Aktivierung nachzuholen.
Runbook/Research dokumentieren externe Ledger- und Plattformgrenzen. Zusaetzlich
bestehen die unveraenderten 10 BKL-040- und 5 Tooling-Tests, anchored CLI und
Missing-Anchor-Rejection; Graph 216/1.357 mit 0 uncovered BEH/nur CHG-004,
Backlog 6 und diff-check PASS mit LF/CRLF-Hinweis. Kein
Produktcode, Pi, Provider, Deploy, Commit oder Push; BKL-040 bleibt blocked,
Marker BKL-042, kein BEH/Operations-ID. Same-reviewer Verifikation steht noch
aus. Commit-Entwurf bleibt `Add prospective feed-in archive collector`.

## Owner-Summary Final (Author/Registrar, 2026-11-13)

Der Final-Abschnitt desselben Reviewers wurde selbst gelesen: **PASS**,
BKL041-01/02 explizit closed, keine actionable findings. **BKL-041 ist unter
CHG-071 als lokale Collector+Runbook-Unit geschlossen und aus BACKLOG entfernt.**
Marker BKL-042 bleibt unveraendert; offene Rows sind exakt BKL-002/040 blocked
und BKL-003/005/023 open. BKL-040 bleibt blocked, kein BEH und keine
Operations-Folge-ID.

Final bestehen **15 Collector- + 10 unveraenderte BKL-040- + 5 Tooling-Tests**,
anchored CLI und Missing-/Wrong-Anchor-Rejection. Der frische Graph hat
**215 Knoten/1.349 Kanten**, 0 uncovered BEH und nur CHG-004 als Orphan;
Backlog-Query 5. Artifact-impact bleibt auf Scripts, kleine Fixtures,
Research/Runbook, Handoff/Review, Register/Generated und WORKLOG begrenzt;
beide HTMLs bleiben unveraendert. Externe Ledger-Authentizitaet/Access-Control
und ein erfolgreicher target-POSIX-Symlink-Test sind weiterhin verbindliche
Gates vor jeder separaten Owner-Pi-Aktivierung. Diese ist nicht freigegeben.
Actual Dauer M wie geschaetzt, Serverkosten EUR 0, Token/EUR actual nicht
metered. Kein Pi/Provider/Produkt/Deploy/Commit/Push. Commit-Entwurf:
`Add prospective feed-in archive collector`.
