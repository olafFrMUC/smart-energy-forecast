# BKL-041 minimal prospective realized-feed-in archive

Date: 2026-11-12
Role: Author/Registrar
Status: **CLOSED under CHG-071 after same-reviewer final PASS; BKL041-01/02 closed**
Change: CHG-071

## 1. Decision and evidence boundary

The Owner approved only a local, standard-library, manual one-shot collector and
its contract tests, research record, runbook and a separate Pi activation
proposal. This unit performs no Pi or production HTTP request, timer/daemon,
deployment, model fit, provider bulk/backfill, account/paid call, database
operation, scheduler change, commit or push. The active model and the BKL-040
harness are unchanged.

The frozen scope is exactly:

- target: `solar`, meaning Energy-Charts **public net electricity production**;
- family: `de-solar-utc-15m-fixed-1h-v1`;
- UTC issue cadence: one hour;
- fixed horizon: one hour, so `delivery_start - issue_time = 1h`;
- delivery interval: 15 minutes, `[delivery_start, delivery_end)`;
- predictor contract: exactly the manually captured unchanged `baseline` and one
  original Open-Meteo Single-Runs `weather` payload;
- label contract: one Energy-Charts v2 `public_power` interval and an immutable
  observation/revision chain.

This is realized-feed-in archive tooling only. It supplies no measured
curtailment, available-generation, causal, forecast-skill or data-readiness
claim. Synthetic ELIGIBLE plus an externally anchored READY verification means
only that the local contract path is executable, not that a real source
satisfies BKL-040. **BKL-040 remains blocked on actual data.**

## 2. Bounded official source evidence

Exactly three targeted official attempts were used per provider. No account,
credential, paid endpoint or bulk request was used. The bounded Energy-Charts
response was source-contract evidence only; its raw payload was not committed
and no experiment row or metric was produced.

### 2.1 Open-Meteo: original run and predictor availability

| Attempt | Official source | Supported finding | Remaining gap |
|---|---|---|---|
| OM-1 | https://open-meteo.com/en/docs | `models` selects a model. The normal forecast stitches each new run into the latest-available initialization. `generationtime_ms` is response-generation performance time in milliseconds, not an initialization timestamp. The documented JSON shape contains valid-time arrays and units. | The normal response does not establish the original model run needed here. Latest-initialized/stitched output is not accepted. |
| OM-2 | https://open-meteo.com/en/docs/historical-forecast-api | Historical Forecast stitches the first hours of runs. Single Runs instead preserves each complete run and selects it by UTC initialization with `run=...`; it is the appropriate contract for a fixed original run. | No per-variable actual `available_time` response field is documented here. |
| OM-3 | https://open-meteo.com/en/docs/previous-runs-api | Previous Runs uses fixed lead-time offsets; the documentation again distinguishes Single Runs with initialization datetime and all forecast hours. | Fixed lead-time offsets do not replace the selected original run. Actual provider ingestion/publication time remains unexposed. |

The collector therefore preserves the exact Single-Runs request endpoint and
requires its `models=icon_d2`, `hourly=shortwave_radiation` and `run` parameters
to agree with the metadata. It derives only an **archive-local** run ID
`open-meteo:<model>:<verified run parameter>`. This is not presented as an
upstream response field. The operator must record `weather.available_time` as
the actual observed response-availability time. It is evidence that the payload
was available then, not the original initialization or earliest provider
publication. ELIGIBLE additionally requires that time to be no later than the
baseline issue time. A response observed only after issue cannot be used as an
as-issued predictor.

Open-Meteo usage rights depend on the actual usage context. The fixture uses no
external data. A real capture must carry its applicable licence/attribution in
metadata; this unit does not assert a universal reuse right.

### 2.2 Energy-Charts: publication, revision and finality

