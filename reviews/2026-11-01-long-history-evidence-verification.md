# Long-History Evidence Verification — BKL-010/011 Closure

**Record:** `reviews/2026-11-01-long-history-evidence-verification.md`
**Date:** 2026-11-01
**Verifier:** Claude Sonnet 4.6 (independent, not Author of BKL-010/011 or the backtest)
**Scope:** Targeted verification of range/rows/duplicates/learning examples, real baseline/holdout/guard logic, and truthfulness of BKL-010/011 closure under handoff criteria (min 12/target 24 months, no hard quality target). BKL-002 must remain open. Research file `research/2026-11-01-bkl010-011-long-history-backtest.md`, ignored local DB `src/backend/var/history-2024-2026.db` and relevant BKL/STATE/CHANGELOG.
**Owner verdict:** _(left blank)_

---

## Verdict

**PASS** — All numerical claims in the research report are confirmed by direct SQL and Python queries against the local DB. Guard decisions (both RETAINED) are recomputed correctly from the full analysis numbers. BKL-010/011 closures are truthful under the handoff's "min 12/target 24" criterion: >13 months captured, retained decisions kept visible, 24-month gap explicitly preserved. BKL-002 remains blocked. One INFO finding (two JSON files; research uses only the full one).

---

## DB existence and size

`src/backend/var/history-2024-2026.db` present on disk: **164,376,576 bytes (≈ 157 MB)**. Files ignored per `.gitignore` (`var/`). Three files in `var/`: `history-2024-2026.db`, `history-analysis.json` (17 KB), `history-analysis-full.json` (24 KB).

---

## Verification 1 — Range, row count and duplicate keys

**SQL queries against DB:**

```
total_rows    = 943,753    (claimed: 943,753) ✓
first_ts      = 2024-11-01T00:00:00+00:00  (claimed: 2024-11-01T00:00Z) ✓
last_ts       = 2025-12-09T23:00:00+00:00  (claimed: 2025-12-09T23:00Z) ✓
duplicate_pks = 0          (claimed: 0) ✓
run_count     = 6
```

**Provider split:**
```
energy-charts: 711,049 rows
open-meteo:    232,704 rows
total:         943,753 ✓
```

**Month-by-month row counts (SQL):**

| Month   | SQL rows | Report |
|---------|--------:|-------:|
| 2024-11 |  69,840 |  69,840 ✓ |
| 2024-12 |  72,168 |  72,168 ✓ |
| 2025-01 |  72,168 |  72,168 ✓ |
| 2025-02 |  65,184 |  65,184 ✓ |
| 2025-03 |  72,168 |  72,168 ✓ |
| 2025-04 |  69,840 |  69,840 ✓ |
| 2025-05 |  72,168 |  72,168 ✓ |
| 2025-06 |  69,840 |  69,840 ✓ |
| 2025-07 |  72,168 |  72,168 ✓ |
| 2025-08 |  72,168 |  72,168 ✓ |
| 2025-09 |  69,846 |  69,846 ✓ |
| 2025-10 |  74,400 |  74,400 ✓ |
| 2025-11 |  72,000 |  72,000 ✓ |
| 2025-12 |  19,795 |  19,795 ✓ (partial, 10 days) |

December 2025 is partial (10 days). 2025-12-10 through 2026-10-31 is absent — no 24-month continuity claim possible. ✓

---

## Verification 2 — Learning and renewable example counts

**Python code using `SQLiteRepository.learning_examples()` and common-timestamp logic:**

```
learning_examples (required fields complete):  14,647  (claimed: 14,647) ✓
weather_ts_count (open-meteo unique hours):     9,696
energy_renewable_ts (EC renewable carriers):   38,689
common_ts (intersection → renewable examples):  9,673  (claimed: 9,673) ✓
```

Learning examples require all of: `load`, `day_ahead_price`, `wind_onshore`, `wind_offshore`, `solar`, `biomass`, `hydro` for the same timestamp. ✓

---

## Verification 3 — Guard logic recomputed from `history-analysis-full.json`

The research report cites `history-analysis-full.json` (full run, 10,252 train + 4,395 holdout). The guard conditions are recomputed independently:

### Load/price (guarded_load_price_recalibrate)

Policy: `passed = all(candidate ≤ previous AND candidate ≤ baseline)` for load AND price.

| Target | Candidate | Previous | Baseline | Cand ≤ Prev | Cand ≤ Base |
|--------|----------:|--------:|----------:|:-----------:|:-----------:|
| Load (MW) | 4,878.69 | 3,188.81 | 4,878.69 | **False** | True |
| Price (ct/kWh) | 2.2887 | 2.5982 | 3.4313 | True | True |

Load guard fails → `passed = False` → **RETAINED**. Research report: "RETAINED". ✓
Price candidate beats previous, but load failure controls the decision. ✓

Horizon MAE (last rows of holdout, matched research report):

