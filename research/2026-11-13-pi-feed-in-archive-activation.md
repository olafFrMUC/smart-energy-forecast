# BKL-042 Phase A: Pi prospective feed-in archive activation preflight

Date: 2026-11-13
Role: Ops Author/Registrar
Change: CHG-072 (uncommitted)
Status: **BLOCKED AFTER INDEPENDENT PLAN PASS; NOT CLOSED; PHASE C FORBIDDEN**

## 1. Decision and non-action boundary

The Owner authorized an initial manual Pi operation, subject to the Phase-A
compatibility/no-fit gates and an independent plan review. Phase A finds two
independent hard blockers:

1. **BASELINE/WEATHER LINEAGE INCOMPATIBLE.** The productive solar baseline uses
   the normal Open-Meteo forecast for six regions and a weighted radiation/cloud
   calculation. The BKL-041 collector instead accepts exactly one `icon_d2`
   Single-Runs shortwave payload. An unrelated Single-Runs ID or payload must not
   be attached to the productive baseline.
2. **NO-FIT PROOF FAILED.** On a refresh, `LiveForecastRuntime.get()` calls
   `self.recalibration.run(...)` regardless of the scheduler-enabled flag. Both
   production `/health` and `/api/v1/forecast` can reach that refresh through
   `current_bundle()` precisely when the scheduler is disabled. The durable
   recalibration ledger records and guards runs; it does not prevent this call.

The only valid Phase-C execution decision for the reviewed `57c7697` baseline is
therefore **STOP BEFORE PULL, DIRECTORY CREATION OR CAPTURE**. There was no
baseline, forecast, health, weather or label capture; no production HTTP request;
no fit; no pull/deploy; no Pi file/directory creation; no POSIX test on Pi; no
timer/daemon; no scheduler/database/model/configuration change; and no commit or
push. This is not a successful activation and creates no real archive envelope,
operation anchor, READY row or BKL-040 data readiness.

The detailed post-gate procedure below is an exact operations reference for the
independent reviewer. It is **currently unreachable and must not be executed**
under BKL-042. It is not permission to change the target SHA, product runtime,
collector, scheduler or source contract. Resolving either blocker requires a
separately Owner-authorized and reviewed change; no new BKL/BEH/operations ID is
registered here.

## 2. Actual productive baseline compatibility

Evidence is from the local reviewed HEAD
`57c76976e7869eb852feaf4a0b1ce96a05fbdd5d`. A local
`git diff --exit-code 72a0d17..57c7697 -- src/backend/app` returned no diff, so
this application code is identical to the code at the current Pi HEAD.

| Product evidence | Actual behavior | Collector requirement | Verdict |
|---|---|---|---|
| `src/backend/app/adapters.py:101-118` | For every entry in `REGION_COORDINATES`, request `https://api.open-meteo.com/v1/forecast` with four hourly variables, daily sunrise/sunset and no `models` or `run` parameter. | `scripts/prospective_feed_in_archive.py:218-229` requires `single-runs-api.open-meteo.com/v1/forecast`, one `models` value and one verified `run`. | **FAIL** |
| `src/backend/app/calibration.py:13-20` | Six regions: `de_coast`, `de_inland_north`, `de_east`, `de_west`, `de_south`, `offshore`, with weights. | One Open-Meteo payload with `hourly=shortwave_radiation` and one delivery value. | **FAIL** |
| `src/backend/app/calibration.py:53-95` | Solar prediction selects nearest samples per region, weights radiation and cloud cover, applies seasonal daylight, calibration scale/monthly factor and capacity. | `parse_weather` selects one shortwave value; it cannot represent cloud cover, six regional runs or their availability. | **FAIL** |
| `src/backend/app/runtime.py:517-535` | The live forecast uses `OpenMeteoLiveAdapter`, possibly cached for four hours, and passes its complete regional weather to `WeeklyForecaster`. | The archive must bind the exact original predictor lineage and actual availability used by that forecast. | **FAIL** |

The normal forecast's stitched/default model output cannot be renamed an
`icon_d2` original run. Selecting one region or replaying a separate Single-Runs
request would be a different predictor, not a capture of the frozen production
baseline. Six Single-Runs calls would also not match the collector schema and
are expressly not proposed as a workaround.

A further readiness limitation is preserved: production `issued_at` is rounded
to the current UTC hour, while the HTTP response becomes observable after
forecast generation. A real response-observation time must not be rewritten to
the logical issue time merely to satisfy `baseline.available_time <= issue_time`.
PENDING archival would still be possible in an otherwise compatible system, but
this timestamp distinction cannot be used to manufacture BKL-040 eligibility.