| Attempt | Official source | Supported finding | Remaining gap |
|---|---|---|---|
| EC-1 | https://api.energy-charts.info/openapi.json | `/v2/public_power` is public net production in MW. v2 supplies local-offset interval-start timestamps, `resolution`/`interval_minutes`, series values, `generated_at`, `available_from`, `available_until` and licence. Unless otherwise stated, data are CC BY 4.0 with Energy-Charts.info attribution. | The schema has no `published_at`, `final_at`, provider `revision_id` or finality rule. `available_from/until` describe coverage at generation time. |
| EC-2 | Bounded `/v2/public_power?country=de&start=2026-11-11T00:00Z&end=2026-11-11T00:15Z` | The response contained two 15-minute records, `unit=MW`, `resolution=PT15M`, `solar` values, `generated_at=2026-11-12T23:55:41+01:00`, availability bounds and `CC BY 4.0 ... attribution: energy-charts.info`. | The observed response likewise had no publication/finality/revision fields. Response generation and retrieval do not repair that gap. |
| EC-3 | https://energy-charts.info/publishing-notes.html | No textual content was returned; this is a failed evidence attempt and supports no semantics claim. | Publication lag, correction/revision policy, finality and point-in-time reconstruction remain unresolved. No fourth attempt was made. |

Consequently a current real Energy-Charts label must be archived as
`finality_status=PENDING`, `final_at=null`; `published_at` is also null unless
actual source evidence supplies it. `generated_at`, HTTP retrieval, first-seen
and last-seen times are never substituted for either field. A later FINAL
transition requires genuine externally validated publication/finality metadata,
which this bounded source review did not obtain. The collector supports that
future contract without claiming that the current provider supplies it.

## 3. Versioned archive and manifest v1

The runtime layout is deliberately small and contains no database:

```text
research/data/prospective-feed-in-archive/
├── fixtures/valid-minimal-v1/
│   ├── capture.json          # synthetic metadata
│   ├── weather.json          # synthetic Open-Meteo-shaped payload
│   ├── baseline.json         # synthetic future manual baseline input
│   └── label.json            # synthetic Energy-Charts-v2-shaped payload
└── v1/captures/              # created only by an actual manual run
    └── cap-<24 hex>.json     # one atomic envelope, manifest + exact raw texts
```

No runtime capture is committed by this unit. The four small fixtures are
synthetic contract evidence. Raw response bytes must be UTF-8 JSON. Their exact
decoded text is embedded in the envelope, so encoding that text as UTF-8
reproduces the hashed input bytes; canonicalization never replaces the raw text.

Every manifest has `schema_version=prospective-feed-in-archive-v1` and contains:

| Area | Frozen fields and semantics |
|---|---|
| Identity | `capture_id`, `target`, full `family`, `issue_time`, `delivery_start/end`, `horizon_hours`, `collected_at` |
| Weather | provider/endpoint, `model`, verified request `run` as `initialization`, archive-local `run_id`, actual observed `available_time`, shortwave value/unit, raw SHA256, licence/attribution |
| Baseline | `version`, `run_id`, `input_sha256`, canonical `prediction_sha256`, actual `available_time`, selected MW value, raw SHA256, provenance/licence |
| Label | provider/endpoint, `published_at`, `finality_status`, actual `final_at` or null for PENDING, `revision_id`, `first_seen_at`, `last_seen_at`, `previous_capture_id`, selected MW value, `source_generated_at`, raw-label SHA256, licence/attribution |
| Self-consistency | SHA256 for all three exact raw payloads and `manifest_sha256` over canonical manifest content excluding that self-field; these unkeyed hashes detect inconsistency, not malicious rehashing |
| Boundary | input kind (`synthetic`, `source_contract` or `real`), explicit retrieval/generated-at non-finality semantics, intrinsic `experiment.status` (`ELIGIBLE` or `NOT_READY`) and reasons |

All normalized timestamps are UTC ISO 8601 with `+00:00`. Input may use another
explicit ISO offset. Naive provider timestamps are accepted only for the
Open-Meteo valid-time array when `utc_offset_seconds=0`; original run, issue,
availability, publication and finality timestamps must always carry a timezone.

`revision_id` is an archive-local SHA256 of `(target, delivery_start, realized
MW)`. It is not a claimed provider revision identifier. This avoids creating a
new semantic revision merely because response `generated_at` changes, while the
separate exact raw-label hash still distinguishes every observation. A changed
label value creates a new revision. The capture ID additionally binds the full
key, all raw hashes, availability/finality and observation-chain fields.

