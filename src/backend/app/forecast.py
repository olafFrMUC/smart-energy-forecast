from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .domain import CarbonPoint, ForecastPoint, MarketPoint, NightInterval, PriceConfig, WeatherSample, Window, utc
from .co2 import MixCO2Model, StorageScenario, TradeScenario, REQUIRED as CO2_REQUIRED
from .load_price import wind_spatial_features


@dataclass(frozen=True)
class ForecastInput:
    issued_at: datetime
    weather: list[WeatherSample]
    history: list[MarketPoint]
    carbon: list[CarbonPoint]
    config: PriceConfig = PriceConfig()
    model_version: str = "fixture-v1"
    renewable_model: object | None = None
    price_model: object | None = None
    co2_model: object | None = None
    storage_scenario: StorageScenario = StorageScenario()
    trade_scenario: TradeScenario = TradeScenario()
    night_intervals: list[NightInterval] = field(default_factory=list)


def contiguous_windows(points) -> list[Window]:
    points = sorted(points, key=lambda point: point.ts)
    if not points:
        return []
    groups = [[points[0]]]
    for point in points[1:]:
        if point.ts - groups[-1][-1].ts == timedelta(minutes=15):
            groups[-1].append(point)
        else:
            groups.append([point])
    return [Window(group[0].ts, group[-1].ts + timedelta(minutes=15)) for group in groups]


