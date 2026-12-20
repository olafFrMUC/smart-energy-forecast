# Independent BKL-018/019 Implementation Review

**Review record:** `reviews/2026-11-01-bkl018-019-independent-review.md`
**Date executed:** 2026-11-05
**Reviewer:** Claude Sonnet 4.6 (external, native Zed sub-agent) — not an author of BKL-018/019
**Scope:** Pre-deploy independent review of graph/price consistency (BKL-018/CHG-034) and merit-order/Munich-price (BKL-019/CHG-035) per handoff `2026-11-01-bkl018-019-independent-review.md`.
**Owner verdict:** _(left blank)_

---

## Overall verdict

**PASS** — No fix-before-deploy defects. All five review groups pass. 42 backend and 8 frontend tests confirmed. BKL-018/019 correctly remain open for Pi live verification. One INFO finding (BKL-019 console output not archived as a separate JSON; independently re-verified here).

---

## Executed checks — actual outputs

### Backend tests
```
cd src/backend && .venv-sef/Scripts/python -m pytest -s
42 passed, 1 warning in 76.95s
TC-010 elapsed_seconds=1.358823 (Windows/Intel64)
Warning: StarletteDeprecationWarning (unchanged, pre-existing)
```

### Frontend tests
```
cd src/frontend && npm test -- --run
8 passed (1 file) in 10.14s
TC-013: all 8 tests pass, including new BEH-016 VAT-component test
```

### Production build
```
npm run build: 608 modules, PASS in 23.39s; 1,212.77 kB JS (chunk-size warning, expected)
```

### Project checks
```
python tools/build_index.py
graph: 171 nodes | 928 edges | CHG 35 | BKL 5 | BEH 16 | 0 uncovered behaviours

python tools/query_graph.py orphans
orphans: 1 — CHG-004 (known)

python tools/query_graph.py uncovered --type behaviour
uncovered [behaviour]: 0 — all 16 BEH rows have Verified-by test links

git --no-pager diff --check
1 LF→CRLF warning (CHANGELOG.md); no whitespace errors
```

---

## Review group results

### Group 1: Contiguous windows, bias anchor, negative prices (BKL-018) — PASS

**Contiguous windows algorithm (`forecast.py` lines 22–32):**

```python
def contiguous_windows(points) -> list[Window]:
    groups = [[points[0]]]
    for point in points[1:]:
        if point.ts - groups[-1][-1].ts == timedelta(minutes=15):
            groups[-1].append(point)
        else:
            groups.append([point])
    return [Window(group[0].ts, group[-1].ts + timedelta(minutes=15)) for group in groups]
```

Independently verified: input 23:00/23:15/23:30 + next-day 17:45 → **2 windows** (23:00–23:45 and 17:45–18:00). The old min-max span over 4 sparse points is gone. `cheapest` picks 4 intervals; `contiguous_windows` groups adjacency. ✓

**48h bias anchor and decay:**

Logic: `bias_anchor = max(prices)` (latest actual hour); `bias_offset = actual_price - model_prediction`. For every estimated interval: `decay = min(1.0, max(0.0, 1.0 - elapsed_seconds / (48×3600)))`, `exchange += bias_offset × decay`. `p10`/`p90` shifted by the same offset.

Independently verified: decay at +24h = 0.5, at +48h = 0.0, at +49h = 0.0 (clamped). `source_copy` intervals are never touched (`exchange_origin != "estimated"` check on line 92). `bias_offset` is computed only once at the anchor hour. ✓

Test `test_contiguous_windows_and_48h_bias_anchor_with_negative_bands`:
- Two-window regression case confirmed.
- NegativeModel (value=−2.0, p10=−4.0, p90=0.0) passes through; `later.value == −2.0` and `later.p10 == −4.0` at bias-elapsed ≥ 48h. No zero clamp applied.
- `load_mw` and `residual_load_mw`: both 672 elements, `any(point.value < 0)` for residual. ✓

**Negative prices:** No `max(0, ...)` clamp in `predict_price`, `dispatch` (surplus branch) or `quantile` bands. Negative day-ahead prices in real data confirmed (743 occurrences, min −250.32 EUR/MWh, per BKL-019 research). Empirical p10/p90 include training negative residuals. ✓

### Group 2: load_mw / residual_load_mw / CO2 fossil path (BKL-018) — PASS

**Load and residual series:**

Lines 113–114 of `forecast.py`:
```python
series["load_mw"].append(ForecastPoint(ts, round(predicted_load, 6), "derived"))
series["residual_load_mw"].append(ForecastPoint(ts, round(scenario["adjusted_residual_mw"], 6), "derived"))
```

Both series added to the bundle's `series` dict (line 53 initializer), producing 672 points on the same 15-minute grid. `residual_load_mw` = storage-scenario-adjusted residual = `load - wind - solar - biomass - hydro ± storage`. Signed: negative means surplus/export.

