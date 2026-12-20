# BKL-037 offline installed-capacity snapshot evaluation

- **Execution date:** 2026-11-09
- **Role:** Researcher/Registrar; final closure after independent review `23e3252e` PASS
- **Study label:** **LATEST-REVISED** sensitivity, not point-in-time operational skill
- **Boundary:** one bounded public aggregate JSON request, immutable local snapshot and read-only existing history. No activation, production mapping, source/provider decision, BEH change, bulk/registry/account/paid call, commit/push or deployment.

## Reproduction and immutable inputs

Run from the project root:

```sh
python scripts/capacity_snapshot_evaluation.py
```

The script has no network code. It opens SQLite with `mode=ro`, verifies immutable input hashes, rejects invalid schema/units/values, fits only on chronological training rows and prints the complete machine-readable result as JSON.

### Energy-Charts snapshot

Exactly one request was made; it succeeded on attempt 1 with HTTP 200 and needed no retry:

- URL: `https://api.energy-charts.info/v2/installed_power?country=de&time_step=monthly&installation_decommission=false`
- Retrieved: **2026-11-09T01:01:38.601356+00:00**
- Original response: **64,013 bytes**, SHA256 **`85f68087035078832ac4929b83425ebe301bb7884e8c7e471eb8b1fb80a46c6e`**
- Immutable envelope: `research/data/2026-11-08-energy-charts-installed-power-de-monthly.json`, SHA256 **`aa77859b68e93b5957ab9158364fe4d784dbcd1d18aa5bf936680f9c67db9f3a`**
- The envelope contains the complete response JSON value without changing its data, plus retrieval/request metadata. The response hash was computed over the original HTTP body before envelope serialization; the envelope hash protects the stored artifact. Later revisions require a new file rather than mutation.
- Licence/attribution: **CC BY 4.0, Energy-Charts.info** (the response also states `CC BY 4.0 (creativecommons.org/licenses/by/4.0), attribution: energy-charts.info`).
- Source metadata: schema **2.0**, `country=de`, `resolution=P1M`, `timestamp_reference=period_end`, `installation_decommission=false`, generated **2026-11-09T02:01:38+01:00**, available from **2002-01-01T00:00:00+01:00**, `available_until=2026-11-01T00:00:00+01:00`, source update epoch **1793875076 = 2026-11-05T10:37:56Z**.
- The response has **299 monthly rows** from 2002-01 through 2026-11. November 2026 is the unfinalized retrieval month and its period ends after retrieval; it is excluded. The remaining **298 rows** end with October 2026, effective at **2026-10-31T23:00:00Z**. `available_until` identifies the available current reporting period, not proof that this period is final.
- Required series units must be exactly GW and are converted with `value * 1000` to MW. Missing keys, nonnumeric/nonfinite/negative values and unit mismatches are rejected. Explicit historical nulls remain unavailable rather than zero or backfill; offshore has 91 early null rows, none in the evaluated 2024-2025 period. No null is selected for any evaluation row.

### Existing weather/actual evidence and models

- Database: ignored existing `src/backend/var/history-2024-2026.db`, SHA256 **`a61c8b1f7c32f243caed5d6ebf4505ca9d1b7fb03a317565226f4f3850dc2e96`**, unchanged after the runs.
- Raw coverage: **943,753 rows**, 2024-11-01T00:00Z through 2025-12-09T23:00Z.
- Exact timestamp joins require all three Energy-Charts MW actuals and complete Open-Meteo weather in all six existing regions. Persisted units are checked: solar/onshore/offshore MW, radiation W/m2, wind m/s, cloud percent and temperature Celsius.
- Identical joined set for every model: **9,673 rows**, SHA256 **`bad31b7acd8c07af8b16ded8b028658fb08f483618fd62549afca856286f9d08`**.
- Chronological split: **6,771 training rows**, 2024-11-01T00:00Z through 2025-08-10T02:00Z; **2,902 strictly later holdout rows**, 2025-08-10T03:00Z through 2025-12-09T00:00Z. No holdout fitting or tuning.
- The local persisted ACTIVE evidence is `national-seasonal-v1`, `legacy_scale_v1`, solar scale **18**. This is reported separately as `persisted_local_active`; no deployed/Pi state was queried or changed.
- The immediate-predecessor control established in BKL-027 is reconstructed as `legacy_scale_v1`, solar scale **250**, fixed 130,000 MW cap, with the same fixed wind controls. The existing fixed-capacity physical candidate is refit on training only and exactly reproduces solar unit performance **0.7841747403949847** and the BKL-027 metrics. Fixed caps are 70,000/15,000/130,000 MW for onshore/offshore/solar.
- The seasonal baseline is the training actual mean: onshore **11,868.112686 MW**, offshore **2,713.646005 MW**, solar **7,797.173047 MW**.

## Effective dating and candidate construction

Although the source labels monthly timestamps `period_end`, the timestamp is the first instant of the named month and the value represents that month's end. For each observation, the script selects the latest finalized row whose **next Europe/Berlin month start**, converted to UTC, is `<=` the observation timestamp. Thus a value for month M is not used during M. Every selected row satisfies this check; no source row effective after an observation is used.

This prevents timestamp look-ahead but cannot remove **revision look-ahead**: one response generated in November 2026 contains the latest revised 2024-2025 values, not necessarily the values published at each historical cutoff.

Two separate solar alternatives are fitted with the existing upper-median performance and monthly-ratio method:

1. `solar_dc`: monthly DC GW is the physical multiplier and final cap at every training/holdout timestamp.
2. `solar_ac`: monthly AC GW is used independently in exactly the same way.