**Compatibility verdict: BLOCKED.** No source or Pi request is needed to remove
this direct code-level contradiction.

## 3. No-fit proof and production endpoint decision

### 3.1 Call-path evidence

- `src/backend/app/service.py:89-95`: when the scheduler is absent or disabled,
  `current_bundle()` calls `app.state.runtime.get()`.
- `src/backend/app/service.py:97-117`: both `/health` and
  `/api/v1/forecast` call `current_bundle()` before returning data.
- `src/backend/app/runtime.py:510-540`: a cache miss or forced refresh obtains
  weather and market data, writes their observations, and at line 532 calls
  `self.recalibration.run(calibration_day, issued, ...)` before forecast
  generation. This call is not conditional on `CalibrationScheduler.enabled`.
- `src/backend/app/runtime.py:125-139,181-214`: the orchestrator acquires a
  lease and invokes each family guard when that family is not terminal. Those
  guards include the renewable/load-price/CO2 fitting paths. A completed current
  run could return idempotently, but a cache-hit or completed-run assumption is
  not durable proof for a future request.
- `src/backend/app/runtime.py:353-375,408-448`: the environment flag controls
  the scheduler thread and its polling loop, not the direct recalibration call
  in `LiveForecastRuntime.get()`.

### 3.2 Ledger/active-version interpretation

The persisted `recalibration_runs`, family results, active versions and lease /
fencing evidence can show what happened and make completed runs idempotent.
They cannot prove that the next HTTP request will not refresh, create an
incomplete/new run, or enter a fitting guard. Previously captured health showing
`enabled=false`, `alive=false` or a released lease is therefore not a no-fit
guarantee. Inspecting current health would itself enter the suspect path.

**No-fit verdict: BLOCKED. Baseline capture is forbidden and was not attempted.**
No forecast or health endpoint was called, no refresh was triggered, and no Pi
SQLite/model state was read or changed. There is consequently no capture ID,
raw hash, external anchor or PENDING envelope to report.

## 4. Bounded official source evidence and label semantics

### 4.1 Open-Meteo

BKL-042 made **zero new Open-Meteo requests**. It reused the three already
recorded official BKL-041 attempts (normal docs, Historical Forecast/Single
Runs, Previous Runs) and checked the actual product code above. Those attempts
support a verified Single-Runs `run` parameter but no explicit provider
`available_time` field. They do not establish that the productive default blend
uses `icon_d2` or any particular original run. The observed response retrieval
time remains availability evidence only, never initialization/finality.

### 4.2 Energy-Charts

Exactly **one new targeted official request**, BKL042-EC-1, fetched
`https://api.energy-charts.info/openapi.json`. No second or third attempt was
needed. It established:

- `/v2/public_power` is public net electricity production in MW; response
  timestamps denote the beginning of each interval.
- The selected contract must use `country=de`, `resolution=PT15M`,
  `interval_minutes=15`, the `solar` series and exactly the selected delivery
  interval.
- Unless stated otherwise, data are CC BY 4.0 with Energy-Charts.info
  attribution. The actual response `license` must still be preserved verbatim.
- Requests are limited per client IP **and per endpoint** using a token bucket.
  The documented default is 2 requests/minute with burst 4; `/v2` inherits its
  v1 counterpart's limit. Limits may dynamically be lower under server load.
  HTTP 429 supplies `Retry-After`, which clients must honor; responses should be
  cached. Commercial higher limits are irrelevant and were not requested.
- The response schema still has no `published_at`, `final_at`, provider revision
  ID or finality rule. `generated_at`, `available_from/until`, retrieval and
  first/last-seen times do not establish publication or finality.

Thus any eventual real label must have `published_at=null` absent actual source
evidence, `finality_status=PENDING`, `final_at=null` and
`previous_capture_id=null` for the first capture. READY/export remains
forbidden. No label endpoint was called in Phase A.

### 4.3 Request/attempt accounting

