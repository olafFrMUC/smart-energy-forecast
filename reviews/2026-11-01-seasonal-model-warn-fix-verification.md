# WARN-001/002 Fix Verification — Seasonal Model Bundle

**Record:** `reviews/2026-11-01-seasonal-model-warn-fix-verification.md`
**Date:** 2026-11-01
**Verifier:** Claude Sonnet 4.6 (independent, not Author of fixes)
**Scope:** Targeted verification of WARN-001 (CO2 double-counting) and WARN-002 (triple `predict()` calls) from `reviews/2026-11-01-seasonal-model-bundle-review.md`. Original review unchanged.
**Owner verdict:** _(left blank)_

---

## Verdict

**PASS** — Both WARN findings are resolved. Dedicated new tests cover each fix. 35 backend tests pass with no regressions (up from 33 before fixes).

---

## WARN-001 — CO2 double-counting: RESOLVED

**Finding:** `forecast_residual=True` was set unconditionally; for live intervals with actual coal/gas carrier data AND positive residual, fossil emissions were counted twice.

**Fix in `forecast.py`:**

```python
# line 56 — new: capture whether real hourly data was found
actual_carriers = bool(carriers)
if not carriers:
    carriers = {name: average... for name in names}   # averaged fallback
# line 72 — fixed: only True when carrier data is estimated
mix_row["forecast_residual"] = not actual_carriers
```

**Verification:** `forecast_residual` is now `True` only when `carriers` fell back to the averaged estimate (no matching hourly row found); `False` when actual market data is present. The residual fossil term in `co2.py` therefore fires only for genuinely estimated intervals.

**New test `test_actual_coal_gas_is_not_added_again_as_forecast_residual` (`test_co2.py` lines 60–75):**
- Uses `unittest.mock.patch.object(MixCO2Model, "intensity", autospec=True)` to intercept every CO2 call during a full `WeeklyForecaster().generate()` run with fixture input (192 h of actual carrier data).
- Asserts `intensity.call_args_list[3].args[1]["forecast_residual"] is False` — confirms the 4th interval (where actual carrier data exists) passes `forecast_residual=False`.
- Directly proves value separation: `mix_row(gas=100, coal=100, forecast_residual=False)` → 131.0 g/kWh (carrier-only); `forecast_residual=True` → > 131.0 g/kWh (carrier + residual). The flag controls the formula branch as intended.

**Test result:** PASS (included in the 35-test suite run below).

---

## WARN-002 — Triple `predict()` calls per interval: RESOLVED

**Finding:** `data.renewable_model.predict(data.weather, ts)` was called 3× per of 672 intervals (once on line 47, twice inline on old line 70), producing 2,016 redundant calls.

**Fix in `forecast.py` line 71:**

```python
# Before (old line 70):
mix_row = {**carriers, ...,
    "wind_onshore": wind - (data.renewable_model.predict(data.weather, ts)["wind_offshore"] ...),
    "wind_offshore": data.renewable_model.predict(data.weather, ts)["wind_offshore"] ...}

# After (new line 71) — reuses cached dict from line 47:
mix_row = {**carriers, ...,
    "wind_onshore": wind - (renewable["wind_offshore"] if data.renewable_model is not None else 0.0),
    "wind_offshore": renewable["wind_offshore"] if data.renewable_model is not None else 0.0, ...}
```

`renewable` (computed once at line 47 via `renewable = data.renewable_model.predict(data.weather, ts)`) is now reused directly. No second or third call.

**New test `test_renewable_model_predict_is_called_exactly_once_per_interval` (`test_co2.py` lines 78–91):**
- `CountingModel` increments `self.calls` on every `predict()` invocation.
- Runs `WeeklyForecaster().generate(replace(forecast_input(), renewable_model=model))` through all 672 intervals.
- Asserts `model.calls == 672` — exactly one call per interval, no redundant calls.

**Test result:** PASS.

---

## Regression check

```
cd src/backend && .venv-sef/Scripts/python -m pytest -s
35 passed, 1 warning in 40.99s
TC-010 elapsed_seconds=1.090155 (Windows/Intel64, fixture mode)
Warning: StarletteDeprecationWarning (unchanged, pre-existing)
```

33 existing tests unchanged + 2 new dedicated fix tests = 35. No regressions.

---

## Scope boundary

No other code, design, BEH, BKL or register was inspected or modified. Frontend tests and build were not re-run (no frontend changes in scope). Original review record `2026-11-01-seasonal-model-bundle-review.md` is unchanged.
