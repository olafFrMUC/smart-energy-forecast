from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Literal

Origin = Literal["source_copy", "derived", "estimated"]


class ContractError(ValueError):
    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.details = code, message, details or {}


@dataclass(frozen=True)
class WeatherSample:
    location_id: str
    ts: datetime
    radiation_wm2: float
    wind_100m_ms: float
    temperature_2m_c: float
    cloud_cover_pct: float
    origin: Origin = "source_copy"


@dataclass(frozen=True)
class MarketPoint:
    ts: datetime
    series: str
    value: float
    unit: Literal["MW", "EUR_MWH"]
    source_field: str
    carrier: str | None = None
    origin: Origin = "source_copy"


@dataclass(frozen=True)
class CarbonPoint:
    ts: datetime
    co2_g_kwh: float
    source: str
    origin: Origin = "source_copy"


@dataclass(frozen=True)
class PriceConfig:
    """Configurable net ct/kWh components from the Owner Munich analysis."""
    supplier_ct_kwh: float = 2.0
    grid_ct_kwh: float = 6.47
    taxes_ct_kwh: float = 0.0
    levies_ct_kwh: float = 0.0
    vat_rate: float = 0.19
    reference: str = "owner-provided Munich component analysis; configurable, not universal tariff"
    concession_ct_kwh: float = 2.39
    electricity_tax_ct_kwh: float = 2.05
    stromnev_ct_kwh: float = 1.559
    offshore_ct_kwh: float = 0.941
    kwkg_ct_kwh: float = 0.446

    @property
    def fixed_net_ct_kwh(self) -> float:
        return self.grid_ct_kwh + self.concession_ct_kwh + self.electricity_tax_ct_kwh + self.stromnev_ct_kwh + self.offshore_ct_kwh + self.kwkg_ct_kwh + self.taxes_ct_kwh + self.levies_ct_kwh

    def retail_components(self, exchange_ct_kwh: float) -> dict:
        net_energy = exchange_ct_kwh + self.supplier_ct_kwh
        net_subtotal = net_energy + self.fixed_net_ct_kwh
        vat = net_subtotal * self.vat_rate
        return {
            "exchange_ct_kwh": exchange_ct_kwh,
            "supplier_procurement_net_ct_kwh": self.supplier_ct_kwh,
            "grid_net_ct_kwh": self.grid_ct_kwh,
            "concession_net_ct_kwh": self.concession_ct_kwh,
            "electricity_tax_net_ct_kwh": self.electricity_tax_ct_kwh,
            "stromnev_net_ct_kwh": self.stromnev_ct_kwh,
            "offshore_net_ct_kwh": self.offshore_ct_kwh,
            "kwkg_net_ct_kwh": self.kwkg_ct_kwh,
            "other_taxes_net_ct_kwh": self.taxes_ct_kwh,
            "other_levies_net_ct_kwh": self.levies_ct_kwh,
            "net_energy_ct_kwh": net_energy,
            "fixed_net_ct_kwh": self.fixed_net_ct_kwh,
            "net_subtotal_ct_kwh": net_subtotal,
            "vat_rate": self.vat_rate,
            "vat_ct_kwh": vat,
            "gross_retail_ct_kwh": net_subtotal + vat,
        }

    def metadata(self) -> dict:
        return {"formula": "(exchange + supplier_procurement + fixed_grid_levies_taxes) * (1 + VAT)", "units": "ct/kWh; all additive components are net", "vat_rate": self.vat_rate, "reference": self.reference, "annual_grid_eur_net": 63.27, "metering_supplier_base_fees_included": False, "fixed_fee_note": "Annual grid charge is 63.27 EUR net; metering and supplier base fees are not included in the per-kWh energy price.", "tariff_limitation": "Owner-provided component analysis, configurable and not a universal tariff."}


@dataclass(frozen=True)
class ForecastPoint:
    ts: datetime
    value: float
    origin: Origin
    p10: float | None = None
    p90: float | None = None
    components: dict | None = None


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime
    label: str = "recommendation_only"


@dataclass(frozen=True)
class NightInterval:
    start: datetime
    end: datetime
    label: str = "munich_night"


def utc(value: datetime | str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    if parsed.tzinfo is None:
        raise ContractError("schema_error", "Timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def jsonable(value):
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if hasattr(value, "__dataclass_fields__"):
        return {key: jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, list):
        return [jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    return value
