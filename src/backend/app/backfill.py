"""Bounded public history capture for reusable calibration analysis."""
import argparse
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from .adapters import CARRIER_FIELDS, fetch_json
from .calibration import REGION_COORDINATES
from .domain import MarketPoint, WeatherSample, utc
from .persistence import SQLiteRepository


def windows(start, end, page_hours=24, max_pages=1):
    current = utc(start)
    end = utc(end)
    for _ in range(max_pages):
        page_end = min(current + timedelta(hours=page_hours), end)
        if current >= page_end:
            break
        yield current, page_end
        current = page_end


def capture_page(repository, start, end, run_id):
    """One Open-Meteo multi-region request plus one Energy-Charts power request."""
    locations = list(REGION_COORDINATES.items())
    query = ("https://archive-api.open-meteo.com/v1/archive?latitude=" + ",".join(str(v[0]) for _, v in locations) + "&longitude=" + ",".join(str(v[1]) for _, v in locations) + f"&start_date={start.date()}&end_date={end.date()}&hourly=temperature_2m,cloud_cover,shortwave_radiation,wind_speed_100m&timezone=UTC&wind_speed_unit=ms")
    payload = fetch_json(query)
    payloads = payload if isinstance(payload, list) else [payload]
    weather = []
    for location, data in zip(REGION_COORDINATES, payloads):
        hourly = data["hourly"]
        for index, timestamp in enumerate(hourly["time"]):
            weather.append(WeatherSample(location, utc(timestamp + "Z"), hourly["shortwave_radiation"][index], hourly["wind_speed_100m"][index], hourly["temperature_2m"][index], hourly["cloud_cover"][index]))
    energy = fetch_json("https://api.energy-charts.info/v2/public_power?" + urlencode({"country": "de", "start": start.isoformat(), "end": end.isoformat()}))
    points = []
    for row in energy["data"]:
        load = row.get("values", {}).get("load")
        if load is not None:
            points.append(MarketPoint(utc(row["timestamp"]), "load", load, "MW", "load"))
        for series, field in CARRIER_FIELDS.items():
            value = row.get("values", {}).get(field)
            if value is not None:
                points.append(MarketPoint(utc(row["timestamp"]), series, value, "MW", field, series))
    flow = fetch_json("https://api.energy-charts.info/v2/cbpf?" + urlencode({"country": "de", "start": start.isoformat(), "end": end.isoformat()}))
    for row in flow["data"]:
        signed_values = [value for key, value in row.get("values", {}).items() if key != "sum" and value is not None]
        if signed_values:
            signed = sum(signed_values) * 1000
            points.append(MarketPoint(utc(row["timestamp"]), "import", max(0, signed), "MW", "cbpf", origin="derived"))
            points.append(MarketPoint(utc(row["timestamp"]), "export", max(0, -signed), "MW", "cbpf", origin="derived"))
    price = fetch_json("https://api.energy-charts.info/v2/price?" + urlencode({"bzn": "DE-LU", "start": start.isoformat(), "end": end.isoformat()}))
    for row in price["data"]:
        value = row.get("values", {}).get("day_ahead_price")
        if value is not None:
            points.append(MarketPoint(utc(row["timestamp"]), "day_ahead_price", value, "EUR_MWH", "day_ahead_price"))
    repository.capture_weather(weather, run_id)
    repository.capture_market(points, run_id)
    return {"weather_rows": len(weather), "market_rows": len(points), "start": start.isoformat(), "end": end.isoformat()}


def main():
    parser = argparse.ArgumentParser(description="Bounded public renewable-history capture; no bulk default")
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--database", default=":memory:")
    parser.add_argument("--page-hours", type=int, default=24)
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--backtest", action="store_true")
    args = parser.parse_args()
    repository = SQLiteRepository(args.database)
    for index, (start, end) in enumerate(windows(datetime.fromisoformat(args.start), datetime.fromisoformat(args.end), args.page_hours, args.max_pages)):
        print(capture_page(repository, start, end, f"backfill-{index}"))
    if args.backtest:
        from .load_price import guarded_load_price_recalibrate
        result = guarded_load_price_recalibrate(repository, repository.learning_examples(), datetime.now(timezone.utc))
        print(result)


if __name__ == "__main__":
    main()
