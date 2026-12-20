# BKL-040 bounded realized-feed-in regime experiment

Date: 2026-11-12  
Role: Author/Researcher/Registrar  
Status: **Final review PASS; BKL040-01..03 closed; BKL-040 BLOCKED at actual-data readiness**  
Change: CHG-070

## 1. Decision and evidence boundary

The Owner selected Option A: prepare the bounded offline experiment and run it
only on genuinely ready data. The candidate estimates **realized public net
feed-in only**. It does not estimate measured curtailment, available-generation
potential, causal effects or production forecast skill.

**Readiness verdict: BLOCKED.** No real fit, candidate selection, baseline score
or other skill metric was executed. Direct shell inspection establishes a
nonempty local history archive and a separate analysis JSON; their reproducible
identity and bounded metadata are recorded below. Neither the local nor the Pi
schema can establish the required original predictor issue/run lineage or
actual target publication/finality/revision contract. Retrieval or
capture time is not reinterpreted as `final_at`, and `source_copy` is not
reinterpreted as as-issued forecast provenance.

The two new standard-library files are:

- `scripts/realized_feed_in_regime_experiment.py` — offline JSON-in/JSON-out
  harness, with no provider, HTTP, database or product-runtime import;
- `scripts/test_realized_feed_in_regime_experiment.py` — ten focused synthetic
  contract tests.

Synthetic PASS is evidence for the executable temporal checks only, never
forecast evidence.

## 2. Actual readiness inventory

### 2.1 Bounded method

No production HTTP request, provider pull, database write, database copy or bulk
export was made. The first SSH/Compose attempt failed at Docker permissions
before SQLite was opened. The second used the existing non-interactive sudo
route and completed one bundled read-only schema/metadata/coverage check. A
second and final SQLite aggregate check established price and origin coverage.
Both successful checks opened only
`file:/app/var/sef-runtime.db?mode=ro` with `PRAGMA query_only=ON`. No further
Pi check is needed: the missing fields are a hard blocker regardless of row
counts.

After BKL040-01, a direct local shell check opened
`file:src/backend/var/history-2024-2026.db?mode=ro` with
`PRAGMA query_only=ON`, hashed both files for SHA256 and inspected only
schema/coverage aggregates plus the JSON top-level keys/types. The earlier
file-tool display `var is empty` was therefore a false file-scanner result, not
a filesystem fact. It supersedes the BKL-039 local-readiness wording in current
summaries; the BKL-039 research and review remain unchanged historical records.
No local or Pi data was fitted or scored. File identity is reproducible with:

```text
sha256sum src/backend/var/history-2024-2026.db src/backend/var/history-analysis-full.json
```

### 2.2 Local immutable file inventory

| File | Bytes | Filesystem mtime (UTC) | SHA256 |
|---|---:|---|---|
| `src/backend/var/history-2024-2026.db` | 164,438,016 | 2026-11-05T22:01:42.780435+00:00 | `a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96` |
| `src/backend/var/history-analysis-full.json` | 24,287 | 2026-11-03T22:16:58.187315+00:00 | `6f34bdc3e356b555fcdd24c85946b6cbe770acfe269b7f6dade128d9849a66f7` |

The JSON top-level keys are `horizons`, `learning_examples`, `load_price`,
`raw`, `renewable`, `renewable_examples` and `runs`; it was not used for fitting
or metrics. The local SQLite inventory is:

| Evidence | Actual bounded finding | Readiness consequence |
|---|---|---|
| Tables | 943,753 `raw_observations`, six `energy-charts` observation runs, **zero** `forecasts` | A real local archive exists, but no persisted local forecast/baseline archive can supply the required joined lineage |
| Schema | `raw_observations`: `provider, location, carrier, ts, value, unit, origin, run_id, quality_status`; `observation_runs`: `run_id, provider, started_at, quality_status` | **FAIL:** no `published_at`, `final_at`, `revision_id` or predictor `available_time`; `started_at` is capture/retrieval time only |
| Realized targets | Each target has 38,689 rows, 2024-11-01T00:00Z..2025-12-09T00:00Z, six run IDs, origin `source_copy` | Coverage does not prove final labels; `source_copy` is not as-issued predictor evidence |
| Weather | Each of `weather`, `radiation`, `temperature_2m`, `cloud_cover` has 58,176 rows, 2024-11-01T00:00Z..2025-12-09T23:00Z, six run IDs, origin `source_copy` | **FAIL:** no complete original issue/run/horizon/availability contract |
| Price evaluation | `day_ahead_price`: 14,647 rows, same first/last date as targets, 743 negative rows, six run IDs | Post-hoc regime coverage only; never used as a predictor |
| Run metadata | Six runs started 2026-11-03T22:33:44.476099..2026-11-03T22:36:59.093220 | Capture timestamps do not establish publication/finality time |