| Question/path | Attempts used | Result |
|---|---:|---|
| Product baseline/weather compatibility | 1 bounded local code inspection plus local cross-SHA diff; 0 provider calls | Hard incompatibility |
| Production no-fit | 1 bounded local call-path inspection; 0 production calls | Hard no-fit gap |
| BKL-042 Energy-Charts source/licence/rate/finality | 1 official OpenAPI fetch | Rate and licence proven; finality unresolved |
| BKL-042 Open-Meteo source semantics | 0 new; three prior BKL-041 attempts reused | No productive original-run lineage |
| Pi first contact | 1 SSH session containing only the three required Git commands | PASS, read-only |
| Production forecast/health | 0 | Forbidden by failed no-fit gate |
| Real weather/label capture | 0 | Forbidden by failed compatibility gate |
| Target-POSIX execution | 0 on Pi | Deferred to Phase C, now unreachable |

All paths remain within the maximum of three targeted attempts per question.

## 5. Pi Git preflight

The first and only Pi contact was one read-only SSH session to
`your-user@raspberrypi.local`, using the existing key and
`/home/your-user/smart-energy-forecast`. It ran only `git remote -v`, `git log -1`
and `git status` (with non-pager/no-optional-lock flags):

```text
origin  https://github.com/your-github-user/smart-energy-forecast.git (fetch)
origin  https://github.com/your-github-user/smart-energy-forecast.git (push)
72a0d174008f89312daf70be27b352d9ce779318 HEAD -> main, origin/main, origin/HEAD Document scenarios scheduler and capacity evaluation
## main...origin/main
```

The checkout is a real clone, clean, with no ahead/behind marker. Local and
origin HEAD are `57c76976e7869eb852feaf4a0b1ce96a05fbdd5d` (`Add prospective
feed-in archive collector`). No fetch/pull was performed on Pi; its reported
`origin/main` is only the remote-tracking state already present there. No
current runtime health is inferred from Git cleanliness. Prior persisted CHG-068
health remains historical evidence only and was not refreshed.

## 6. Exact Phase-C gate plan

### 6.1 Mandatory gate evaluation and current stop

The independent reviewer must evaluate gates in this order. A failure stops all
later steps; no reviewer or operator may skip a gate to obtain more evidence.

| Gate | Required evidence | Current result | Required action |
|---|---|---|---|
| C0 review | Independent `PLAN PASS` in `reviews/2026-11-13-bkl042-review.md` | Pending; blockers documented | Do not start Phase C |
| C1 lineage | Exact productive baseline weather model(s), original run(s), initialization(s), per-input availability and cloud/radiation/regional semantics are representable and bound to the frozen baseline | **FAIL** | **STOP** |
| C2 no-fit | Reviewed code plus durable current run/active-version evidence proves the one forecast and one health request cannot invoke any fitting path | **FAIL by direct call path** | **STOP; zero endpoint calls** |
| C3 target clone | Real clean clone, expected remote/start SHA, reviewed FF-only target `57c7697` | Git preflight PASS, deployment not done | Unreachable |
| C4 POSIX | Focused suite and real target symlink regression pass with no skip/failure/reparse escape | Not run on Pi | Unreachable |
| C5 external trust | Root-controlled separate archive/ledger paths, no symlink components, operator cannot write ledger, root recomputes and appends anchor | Not created | Unreachable |
| C6 bounded sources | One compatible original predictor capture, one forecast, one 15-minute label and at most one final health request; PENDING semantics | No capture authorized | Unreachable |

The exact Phase-C action under the present evidence is to record
`ABORT: C1 productive baseline/weather lineage incompatible; C2 production
endpoint no-fit proof absent` and perform no operation. There is no command to
run after that decision. In particular, `git pull`, `install -d`, test-created
Pi directories, HTTP capture and ledger creation are forbidden.

### 6.2 Post-unblock clone and test sequence (reference only)

Only if C0-C2 were affirmatively resolved within a separately approved/reviewed
scope would the following exact sequence apply. A different application target
SHA would invalidate the current handoff rather than being substituted here.

```bash
cd /home/your-user/smart-energy-forecast
test "$(git remote get-url origin)" = "https://github.com/your-github-user/smart-energy-forecast.git"
test "$(git rev-parse HEAD)" = "72a0d174008f89312daf70be27b352d9ce779318"
test -z "$(git status --porcelain)"
git pull --ff-only origin main
test "$(git rev-parse HEAD)" = "57c76976e7869eb852feaf4a0b1ce96a05fbdd5d"
test "$(git rev-parse origin/main)" = "57c76976e7869eb852feaf4a0b1ce96a05fbdd5d"
test -z "$(git status --porcelain)"
test "$(stat -c '%a' src/.env)" = "600"
test -f src/.env
docker volume inspect --format '{{.Name}}' src_sef-data
python3 -B scripts/test_prospective_feed_in_archive.py -v
python3 -B scripts/test_realized_feed_in_regime_experiment.py -v
python3 -B -m unittest discover -s tools -p 'test_*.py' -v
```