### Create-only and revision rules

- Each capture is written to a temporary file in the secured destination,
  flushed and `fsync`ed, then published with an atomic no-clobber hard link.
  The operation fails if the destination exists; it never overwrites. The
  temporary name is removed afterward. An unsupported/failing native operation
  aborts without a final or staging capture.
- POSIX opens every archive component with directory-handle-relative
  `O_DIRECTORY|O_NOFOLLOW`; file reads, random temporary creation, link and
  unlink use the pinned captures directory FD. Windows uses standard-library
  `ctypes` NT calls with `FILE_OPEN_REPARSE_POINT` for every component and file,
  rejects `FILE_ATTRIBUTE_REPARSE_POINT`, and performs creation and
  `FileLinkInformation` relative to the captures handle. No absolute-path or
  reparse-following fallback exists. Renaming a directory after its handle is
  open cannot redirect handle-relative reads or writes.
- The Windows path does not rely on a lexical prefix or a check/use-only
  `resolve()` call. A competitor winning destination creation receives
  `FileExistsError`; its bytes are preserved and the staging file is removed.
  Native unsupported/error paths fail closed as `unsafe_archive_path`.
- Repeating the same input returns `FileExistsError`; the prior envelope remains
  byte-identical. There is no update, delete, reorder or rewrite interface.
- A later observation names `previous_capture_id`. The previous capture must
  verify with its own external anchor and have the same frozen key and
  nondecreasing observation time. Verification repeats these checks rather than
  trusting creation-time results.
- For the same semantic revision, first-seen is immutable; known publication and
  final timestamps cannot be mutated. PENDING may become FINAL only in a newly
  created capture with genuine finality metadata, a linked predecessor and a
  new external anchor. Editing an old PENDING envelope is never a transition.
  FINAL cannot become PENDING.
- A changed value creates a new revision with a new first-seen observation and a
  link to its predecessor. Earlier raw payloads and manifests remain untouched.
- `source_contract` captures are always NOT_READY even if metadata says FINAL.

### External operation-ledger trust anchor

Recomputed manifest/self-hashes are **self-consistency only, not tamper
resistance**. Every ELIGIBLE verification, every export and every predecessor
accepted into a chain therefore requires an independently supplied expected
manifest SHA256. The caller obtains it from a separate append-only operation
ledger outside the editable capture envelope and preferably outside the archive
write domain. The collector prints `operation_anchor` at creation; the operator
must record that value independently before calling anchored verify/export.

The anchor binds the accepted manifest identity. It does not prove provider
finality, source authenticity or the honesty of an operator who edits both the
envelope and the expected-anchor input. Ledger authenticity, access control,
append-only retention and availability are explicit external trust boundaries.
An absent, malformed or mismatched anchor rejects READY/export. An unanchored
PENDING capture may receive a self-consistency-only verification, but it cannot
be READY or exported. Chain verification requires anchors for all predecessors.

## 4. Readiness boundary and collector interface

`create_capture` rejects missing model/run/initialization, baseline run/version/
input hash, issue, availability and observation metadata. It validates the
horizon, exact interval, source shape, units, target, hashes and temporal order.
It archives PENDING labels but marks them NOT_READY. Intrinsic ELIGIBLE requires:

1. FINAL label with real `published_at <= final_at <= last_seen_at`;
2. original initialization no later than issue;
3. weather and baseline `available_time <= issue_time`;
4. valid frozen key, source payloads, values and hashes;
5. no `source_contract_only` evidence boundary.

`verify_capture` requires the explicit archive root and repeats the complete v1
schema and all creation invariants. It reconstructs the entire manifest from
raw bytes plus declared metadata and compares every field, including all
raw-derived hashes, run IDs, values, prediction hash and source metadata. It
also requires `filename == verified capture_id`, recomputes readiness and
revalidates every predecessor's anchor, existence, key and chain rules. These
checks reject forged content even when an attacker recomputes all self-hashes;
the independent anchor separately binds the accepted manifest.

