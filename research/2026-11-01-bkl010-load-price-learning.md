# BKL-010 seasonal load/residual-load and price learning

## Implemented and tested

The BKL-011 raw store and guarded candidate/active persistence are reused. Energy-Charts load, carriers, cbpf import/export and prices use the same UTC/source/origin/run/quality metadata and idempotent bounded backfill.

- Explainable load profiles use Europe/Berlin hour, weekday, German holiday (including Easter) and month; UTC/DST conversion and same-weekday/hour baseline are explicit.
- `residual_load = load - wind_onshore - wind_offshore - solar - biomass - hydro`; nuclear is excluded and negative surplus remains visible.
- Unknown prices use an explainable residual-load coefficient, hour/month effects and empirical training-residual p10/p90 quantiles. Known day-ahead values remain `source_copy`.
- Daily runtime candidate training uses chronological 70/30 holdout and compares candidate, predecessor and same-weekday/hour load or hourly price baselines. Only non-regressing candidates activate; version/metrics/evaluation time persist and health exposes version/status.

Synthetic deterministic tests cover activation, retention, insufficient data, negative residual, German holiday and empirical intervals. The activation fixture records 36 later holdout rows; it is not real-history quality evidence.

## Bounded real history and STOP

Two monthly pages were executed with weather, public power, cbpf and prices:

- January 2025 (`2025-01-01T00:00Z` through `2025-01-31T23:00Z`): **4,464 weather rows and 54,258 market rows**.
- June 2025 (`2025-06-01T00:00Z` through `2025-06-30T23:00Z`): **4,320 weather rows and 52,506 market rows**.

The first run omitted `load` from capture and therefore had zero complete learning examples. After fixing it, the second run captured the row counts above. Its backtest then stopped on a naive `datetime.now()` timezone error. That CLI bug is fixed to `datetime.now(timezone.utc)`, but no further provider attempt was made within the bounded three-attempt budget. **No real baseline/candidate metrics or real activation are claimed.** Full backend evidence is 29 passed, one deprecation warning in 24.13 s.

## Remaining BKL-010/011 gaps

Both remain **open**. BKL-010 needs at least 12, target 24 months continuous real history, real chronological baseline/holdout metrics and seasonal/holiday coverage. BKL-011 still needs longer national renewable calibration/holdout and accuracy assessment. Two non-contiguous months do not close either requirement.
