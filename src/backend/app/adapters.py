from datetime import timedelta
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from .domain import CarbonPoint, ContractError, MarketPoint, NightInterval, WeatherSample, utc
from .calibration import REGION_COORDINATES

REQUIRED_CARRIERS = ("wind_onshore", "wind_offshore", "solar", "biomass", "hydro", "gas", "coal", "nuclear")
LOCATIONS = ("de_north", "de_south", "de_west")
LOCATION_COORDINATES = {"de_north": (54.0, 9.0), "de_south": (48.1, 11.6), "de_west": (51.5, 7.0)}
CARRIER_FIELDS = {
    "wind_onshore": "wind_onshore", "wind_offshore": "wind_offshore", "solar": "solar",
    "biomass": "biomass", "hydro": "hydro_run_of_river", "gas": "fossil_gas",
    "coal": "fossil_hard_coal", "lignite": "fossil_brown_coal_lignite", "oil": "fossil_oil",
    "coal_derived_gas": "fossil_coal_derived_gas", "geothermal": "geothermal",
    "hydro_reservoir": "hydro_water_reservoir", "hydro_pumped_storage": "hydro_pumped_storage",
    "waste": "waste", "other": "others",
}


def fetch_json(url: str) -> dict:
    try:
        with urlopen(url, timeout=30) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise ContractError("provider_unavailable", "Provider request failed", {"url_class": url.split("?", 1)[0]}) from error


class WeatherFixtureAdapter:
    refresh_hours = 4

    def __init__(self, payload: dict, locations=LOCATIONS):
        self.payload, self.locations = payload, locations

    def read(self) -> list[WeatherSample]:
        result = []
        for location in self.locations:
            raw = self.payload.get(location)
            if not raw or len(raw) != 168:
                raise ContractError("provider_unavailable", "Missing required weather location", {"location": location})
            for row in raw:
                result.append(WeatherSample(location, utc(row["ts"]), row["radiation_wm2"], row["wind_100m_ms"], row["temperature_2m_c"], row["cloud_cover_pct"]))
        return interpolate_weather(result)


class MarketFixtureAdapter:
    def __init__(self, rows: list[dict], required_carriers=REQUIRED_CARRIERS):
        self.rows, self.required_carriers = rows, required_carriers

    def read(self) -> list[MarketPoint]:
        present = {row["series"] for row in self.rows}
        required = {"load", "import", "export", "day_ahead_price", *self.required_carriers}
        missing = required - present
        if missing:
            raise ContractError("missing_required_series", "Required market series missing", {"series": sorted(missing)})
        return [MarketPoint(utc(row["ts"]), row["series"], row["value"], row["unit"], row["source_field"], row.get("carrier"), row.get("origin", "source_copy")) for row in self.rows]

    @staticmethod
    def eur_mwh_to_ct_kwh(value: float) -> float:
        return value * 0.1


class CarbonFixtureAdapter:
    def __init__(self, rows: list[dict], available: bool = True):
        self.rows, self.available = rows, available

    def read(self) -> list[CarbonPoint]:
        if not self.available:
            raise ContractError("provider_unavailable", "Recorded carbon fixture unavailable")
        if not self.rows:
            raise ContractError("access_unverified", "Empty carbon history is not a successful live backfill")
        return [CarbonPoint(utc(row["ts"]), row["co2_g_kwh"], row["source"], row["origin"]) for row in self.rows]


class OpenMeteoLiveAdapter:
    refresh_hours = 4

    def __init__(self, transport=fetch_json, model: str | None = None):
        self.transport = transport
        selected_model = os.getenv("SEF_OPEN_METEO_MODEL", "ecmwf_ifs025") if model is None else model
        self.model = selected_model.strip() or None
        self.night_intervals: list[NightInterval] = []

    @staticmethod
    def munich_nights(payload: dict) -> list[NightInterval]:
        try:
            daily = payload["daily"]
            days, sunrises, sunsets = daily["time"], daily["sunrise"], daily["sunset"]
            horizon = utc(payload["hourly"]["time"][-1] + "Z") + timedelta(hours=1)
            nights = [NightInterval(utc(days[0] + "T00:00Z"), utc(sunrises[0] + "Z"))]
            for index, sunset in enumerate(sunsets):
                if sunset is None:
                    continue
                next_sunrise = sunrises[index + 1] if index + 1 < len(sunrises) else None
                end = utc(next_sunrise + "Z") if next_sunrise is not None else horizon
                nights.append(NightInterval(utc(sunset + "Z"), min(end, horizon)))
            return [night for night in nights if night.start < night.end]
        except (KeyError, IndexError, TypeError, ValueError, ContractError):
            return []

    def read(self) -> list[WeatherSample]:
        samples = []
        fields = "temperature_2m,cloud_cover,shortwave_radiation,wind_speed_100m"
        for location, (latitude, longitude, _) in REGION_COORDINATES.items():
            params = {"latitude": latitude, "longitude": longitude, "hourly": fields, "daily": "sunrise,sunset", "forecast_days": 8, "forecast_hours": 168, "timezone": "UTC", "wind_speed_unit": "ms"}
            if self.model is not None:
                params["models"] = self.model
            query = urlencode(params)
            payload = self.transport(f"https://api.open-meteo.com/v1/forecast?{query}")
            if location == "de_south":
                self.night_intervals = self.munich_nights(payload)
            try:
                hourly = payload["hourly"]
                times = hourly["time"]
                if len(times) != 168:
                    raise ContractError("schema_error", "Open-Meteo must return 168 hours", {"location": location})
                for index, timestamp in enumerate(times):
                    samples.append(WeatherSample(location, utc(timestamp if "+" in timestamp or timestamp.endswith("Z") else timestamp + "Z"), hourly["shortwave_radiation"][index], hourly["wind_speed_100m"][index], hourly["temperature_2m"][index], hourly["cloud_cover"][index]))
            except (KeyError, IndexError, TypeError) as error:
                raise ContractError("schema_error", "Invalid Open-Meteo payload", {"location": location}) from error
        return interpolate_weather(samples)