An anchored ELIGIBLE result is reported as READY. Without a valid external
anchor there is no READY and no export. `export_bkl040_row` additionally refuses
every NOT_READY capture and otherwise emits exactly the unchanged BKL-040 row
fields, including exactly `baseline` and `weather` availability, both run IDs,
publication/finality/revision and MW values.

The focused test also passes finality-less and `final_at=null` rows directly to
the existing BKL-040 harness with both fit functions mocked. Both variants abort
before either fit. Thus pending labels cannot leak through the archive exporter
or the existing readiness boundary. No BKL-040 file was modified.

## 5. Fail-first and validation evidence

Command:

```text
python -B scripts/test_prospective_feed_in_archive.py
```

Before the collector existed, the initial tests failed at import with
`ModuleNotFoundError`. For BKL041-01/02, six new review regressions first
reproduced the old defects as `.........FFFFFF`: rehashed PENDING-to-FINAL and
forged run, missing parent, raw-derived prediction hash, external-anchor/
filename binding, Windows junction and deleted predecessor were accepted. The
competitor destination race already preserved the competing file. The first
Windows handle-pinning implementation then failed with `WinError 32`; instead
of weakening confinement, the second attempt moved to handle-relative NT open/
link operations. Final result: **15 tests PASS** on Windows, including the
junction write/read regressions. The POSIX symlink regression is implemented
and runs on supported POSIX systems; it was not executed on this Windows host.

| Case | Executable evidence |
|---|---|
| Duplicate/overwrite | Second identical capture raises `FileExistsError`; original bytes and one-file count unchanged |
| Atomic failure | Injected platform link error leaves no final JSON or `.tmp-*` artifact |
| Missing metadata | Missing original weather run, weather/baseline availability and baseline run are rejected with no capture |
| Pending versus final | PENDING archives as NOT_READY and export raises `label_not_final`; a genuine new FINAL capture with parent and new anchors exports; the old capture is unchanged |
| Immutable revisions | FINAL-to-PENDING regression is refused; changed value appends a new revision; repeat observation preserves first-seen; predecessor bytes unchanged |
| Hashes and reconstruction | Stale raw/manifest hashes, a rehashed forged run, zero prediction hash, extra schema field and invalid finality order are rejected |
| Rehashed finality | Recomputed PENDING-to-FINAL self-hashes fail against the original external anchor and cannot export |
| External anchors and chain | Missing/wrong anchor, filename/ID mismatch, missing predecessor anchor/file and deleted predecessor are rejected |
| Path confinement | Windows junction write and read probes reject reparse components and leave the outside directory empty; POSIX uses the analogous symlink test |
| Destination race | Competitor bytes survive, `FileExistsError` is returned and no staging file remains |
| Valid minimal fixture | Intrinsic ELIGIBLE, externally anchored verification READY, exact solar/family/MW/run/availability/hash fields and valid BKL-040 row |
| Existing BKL-040 gate | Null and missing `final_at` both abort with `fit_affine` and `fit_error_mean` uncalled |

A real CLI smoke completed anchored `capture`, `verify` and `export-row` for the
synthetic fixture; omitting the anchor returned `external_anchor_required`. Its
temporary `synthetic-cli-smoke` archive was removed. No real provider capture
was created. Final register/tooling/graph results are recorded in CHG-071 and
the handoff.

## 6. Exact manual local runbook

Run all commands from `apps/smart-energy-forecast`. The collector never performs
HTTP. Provider capture and baseline export are separate manual preparatory steps,
not actions performed by this unit.

### 6.1 Synthetic contract smoke

```text
python -B scripts/prospective_feed_in_archive.py capture --metadata research/data/prospective-feed-in-archive/fixtures/valid-minimal-v1/capture.json --weather research/data/prospective-feed-in-archive/fixtures/valid-minimal-v1/weather.json --baseline research/data/prospective-feed-in-archive/fixtures/valid-minimal-v1/baseline.json --label research/data/prospective-feed-in-archive/fixtures/valid-minimal-v1/label.json --archive research/data/prospective-feed-in-archive/synthetic-smoke
```