### 2.3 Recorded Pi coverage and lineage

| Evidence | Actual bounded finding | Readiness consequence |
|---|---|---|
| Realized targets | `wind_onshore`: 39,400 rows, 2024-11-01T00:00Z..2026-11-12T18:45Z; `wind_offshore`: 39,481 rows, same first timestamp and last 18:45Z; `solar`: 39,398 rows, last 18:15Z | Useful realized-feed-in coverage, but not admissible labels without finality/revision evidence |
| Target metadata | `raw_observations` columns are only `provider, location, carrier, ts, value, unit, origin, run_id, quality_status`; all three targets have origin `source_copy` | **FAIL:** no `published_at`, `final_at` or `revision_id`; no selected final revision can be demonstrated |
| Weather predictors | Each of `weather`, `radiation`, `temperature_2m`, `cloud_cover` has 60,408 rows, 2024-11-01T00:00Z..2026-11-19T16:00Z, 30 distinct run IDs, origin `source_copy` | **FAIL:** valid delivery timestamps and future coverage do not establish original forecast issue time, model/run family, horizon or predictor availability |
| Run metadata | 75 `energy-charts` observation runs, started 2026-11-03T22:33:44.476099..2026-11-12T20:48:46.801670; `observation_runs` has `run_id, provider, started_at, quality_status` | `started_at` is capture/retrieval metadata, not target publication/finality or original weather issue time |
| Forecast archive | 69 forecast payloads, issued 2026-11-04T05:00Z..2026-11-12T20:00Z | Not a complete immutable original weather/predictor archive for the realized target history |
| Current baseline | Active `national-20261107T220000Z`; latest checked forecast uses `live-weather-market-v1`, 168-hour horizon, 900-second intervals and active calibration `national-20261107T220000Z` | Baseline version lineage is partially identifiable, but historical per-row frozen baseline/input hashes and original predictor lineage are not established |
| Recalibration lineage | Tables contain run/family input hashes, cutoffs, candidate/selected/previous versions and result JSON | These guards do not prove as-issued predictor availability or label finality and cannot substitute for the frozen experiment manifest |
| Negative-price evaluation | `day_ahead_price`: 15,583 rows, 2024-11-01T00:00Z..2026-11-13T22:45Z, 743 negative rows, 15 run IDs | Adequate aggregate coverage signal for a post-hoc regime only; it does not repair predictor/label readiness and is not a predictor |


The target rows can therefore support future research only after their missing
publication/finality/revision provenance is supplied. The current weather rows
cannot be relabeled as original as-issued forecasts. Latest-revised or stitched
weather remains inadmissible.

## 3. Frozen executable contract

The harness accepts one immutable JSON document with `contract`, `rows`,
`baseline_manifest` and `candidate_manifest`. It validates every readiness and
temporal assertion before fitting or computing metrics. Any violation raises
`ContractViolation`; the CLI returns status `BLOCKED`, exit code 2 and no
metrics. It never drops or repairs a bad real row to make the experiment pass.

### 3.1 Target, origin/horizon family and immutable identity

One target is run at a time (`wind_onshore`, `wind_offshore` or `solar`). The
contract freezes a named family, UTC origin cadence, delivery resolution,
explicit horizon set, capacity/baseline version and baseline input SHA256. The
immutable archive reference and reuse-rights evidence are also required. The
minimal real design is one origin cadence and one fixed horizon. Every row must
satisfy `delivery_start - issue_time = horizon` and the declared delivery
resolution.

The frozen key and delivery identity are:

```text
K = (target, family, issue_time, delivery_start, delivery_end, horizon)
D = (target, delivery_start, delivery_end)
```