class WeeklyForecaster:
    interval_seconds = 900
    interval_hours = 0.25
    intervals = 672

    def generate(self, data: ForecastInput) -> dict:
        issued = utc(data.issued_at)
        if not data.weather or not data.carbon:
            from .domain import ContractError
            raise ContractError("insufficient_input", "Weather and carbon fixtures are required")
        by_location: dict[str, list[WeatherSample]] = {}
        for row in data.weather:
            by_location.setdefault(row.location_id, []).append(row)
        for rows in by_location.values():
            rows.sort(key=lambda row: row.ts)
        all_weather = [row for rows in by_location.values() for row in rows]
        if not all_weather:
            raise ValueError("weather required")
        prices = {utc(row.ts): row.value * 0.1 for row in data.history if row.series == "day_ahead_price"}
        series = {name: [] for name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh", "wind_mw", "solar_mw", "biomass_mw", "hydro_mw", "load_mw", "residual_load_mw")}
        bias_anchor = max(prices) if prices else None
        bias_offset = 0.0
        storage_soc = data.storage_scenario.initial_soc_mwh
        trade_delta_mw = data.trade_scenario.net_import_delta_mw
        history_means: dict[str, float] = {}
        history_counts: dict[str, int] = {}
        for row in data.history:
            history_means[row.series] = history_means.get(row.series, 0.0) + row.value
            history_counts[row.series] = history_counts.get(row.series, 0) + 1
        history_means = {name: total / history_counts[name] for name, total in history_means.items()}

        def conditions(ts):
            hour = ts.replace(minute=0, second=0, microsecond=0)
            weather = [min(rows, key=lambda row: abs((row.ts - ts).total_seconds())) for rows in by_location.values()]
            if data.renewable_model is not None:
                renewable = data.renewable_model.predict(data.weather, ts)
                wind = renewable["wind_onshore"] + renewable["wind_offshore"]
                solar = renewable["solar"]
            else:
                renewable = None
                wind = sum(max(0.0, row.wind_100m_ms) ** 3 * 45 for row in weather)
                solar = sum(max(0.0, row.radiation_wm2) * 22 * (1 - row.cloud_cover_pct / 150) for row in weather)
            carriers = {row.series: row.value for row in data.history if utc(row.ts) == hour}
            actual_carriers = bool(carriers) and all(name in carriers for name in CO2_REQUIRED)
            if not carriers:
                carriers = dict(history_means)
            else:
                for name in ("biomass", "hydro", "load"):
                    if name not in carriers:
                        if name in history_means:
                            carriers[name] = history_means[name]
                        elif name in ("biomass", "hydro") and data.price_model is not None:
                            fallback_val = getattr(data.price_model, f"mean_{name}", 0.0)
                            if fallback_val:
                                carriers[name] = float(fallback_val)
            if not actual_carriers:
                for fossil in ("coal", "gas", "lignite"):
                    carriers[fossil] = 0.0  # Residual fossil is allocated separately, never on top of fossil averages.
            predicted_load = data.price_model.predict_load(ts) if data.price_model is not None else carriers.get("load", 0.0)
            residual = predicted_load - wind - solar - carriers.get("biomass", 0.0) - carriers.get("hydro", 0.0)
            return renewable, wind, solar, carriers, actual_carriers, predicted_load, residual, weather

        causal_residuals: list[tuple[datetime, float]] = []

        def _build_price_context(ts: datetime, res_val: float, weather_samples: list[WeatherSample]) -> dict:
            cutoff_24h = ts - timedelta(hours=24)
            win_vals = [val for prev_ts, val in causal_residuals if cutoff_24h <= prev_ts <= ts]
            win_vals.append(res_val)
            spread_24h = (max(win_vals) - min(win_vals)) / 10000.0
            mean_24h = sum(win_vals) / len(win_vals)
            dev_24h = (res_val - mean_24h) / 10000.0

            target_1h = ts - timedelta(hours=1)
            prev_1h = [val for prev_ts, val in causal_residuals if prev_ts <= target_1h]
            ramp_1h = (res_val - prev_1h[-1]) / 10000.0 if prev_1h else 0.0

            target_3h = ts - timedelta(hours=3)
            prev_3h = [val for prev_ts, val in causal_residuals if prev_ts <= target_3h]
            ramp_3h = (res_val - prev_3h[-1]) / 10000.0 if prev_3h else 0.0

            wind_diff, wind_log_ratio = wind_spatial_features(weather_samples)
            return {
                "spread_24h": spread_24h,
                "dev_24h": dev_24h,
                "ramp_1h": ramp_1h,
                "ramp_3h": ramp_3h,
                "wind_diff": wind_diff,
                "wind_log_ratio": wind_log_ratio,
            }

        anchor_conditions = None
        if bias_anchor is not None:
            anchor_conditions = conditions(bias_anchor)
            _, wind, solar, _, _, _, residual, anchor_weather = anchor_conditions
            anchor_scenario = data.storage_scenario.apply(residual, storage_soc, dt_hours=self.interval_hours)
            anchor_residual = anchor_scenario["adjusted_residual_mw"] - trade_delta_mw
            if data.price_model is not None:
                if hasattr(data.price_model, "predict_price_with_context"):
                    anchor_ctx = _build_price_context(bias_anchor, anchor_residual, anchor_weather)
                    model_at_anchor = data.price_model.predict_price_with_context(bias_anchor, wind, solar, data.history, residual_override=anchor_residual, context=anchor_ctx)["value"]
                else:
                    model_at_anchor = data.price_model.predict_price(bias_anchor, wind, solar, data.history, residual_override=anchor_residual)["value"]
            else:
                model_at_anchor = max(2.0, 24.0 - wind / 5000 - solar / 7000)
            bias_offset = prices[bias_anchor] - model_at_anchor

        for index in range(self.intervals):
            ts = issued + timedelta(minutes=15 * (index + 1))
            hour = ts.replace(minute=0, second=0, microsecond=0)
            renewable, wind, solar, carriers, actual_carriers, predicted_load, residual, weather = anchor_conditions if hour == bias_anchor and anchor_conditions is not None else conditions(ts)
            exchange = prices.get(hour)
            exchange_origin = "source_copy" if exchange is not None else "estimated"
            scenario = data.storage_scenario.apply(residual, storage_soc, dt_hours=self.interval_hours)
            storage_soc = scenario["soc_mwh"]
            scenario_residual = scenario["adjusted_residual_mw"] - trade_delta_mw
            price_ctx = _build_price_context(ts, scenario_residual, weather)
            causal_residuals.append((ts, scenario_residual))
            if exchange is None and data.price_model is not None:
                if hasattr(data.price_model, "predict_price_with_context"):
                    learned_price = data.price_model.predict_price_with_context(ts, wind, solar, data.history, residual_override=scenario_residual, context=price_ctx)
                else:
                    learned_price = data.price_model.predict_price(ts, wind, solar, data.history, residual_override=scenario_residual)
            else:
                learned_price = None
            if learned_price is not None:
                exchange = learned_price["value"]
            elif exchange is None:
                exchange = max(2.0, 24.0 - wind / 5000 - solar / 7000)
            if exchange_origin == "estimated" and bias_anchor is not None:
                decay = min(1.0, max(0.0, 1.0 - (ts - bias_anchor).total_seconds() / (48 * 3600)))
                offset = bias_offset * decay
                exchange += offset
                p10 = (learned_price["p10"] + offset) if learned_price is not None else round(exchange * 0.85, 6)
                p90 = (learned_price["p90"] + offset) if learned_price is not None else round(exchange * 1.15, 6)
            else:
                p10 = learned_price["p10"] if learned_price is not None else None
                p90 = learned_price["p90"] if learned_price is not None else None
            exchange_point = ForecastPoint(ts, round(exchange, 6), exchange_origin, p10, p90)
            retail_components = data.config.retail_components(exchange)
            retail = ForecastPoint(ts, round(retail_components["gross_retail_ct_kwh"], 6), "derived", components={name: round(value, 6) if isinstance(value, float) else value for name, value in retail_components.items()})
            mix_row = {**carriers, "load": predicted_load, "wind_onshore": wind - (renewable["wind_offshore"] if data.renewable_model is not None else 0.0), "wind_offshore": renewable["wind_offshore"] if data.renewable_model is not None else 0.0, "solar": solar}
            mix_row["forecast_residual"] = not actual_carriers
            carbon_result = (data.co2_model or MixCO2Model()).intensity(mix_row, scenario_residual, trade_delta_mw=trade_delta_mw)
            carbon = carbon_result["value"]
            series["exchange_ct_kwh"].append(exchange_point)
            series["retail_ct_kwh"].append(retail)
            series["co2_g_kwh"].append(ForecastPoint(ts, round(carbon, 6), "estimated"))
            series["wind_mw"].append(ForecastPoint(ts, round(wind, 6), "derived"))
            series["solar_mw"].append(ForecastPoint(ts, round(solar, 6), "derived"))
            series["biomass_mw"].append(ForecastPoint(ts, round(carriers.get("biomass", 0.0), 6), "derived"))
            series["hydro_mw"].append(ForecastPoint(ts, round(carriers.get("hydro", 0.0), 6), "derived"))
            series["load_mw"].append(ForecastPoint(ts, round(predicted_load, 6), "derived"))
            series["residual_load_mw"].append(ForecastPoint(ts, round(scenario_residual, 6), "derived"))
        cheapest = sorted(series["retail_ct_kwh"], key=lambda point: point.value)[:4]
        windows = contiguous_windows(cheapest)
        result = {"issued_at": issued, "interval_seconds": 900, "horizon_hours": 168, **series, "recommended_windows": windows, "night_intervals": data.night_intervals, "model_version": data.model_version, "data_mode": "fixture_derived_not_live", "retail_price_formation": data.config.metadata()}
        if data.renewable_model is not None:
            result.update(calibration_version=data.renewable_model.version, calibration_status=data.renewable_model.status)
        if data.price_model is not None:
            result.update(load_price_version=data.price_model.version, load_price_status=data.price_model.status)
        active_co2_model = data.co2_model or MixCO2Model()
        result.update(co2_model_version=active_co2_model.version, co2_model_status=active_co2_model.status, storage_scenario=data.storage_scenario.name)
        return result