Record the printed `operation_anchor.expected_manifest_sha256` as
`<manifest-sha256>` in a separate append-only operation ledger, not merely in
the envelope or this shell history. Then use the printed capture ID and the
independent ledger value:

```text
python -B scripts/prospective_feed_in_archive.py verify research/data/prospective-feed-in-archive/synthetic-smoke/v1/captures/<capture-id>.json --archive research/data/prospective-feed-in-archive/synthetic-smoke --expected-manifest-hash <manifest-sha256>
python -B scripts/prospective_feed_in_archive.py export-row research/data/prospective-feed-in-archive/synthetic-smoke/v1/captures/<capture-id>.json --archive research/data/prospective-feed-in-archive/synthetic-smoke --expected-manifest-hash <manifest-sha256> --partition training --negative-price false
```

Omitting `--expected-manifest-hash` must reject ELIGIBLE verification/export.
The exact second capture invocation is expected to refuse overwrite. Use a
fresh smoke root for another smoke run. Synthetic READY is contract evidence,
not experiment input for a real fit.

### 6.2 One real manual capture, after separate authorization

1. Select one original `icon_d2` run and obtain one bounded Single-Runs response
   with `models=icon_d2`, `hourly=shortwave_radiation`, `run=<actual UTC run>` and
   UTC timestamps. Save the unmodified response as `weather.json`. Record actual
   observed response availability, never `generationtime_ms`, as
   `weather.available_time`.
2. Save a future manual unchanged-baseline capture as `baseline.json` with
   `baseline_version`, `baseline_run_id`, actual `issued_at`, actual input
   SHA256, the interval prediction list, provenance and licence. Record actual
   baseline availability in metadata. `issue_time` must equal `issued_at`, and
   both predictors must already be available then.
3. Save the exact bounded Energy-Charts v2 response containing the same 15-minute
   solar interval as `label.json`. Record first/last observation times. With the
   currently verified provider contract use:

   ```json
   {
     "published_at": null,
     "finality_status": "PENDING",
     "final_at": null,
     "previous_capture_id": null
   }
   ```

   Do not use `generated_at`, retrieval time or `available_until` as publication
   or finality. Later revisions/observations set the actual previous capture ID.
4. Copy `fixtures/valid-minimal-v1/capture.json` to a local, noncommitted inbox
   and replace all synthetic values with the actual target/family, request,
   availability, observation and applicable licence metadata. Keep the one
   target/family unchanged. Supply `label.endpoint` and source licence from the
   actual response. The archive root and every ancestor must be ordinary local
   directories, never symlinks/junctions/reparse points; native failure stops
   the capture.
5. Create exactly one local envelope (Windows paths shown). For a capture with a
   predecessor, additionally pass every chain anchor as repeated
   `--anchor <capture-id>=<manifest-sha256>` arguments from the external ledger:

   ```text
   python -B scripts/prospective_feed_in_archive.py capture --metadata C:\capture-inbox\capture.json --weather C:\capture-inbox\weather.json --baseline C:\capture-inbox\baseline.json --label C:\capture-inbox\label.json --archive research/data/prospective-feed-in-archive
   ```

6. Immediately record the new `operation_anchor.expected_manifest_sha256` in the
   independent operation ledger. Verify with that external value and any parent
   anchors:

   ```text
   python -B scripts/prospective_feed_in_archive.py verify research/data/prospective-feed-in-archive/v1/captures/<capture-id>.json --archive research/data/prospective-feed-in-archive --expected-manifest-hash <manifest-sha256> --anchor <previous-capture-id>=<previous-manifest-sha256>
   ```

   Omit `--anchor` only for a root capture. A later PENDING-to-FINAL transition
   creates a new capture and new ledger entry; never edit the old envelope.
7. Treat `CREATED + NOT_READY/label_not_final` as successful immutable archival,
   not data readiness. Do not call `export-row` for that capture. Only a later
   genuinely FINAL, ELIGIBLE and externally anchored READY capture may be
   exported, using the same `--archive`, `--expected-manifest-hash` and required
   `--anchor` arguments. A single exported row is not a complete BKL-040
   experiment manifest; no fit is part of this runbook.