`K` is unique globally in the supplied experiment input. Baseline and candidate
ordered `K` manifests must exactly equal each other and the joined rows. The
contract carries SHA256 hashes of canonical row content and the ordered key
manifest; the CLI additionally hashes the immutable input file.

The contract explicitly freezes `required_predictors = [baseline, weather]`.
Every row's `predictor_available_times` keys must equal exactly that set;
missing keys and additional ambiguous predictor metadata raise
`predictor_schema` before either fitting function. Each row also requires a
nonempty original weather `predictor_run_id` and `baseline_run_id`, while the
contract requires the unchanged `baseline_version` and baseline input SHA256.
Target `published_at`, actual `final_at` and nonempty `revision_id` are frozen
per row. `published_at <= final_at` is required. Every required predictor must
satisfy `available_time <= issue_time`. Actual `final_at` is mandatory for
training, validation-selection and final-holdout labels. Missing
publication/finality metadata is an abort, not an invitation to substitute
retrieval time.

### 3.2 Delivery partitions, embargo and decision origins

The predeclared delivery bounds are strictly ordered:

```text
training:    delivery_end <= train_delivery_end
validation:  validation_delivery_start <= delivery interval <= validation_delivery_end
holdout:     delivery_start >= holdout_delivery_start
train_delivery_end < validation_delivery_start
validation_delivery_end < holdout_delivery_start
```

The declared partition must match those bounds. Pairwise `D` intersections and
actual delivery-interval intersections across partitions are forbidden,
including across different origins/horizons. A multi-horizon duplicate target
across partitions is explicitly rejected. Identical `D` rows may be retained
only when grouped into one partition.

This implementation deliberately uses the simpler **single-fit
publication-lag embargo**, not rolling-origin refits:

- every training label has `final_at <= train_fit_origin`;
- every validation-selection label has
  `final_at <= validation_selection_origin`;
- every holdout label has `final_at <= holdout_evaluation_origin`;
- `train_fit_origin` is no later than every validation/holdout forecast issue;
- `validation_selection_origin` is no later than every holdout forecast issue;
- origins are ordered and no holdout row enters fitting, thresholding or
  selection.

Thus no later-origin coefficients, error mean, threshold or candidate choice can
be used for an earlier-issued evaluation forecast. Late labels abort rather than
being silently embargoed; the reported embargo count for a valid run is zero.
Realized future prices and `cbpf` are never candidate features. The boolean
negative-price field is used only after prediction for evaluation stratification.

### 3.3 Unchanged baseline, one candidate and control

For each target, all models use identical frozen rows:

1. **Baseline:** unchanged supplied `baseline_mw`, with its frozen capacity
   handling and lineage.
2. **Training error-mean control:** add the mean training residual
   `realized - baseline`.
3. **Affine residual candidate:** the sole learned correction is
   `intercept + slope * baseline_mw / capacity_mw`, fitted on training residuals
   by ordinary least squares. A degenerate level variance freezes slope to zero.
   Candidate/control predictions are clipped only to the predeclared
   `[0, capacity_mw]`; clipping is reported.

There is no hand-tuned wind speed, curtailment percentage or blanket scale.
The high-renewable threshold is the nearest-rank quantile of **training baseline
predictions only**; `high_renewable_quantile=0.75` is the intended real-run
setting. The threshold is applied to issue-time baseline predictions in every
partition. It is computed before either fitting function, and **all five**
predeclared holdout regime counts—overall, high, not-high, negative and
nonnegative price—are checked against the unchanged minimum before
`fit_error_mean` or `fit_affine` is called.

Model choice uses validation overall MAE only. Deterministic ties retain the
first of `baseline`, `training_error_mean`, `affine_residual`. The untouched
holdout is evaluated once after selection. The intended real-run minimum is 30
rows in every reported evaluation regime; sparse regimes abort instead of
producing unstable claims.

For each model the harness reports count, signed bias (`forecast - realized`),
MAE and clipping rate overall, high/not-high predicted renewable and
negative/nonnegative price. A candidate can only receive
`candidate_no_worse_owner_gated_review_required` when validation selected it,
holdout overall MAE improves and overall/high-renewable/negative-price MAE are
all no worse than baseline. Otherwise the recommendation is
`retain_unchanged_baseline`. Even the former is not integration: separate Owner
approval, the existing per-target guard and independent review remain mandatory.