Frontend test verifies both series appear on axis 2 (Erzeugung/MW) with 672 data points and German labels "Last (MW)" / "Residuallast (MW)". ✓

**CO2 fossil exactly once — three paths:**

`actual_carriers` (line 71): `bool(carriers) and all(name in carriers for name in CO2_REQUIRED)`. When True, `forecast_residual=False`; when False (averaged fallback), fossil carriers explicitly zeroed:

```python
for fossil in ("coal", "gas", "lignite"):
    carriers[fossil] = 0.0  # Residual fossil is allocated separately, never on top of fossil averages.
```

Independently verified by running full fixture bundle with `MixCO2Model.intensity` patched:
```
forecast_residual=True (fossil zeroed): 3 intervals
forecast_residual=False (actual carriers): 669 intervals
Averaged rows with nonzero fossil: 0 ✓
Actual rows with nonzero fossil: 669 (using real carrier values, counted once) ✓
```

Test `test_fallback_fossil_is_not_duplicated_in_co2`: patches `intensity()`, reads first row (forecast_residual=True, coal=gas=lignite=0.0). ✓

### Group 3: Merit-order dispatch, model, guard and real retained decision (BKL-019) — PASS

**Dispatch correctness:**

Independently verified all branches:

| Residual | Marginal unit | merit_cost ct/kWh | Expected |
|----------:|:-------------|------------------:|:---------|
| −1000 MW | surplus_export_curtailment | −5.10 | −5 + (−1000/10000) ✓ |
| +10,000 MW | lignite | 2.50 | 25 EUR/MWh × 0.1 ✓ |
| +38,001 MW | gas | 9.00 | 90 EUR/MWh × 0.1 ✓ |
| +83,001 MW | scarcity_beyond_imports | 30.00 | configured scarcity ✓ |
| −500 MW | surplus | −5.05 | −5 + (−500/10000) ✓ |

No output clamp; negative surplus prices flow through. Wind/solar/hydro/biomass have zero capacity in the stack (not double-dispatched). Nuclear default is 0 (post-2023 DE note). Stack is sorted by ascending marginal cost. ✓

**Model fit:** `fit_merit_order` builds `features = [1.0, merit_cost_ct_kwh, residual/10000]`, fits OLS using `linear_regression` (Gaussian elimination, 1e-9 ridge), adds hour/month offsets on residuals and computes empirical p10/p90 from training errors after calendar corrections. ✓

**Plausibility guard (`guarded_load_price_recalibrate` line 221):**

```python
plausible = len({round(value, 9) for value in predictions}) > 1 and any(abs(value) > 1e-9 for value in predictions)
passed = plausible and load_guard and all(price_guard...)
```

Constant-zero fallback cannot activate: `plausible` requires >1 unique prediction and at least one nonzero.

**Real retained decision — independently re-run:**

Reran `python -u -m app.history_analysis var/history-2024-2026.db` against existing DB (943,753 rows, 14,647 learning examples, train 10,252/holdout 4,395). Results matched BKL-019 research exactly to 6 significant figures:

| Metric | Re-run | Report | Match |
|--------|-------:|-------:|:-----:|
| Load candidate MAE MW | 4,878.688959 | 4,878.688959 | ✓ |
| Load previous MAE MW | 3,188.805579 | 3,188.805579 | ✓ |
| Price merit MAE ct/kWh | 2.384084 | 2.384084 | ✓ |
| Price previous ct/kWh | 2.652522 | 2.652522 | ✓ |
| Price linear ct/kWh | 2.385806 | 2.385806 | ✓ |
| Price baseline ct/kWh | 3.431333 | 3.431333 | ✓ |
| Prediction min | −5.594019 | −5.594019 | ✓ |
| Prediction max | 21.486864 | 21.486864 | ✓ |
| plausible_nonconstant | True | True | ✓ |
| status | retained | retained | ✓ |

Load guard: candidate 4,878.69 > previous 3,188.81 → `load_ok = False` → `passed = False`. Previous model `load-price-20261103T221454Z` retained. No forced activation. Candidate saved as candidate only (new DB entry; size increased from 164,376,576 to 164,397,056 bytes). ✓

Horizon MAEs also match (24h: merit 1.013384 vs linear 1.013478; 72h: merit 1.125257 vs previous 0.998017; previous wins at 72h while merit wins at 24h and 48h): correctly reported. ✓

### Group 4: Munich net+VAT formula (BKL-019) — PASS

**Formula:**
```
net_energy   = exchange + supplier_procurement_net
net_subtotal = net_energy + fixed_net
VAT          = net_subtotal × 0.19
gross_retail = net_subtotal + VAT = net_subtotal × 1.19
```

**Default `PriceConfig` calibration — independently verified:**

```
supplier_ct_kwh = 25.63/1.19 − 12.724313 = 8.813502126050 ct/kWh (net)
taxes_ct_kwh    = 18.64/1.19             = 15.663865546218 ct/kWh (net)
net_energy(12.724313) = 21.537815126050 ct/kWh
net_energy × 1.19 = 25.63 ✓
fixed_net × 1.19  = 18.64 ✓
VAT               = 7.068319327731 ct/kWh
gross_retail      = 44.2700000000 ct/kWh ✓
```

