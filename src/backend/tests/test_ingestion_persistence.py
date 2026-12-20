from datetime import timedelta

import pytest

from app.adapters import CarbonFixtureAdapter, LOCATIONS, MarketFixtureAdapter, REQUIRED_CARRIERS, WeatherFixtureAdapter
from app.domain import ContractError
from app.fixtures import BASE, carbon_rows, market_rows, weather_payload
from app.persistence import SQLiteRepository


def test_tc001_weather_complete_interpolation_refresh_and_large_gap():
    rows = WeatherFixtureAdapter(weather_payload(gap_hours=3)).read()
    assert len(rows) == 504
    assert WeatherFixtureAdapter.refresh_hours in range(3, 7)
    for location in LOCATIONS:
        located = [row for row in rows if row.location_id == location]
        assert len(located) == 168 and len({row.ts for row in located}) == 168
        assert all((b.ts - a.ts) == timedelta(hours=1) for a, b in zip(located, located[1:]))
        assert [row.origin for row in located[10:13]] == ["derived"] * 3
    with pytest.raises(ContractError, match="exceeds three hours"):
        WeatherFixtureAdapter(weather_payload(gap_hours=4)).read()


def test_tc002_full_24_month_history_carriers_cbpf_and_conversion():
    rows = MarketFixtureAdapter(market_rows()).read()
    assert len({row.ts for row in rows}) == 17520
    for name in ("load", "import", "export", "day_ahead_price", *REQUIRED_CARRIERS):
        assert sum(row.series == name for row in rows) == 17520
    flows = [row for row in rows if row.series in ("import", "export")]
    assert all(row.source_field == "cbpf" and row.value >= 0 for row in flows)
    assert MarketFixtureAdapter.eur_mwh_to_ct_kwh(80) == pytest.approx(8)


def test_tc003_carbon_history_fixture_labels_and_empty_failure():
    rows = CarbonFixtureAdapter(carbon_rows()).read()
    assert len(rows) == 17520 and all(row.origin == "source_copy" for row in rows)
    derived = CarbonFixtureAdapter(carbon_rows(24, derived=True)).read()
    assert all(row.origin == "derived" and row.source == "derived-development" for row in derived)
    with pytest.raises(ContractError) as error:
        CarbonFixtureAdapter([]).read()
    assert error.value.code == "access_unverified"


def test_tc004_transactional_idempotent_history_and_incomplete_rejection():
    repository = SQLiteRepository()
    rows = MarketFixtureAdapter(market_rows(48)).read()
    repository.append_points(rows)
    repository.append_points(rows)
    assert len(repository.load_range("load", BASE, BASE + timedelta(hours=48))) == 48
    assert repository.load_range("load", BASE, BASE + timedelta(hours=48))[0]["unit"] == "MW"
    with pytest.raises(ContractError):
        repository.append_points(rows[:20], complete=False)
    assert len(repository.load_range("load", BASE, BASE + timedelta(hours=48))) == 48


def test_tc005_hourly_next_day_prices_and_missing_carrier():
    rows = MarketFixtureAdapter(market_rows(48)).read()
    prices = [row for row in rows if row.series == "day_ahead_price" and BASE + timedelta(hours=24) <= row.ts < BASE + timedelta(hours=48)]
    assert len(prices) == 24 and len({row.ts for row in prices}) == 24
    assert prices[0].unit == "EUR_MWH"
    with pytest.raises(ContractError) as error:
        MarketFixtureAdapter(market_rows(24, omit="solar")).read()
    assert error.value.code == "missing_required_series"


def test_tc006_current_carbon_once_and_typed_outage():
    repository = SQLiteRepository()
    rows = MarketFixtureAdapter(market_rows(2)).read()
    repository.append_points(rows)
    repository.append_points(rows)
    current = CarbonFixtureAdapter(carbon_rows(1)).read()[0]
    assert current.ts == BASE and current.source == "recorded-fixture"
    with pytest.raises(ContractError) as error:
        CarbonFixtureAdapter([], available=False).read()
    assert error.value.code == "provider_unavailable"


def test_tc007_replay_persisted_updates_and_explicit_empty_read():
    repository = SQLiteRepository()
    rows = MarketFixtureAdapter(market_rows(24)).read()
    repository.append_points(rows)
    repository.append_points(rows)
    stored = repository.load_range("solar", BASE, BASE + timedelta(hours=24))
    assert len(stored) == 24
    assert stored[0]["ts"] == BASE.isoformat() and stored[0]["origin"] == "source_copy"
    assert repository.load_range("unknown", BASE, BASE + timedelta(hours=24)) == []