class EnergyChartsLiveAdapter:
    def __init__(self, start, end, transport=fetch_json):
        self.start, self.end, self.transport = utc(start), utc(end), transport

    def _get(self, endpoint: str, **params) -> dict:
        query = urlencode(params)
        return self.transport(f"https://api.energy-charts.info/v2/{endpoint}?{query}")

    @staticmethod
    def _rows(payload: dict, endpoint: str) -> tuple[list[dict], str]:
        try:
            rows, unit = payload["data"], payload["unit"]
            if not rows:
                raise ContractError("missing_required_series", "Empty Energy-Charts response", {"endpoint": endpoint})
            return rows, unit
        except (KeyError, TypeError) as error:
            raise ContractError("schema_error", "Invalid Energy-Charts envelope", {"endpoint": endpoint}) from error

    def read(self, next_day: bool = False) -> list[MarketPoint]:
        points = []
        power = self._get("public_power", country="de", start=self.start.isoformat(), end=self.end.isoformat())
        rows, unit = self._rows(power, "public_power")
        if unit != "MW":
            raise ContractError("schema_error", "Unexpected public_power unit", {"unit": unit})
        required = {"load", *CARRIER_FIELDS.values()}
        for row in rows:
            timestamp = utc(row["timestamp"])
            for series, field in CARRIER_FIELDS.items():
                value = row.get("values", {}).get(field)
                if value is not None:
                    points.append(MarketPoint(timestamp, series, value, "MW", field, series))
            value = row.get("values", {}).get("load")
            if value is not None:
                points.append(MarketPoint(timestamp, "load", value, "MW", "load"))
        missing = {field for field in required if not any(point.source_field == field for point in points)}
        if missing:
            raise ContractError("missing_required_series", "Required Energy-Charts carriers missing", {"fields": sorted(missing)})
        flow = self._get("cbpf", country="de", start=self.start.isoformat(), end=self.end.isoformat())
        rows, unit = self._rows(flow, "cbpf")
        if unit != "GW":
            raise ContractError("schema_error", "Unexpected cbpf unit", {"unit": unit})
        for row in rows:
            values = [value for key, value in row.get("values", {}).items() if key != "sum" and value is not None]
            if not values:
                continue
            signed = sum(values) * 1000
            points.append(MarketPoint(utc(row["timestamp"]), "import", max(signed, 0), "MW", "cbpf", origin="derived"))
            points.append(MarketPoint(utc(row["timestamp"]), "export", max(-signed, 0), "MW", "cbpf", origin="derived"))
        price_params = {"bzn": "DE-LU"} if next_day else {"bzn": "DE-LU", "start": self.start.isoformat(), "end": self.end.isoformat()}
        price = self._get("price_next_day" if next_day else "price", **price_params)
        rows, unit = self._rows(price, "price")
        if unit != "EUR / MWh":
            raise ContractError("schema_error", "Unexpected price unit", {"unit": unit})
        for row in rows:
            value = row.get("values", {}).get("day_ahead_price")
            if value is not None:
                points.append(MarketPoint(utc(row["timestamp"]), "day_ahead_price", value, "EUR_MWH", "day_ahead_price"))
        return points


def interpolate_weather(samples: list[WeatherSample]) -> list[WeatherSample]:
    grouped: dict[str, list[WeatherSample]] = {}
    for sample in samples:
        grouped.setdefault(sample.location_id, []).append(sample)
    output = []
    fields = ("radiation_wm2", "wind_100m_ms", "temperature_2m_c", "cloud_cover_pct")
    for location, rows in grouped.items():
        rows.sort(key=lambda row: row.ts)
        for index, row in enumerate(rows):
            changes = {}
            derived = False
            for field in fields:
                if getattr(row, field) is not None:
                    continue
                left = next((rows[i] for i in range(index - 1, -1, -1) if getattr(rows[i], field) is not None), None)
                right = next((rows[i] for i in range(index + 1, len(rows)) if getattr(rows[i], field) is not None), None)
                if not left or not right or not timedelta(hours=1) <= right.ts - left.ts <= timedelta(hours=4):
                    raise ContractError("provider_unavailable", "Weather gap exceeds three hours", {"location": location})
                ratio = (row.ts - left.ts) / (right.ts - left.ts)
                changes[field] = getattr(left, field) + ratio * (getattr(right, field) - getattr(left, field))
                derived = True
            output.append(WeatherSample(**{**row.__dict__, **changes, "origin": "derived" if derived else row.origin}))
    return output