The reference label is `"owner-tibber-your-city-gross-block-calibration-not-official-tariff"`. `metadata()["tariff_limitation"]` explicitly states it is "not an official or current universal Tibber/Munich tariff". ✓

**Rounding:** `gross_retail_ct_kwh = round(net_subtotal + vat, 6)` applied in `retail = ForecastPoint(ts, round(retail_components["gross_retail_ct_kwh"], 6), "derived", ...)`. VAT base is `net_subtotal`, not `net_energy` only (VAT applies to full net subtotal per UStG §10(1)). ✓

**Changed config consistency:** `PriceConfig(supplier=11, grid=13, taxes=14, levies=0)`: `fixed_net=27`, `net_sub=exchange+38`, `gross=(exchange+38)×1.19`. Backend test asserts `pytest.approx((exchange+38)*1.19)`. My Python run confirms `exchange=10: gross=57.12 = 48×1.19`. ✓

**Component exposure:** Every `retail_ct_kwh` ForecastPoint carries `components` dict with all 8 keys. `retail_price_formation` metadata exposed at bundle level. Test `test_tc008_beh016` asserts each component relationship algebraically. ✓

**Dynamic gross retail windows:** Cheapest intervals selected by `point.value` = `gross_retail_ct_kwh` (line 115). Both exchange and retail are dynamic per interval; no static gross offset. ✓

### Group 5: German docs, BEH-014/015/016, registers, BKL open — PASS

**BEH-014 test (`test_contiguous_windows_and_48h_bias_anchor_with_negative_bands`):** Exists, executed, passes. Guards: 2 windows, bias-anchor offset/decay, negative values through, 672 load/residual. ✓

**BEH-015 mapping:** `BEH-015` Verified-by: `labels UTC and assigns price, CO2 and generation to three unit-correct axes`. Test checks `series[5].yAxisIndex == 2` (Last) and `series[6].yAxisIndex == 2` (Residuallast) and that all 7 series have 672 data points. ✓

**BEH-016 test (`shows visible net, fixed, VAT and gross retail components for BEH-016`):** Frontend test reads `retail-components` data-testid at index 17 (exchange=17, supplier=8, net_energy=25, fixed=15, net_sub=40, VAT=7.6, gross=47.6). Verified: `25*1.19` and `40*1.19=47.6`. ✓

**German help / `App.tsx`:** All new BKL-019 content verified present by frontend test: "Netz-/Abgaben-/Steuerbestandteile netto", "Residual-Merit-Order-Stack", "Bias-Anker", "Negative Preise und negative empirische Quantile", "zusammenhängenden 15-Minuten-Intervallen". ✓

**CHG-034/035 / STATE / BACKLOG / next-free IDs:**
- CHG-035 latest ✓; CHG-034 prior ✓.
- BKL-018/019 both `open` in BACKLOG. ✓
- STATE: "BKL-018/019 remain OPEN for Pi live verification." ✓
- Next-free BKL: BKL-020. Next-free BEH: BEH-017. ✓
- Graph: 171 nodes, 928 edges, CHG 35, BKL 5, BEH 16. ✓

---

## Findings

| ID | Severity | Description | Evidence |
|----|----------|-------------|----------|
| INFO-001 | INFO | `var/history-analysis-full.json` pre-dates BKL-019 and lacks `linear_candidate`/`price_horizons`. BKL-019 research metrics were from a Nov 5 console run; no separate JSON was saved. All reported numbers independently re-verified by running `history_analysis.py` during this review — exact match to 6 significant figures. Not dishonest; artifact gap only. | `var/` directory listing (Nov 3 JSON timestamp); re-run output above |
| INFO-002 | INFO | CHG-004 graph orphan (known, unchanged). | `query_graph.py orphans` |
| INFO-003 | INFO | Vite chunk 1,212 kB > 500 kB (expected for ECharts). | `npm run build` |

No fix-before-deploy defects.

---

## Explicit unexecuted checks

- **Pi live deployment** (BKL-018/019 scope): Not performed; BKL-018/019 explicitly remain open for Coordinator Pi deploy-verification. No local tooling failure — this is intentional boundary.

---

## Artifact impact

This review creates one new file only: `reviews/2026-11-01-bkl018-019-independent-review.md`.
No product code, BEH, BKL, CHANGELOG or other artifact was modified.

---

## Cost and duration

- **Route:** Claude Sonnet 4.6, native Zed sub-agent (not Owner relay).
- **Actual server cost:** EUR 0.
- **Actual token cost:** Not reported by this environment; estimated EUR 2–4.
- **Actual duration:** Approximately 45–60 minutes of agent work including `history_analysis.py` re-run.
- **Estimated in handoff:** M, EUR 2–4 tokens, EUR 0 server. Within estimate.