## 4. Fail-first and passing contract evidence

Command:

```text
python -B scripts/test_realized_feed_in_regime_experiment.py
```

Fail-first before the harness existed: import failed with
`ModuleNotFoundError`, so none of the six tests could pass. The first
implementation run exposed a fixture-family inconsistency and harness
validation/normalization defects (`F.FF.E`); these were corrected without
weakening any assertion. BKL040-02/03 then added four fail-first regressions.
Before the correction, all four reached the mocked fits and errored downstream
(`E...E.EE..`), proving the missing availability/schema and pre-fit sparse
boundaries. After the correction, the final result is **10 tests PASS** with
both fitting spies uncalled in every negative case. The five register-
tooling tests also PASS. The regenerated graph has 214 nodes/1,341 edges, zero
uncovered BEH and only the known CHG-004 orphan; backlog/neighbor queries show
BKL-040 in-progress and its seven declared tracking links. `git diff --check`
passes with only the existing LF/CRLF advisory.

| Synthetic case | Required executable result |
|---|---|
| Late training label | `label_finality`; fitting spy remains uncalled |
| Predictor available after issue | `predictor_availability`; fitting spy remains uncalled |
| Cross-partition delivery overlap | `delivery_overlap`; fitting spy remains uncalled |
| Multi-horizon duplicate target | `multi_horizon_duplicate`; fitting spy remains uncalled |
| Baseline/candidate manifest mismatch | `manifest_mismatch`; both fitting spies remain uncalled |
| Baseline availability removed everywhere | `predictor_schema`; both fitting spies remain uncalled |
| Additional ambiguous predictor metadata | `predictor_schema`; both fitting spies remain uncalled |
| Empty high-renewable holdout regime | `sparse_regime:high_predicted_renewable`; both fitting spies remain uncalled |
| Empty not-high-renewable holdout regime | `sparse_regime:not_high_predicted_renewable`; both fitting spies remain uncalled |
| Valid minimal three-partition fixture | `SYNTHETIC_PASS`, matching input/key hashes and expected overall/negative-regime counts |

The valid fixture is deliberately labeled
`temporal_contract_only_not_forecast_evidence`. Its predictions and metrics are
not reproduced as empirical results in this report.

## 5. Blocked finding and smallest prospective data step

**No real baseline/candidate metrics exist under CHG-070.** The precise blockers
are:

1. actual target `final_at` and selected `revision_id` are absent;
2. target `published_at` and a validated finality rule are absent;
3. original weather forecast issue time, model/run identity, horizon and
   per-predictor `available_time` are absent;
4. a complete immutable joined baseline/candidate manifest with original input
   hashes cannot be reconstructed from the current archive.

The smallest prospective step, without a new BKL/BEH ID, is to capture one
target and one fixed origin/horizon family prospectively before outcomes are
read:

- immutable original predictor/run payloads with model/run ID, true issue time,
  delivery interval, horizon and actual predictor availability;
- unchanged baseline prediction, model version and input hash at that issue;
- every realized target revision with source `published_at`, actual `final_at`
  and `revision_id`, preserving rather than overwriting revisions;
- interval-matched day-ahead price solely for the evaluation regime and the
  necessary reuse rights.

Only after enough disjoint delivery intervals and predeclared regime counts
exist may the same harness be run on that immutable input. If the source cannot
supply actual finality or original as-issued predictor provenance, BKL-040 stays
blocked. No latest-revised substitute or inferred retrieval timestamp is
allowed.

## 6. Recommendation and limitations

**Retain the unchanged active model; integrate nothing; collect the minimum
prospective provenance above.** The harness is ready for independent review and
later use on a qualifying immutable dataset. There is no evidence that the
candidate improves realized feed-in, no curtailment decomposition and no basis
for production activation.

Observed curtailment remains a separate evidence problem. In particular,
negative residual, negative prices, storage charging, exports or the supplied
HTML simulator must not be imputed as curtailment. This unit adds no product
code, active-model change, provider ingestion, scheduler, API/UI/configuration,
deployment or observable-production-behaviour change.