Do not rebuild/restart containers, print `.env`, alter the named volume or run
`tools/build_index.py` on Pi. Require 15 collector, 10 unchanged BKL-040 and 5
tooling tests. The verbose collector output must show
`ReviewRegressionTests.test_symlink_or_junction_archive_component_is_rejected`
as `ok`, not skipped; it creates only its own temporary POSIX symlink/tree and
must leave its outside target empty. Any failure, skip, unsupported native
operation or symlink/reparse escape aborts before archive creation. At most
three targeted diagnosis attempts are allowed for the POSIX question, with no
weakening of `dir_fd`/`O_NOFOLLOW` or lexical fallback.

### 6.3 Root-controlled archive and operation ledger (reference only)

Paths are outside the product clone, SQLite, forecast store and active models:

```text
/var/lib/sef-research/prospective-feed-in-archive/
/var/lib/sef-research/inbox/
/var/lib/sef-research-operation-ledger/entries/
/var/lib/sef-research-operation-ledger/append.lock
```

After C0-C4 PASS, root would create exactly:

```bash
sudo install -d -o root -g root  -m 0755 /var/lib/sef-research
sudo install -d -o root -g your-user -m 0750 /var/lib/sef-research/prospective-feed-in-archive
sudo install -d -o root -g your-user -m 0770 /var/lib/sef-research/prospective-feed-in-archive/v1/captures
sudo install -d -o root -g your-user -m 0770 /var/lib/sef-research/inbox
sudo install -d -o root -g root  -m 0700 /var/lib/sef-research-operation-ledger
sudo install -d -o root -g root  -m 0700 /var/lib/sef-research-operation-ledger/entries
sudo install -o root -g root -m 0600 /dev/null /var/lib/sef-research-operation-ledger/append.lock
```

Verify with `namei -l` on every path, `find -P` for symlink components and
`stat -c '%U %G %a %F %h %n'`; require root ownership of every directory, the
stated modes, a regular single-link lock file and no symlinks. As `your-user`,
`test ! -w /var/lib/sef-research-operation-ledger`,
`test ! -w /var/lib/sef-research-operation-ledger/entries` and
`test ! -w /var/lib/sef-research-operation-ledger/append.lock` must all
succeed. Only root publishes ledger entries. Group write on archive/inbox is the
capture-operator boundary; create-only collector behavior is not claimed to
protect against a malicious root or a filesystem operator manually deleting or
rehashing files. The independent root ledger, not an envelope self-hash, is the
accepted-manifest trust anchor. Root and host compromise remain outside the
threat boundary.

The operation inbox would contain exactly four UTF-8 JSON inputs and one capture
result: `capture.json`, `weather.json`, `baseline.json`, `label.json`, and
`capture-result.json`. No secrets, `.env`, database copy or model file is
permitted there.

### 6.4 Source payload and request budget (reference only)

1. Freeze one UTC `ISSUE_TIME` on the hourly origin cadence and one
   `DELIVERY_START=ISSUE_TIME+1h`; `DELIVERY_END=DELIVERY_START+15min`.
2. A compatible predictor capture must preserve the exact bytes and original
   model/run/initialization for **every weather input actually used** by the
   frozen baseline, plus actual observed availability. Under the current v1
   single-payload/single-run collector this is impossible, so no valid
   `weather.json` or weather metadata can be produced for this baseline. Do not
   substitute the unrelated `icon_d2` fixture/request.
3. At most one forecast request could create the unchanged-baseline raw input,
   and only after a real C2 no-fit proof. `baseline.json` must contain actual
   `baseline_version`, `baseline_run_id`, `issued_at == ISSUE_TIME`, a SHA256 of
   the explicitly defined canonical predictor input, the complete prediction
   list used for hashing, `provenance`, `licence`, and the selected delivery MW.
   Actual response availability goes in `capture.json`; no logical-issue or
   retrieval timestamp is invented.
4. At most one label request would be made after delivery, using the documented
   public endpoint and exactly one interval:

   ```text
   https://api.energy-charts.info/v2/public_power?country=de&start=<DELIVERY_START>&end=<DELIVERY_START>
   ```

   Preserve the exact response bytes as `label.json`, the actual full request as
   label endpoint, first/last observation and source `license`. Require exactly
   one `solar` value matching `DELIVERY_START`; extra/mismatched intervals abort
   rather than becoming a bulk capture. On 429 record `Retry-After` and stop the
   one-attempt operation; no immediate retry or repeated polling is allowed.
