"""Read-only metrics for an already captured local history database."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json

from .calibration import CalibrationModel, fit_candidate, mae, model_from_dict, seasonal_baseline
from .load_price import LoadPriceModel, baseline_load, baseline_price
from .persistence import SQLiteRepository


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("database")
    args = parser.parse_args()
    repository = SQLiteRepository(args.database)
    raw = repository.connection.execute("SELECT COUNT(*), MIN(ts), MAX(ts) FROM raw_observations").fetchone()
    runs = repository.connection.execute("SELECT run_id, provider, quality_status FROM observation_runs ORDER BY run_id").fetchall()
    learning = repository.learning_examples()
    renewable = repository.calibration_examples()
    from .load_price import guarded_load_price_recalibrate
    from .calibration import guarded_recalibrate
    now = datetime.now(timezone.utc)
    load_result = guarded_load_price_recalibrate(repository, learning, now)
    renewable_result = guarded_recalibrate(repository, renewable, now)
    split = int(len(learning) * 0.7)
    train, holdout = learning[:split], learning[split:]
    candidate_load = LoadPriceModel(**load_result["evidence"]["model"])
    horizons = {}
    for hours in (24, 48, 72, 168):
        rows = holdout[-hours:]
        horizons[str(hours)] = {"rows": len(rows), "load_mae_mw": sum(abs(candidate_load.predict_load(row["ts"]) - row["load"]) for row in rows) / len(rows), "load_baseline_mae_mw": sum(abs(baseline_load(row, train) - row["load"]) for row in rows) / len(rows), "price_mae_ct_kwh": sum(abs(candidate_load.predict_price(row["ts"], sum(row.get(target, 0) for target in ("wind_onshore", "wind_offshore", "solar")), 0)["value"] - row["day_ahead_price"] * 0.1) for row in rows) / len(rows), "price_baseline_mae_ct_kwh": sum(abs(baseline_price(row, train) - row["day_ahead_price"] * 0.1) for row in rows) / len(rows)}
    output = {"raw": {"rows": raw[0], "first": raw[1], "last": raw[2]}, "runs": [dict(row) for row in runs], "learning_examples": len(learning), "renewable_examples": len(renewable), "load_price": load_result, "renewable": renewable_result, "horizons": horizons}
    print(json.dumps(output, default=str, indent=2))


if __name__ == "__main__":
    main()
