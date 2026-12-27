import json

import pytest
from fastapi.testclient import TestClient

from app.domain import jsonable
from app.fixtures import fixture_bundle
from app.service import AccessControl, create_app

SECRET = "test-only-secret"


def client(access=None, bundle=None):
    app = create_app(bundle if isinstance(bundle, dict) else fixture_bundle(), access or AccessControl({"test": SECRET}, limit=2))
    if bundle is False:
        app.state.bundle = None
    return TestClient(app)


def test_tc009_ui_api_complete_exact_interval_and_typed_missing():
    response = client().get("/api/v1/forecast")
    assert response.status_code == 200
    body = response.json()
    assert body["horizon_hours"] == 168 and body["data_mode"] == "fixture_derived_not_live"
    assert all(len(body[name]) == 672 for name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh", "wind_mw", "solar_mw", "biomass_mw", "hydro_mw", "load_mw", "residual_load_mw"))
    ts = body["exchange_ct_kwh"][0]["ts"]
    exact = client().get(f"/api/v1/forecast?ts={ts}").json()["selected_interval"]
    assert exact["retail_ct_kwh"]["ts"] == ts
    assert exact["biomass_mw"] == body["biomass_mw"][0]
    assert exact["hydro_mw"] == body["hydro_mw"][0]
    assert exact["residual_load_mw"]["value"] + exact["biomass_mw"]["value"] + exact["hydro_mw"]["value"] + exact["wind_mw"]["value"] + exact["solar_mw"]["value"] == pytest.approx(exact["load_mw"]["value"], abs=0.000003)
    assert client().get("/api/v1/forecast?ts=2020-01-01T00:00:00Z").status_code == 422
    assert client().get("/api/v1/forecast?issued_at=2020-01-01T00:00:00Z").status_code == 404
    assert client(bundle=False).get("/api/v1/forecast").status_code == 503


def test_tc018_external_keys_disabled_revoked_limits_openapi_and_no_leakage(caplog):
    valid = client().get("/api/v1/external/forecast", headers={"X-API-Key": SECRET})
    assert valid.status_code == 200
    assert all(len(valid.json()[name]) == 672 for name in ("exchange_ct_kwh", "retail_ct_kwh", "co2_g_kwh"))
    assert "wind_mw" not in valid.json()
    assert "solar_mw" not in valid.json()
    assert client().get("/api/v1/external/forecast").status_code == 401
    assert client().get("/api/v1/external/forecast", headers={"X-API-Key": "wrong"}).status_code == 401
    revoked = AccessControl({"test": SECRET}, revoked={"test"})
    assert client(revoked).get("/api/v1/external/forecast", headers={"X-API-Key": SECRET}).status_code == 401
    disabled = AccessControl({"test": SECRET}, enabled=False)
    assert client(disabled).get("/api/v1/external/forecast", headers={"X-API-Key": SECRET}).status_code == 403
    limited = client(AccessControl({"test": SECRET}, limit=1))
    assert limited.get("/api/v1/external/forecast", headers={"X-API-Key": SECRET}).status_code == 200
    assert limited.get("/api/v1/external/forecast", headers={"X-API-Key": SECRET}).status_code == 429
    schema = client().get("/openapi.json")
    assert schema.status_code == 200 and "/api/v1/external/forecast" in schema.json()["paths"]
    for response in (valid, revoked and client(revoked).get("/api/v1/external/forecast", headers={"X-API-Key": SECRET})):
        text = json.dumps(response.json()).lower()
        assert SECRET not in text and "vehicle" not in text and "consumption" not in text
    assert SECRET not in caplog.text


def test_unknown_revoked_id_preserves_valid_key_access_semantics():
    enabled = AccessControl({"test": SECRET}, revoked={"unknown"})
    assert enabled.check(SECRET) is None
    disabled = AccessControl({"test": SECRET}, revoked={"unknown"}, enabled=False)
    assert disabled.check(SECRET) == (403, "external_access_disabled")
    limited = AccessControl({"test": SECRET}, revoked={"unknown"}, limit=1)
    assert limited.check(SECRET) is None
    assert limited.check(SECRET) == (429, "abuse_limit")


def test_initial_live_failure_retries_runtime_and_recovers(monkeypatch, caplog):
    from app.domain import ContractError
    class FailFirstRuntime:
        calls = 0
        def get(self):
            self.calls += 1
            if self.calls <= 2:
                raise ContractError("provider_unavailable", "injected initial outage")
            live = fixture_bundle()
            live["data_mode"] = "live_weather_market_derived_co2"
            return live
    runtime = FailFirstRuntime()
    monkeypatch.setenv("SEF_DATA_MODE", "live")
    monkeypatch.setattr("app.service.LiveForecastRuntime", lambda: runtime)
    client = TestClient(create_app())
    assert client.get("/health").json()["status"] == "failed"
    assert client.get("/health").json()["status"] == "failed"
    assert runtime.calls == 1
    assert client.get("/api/v1/forecast").status_code == 503
    response = client.get("/api/v1/forecast")
    assert response.status_code == 200 and len(response.json()["co2_g_kwh"]) == 672
    assert client.get("/health").json()["status"] == "ready"
    assert "Initial live forecast startup failed" in caplog.text


def test_health_is_ready_and_explicitly_fixture_only():
    response = client().get("/health")
    assert response.status_code == 200 and response.json()["status"] == "ready"
    assert response.json()["data_mode"] == "fixture_derived_not_live"
    live = fixture_bundle()
    live["data_mode"] = "live_weather_market_derived_co2"
    live["source_limitations"] = ["CO2 is internally estimated; no Electricity Maps claim."]
    live["calibration_version"] = "national-seasonal-v1"
    live["calibration_status"] = "active"
    live["load_price_version"] = "load-price-test-v1"
    live["load_price_status"] = "active"
    live["co2_model_version"] = "mix-test-v1"
    live["co2_model_status"] = "active"
    live["storage_scenario"] = "none"
    response = client(bundle=live).get("/health")
    assert response.json()["data_mode"] == "live_weather_market_derived_co2"
    assert response.json()["source_limitations"] == live["source_limitations"]
    assert response.json()["calibration_version"] == "national-seasonal-v1"
    assert response.json()["calibration_status"] == "active"
    assert response.json()["load_price_version"] == "load-price-test-v1"
    assert response.json()["load_price_status"] == "active"
    assert response.json()["co2_model_version"] == "mix-test-v1"
    assert response.json()["co2_model_status"] == "active"
    assert response.json()["storage_scenario"] == "none"


def _capture_envelope(capture_id: str, finality_status: str, baseline_mw: float, label_mw: float, delivery_start: str, delivery_end: str):
    return {
        "manifest": {
            "schema_version": "prospective-feed-in-archive-v2",
            "capture_id": capture_id,
            "target": "solar",
            "family": {"id": "de-solar-utc-15m-fixed-1h-v1", "origin_timezone": "UTC", "origin_cadence_hours": 1, "delivery_seconds": 900, "horizon_hours": 1},
            "issue_time": "2026-11-14T10:00:00+00:00",
            "delivery_start": delivery_start,
            "delivery_end": delivery_end,
            "horizon_hours": 1,
            "collected_at": "2026-11-14T10:05:00+00:00",
            "baseline": {"value_mw": baseline_mw},
            "label": {
                "finality_status": finality_status,
                "value_mw": label_mw,
                "final_at": "2026-11-15T11:15:00+00:00" if finality_status == "FINAL" else None,
            },
            "experiment": {
                "status": "ELIGIBLE" if finality_status == "FINAL" else "NOT_READY",
                "reasons": [] if finality_status == "FINAL" else ["label_not_final"],
            },
        },
        "raw_payloads": {},
    }


def test_prospective_archive_summary_unset_or_missing_dir(monkeypatch, tmp_path):
    monkeypatch.delenv("SEF_PROSPECTIVE_ARCHIVE_DIR", raising=False)
    res_unset = client().get("/api/v1/prospective-archive/summary")
    assert res_unset.status_code == 200
    body_unset = res_unset.json()
    assert body_unset["available"] is False
    assert body_unset["total_captures"] == 0
    assert body_unset["pending_count"] == 0
    assert body_unset["final_count"] == 0
    assert body_unset["captures"] == []
    assert body_unset["final_metrics"] == {"count": 0, "mae_mw": None, "bias_mw": None}

    missing_dir = tmp_path / "secret-missing-archive"
    monkeypatch.setenv("SEF_PROSPECTIVE_ARCHIVE_DIR", str(missing_dir))
    res_missing = client().get("/api/v1/prospective-archive/summary")
    assert res_missing.status_code == 200
    body_missing = res_missing.json()
    assert body_missing["available"] is False
    assert body_missing["total_captures"] == 0
    assert body_missing["pending_count"] == 0
    assert body_missing["final_count"] == 0
    assert body_missing["captures"] == []
    assert str(missing_dir) not in json.dumps(body_missing)
    assert "secret-missing-archive" not in json.dumps(body_missing)


def test_prospective_archive_summary_reads_pending_and_final_without_path_leakage(monkeypatch, tmp_path):
    archive_dir = tmp_path / "private-archive-root"
    captures_dir = archive_dir / "v1" / "captures"
    captures_dir.mkdir(parents=True)

    pending_id = "cap-111111111111111111111111"
    final_id = "cap-222222222222222222222222"
    (captures_dir / f"{pending_id}.json").write_text(
        json.dumps(_capture_envelope(pending_id, "PENDING", baseline_mw=1200.0, label_mw=1100.0, delivery_start="2026-11-14T11:00:00+00:00", delivery_end="2026-11-14T11:15:00+00:00")),
        encoding="utf-8",
    )
    (captures_dir / f"{final_id}.json").write_text(
        json.dumps(_capture_envelope(final_id, "FINAL", baseline_mw=850.5, label_mw=800.5, delivery_start="2026-11-14T10:45:00+00:00", delivery_end="2026-11-14T11:00:00+00:00")),
        encoding="utf-8",
    )

    monkeypatch.setenv("SEF_PROSPECTIVE_ARCHIVE_DIR", str(archive_dir))
    response = client().get("/api/v1/prospective-archive/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is True
    assert body["total_captures"] == 2
    assert body["pending_count"] == 1
    assert body["final_count"] == 1
    assert body["final_metrics"] == {"count": 1, "mae_mw": 50.0, "bias_mw": 50.0}

    by_id = {item["capture_id"]: item for item in body["captures"]}
    assert set(by_id) == {pending_id, final_id}
    assert by_id[pending_id]["finality_status"] == "PENDING"
    assert by_id[pending_id]["baseline_solar_mw"] == 1200.0
    assert by_id[pending_id]["observed_solar_mw"] is None
    assert by_id[pending_id]["error_mw"] is None
    assert by_id[pending_id]["abs_error_mw"] is None

    assert by_id[final_id]["finality_status"] == "FINAL"
    assert by_id[final_id]["baseline_solar_mw"] == 850.5
    assert by_id[final_id]["observed_solar_mw"] == 800.5
    assert by_id[final_id]["error_mw"] == 50.0
    assert by_id[final_id]["abs_error_mw"] == 50.0

    raw_text = json.dumps(body)
    assert str(archive_dir) not in raw_text
    assert "private-archive-root" not in raw_text


def test_prospective_archive_summary_computes_target_metrics_with_and_without_sidecars(monkeypatch, tmp_path):
    archive_dir = tmp_path / "private-archive-multi"
    captures_dir = archive_dir / "v1" / "captures"
    sidecar_dir = archive_dir / "v1" / "multi_target"
    captures_dir.mkdir(parents=True)
    sidecar_dir.mkdir(parents=True)

    legacy_final_id = "cap-333333333333333333333333"
    multi_final_id = "cap-444444444444444444444444"
    pending_id = "cap-555555555555555555555555"

    (captures_dir / f"{legacy_final_id}.json").write_text(
        json.dumps(_capture_envelope(legacy_final_id, "FINAL", baseline_mw=900.0, label_mw=800.0, delivery_start="2026-11-14T10:00:00+00:00", delivery_end="2026-11-14T10:15:00+00:00")),
        encoding="utf-8",
    )
    (captures_dir / f"{multi_final_id}.json").write_text(
        json.dumps(_capture_envelope(multi_final_id, "FINAL", baseline_mw=1100.0, label_mw=1050.0, delivery_start="2026-11-14T11:00:00+00:00", delivery_end="2026-11-14T11:15:00+00:00")),
        encoding="utf-8",
    )
    (captures_dir / f"{pending_id}.json").write_text(
        json.dumps(_capture_envelope(pending_id, "PENDING", baseline_mw=1200.0, label_mw=0.0, delivery_start="2026-11-15T11:00:00+00:00", delivery_end="2026-11-15T11:15:00+00:00")),
        encoding="utf-8",
    )

    (sidecar_dir / f"{multi_final_id}.json").write_text(
        json.dumps({
            "schema_version": "prospective-multi-target-sidecar-v1",
            "capture_id": multi_final_id,
            "finality_status": "FINAL",
            "predicted": {
                "solar_mw": 1100.0,
                "wind_mw": 10000.0,
                "biomass_mw": 4200.0,
                "hydro_mw": 1800.0,
                "load_mw": 55000.0,
                "residual_load_mw": 37900.0,
                "exchange_ct_kwh": 8.0,
                "co2_g_kwh": 310.0,
            },
            "observed": {
                "solar_mw": 1050.0,
                "wind_mw": 10500.0,
                "biomass_mw": 4100.0,
                "hydro_mw": 1750.0,
                "load_mw": 56000.0,
                "residual_load_mw": 38600.0,
                "exchange_ct_kwh": 9.5,
                "co2_proxy_g_kwh": 330.0,
            },
        }),
        encoding="utf-8",
    )
    (sidecar_dir / f"{pending_id}.json").write_text(
        json.dumps({
            "schema_version": "prospective-multi-target-sidecar-v1",
            "capture_id": pending_id,
            "finality_status": "PENDING",
            "predicted": {"wind_mw": 99999.0},
            "observed": None,
        }),
        encoding="utf-8",
    )

    monkeypatch.setenv("SEF_PROSPECTIVE_ARCHIVE_DIR", str(archive_dir))
    response = client().get("/api/v1/prospective-archive/summary")
    assert response.status_code == 200
    body = response.json()
    assert "target_metrics" in body
    tm = body["target_metrics"]
    assert tm["wind_mw"] == {"count": 1, "mae": 500.0, "bias": -500.0}
    assert tm["biomass_mw"] == {"count": 1, "mae": 100.0, "bias": 100.0}
    assert tm["hydro_mw"] == {"count": 1, "mae": 50.0, "bias": 50.0}
    assert tm["load_mw"] == {"count": 1, "mae": 1000.0, "bias": -1000.0}
    assert tm["residual_load_mw"] == {"count": 1, "mae": 700.0, "bias": -700.0}
    assert tm["exchange_ct_kwh"] == {"count": 1, "mae": 1.5, "bias": -1.5}
    assert tm["co2_g_kwh"] == {"count": 1, "mae": 20.0, "bias": -20.0}
    assert tm["solar_mw"]["count"] >= 1
    assert str(archive_dir) not in json.dumps(body)


def test_prospective_archive_summary_period_and_target_series(monkeypatch, tmp_path):
    monkeypatch.delenv("SEF_PROSPECTIVE_ARCHIVE_DIR", raising=False)
    res_unset = client().get("/api/v1/prospective-archive/summary").json()
    assert res_unset["period_start"] is None
    assert res_unset["period_end"] is None
    assert set(res_unset["target_series"]) == {
        "solar_mw", "wind_mw", "biomass_mw", "hydro_mw",
        "load_mw", "residual_load_mw", "exchange_ct_kwh", "co2_g_kwh",
    }
    assert all(res_unset["target_series"][k] == [] for k in res_unset["target_series"])

    archive_dir = tmp_path / "private-archive-series"
    captures_dir = archive_dir / "v1" / "captures"
    sidecar_dir = archive_dir / "v1" / "multi_target"
    captures_dir.mkdir(parents=True)
    sidecar_dir.mkdir(parents=True)

    # Only PENDING first: period_start / period_end must be None
    pending_id = "cap-999999999999999999999999"
    (captures_dir / f"{pending_id}.json").write_text(
        json.dumps(_capture_envelope(pending_id, "PENDING", baseline_mw=1300.0, label_mw=999.0, delivery_start="2026-11-16T12:00:00+00:00", delivery_end="2026-11-16T12:15:00+00:00")),
        encoding="utf-8",
    )
    monkeypatch.setenv("SEF_PROSPECTIVE_ARCHIVE_DIR", str(archive_dir))
    pending_only = client().get("/api/v1/prospective-archive/summary").json()
    assert pending_only["final_count"] == 0
    assert pending_only["period_start"] is None
    assert pending_only["period_end"] is None
    assert pending_only["target_series"]["solar_mw"] == [
        {"ts": "2026-11-16T12:00:00+00:00", "predicted": 1300.0, "observed": None, "finality_status": "PENDING"}
    ]

    # Add two FINAL captures out of chronological order by ID
    final_late_id = "cap-111111111111111111111111"
    final_early_id = "cap-222222222222222222222222"
    (captures_dir / f"{final_late_id}.json").write_text(
        json.dumps(_capture_envelope(final_late_id, "FINAL", baseline_mw=1100.0, label_mw=1050.0, delivery_start="2026-11-15T11:00:00+00:00", delivery_end="2026-11-15T11:15:00+00:00")),
        encoding="utf-8",
    )
    (captures_dir / f"{final_early_id}.json").write_text(
        json.dumps(_capture_envelope(final_early_id, "FINAL", baseline_mw=900.0, label_mw=800.0, delivery_start="2026-11-14T10:00:00+00:00", delivery_end="2026-11-14T10:15:00+00:00")),
        encoding="utf-8",
    )
    (sidecar_dir / f"{final_late_id}.json").write_text(
        json.dumps({
            "schema_version": "prospective-multi-target-sidecar-v1",
            "capture_id": final_late_id,
            "finality_status": "FINAL",
            "predicted": {
                "solar_mw": 1100.0, "wind_mw": 10000.0, "biomass_mw": 4200.0, "hydro_mw": 1800.0,
                "load_mw": 55000.0, "residual_load_mw": 37900.0, "exchange_ct_kwh": 8.0, "co2_g_kwh": 310.0,
            },
            "observed": {
                "solar_mw": 1050.0, "wind_mw": 10500.0, "biomass_mw": 4100.0, "hydro_mw": 1750.0,
                "load_mw": 56000.0, "residual_load_mw": 38600.0, "exchange_ct_kwh": 9.5, "co2_proxy_g_kwh": 330.0,
            },
        }),
        encoding="utf-8",
    )
    (sidecar_dir / f"{pending_id}.json").write_text(
        json.dumps({
            "schema_version": "prospective-multi-target-sidecar-v1",
            "capture_id": pending_id,
            "finality_status": "PENDING",
            "predicted": {"wind_mw": 12000.0},
            "observed": {"wind_mw": 99999.0},
        }),
        encoding="utf-8",
    )

    body = client().get("/api/v1/prospective-archive/summary").json()
    assert body["period_start"] == "2026-11-14T10:00:00+00:00"
    assert body["period_end"] == "2026-11-15T11:00:00+00:00"

    solar = body["target_series"]["solar_mw"]
    assert [p["ts"] for p in solar] == [
        "2026-11-14T10:00:00+00:00",
        "2026-11-15T11:00:00+00:00",
        "2026-11-16T12:00:00+00:00",
    ]
    assert solar[0] == {"ts": "2026-11-14T10:00:00+00:00", "predicted": 900.0, "observed": 800.0, "finality_status": "FINAL"}
    assert solar[1] == {"ts": "2026-11-15T11:00:00+00:00", "predicted": 1100.0, "observed": 1050.0, "finality_status": "FINAL"}
    assert solar[2] == {"ts": "2026-11-16T12:00:00+00:00", "predicted": 1300.0, "observed": None, "finality_status": "PENDING"}

    wind = body["target_series"]["wind_mw"]
    assert wind == [
        {"ts": "2026-11-14T10:00:00+00:00", "predicted": None, "observed": None, "finality_status": "FINAL"},
        {"ts": "2026-11-15T11:00:00+00:00", "predicted": 10000.0, "observed": 10500.0, "finality_status": "FINAL"},
        {"ts": "2026-11-16T12:00:00+00:00", "predicted": 12000.0, "observed": None, "finality_status": "PENDING"},
    ]
    assert body["target_series"]["co2_g_kwh"][1] == {
        "ts": "2026-11-15T11:00:00+00:00",
        "predicted": 310.0,
        "observed": 330.0,
        "finality_status": "FINAL",
    }
    assert body["exchange_price_mode"] == "sidecar_fallback"
    assert str(archive_dir) not in json.dumps(body)


def test_prospective_archive_summary_uses_last_estimated_prices_when_present(monkeypatch, tmp_path):
    archive_dir = tmp_path / "private-archive-last-est"
    captures_dir = archive_dir / "v1" / "captures"
    sidecar_dir = archive_dir / "v1" / "multi_target"
    captures_dir.mkdir(parents=True)
    sidecar_dir.mkdir(parents=True)

    cap_id = "cap-333333333333333333333333"
    (captures_dir / f"{cap_id}.json").write_text(
        json.dumps(_capture_envelope(cap_id, "FINAL", baseline_mw=1000.0, label_mw=950.0, delivery_start="2026-11-15T11:00:00+00:00", delivery_end="2026-11-15T11:15:00+00:00")),
        encoding="utf-8",
    )
    (sidecar_dir / f"{cap_id}.json").write_text(
        json.dumps({
            "schema_version": "prospective-multi-target-sidecar-v1",
            "capture_id": cap_id,
            "finality_status": "FINAL",
            "predicted": {"exchange_ct_kwh": 99.0},
            "observed": {"exchange_ct_kwh": 99.0},
        }),
        encoding="utf-8",
    )
    (archive_dir / "v1" / "last_estimated_prices.json").write_text(
        json.dumps({
            "schema_version": "prospective-last-estimated-prices-v1",
            "entries": {
                "2026-11-16T10:15:00+00:00": {
                    "ts": "2026-11-16T10:15:00+00:00",
                    "issue_time": "2026-11-15T08:00:00+00:00",
                    "predicted_ct_kwh": 12.0,
                    "origin": "estimated",
                    "observed_ct_kwh": None,
                    "finality_status": "PENDING",
                },
                "2026-11-15T11:00:00+00:00": {
                    "ts": "2026-11-15T11:00:00+00:00",
                    "issue_time": "2026-11-14T08:00:00+00:00",
                    "predicted_ct_kwh": 10.0,
                    "origin": "estimated",
                    "observed_ct_kwh": 8.0,
                    "finality_status": "FINAL",
                },
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.setenv("SEF_PROSPECTIVE_ARCHIVE_DIR", str(archive_dir))
    body = client().get("/api/v1/prospective-archive/summary").json()
    assert body["exchange_price_mode"] == "last_estimated"
    assert body["target_series"]["exchange_ct_kwh"] == [
        {"ts": "2026-11-15T11:00:00+00:00", "predicted": 10.0, "observed": 8.0, "finality_status": "FINAL"},
        {"ts": "2026-11-16T10:15:00+00:00", "predicted": 12.0, "observed": None, "finality_status": "PENDING"},
    ]
    assert body["target_metrics"]["exchange_ct_kwh"] == {"count": 1, "mae": 2.0, "bias": 2.0}
    assert str(archive_dir) not in json.dumps(body)