They are never summed and neither is selected. For wind, the fixed-capacity candidate's learned scale/monthly weights are frozen. Monthly onshore/offshore capacity changes only `min(capacity, max(0, uncapped_prediction))`; it does not scale the wind shape or refit a capacity-responsive wind model. National capacity is not allocated to weather regions.

## Holdout results

All values are MAE in MW on the same 2,902 later rows. Lower is better. These are descriptive offline comparisons, not activation decisions.

### Controls

| Target | Previous legacy 250 | Persisted local active legacy 18 | Fixed physical candidate | Seasonal baseline |
|---|---:|---:|---:|---:|
| Onshore wind | 3,637.522253 | 3,637.522253 | 3,825.123315 | 8,054.461046 |
| Offshore wind | 10,007.869889 | 10,007.869889 | 6,364.778197 | 1,855.695630 |
| Solar | 4,754.520300 | 5,725.849364 | 2,621.608508 | 8,661.260770 |

### Separate solar alternatives

| Alternative | Learned unit performance | Dynamic MAE | Delta vs fixed physical | Delta vs previous 250 | Delta vs baseline | Same-fit fixed-cap MAE | Dynamic delta vs same-fit fixed |
|---|---:|---:|---:|---:|---:|---:|---:|
| `solar_dc` | 0.968318390887123 | **2,496.265083** | **-125.343425** | -2,258.255217 | -6,164.995687 | 2,508.956797 | **-12.691714** |
| `solar_ac` | 1.056189203448239 | **2,501.301171** | **-120.307337** | -2,253.219129 | -6,159.959599 | 2,604.196762 | **-102.895591** |

Both alternatives beat all three named controls on this revised holdout. Their MAEs differ by only **5.036088 MW**, which does not resolve the AC/DC semantic mapping or justify selecting either. For each alternative, 1,468 predictions differ from the same-fit fixed-capacity ablation and zero dynamic-cap clips occur: the measured solar effect is through capacity multiplication/refitting, not cap clipping. The same-fit ablation is important because the dynamic alternatives also have different fitted performance/monthly weights; it isolates the effect of evaluating those same coefficients with time-varying rather than fixed capacity.

### Wind cap-only results

Wind results are identical in the DC and AC scenarios because solar semantics do not enter wind fitting or prediction.

| Target | Dynamic cap-only MAE | Delta vs fixed physical | Delta vs previous 250 | Delta vs baseline | Dynamic cap rows / 2,902 | Changed rows | Non-clipping changed rows | Max abs prediction delta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Onshore | **3,735.179304** | -89.944011 | **+97.657051** | -4,319.281742 | 78 | 78 | **0** | 3,883 MW |
| Offshore | **3,561.216388** | -2,803.561809 | -6,446.653502 | **+1,705.520758** | 1,645 | 1,645 | **0** | 5,785 MW |

Every changed wind prediction is explained by the fixed and/or dynamic cap; the script asserts zero non-clipping changes. Onshore still fails the previous-model comparison, and offshore still fails the seasonal-baseline comparison. The large offshore improvement against its own fixed candidate is therefore **clipping-only error reduction**, not evidence of a generally capacity-responsive wind forecast or operational guard passage.

## Limitations

1. **Latest-revised, not point-in-time:** no archived as-published responses or revision policy were available. Historical values may include corrections unavailable at the observation/training cutoff. The metrics cannot establish operational skill.
2. **Publication lag/finality:** only the retrieval-month row is proven excludable as unfinalized here. Normal publication latency and historical finalization times remain unknown. Period-end effective dating is necessary but not sufficient for point-in-time validation.
3. **Solar semantics:** AC and DC remain separate hypotheses. Their close scores do not establish which matches Energy-Charts public-generation actuals or the model's physical `capacity_mw`; no mapping decision follows.
4. **Wind model boundary:** installed capacity is only a hard cap. The study does not create wind capacity multiplication, regional allocation, commissioning response or causal effects.
5. **National/weather aggregation:** the six existing locations and weights are unchanged weather features, not regional installed-capacity shares. National aggregates cannot validate regional representativeness.
6. **One response and existing history:** source stability, upstream provenance and revisions were not audited with extra calls. The joined history ends 2025-12-09T00:00Z despite later incomplete raw rows; no missing history was fabricated or fetched.
7. **Model comparison scope:** refitting with dynamic solar capacity changes performance/monthly coefficients as well as capacity. Same-fit fixed-capacity ablations are reported to separate prediction sensitivity from the full refit result. No hyperparameter/holdout tuning was performed.
8. **No activation:** passing a descriptive MAE comparison is not an activation. Existing per-target production guards, persisted active evidence and runtime/provider behavior were not invoked or modified.

## Recommendation for a later Owner experiment

**GO only for a separate, Owner-approved prospective point-in-time experiment; NO-GO for production integration, activation or source/solar-semantics selection on this evidence.**

The revised-history sensitivity justifies gathering better evidence because both solar alternatives improve on the fixed physical candidate and cap-only wind effects are material. A later experiment should preserve immutable responses at their actual publication/retrieval times, apply only snapshots demonstrably available at each cutoff, exclude not-yet-final periods, keep DC/AC separate, retain identical chronological controls and report wind clipping separately. It must not infer historical as-published values from this one latest-revised response. Any subsequent source decision, production mapping or model activation remains independently Owner-gated and reviewed.

## Execution boundary and review state

One source attempt and two successful offline evaluations followed one bounded script correction for the source's numeric-string update epoch. No further source request was made. Independent review `23e3252e` is **PASS with no actionable findings** and independently reproduces the metrics, hashes and research boundaries. BKL-037 is **closed and removed under CHG-066**; open backlog is exactly BKL-002 (blocked) and BKL-003/005/023 (open). Next-free BKL-038 remains reserved for the handbook/help update, not an automatic follow-up from this research. BEH remains unchanged at 24 rows.
