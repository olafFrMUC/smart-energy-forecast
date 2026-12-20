"""Frozen offline BKL-035 scenario sensitivities; no network, fitting or activation."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "backend"))

from app.calibration import model_from_dict
from app.co2 import MixCO2Model, StorageScenario, TradeScenario
from app.domain import CarbonPoint, MarketPoint, WeatherSample, utc
from app.forecast import ForecastInput, WeeklyForecaster
from app.load_price import model_from_evidence

DATABASE = PROJECT_ROOT / "src" / "backend" / "var" / "history-2024-2026.db"
ISSUED_AT = datetime(2025, 12, 2, tzinfo=timezone.utc)
INTERVAL_HOURS = 0.25
TRADE_DELTA_MW = 2000.0
STORAGE = StorageScenario(
    capacity_mwh=8000.0,
    power_mw=2000.0,
    round_trip_efficiency=0.9,
    initial_soc_mwh=4000.0,
    name="storage_2000mw_8000mwh_initial4000_eta090",
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def evidence_sha256(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def load_inputs(connection):
    active = connection.execute("SELECT version, evidence FROM models WHERE id=1").fetchone()
    if active is None:
        raise RuntimeError("No persisted ACTIVE renewable model")
    renewable = model_from_dict(json.loads(active["evidence"])["model"])
    price_raw = connection.execute("SELECT value FROM config WHERE key='active_load_price_model'").fetchone()
    if price_raw is None:
        raise RuntimeError("No persisted ACTIVE load/price model")
    price = model_from_evidence(json.loads(price_raw[0]))

    history_start = ISSUED_AT - timedelta(hours=24)
    history_rows = connection.execute(
        "SELECT carrier,ts,value,unit,origin FROM raw_observations "
        "WHERE provider='energy-charts' AND ts>=? AND ts<=? ORDER BY ts,carrier",
        (history_start.isoformat(), ISSUED_AT.isoformat()),
    ).fetchall()
    history = [
        MarketPoint(utc(row["ts"]), row["carrier"], row["value"], row["unit"], row["carrier"], origin=row["origin"])
        for row in history_rows
    ]

    weather_start = ISSUED_AT - timedelta(hours=1)
    weather_end = ISSUED_AT + timedelta(hours=169)
    weather_rows = connection.execute(
        "SELECT location,carrier,ts,value,origin FROM raw_observations "
        "WHERE provider='open-meteo' AND ts>=? AND ts<=? ORDER BY location,ts,carrier",
        (weather_start.isoformat(), weather_end.isoformat()),
    ).fetchall()
    grouped = {}
    for row in weather_rows:
        grouped.setdefault((row["location"], row["ts"]), {})[row["carrier"]] = row
    weather = []
    for (location, ts), values in sorted(grouped.items()):
        required = {"weather", "radiation", "temperature_2m", "cloud_cover"}
        if not required <= set(values):
            raise RuntimeError(f"Incomplete persisted weather at {location}/{ts}")
        weather.append(WeatherSample(
            location,
            utc(ts),
            values["radiation"]["value"],
            values["weather"]["value"],
            values["temperature_2m"]["value"],
            values["cloud_cover"]["value"],
            values["weather"]["origin"],
        ))

    carbon = [CarbonPoint(ISSUED_AT + timedelta(hours=index), 0.0, "unused-derived-offline-placeholder", "derived") for index in range(169)]
    data = ForecastInput(
        ISSUED_AT,
        weather,
        history,
        carbon,
        model_version="frozen-existing-models-no-refit",
        renewable_model=renewable,
        price_model=price,
        co2_model=MixCO2Model(),
    )
    metadata = {
        "database": str(DATABASE),
        "database_sha256": sha256(DATABASE),
        "issued_at": ISSUED_AT.isoformat(),
        "history_window": {"start": history_start.isoformat(), "end": ISSUED_AT.isoformat(), "rows": len(history)},
        "weather_window": {"start": weather_start.isoformat(), "end": weather_end.isoformat(), "samples": len(weather)},
        "post_cutoff_market_rows": 0,
        "renewable_model": {"version": renewable.version, "status": renewable.status, "evidence_sha256": evidence_sha256(active["evidence"])},
        "load_price_model": {"version": price.version, "status": price.status, "model_type": price.model_type, "evidence_sha256": evidence_sha256(price_raw[0])},
        "co2_model": {"version": data.co2_model.version, "status": data.co2_model.status, "source": "unchanged configured default; no persisted active mix config", "import_factor": data.co2_model.import_factor, "gas_share": data.co2_model.gas_share, "coal_share": data.co2_model.coal_share},
    }
    return data, metadata


def metrics(bundle, baseline):
    residual = [point.value for point in bundle["residual_load_mw"]]
    baseline_residual = [point.value for point in baseline["residual_load_mw"]]
    estimated = [(point, base) for point, base in zip(bundle["exchange_ct_kwh"], baseline["exchange_ct_kwh"]) if point.origin == "estimated"]
    source_copy = [(point, base) for point, base in zip(bundle["exchange_ct_kwh"], baseline["exchange_ct_kwh"]) if point.origin == "source_copy"]
    load = [point.value for point in bundle["load_mw"]]
    co2 = [point.value for point in bundle["co2_g_kwh"]]
    baseline_load = [point.value for point in baseline["load_mw"]]
    baseline_co2 = [point.value for point in baseline["co2_g_kwh"]]
    residual_mwh = sum(residual) * INTERVAL_HOURS
    baseline_residual_mwh = sum(baseline_residual) * INTERVAL_HOURS
    surplus_mwh = sum(max(0.0, -value) for value in residual) * INTERVAL_HOURS
    baseline_surplus_mwh = sum(max(0.0, -value) for value in baseline_residual) * INTERVAL_HOURS
    price_deltas = [point.value - base.value for point, base in estimated]
    weighted_co2 = sum(value * demand for value, demand in zip(co2, load)) / sum(load)
    baseline_weighted_co2 = sum(value * demand for value, demand in zip(baseline_co2, baseline_load)) / sum(baseline_load)
    return {
        "intervals": len(residual),
        "residual_mean_mw": sum(residual) / len(residual),
        "residual_delta_mean_mw": (sum(residual) - sum(baseline_residual)) / len(residual),
        "residual_total_mwh": residual_mwh,
        "residual_delta_mwh": residual_mwh - baseline_residual_mwh,
        "potential_surplus_mwh": surplus_mwh,
        "potential_surplus_delta_mwh": surplus_mwh - baseline_surplus_mwh,
        "estimated_prices": len(estimated),
        "estimated_price_delta_mean_ct_kwh": sum(price_deltas) / len(price_deltas),
        "estimated_price_delta_min_ct_kwh": min(price_deltas),
        "estimated_price_delta_max_ct_kwh": max(price_deltas),
        "source_copy_prices": len(source_copy),
        "source_copy_max_abs_delta_ct_kwh": max((abs(point.value - base.value) for point, base in source_copy), default=0.0),
        "co2_proxy_load_weighted_g_kwh": weighted_co2,
        "co2_proxy_delta_load_weighted_g_kwh": weighted_co2 - baseline_weighted_co2,
        "load_max_abs_delta_mw": max(abs(value - base) for value, base in zip(load, baseline_load)),
    }


def main():
    uri = f"file:{DATABASE.resolve().as_posix()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        data, metadata = load_inputs(connection)
        coverage = connection.execute("SELECT COUNT(*),MIN(ts),MAX(ts) FROM raw_observations").fetchone()
        metadata["raw_observations"] = {"rows": coverage[0], "first": coverage[1], "last": coverage[2]}
    finally:
        connection.close()

    scenarios = {
        "baseline": (StorageScenario(), TradeScenario()),
        "storage_only": (STORAGE, TradeScenario()),
        "trade_import_2000": (StorageScenario(), TradeScenario(TRADE_DELTA_MW, "incremental_net_import_plus_2000mw")),
        "trade_export_2000": (StorageScenario(), TradeScenario(-TRADE_DELTA_MW, "incremental_net_import_minus_2000mw")),
        "joint_import_2000": (STORAGE, TradeScenario(TRADE_DELTA_MW, "joint_storage_plus_net_import_2000mw")),
        "joint_export_2000": (STORAGE, TradeScenario(-TRADE_DELTA_MW, "joint_storage_minus_net_import_2000mw")),
    }
    bundles = {
        name: WeeklyForecaster().generate(replace(data, storage_scenario=storage, trade_scenario=trade))
        for name, (storage, trade) in scenarios.items()
    }
    baseline = bundles["baseline"]
    results = {name: metrics(bundle, baseline) for name, bundle in bundles.items()}
    output = {
        "metadata": metadata,
        "scenario_configuration": {
            "trade_delta_mw": [-TRADE_DELTA_MW, 0.0, TRADE_DELTA_MW],
            "trade_bound_note": "Constant exogenous incremental sensitivity; +/-2000 MW is 13.333333% of the unchanged synthetic 15000 MW import stack capacity used only as a scale reference, not NTC or realized flow. The frozen ACTIVE linear model does not dispatch that stack.",
            "storage": {"capacity_mwh": STORAGE.capacity_mwh, "power_mw": STORAGE.power_mw, "round_trip_efficiency": STORAGE.round_trip_efficiency, "initial_soc_mwh": STORAGE.initial_soc_mwh, "dt_hours": INTERVAL_HOURS},
            "scenario_order": "baseline residual -> unchanged storage heuristic -> subtract incremental net-import F",
        },
        "results": results,
        "interpretation": "Deterministic scenario deltas only; no forecast-skill, causal-effect, measured-CO2, realized-flow, NTC, partner, network or curtailment claim.",
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