5. Metadata uses target `solar`, family `de-solar-utc-15m-fixed-1h-v1`, real
   `input_kind`, `published_at=null`, `finality_status=PENDING`, `final_at=null`,
   `previous_capture_id=null`. `generated_at` and retrieval are non-finality.
6. A fifth file must never be introduced into the collector input set. Compute
   SHA256 over exact `weather.json`, `baseline.json` and `label.json` bytes and
   preserve the values in the result/ledger evidence. The collector embeds exact
   raw text and computes canonical prediction/manifest hashes; canonicalization
   never replaces the raw payload.

The total post-unblock budget remains at most one forecast, one health, one
selected original-weather capture and one label attempt, with no backfill,
account/paid call, repeated polling or recurring job. The present failed C1/C2
budget consumption is zero and cannot be increased to work around the gates.

### 6.5 Create, root-anchor and verify (reference only)

Only after all prior gates and payload validation:

```bash
cd /home/your-user/smart-energy-forecast
python3 -B scripts/prospective_feed_in_archive.py capture \
  --metadata /var/lib/sef-research/inbox/capture.json \
  --weather /var/lib/sef-research/inbox/weather.json \
  --baseline /var/lib/sef-research/inbox/baseline.json \
  --label /var/lib/sef-research/inbox/label.json \
  --archive /var/lib/sef-research/prospective-feed-in-archive \
  > /var/lib/sef-research/inbox/capture-result.json
cat /var/lib/sef-research/inbox/capture-result.json
```

Exactly one invocation is permitted. The second command only displays the
result and never captures again; any validation/native/atomic error aborts
with no retry. Require `CREATED`,
`experiment.status=NOT_READY` with `label_not_final`; the printed path must be
`/var/lib/sef-research/prospective-feed-in-archive/v1/captures/<capture-id>.json`.

Before anchored verify, the root operator independently reads the new envelope
with no-follow semantics and recomputes:

- `manifest_sha256` over canonical manifest content excluding that self-field;
- SHA256 of the complete envelope bytes;
- SHA256 of the exact raw UTF-8 texts embedded for weather/baseline/label;
- equality of filename stem and manifest `capture_id`;
- equality with the operator-reported `capture-result.json` values.

Under an exclusive root `flock` on `append.lock`, root reads every final entry
through the pinned `entries` directory FD, rejects any duplicate capture ID,
and selects the entry with the highest zero-based `sequence`. The new sequence
is previous+1 (or zero); `previous_entry_sha256` is SHA256 over the previous
entry's exact bytes (or null for the first). Root creates one canonical JSON
record containing `sequence`, `recorded_at`, `capture_id`, `capture_path`,
`expected_manifest_sha256`, `envelope_sha256`, all three raw hashes,
`previous_entry_sha256`, `readiness=NOT_READY`, `finality_status=PENDING`, and
`trust_boundary=root_recomputed_external_anchor`.

Root writes those bytes to a random temporary file opened relative to the
pinned entries FD with `O_EXCL|O_NOFOLLOW`, mode 0600, requires a complete
write and `fsync`s that file. It publishes with a handle-relative no-clobber
hard link to `<sequence>-<capture-id>.json`, unlinks only the temporary name
and `fsync`s the entries directory. Existing destinations are never replaced;
there is no JSONL append that could expose a partial final record. Lock,
duplicate, symlink, ownership/mode, short-write, link, fsync or hash failure
aborts without a final new entry and preserves all previous entries. No
update/delete/reorder interface is permitted. Root releases the lock only
after directory fsync and returns the independently recomputed expected
manifest hash to the capture operator. The atomic hard link is the ledger
publication point; an unanchored envelope is never READY/exported.

For a root capture with no parent, anchored verification would be exactly:

```bash
python3 -B scripts/prospective_feed_in_archive.py verify \
  /var/lib/sef-research/prospective-feed-in-archive/v1/captures/<capture-id>.json \
  --archive /var/lib/sef-research/prospective-feed-in-archive \
  --expected-manifest-hash <root-recomputed-manifest-sha256>
```