8. On any validation/native/atomic error, stop and preserve the exact error. Do
   not rename fields, infer missing timestamps, bypass a reparse error or
   overwrite an earlier capture.

## 7. Separate Pi activation proposal — not approved or activated

This is an operations proposal only, with no new operations ID and no action:

- **Cadence:** at the fixed hourly baseline origin, capture the selected original
  weather run and unchanged baseline once. After each 15-minute delivery, poll
  the label only at bounded Owner-selected offsets (proposal +1h, +6h, +24h and
  +72h), recording every distinct observation without backfill. Respect current
  provider rate limits and `Retry-After`. Stop polling only under a separately
  evidenced finality rule; absence of finality stays PENDING. This cadence is not
  a calibration schedule and does not trigger fitting.
- **Storage:** use an independent research directory such as
  `/var/lib/sef-research/prospective-feed-in-archive/v1/captures`, outside the
  product SQLite database, runtime forecast store and active-model paths. Apply
  restrictive filesystem permissions and retain the exact raw payloads. Keep
  the operation ledger in a separately integrity-controlled append-only store.
  Do not put credentials in manifests, anchors or fixture files.
- **Atomic sync:** create and anchor locally first; transfer to a same-filesystem
  staging name, verify byte SHA256 after transfer, then publish with a
  no-clobber handle-relative hard link. Transfer the operation-ledger entry
  independently and require it at destination verification. Never use
  `rsync --delete`, in-place replacement, a latest-only file or an envelope's
  self-hash as its own anchor. A failed transfer leaves prior captures untouched.
- **Path verification:** before any POSIX activation, run the focused suite on
  the target, including its real symlink regression. Continue to use
  `dir_fd`/`O_NOFOLLOW`; do not replace it with lexical path checks. Windows
  activation requires the native NT regression suite, including junctions.
- **Rotation:** rotate only whole closed, verified monthly archive volumes to a
  read-only research location with a signed/hash-checked inventory and their
  independent ledger chain. Never rotate by deleting revisions or rewriting
  first/last-seen chains. Retention/deletion requires separate Owner approval
  and licence review; none is assumed.
- **Calibration isolation:** do not change `SEF_CALIBRATION_SCHEDULE_ENABLED`,
  the existing scheduler, active model, forecast/health endpoints or product
  provider code. The proposal uses a separately approved manual/operations
  trigger only after review, not a daemon installed by BKL-041.
- **Rollback:** disable the separate capture trigger and sync, preserve the
  immutable archive and external ledger for audit, and leave the product
  scheduler and active model untouched. No database rollback or model
  restoration is involved because this proposal writes neither.

Actual Pi activation remains blocked pending same-reviewer PASS, an Owner
operations decision, source finality evidence, a checked licence/rate contract
and a successful target-POSIX security regression. This unit activates nothing.

## 8. Artifact impact, abort and remaining gaps

Artifact impact is limited to the two named scripts, four small synthetic
fixtures, this research record, BKL-041/CHG-071/STATE/generated registers,
handoff/review and WORKLOG. There is no BEH, product/runtime/provider ingestion,
API/UI/configuration/deployment or observable-production-behaviour change.
Both untracked HTML files and all CHG-069/070 artifacts are preserved.

Remaining exact gaps are Energy-Charts publication/finality/revision semantics,
actual earliest Open-Meteo predictor availability, context-specific weather
reuse terms, and enough real anchored READY intervals for any later experiment.
External ledger authenticity/availability and target-POSIX regression evidence
remain operational trust boundaries. Self-consistency hashes are not called
tamper resistance. Same-reviewer final verification is PASS, explicitly closes
BKL041-01/02 and leaves no actionable findings; BKL-041 is therefore closed
and removed from BACKLOG. BKL-040 remains blocked. Actual duration is M as
estimated, server cost EUR 0 incremental; token/EUR actual is not metered.
