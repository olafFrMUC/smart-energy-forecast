# BKL-011 seasonal renewable calibration evidence

## Implemented and executed locally

- Six configurable representative weather regions: coast/north, inland north, east, west/Ruhr, south/Munich and separate offshore. Weights are planning configuration, not plant-level coverage. The explicit legacy three-point fixture remains deterministic.
- Non-negative wind_onshore/offshore/solar calibration uses regional raw shapes, UTC radiation/cloud and month/hour-of-year terms. Tests prove summer/winter and day/night behavior.
- Daily/on-demand guarded recalibration uses chronological 70/30 train/holdout, no random split, candidate versus predecessor and seasonal baseline for each target. Activation persists version, evidence and activation time; worse candidates are retained only as candidates. Insufficient data is explicit.
- Raw weather/market values retain UTC, provider/location/carrier, source unit/value, origin, ingestion run and quality status. Idempotent raw storage is separate from forecasts and model versions. `renewable_analysis` and CSV export are tested.
- Live runtime captures observations, invokes daily guarded recalibration and exposes calibration version/status through forecast and `/health` without a quality claim. Persistent runtime database is configurable with `SEF_DATABASE_PATH`.

## Bounded real public evidence

Command per bounded day: `.venv-sef/Scripts/python -m app.backfill --start <UTC> --end <UTC> --max-pages 1`, with one Open-Meteo multi-region archive request and one Energy-Charts public_power request per page.

- Initial attempts returned HTTP 400; a direct archive contract check succeeded and isolated unencoded `+00:00` in the Energy-Charts query. The backfill now uses `urlencode`; no provider loop or bulk request followed.
- Winter `2025-01-15T00:00Z` through `23:00Z`: **144 weather rows (6×24), 1,395 market/carrier rows**.
- Summer `2025-06-15T00:00Z` through `23:00Z`: **144 weather rows, 1,395 market/carrier rows**.

These are successful bounded seasonal raw-data captures, not continuous 24-month proof or national forecast-quality validation. No Electricity Maps/paid request was made.

## Remaining BKL-011 gap

BKL-011 remains **open** specifically for longer chronological real-history calibration/holdout evaluation toward the target 24 months and assessment of representative/national accuracy. Local guarded activation tests and two bounded seasonal days do not establish that accuracy.