Require `VERIFIED`, `readiness=NOT_READY` and
`trust=external_anchor_verified`. Do **not** call `export-row`. Any later
PENDING-to-FINAL transition would need genuine source finality, a new envelope,
a linked parent and independent anchors for the entire chain; it is not part of
this operation.

At most one final health capture and read-only container/volume/process/config
inspection would then verify unchanged runtime, disabled scheduler, active
versions and no new worker/timer/daemon. That health request remains forbidden
under the current C2 result. Preserve the archive and root ledger on every later
failure.

### 6.6 Rollback and abort

Rollback of this one-shot design means stopping the manual trigger. There is no
recurring trigger to disable and no database/model rollback because the approved
collector writes neither. Never delete an already published envelope or ledger
record to make an operation appear not to have happened. No `rsync --delete`,
in-place replacement, old-envelope edit or finality inference is permitted.

Abort immediately on C1/C2, wrong SHA/remote/dirty clone, `.env`/volume change,
failed/skipped POSIX regression, unsafe path/permissions, source shape or rate
failure, fit possibility, non-PENDING result, anchor mismatch, or unhealthy
runtime evidence. Maximum three targeted attempts per question applies; a hard
compatibility failure is not retried as a workaround.

## 7. Local validation and artifact scope

Phase-A local synthetic/offline commands completed without production access:

```text
python -B scripts/test_prospective_feed_in_archive.py -v
Ran 15 tests ... OK

python -B scripts/test_realized_feed_in_regime_experiment.py -v
Ran 10 tests ... OK

python -B -m unittest discover -s tools -p "test_*.py" -v
Ran 5 tests ... OK
```

These tests do not cure either production blocker and are not target-POSIX
execution evidence. Generated-register, graph, backlog, orphan and diff-check
results are finalized in CHG-072/STATE/handoff after local index generation.
Only the named research/handoff/register/WORKLOG artifacts are edited. No
product scripts, BKL-040/041 artifacts, BEHAVIOUR, runtime/provider/deployment
configuration, supplied HTML, Pi archive or ledger was changed. No CHG-072
commit or push is approved.

## 8. Independent review result and final disposition

The Author read `reviews/2026-11-13-bkl042-review.md` in full. Its verdict is
**PLAN PASS — the Phase-A BLOCKED determination and stop plan are correct**,
expressly **not an activation PASS**. There are no actionable findings against
the stop decision. The independent reviewer confirms:

- **C1 FAIL:** a no-network transport stub observed six default-forecast
  requests across the six actual regions with no model/run selection; the
  unchanged collector rejected a normal forecast endpoint with
  `weather_endpoint_contract`.
- **C2 FAIL on the available evidence:** fully stubbed service/runtime probes
  reached `runtime.get()` through both endpoints and reached the recalibration
  spy without the scheduler being enabled. No fitting function, provider or
  production database was used. This proves the relevant path can be reached;
  it does not overclaim that every cache/ledger state must fit.
- C3-C6 remain unreachable and unperformed. The root-ledger/POSIX design is
  reviewed only as a gated design; there is no target-POSIX, live-capture,
  external-anchor or runtime-health success.

Accordingly **BKL-042 is `blocked`, not closed**, and BKL-040 remains `blocked`.
Open rows are exactly BKL-002/040/042 `blocked` plus BKL-003/005/023 `open`.
The next-free markers remain BKL-043 and BEH-025. No new unit, ID or activation
is started by this registration.

## 9. Minimum technical prerequisites for a later Owner decision

These are unresolved prerequisites, not approved follow-up work:

1. **Exact baseline/weather lineage:** the frozen baseline and archive contract
   must describe the same predictor. Preserve every regional input and variable
   actually used, its genuine model/original run/initialization where available,
   and actual availability; never relabel default/stitched output or substitute
   a separate Single-Runs request. If the current provider/baseline cannot expose
   and represent that lineage, a separately Owner-approved and independently
   reviewed baseline or archive-contract change is indispensable before capture.
2. **A capture path that cannot fit:** provide a reviewed read-only baseline /
   health capture mechanism that cannot enter refresh-driven
   `recalibration.run()` or any fitting guard, with active-version and durable
   run/input evidence bound to the exact capture. A scheduler-disabled flag,
   cache-hit hope, historical health or a released lease is insufficient.

Only after both prerequisites are satisfied could a new Owner decision consider
re-entering the still-required independent plan review, target-POSIX,
root-ledger/access, bounded-source and PENDING-capture gates. Genuine label
finality remains separately unproven; PENDING must not become READY by
assumption. No such work is initiated here.
