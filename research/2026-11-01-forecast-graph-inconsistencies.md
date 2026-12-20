# Forecast graph inconsistencies — Owner screenshot analysis

## Evidence boundaries

The current UI is an exploratory fixture/live-model view, not a validated dispatch or price-formation model. The active renewable calibration remains `national-seasonal-v1` with status `configured_unverified`; no activated renewable calibration is evidenced here. Negative day-ahead prices are possible in real markets, but this specific active model is unverified and its clamp creates artificial plateaus.

## Orange recommendation window

Observed `recommended_window` spans **23:00 to 18:00**, but the only four cheapest points are **23:00, 23:15, 23:30 and 17:45**. The algorithm takes the four cheapest points and uses `min(ts)` through `max(ts)+15 min`. It therefore renders a misleading **19-hour continuous block**, although 17:45 is isolated and 18:00 is not a model boundary. The orange end is merely `max(selected_ts)+15 min`, not a forecast/source transition or operational charging limit.

**Disposition:** visualization defect, BKL-018. Split into contiguous windows with gaps; do not imply that the entire interval is recommended.

## Source/model transition and zero-price plateau

At 22:45, exchange is **22.634**, origin `source_copy`. At 23:00, the raw model result is **−0.717802**, clamped to **0**, with p90 **2.285865**. There are **126 zero intervals**. Actual negative prices can occur, but the active unverified model cannot distinguish a genuine negative-price forecast from a model undershoot. `max(0, value)` hides that distinction and produces a flat zero segment.

Active model evidence: intercept **0.852331**, residual coefficient **3.40393**, mean biomass **4,124.99 MW**, hydro **1,778.05 MW**.

Examples:

- 23:00: load 47,356.91 MW, wind 44,714.07 MW, biomass+hydro 5,903.04 MW; residual **−3,260 MW**, raw **−0.7178 ct/kWh**.
- 17:45: load 62,637.92 MW, wind 65,938.03 MW; residual **−9,203 MW**, raw **−0.5286 ct/kWh**.
- 18:45: residual **−12,476 MW**, raw **−1.6944 ct/kWh**.

The 22:45/23:00 jump also crosses from exact source data to modelled price. Hourly nearest-weather selection can add discontinuities. This is not evidence of a real Merit Order or a physical merit-order boundary.

## Missing load/residual-load context

Observed load exists and varies materially: 00h **45,408.87**, 06h **60,028.89**, 10h **64,296.79**, 16h **61,326.83**, 22h **50,765.41 MW**. The UI does not display load or residual load, so users cannot see why the linear price feature changes. Adding these series is a visualization task, not evidence of a better model.

## Price formation is not Merit Order

The current model is a linear residual-load coefficient plus hour/month offsets and empirical residual intervals. It does not model a generator stack, marginal unit, fuel-specific marginal cost, ramping, must-run constraints, imports, scarcity or curtailment bidding. BKL-019 owns an explainable residual-merit-order redesign with calibrated marginal unit and chronological backtest.

## CO2 fallback discontinuity/double-count risk

When no exact hourly carrier set exists, forecast constructs carriers as means over all history, including actual coal/gas values, and sets `forecast_residual=True`. Positive residual can therefore add a fossil residual term **on top of mean fossil carriers**, causing discontinuity and possible double counting. This differs from intervals with exact hourly carrier data and needs a targeted fix in BKL-018; model consistency belongs to BKL-019.

## Options

**A — visualization and honesty first (recommended immediate work):** contiguous windows, explicit estimate/source boundary, load and residual-load displays, distinguish real negative values from clamp zeros, and remove mean-fossil+residual double allocation. These changes improve interpretation without claiming a new price model.

**B — residual Merit Order redesign:** calibrated marginal unit/stack with observed residual load, renewable must-run/surplus, import/export and scarcity treatment plus rolling holdout/backtest. This is a model change requiring separate validation; not justified by the screenshot alone.