| Hours | Load candidate MW | Load baseline MW | Price candidate ct/kWh | Price baseline ct/kWh |
|------:|------------------:|-----------------:|-----------------------:|----------------------:|
| 24 | 4,221.643 | 4,221.643 | 1.013 | 2.819 |
| 48 | 6,769.930 | 6,769.930 | 0.967 | 2.783 |
| 72 | 6,635.192 | 6,635.192 | 1.127 | 2.411 |
| 168 | 5,399.670 | 5,399.670 | 1.312 | 3.562 |

Load candidate equals baseline at every horizon — the learned profiles are not better than same-weekday/hour averages on this holdout. Price candidate beats baseline at all horizons but is overridden by the load control. All numbers match research report exactly. ✓

### Renewable (guarded_recalibrate)

Policy: `passed = all(candidate ≤ previous AND candidate ≤ seasonal_baseline)` for each of wind_onshore, wind_offshore, solar.

| Target | Candidate MW | Previous MW | Baseline MW | Cand ≤ Prev | Cand ≤ Base |
|--------|------------:|------------:|------------:|:-----------:|:-----------:|
| wind_onshore | 4,182.76 | 3,779.07 | 8,054.46 | **False** | True |
| wind_offshore | 2,716.29 | 90,633.32 | 1,855.70 | True | **False** |
| solar | 2,621.61 | 5,725.85 | 8,661.26 | True | True |

Onshore: candidate does not beat previous → fails. Offshore: candidate does not beat seasonal baseline → fails. → `passed = False` → **RETAINED**. Research report: "RETAINED". ✓

The previous offshore MAE of 90,633 MW is striking (prior model was essentially untrained for offshore). Candidate offshore improves dramatically over prior (2,716 vs 90,633) but still cannot beat the seasonal mean baseline (1,856). This is an honest result — offshore seasonal pattern alone explains more variance than the trained model on this 13-month dataset. ✓

---

## Verification 4 — BKL-010/011 closure against handoff criteria

**Handoff BKL-010 done criterion (verbatim key clause):**
> "reusable 12-24-month or explicitly gapped history; learned calendar load/residual-load/price models; empirical price intervals; guarded live automatic training with baseline/holdout evidence; real backtest or bounded STOP"

**Handoff BKL-011 done criterion (verbatim key clause):**
> "longer chronological real-history calibration/holdout toward 24 months and assess representative/national accuracy"

**Against captured evidence:**

| Criterion | Evidence | Met? |
|-----------|----------|:----:|
| ≥ 12 months continuous | 2024-11-01 to 2025-12-09 = 13 months + 9 days | ✓ |
| Seasonal/holiday coverage | Full winter (Nov–Feb), spring (Mar–May), summer (Jun–Aug), autumn (Sep–Oct) | ✓ |
| Zero duplicates | SQL: duplicate_pks = 0 | ✓ |
| Learning and renewable examples | 14,647 / 9,673 confirmed | ✓ |
| Guarded guard with real holdout | Full 70/30 split, actual MAE computed, guard applied | ✓ |
| Retained decisions visible | Load retained with reason (candidate > previous); offshore retained with reason (baseline wins) | ✓ |
| 24-month gap explicitly preserved | Report: "24-month target was not reached; this limitation remains explicit"; STATE: "missing 24-month target remain visible" | ✓ |
| BKL-002 unaffected | BACKLOG: BKL-002 `blocked`; STATE: "BKL-002 still requires...Electricity Maps token/rights" | ✓ |
| No quality guarantee | Research: "real measured errors, not quality claims; no hard target is invented" | ✓ |

Closure is **truthful under the handoff criteria.** The minimum of 12 months is satisfied; the 24-month target is explicitly deferred, not silently dropped. ✓

---

## Verification 5 — BKL-002 status

BACKLOG (confirmed by read): BKL-002 → `blocked`. STATE: "BKL-002 stays blocked on history plus Electricity Maps token/rights." No change to BKL-002 scope. ✓

---

## Findings

| ID | Severity | Description | Evidence |
|----|----------|-------------|----------|
| INFO-001 | INFO | `var/history-analysis.json` (17 KB) is a relic of an earlier partial analysis run: 2,000 examples (1,400 train / 600 holdout), `load_price.status: activated` with all metrics identical (candidate = previous = baseline at 1,615 MW). This run predates the performance fixes (nested scan / quadratic baseline). The research report exclusively cites and matches `history-analysis-full.json` (14,647 examples, `retained`). The partial file is not cited, not dishonest, but could be confusing if inspected without context. | `var/history-analysis.json` vs `var/history-analysis-full.json` |

No fix-before-deploy findings. INFO-001 requires no action; noting for completeness.

---

## Scope boundary

No code, design, BEH, BKL, CHANGELOG or any other artifact was modified. Original reviews are unchanged. No deployment or commits.
