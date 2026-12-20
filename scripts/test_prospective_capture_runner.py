import json
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import prospective_feed_in_archive as archive
import run_prospective_capture as runner


def _make_health_payload(*, request_recalibration_enabled=False, scheduler_enabled=False):
    return {
        "status": "ready",
        "recalibration": {
            "request_recalibration_enabled": request_recalibration_enabled,
            "scheduler": {
                "enabled": scheduler_enabled,
                "alive": False,
            },
        },
    }


def _make_forecast_payload(issue_time: datetime, value_mw: float = 1234.5):
    points = []
    for step in range(4):
        ts = issue_time + timedelta(minutes=15 * step)
        points.append({"ts": ts.isoformat(), "value": value_mw + step, "status": "derived"})
    delivery_start = issue_time + timedelta(hours=1)
    points.append({"ts": delivery_start.isoformat(), "value": value_mw, "status": "derived"})
    def _series(val: float):
        return [{"ts": delivery_start.isoformat(), "value": val, "origin": "derived"}]
    return {
        "issued_at": issue_time.isoformat(),
        "interval_seconds": 900,
        "horizon_hours": 168,
        "calibration_version": "national-20261107T220000Z",
        "calibration_status": "active",
        "model_version": "national-20261107T220000Z",
        "data_mode": "live_pi",
        "solar_mw": points,
        "wind_mw": _series(12000.0),
        "biomass_mw": _series(4200.0),
        "hydro_mw": _series(1800.0),
        "load_mw": _series(55000.0),
        "residual_load_mw": _series(55000.0 - (value_mw + 12000.0 + 4200.0 + 1800.0)),
        "exchange_ct_kwh": _series(8.5),
        "co2_g_kwh": _series(320.0),
    }


def _make_open_meteo_payload(lat: float, lon: float, delivery_start: datetime, rad: float = 150.0, cloud: float = 25.0):
    return {
        "latitude": lat,
        "longitude": lon,
        "generationtime_ms": 0.9,
        "utc_offset_seconds": 0,
        "timezone": "GMT",
        "hourly": {
            "time": [delivery_start.strftime("%Y-%m-%dT%H:%M")],
            "temperature_2m": [8.5],
            "cloud_cover": [cloud],
            "shortwave_radiation": [rad],
            "wind_speed_100m": [6.0],
        },
        "hourly_units": {
            "time": "iso8601",
            "temperature_2m": "°C",
            "cloud_cover": "%",
            "shortwave_radiation": "W/m²",
            "wind_speed_100m": "m/s",
        },
    }


def _make_energy_charts_payload(delivery_start: datetime, solar_mw: float = 1300.0, generated_at: datetime | None = None):
    gen = generated_at or (delivery_start + timedelta(minutes=20))
    return {
        "schema_version": "2.0",
        "endpoint": "public_power",
        "country": "de",
        "unit": "MW",
        "resolution": "PT15M",
        "interval_minutes": 15,
        "deprecated": False,
        "generated_at": gen.isoformat(),
        "license": "CC BY 4.0 (energy-charts.info)",
        "series": [{"id": "solar", "unit": "MW"}],
        "data": [
            {
                "timestamp": delivery_start.isoformat(),
                "values": {"solar": solar_mw},
            }
        ],
    }


class FakeHttpRouter:
    def __init__(self, health_payload, forecast_payload, delivery_solar_by_ts=None, delivery_multi_by_ts=None, delivery_price_eur_mwh_by_ts=None):
        self.health_payload = health_payload
        self.forecast_payload = forecast_payload
        self.delivery_solar_by_ts = delivery_solar_by_ts or {}
        self.delivery_multi_by_ts = delivery_multi_by_ts or {}
        self.delivery_price_eur_mwh_by_ts = delivery_price_eur_mwh_by_ts or {}
        self.calls = []

    def __call__(self, url: str) -> bytes:
        self.calls.append(url)
        if url.endswith("/health"):
            return json.dumps(self.health_payload).encode("utf-8")
        if "/api/v1/forecast" in url:
            return json.dumps(self.forecast_payload).encode("utf-8")
        if url.startswith("https://api.open-meteo.com/v1/forecast"):
            from urllib.parse import parse_qs, urlsplit
            qs = parse_qs(urlsplit(url).query)
            lat = float(qs["latitude"][0])
            lon = float(qs["longitude"][0])
            issued = datetime.fromisoformat(self.forecast_payload["issued_at"]).astimezone(UTC)
            delivery = issued + timedelta(hours=1)
            return json.dumps(_make_open_meteo_payload(lat, lon, delivery)).encode("utf-8")
        if url.startswith("https://api.energy-charts.info/public_power"):
            from urllib.parse import parse_qs, urlsplit
            qs = parse_qs(urlsplit(url).query)
            start = datetime.fromisoformat(qs["start"][0].replace("Z", "+00:00")).astimezone(UTC)
            end = datetime.fromisoformat(qs["end"][0].replace("Z", "+00:00")).astimezone(UTC)
            if self.delivery_multi_by_ts:
                pts = [(int(ts.timestamp()), data) for ts, data in sorted(self.delivery_multi_by_ts.items()) if start <= ts <= end]
                if pts:
                    all_names = sorted({k for _, d in pts for k in d.keys()})
                    return json.dumps({
                        "unix_seconds": [p[0] for p in pts],
                        "production_types": [
                            {"name": name, "data": [p[1].get(name) for p in pts]}
                            for name in all_names
                        ],
                        "deprecated": False,
                    }).encode("utf-8")
            pts = [(int(ts.timestamp()), val) for ts, val in sorted(self.delivery_solar_by_ts.items()) if start <= ts <= end]
            if pts:
                return json.dumps({
                    "unix_seconds": [p[0] for p in pts],
                    "production_types": [{"name": "Solar", "data": [p[1] for p in pts]}],
                    "deprecated": False,
                }).encode("utf-8")
            issued = datetime.fromisoformat(self.forecast_payload["issued_at"]).astimezone(UTC)
            delivery = issued + timedelta(hours=1)
            return json.dumps({
                "unix_seconds": [int(delivery.timestamp())],
                "production_types": [{"name": "Solar", "data": [1300.0]}],
                "deprecated": False,
            }).encode("utf-8")
        if url.startswith("https://api.energy-charts.info/price"):
            from urllib.parse import parse_qs, urlsplit
            qs = parse_qs(urlsplit(url).query)
            start = datetime.fromisoformat(qs["start"][0].replace("Z", "+00:00")).astimezone(UTC)
            end = datetime.fromisoformat(qs["end"][0].replace("Z", "+00:00")).astimezone(UTC)
            pts = [(int(ts.timestamp()), val) for ts, val in sorted(self.delivery_price_eur_mwh_by_ts.items()) if start <= ts <= end]
            if not pts:
                issued = datetime.fromisoformat(self.forecast_payload["issued_at"]).astimezone(UTC)
                delivery = issued + timedelta(hours=1)
                pts = [(int(delivery.timestamp()), 85.0)]
            return json.dumps({
                "unix_seconds": [p[0] for p in pts],
                "price": [p[1] for p in pts],
                "unit": "EUR / MWh",
                "deprecated": False,
            }).encode("utf-8")
        raise AssertionError(f"Unexpected URL in unit test: {url}")


class ProspectiveCaptureRunnerTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.archive_root = self.root / "archive"
        self.ledger_path = self.root / "ledger" / "anchors.jsonl"

    def tearDown(self):
        self.tempdir.cleanup()

    def test_preflight_guard_refuses_when_request_recalibration_enabled_or_missing(self):
        issue = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
        now = issue + timedelta(hours=1, minutes=20)
        cases = [
            ("request_recal_true", _make_health_payload(request_recalibration_enabled=True, scheduler_enabled=False)),
            (
                "request_recal_true_scheduler_true",
                _make_health_payload(request_recalibration_enabled=True, scheduler_enabled=True),
            ),
            ("missing_request_recal_flag", {"status": "ready", "recalibration": {"scheduler": {"enabled": True}}}),
            ("missing_recalibration", {"status": "ready"}),
        ]
        for name, health in cases:
            with self.subTest(name=name):
                router = FakeHttpRouter(health, _make_forecast_payload(issue))
                with self.assertRaises(runner.NoFitGuardError):
                    runner.run_once(
                        archive_root=self.archive_root,
                        ledger_path=self.ledger_path,
                        health_url="http://127.0.0.1:8000/health",
                        forecast_url="http://127.0.0.1:8000/api/v1/forecast",
                        http_get=router,
                        now_fn=lambda: now,
                        sleep_fn=lambda _s: None,
                    )
                self.assertEqual(router.calls, ["http://127.0.0.1:8000/health"])
                self.assertFalse(self.ledger_path.exists())
                self.assertEqual(list(self.archive_root.rglob("*.json")), [])

    def test_preflight_guard_allows_scheduler_when_request_recalibration_disabled(self):
        issue = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
        now = issue + timedelta(hours=1, minutes=20)
        health = _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=True)
        router = FakeHttpRouter(health, _make_forecast_payload(issue))

        payload = runner.check_preflight_no_fit("http://127.0.0.1:8000/health", router)
        self.assertEqual(payload, health)

        result = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router,
            now_fn=lambda: now,
            sleep_fn=lambda _s: None,
        )
        self.assertEqual(result["pending_capture"]["status"], "CREATED")

    def test_one_shot_pending_capture_v2_creates_verifies_and_anchors(self):
        issue = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
        now = issue + timedelta(hours=1, minutes=20)
        router = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_forecast_payload(issue, value_mw=1150.0),
        )
        result = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router,
            now_fn=lambda: now,
            sleep_fn=lambda _s: None,
        )
        self.assertEqual(result["pending_capture"]["status"], "CREATED")
        cap_id = result["pending_capture"]["capture_id"]
        anchors = runner.load_ledger(self.ledger_path)
        self.assertIn(cap_id, anchors)
        cap_path = self.archive_root / "v1" / "captures" / f"{cap_id}.json"
        self.assertTrue(cap_path.exists())

        verified = archive.verify_capture(
            cap_path,
            archive_root=self.archive_root,
            expected_manifest_hash=anchors[cap_id],
            predecessor_anchors=anchors,
        )
        manifest = verified["manifest"]
        self.assertEqual(manifest["schema_version"], archive.SCHEMA_VERSION_V2)
        self.assertEqual(manifest["label"]["finality_status"], "PENDING")
        self.assertEqual(manifest["experiment"], {"status": "NOT_READY", "reasons": ["label_not_final"]})
        self.assertEqual(manifest["baseline"]["value_mw"], 1150.0)
        self.assertEqual(manifest["label"]["value_mw"], 1300.0)

    def test_idempotency_skips_existing_capture_without_overwrite(self):
        issue = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
        now = issue + timedelta(hours=1, minutes=20)
        router = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_forecast_payload(issue),
        )
        first = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router,
            now_fn=lambda: now,
            sleep_fn=lambda _s: None,
        )
        cap_id = first["pending_capture"]["capture_id"]
        cap_path = self.archive_root / "v1" / "captures" / f"{cap_id}.json"
        original_bytes = cap_path.read_bytes()
        original_ledger_lines = self.ledger_path.read_text(encoding="utf-8").splitlines()

        second = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router,
            now_fn=lambda: now + timedelta(minutes=5),
            sleep_fn=lambda _s: None,
        )
        self.assertEqual(second["pending_capture"]["status"], "SKIPPED_EXISTING")
        self.assertEqual(second["pending_capture"]["capture_id"], cap_id)
        self.assertEqual(cap_path.read_bytes(), original_bytes)
        self.assertEqual(self.ledger_path.read_text(encoding="utf-8").splitlines(), original_ledger_lines)

    def test_revision_followup_finalizes_pending_after_24h_with_bounded_max_revisions(self):
        t1_issue = datetime(2026, 11, 13, 10, 0, tzinfo=UTC)  # >24h old
        t2_issue = datetime(2026, 11, 13, 11, 0, tzinfo=UTC)  # >24h old
        t3_issue = datetime(2026, 11, 15, 0, 0, tzinfo=UTC)   # 12h old -> NOT due
        now = datetime(2026, 11, 15, 12, 20, tzinfo=UTC)

        # Seed 3 PENDING captures
        for issue_t, solar_val in [(t1_issue, 1000.0), (t2_issue, 2000.0), (t3_issue, 500.0)]:
            delivery_t = issue_t + timedelta(hours=1)
            seed_router = FakeHttpRouter(
                _make_health_payload(),
                _make_forecast_payload(issue_t),
                delivery_solar_by_ts={delivery_t: solar_val},
            )
            runner.run_once(
                archive_root=self.archive_root,
                ledger_path=self.ledger_path,
                health_url="http://127.0.0.1:8000/health",
                forecast_url="http://127.0.0.1:8000/api/v1/forecast",
                http_get=seed_router,
                now_fn=lambda t=delivery_t + timedelta(minutes=20): t,
                sleep_fn=lambda _s: None,
                max_revisions=0,
            )

        # Now run at `now` with current forecast at t3_issue (already exists -> skipped)
        # t1 has unchanged label (1000.0), t2 has changed label (2050.0)
        sleep_calls = []
        followup_router = FakeHttpRouter(
            _make_health_payload(),
            _make_forecast_payload(t3_issue),
            delivery_solar_by_ts={
                t1_issue + timedelta(hours=1): 1000.0,
                t2_issue + timedelta(hours=1): 2050.0,
            },
        )
        res = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=followup_router,
            now_fn=lambda: now,
            sleep_fn=lambda s: sleep_calls.append(s),
            max_revisions=2,
            rate_limit_delay=1.5,
        )
        self.assertEqual(len(res["revisions"]), 2)
        self.assertTrue(all(r["status"] == "FINALIZED" for r in res["revisions"]))
        self.assertTrue(len(sleep_calls) >= 1)

        anchors = runner.load_ledger(self.ledger_path)
        for rev in res["revisions"]:
            cap_id = rev["capture_id"]
            cap_path = self.archive_root / "v1" / "captures" / f"{cap_id}.json"
            env = archive.verify_capture(
                cap_path,
                archive_root=self.archive_root,
                expected_manifest_hash=anchors[cap_id],
                predecessor_anchors=anchors,
            )
            m = env["manifest"]
            self.assertEqual(m["label"]["finality_status"], "FINAL")
            self.assertEqual(m["experiment"], {"status": "ELIGIBLE", "reasons": []})
            self.assertEqual(m["label"]["previous_capture_id"], rev["previous_capture_id"])
            row = archive.export_bkl040_row(
                cap_path,
                archive_root=self.archive_root,
                expected_manifest_hash=anchors[cap_id],
                predecessor_anchors=anchors,
            )
            self.assertEqual(row["final_at"], m["label"]["final_at"])

        # Re-running again should find 0 eligible PENDING revisions left
        res2 = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=followup_router,
            now_fn=lambda: now + timedelta(minutes=5),
            sleep_fn=lambda _s: None,
            max_revisions=2,
        )
        self.assertEqual(res2["revisions"], [])

    def test_cli_dry_run_and_once_no_writes_on_dry_run(self):
        issue = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
        now = issue + timedelta(hours=1, minutes=20)
        router = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_forecast_payload(issue),
        )
        stdout = StringIO()
        with mock.patch.object(runner, "_default_http_get", router), \
             mock.patch.object(runner, "_utc_now", return_value=now), \
             mock.patch("sys.stdout", stdout):
            code = runner.main([
                "--archive", str(self.archive_root),
                "--ledger", str(self.ledger_path),
                "--health-url", "http://127.0.0.1:8000/health",
                "--forecast-url", "http://127.0.0.1:8000/api/v1/forecast",
                "--max-revisions", "2",
                "--dry-run",
                "--once",
            ])
        self.assertEqual(code, 0)
        payload = json.loads(stdout.getvalue())
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["pending_capture"]["status"], "DRY_RUN_WOULD_CREATE")
        self.assertFalse(self.ledger_path.exists())
        self.assertEqual(list(self.archive_root.rglob("*.json")), [])

        # Guard failure via CLI returns non-zero
        bad_router = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=True, scheduler_enabled=False),
            _make_forecast_payload(issue),
        )
        err_out = StringIO()
        with mock.patch.object(runner, "_default_http_get", bad_router), \
             mock.patch("sys.stdout", err_out):
            bad_code = runner.main([
                "--archive", str(self.archive_root),
                "--ledger", str(self.ledger_path),
                "--once",
            ])
        self.assertNotEqual(bad_code, 0)
        self.assertIn("REJECTED", err_out.getvalue())

    def test_pending_and_final_write_multi_target_sidecars_with_price_and_co2_proxy(self):
        issue = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
        delivery = issue + timedelta(hours=1)
        pending_now = delivery + timedelta(minutes=20)
        final_now = delivery + timedelta(hours=25)

        multi_obs = {
            "Solar": 1400.0,
            "Wind onshore": 10000.0,
            "Wind offshore": 2500.0,
            "Biomass": 4300.0,
            "Hydro Run-of-River": 1700.0,
            "Fossil brown coal / lignite": 8000.0,
            "Fossil hard coal": 4000.0,
            "Fossil gas": 6000.0,
            "Nuclear": 0.0,
            "Load": 56000.0,
        }
        router = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_forecast_payload(issue, value_mw=1150.0),
            delivery_multi_by_ts={delivery: multi_obs},
            delivery_price_eur_mwh_by_ts={delivery: 92.5},
        )
        pending_res = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router,
            now_fn=lambda: pending_now,
            sleep_fn=lambda _s: None,
            max_revisions=0,
        )
        pending_id = pending_res["pending_capture"]["capture_id"]
        pending_sidecar_path = self.archive_root / "v1" / "multi_target" / f"{pending_id}.json"
        self.assertTrue(pending_sidecar_path.exists())
        pending_sidecar = json.loads(pending_sidecar_path.read_text(encoding="utf-8"))
        self.assertEqual(pending_sidecar["capture_id"], pending_id)
        self.assertEqual(pending_sidecar["finality_status"], "PENDING")
        self.assertEqual(pending_sidecar["predicted"]["solar_mw"], 1150.0)
        self.assertEqual(pending_sidecar["predicted"]["wind_mw"], 12000.0)
        self.assertEqual(pending_sidecar["predicted"]["biomass_mw"], 4200.0)
        self.assertEqual(pending_sidecar["predicted"]["hydro_mw"], 1800.0)
        self.assertEqual(pending_sidecar["predicted"]["load_mw"], 55000.0)
        self.assertEqual(pending_sidecar["predicted"]["exchange_ct_kwh"], 8.5)
        self.assertEqual(pending_sidecar["predicted"]["co2_g_kwh"], 320.0)
        self.assertIsNone(pending_sidecar["observed"])

        sleep_calls = []
        final_res = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router,
            now_fn=lambda: final_now,
            sleep_fn=lambda s: sleep_calls.append(s),
            max_revisions=2,
            rate_limit_delay=1.5,
        )
        self.assertEqual(len(final_res["revisions"]), 1)
        final_id = final_res["revisions"][0]["capture_id"]
        final_sidecar_path = self.archive_root / "v1" / "multi_target" / f"{final_id}.json"
        self.assertTrue(final_sidecar_path.exists())
        final_sidecar = json.loads(final_sidecar_path.read_text(encoding="utf-8"))
        self.assertEqual(final_sidecar["finality_status"], "FINAL")
        self.assertEqual(final_sidecar["predicted"]["wind_mw"], 12000.0)
        obs = final_sidecar["observed"]
        self.assertEqual(obs["solar_mw"], 1400.0)
        self.assertEqual(obs["wind_mw"], 12500.0)
        self.assertEqual(obs["biomass_mw"], 4300.0)
        self.assertEqual(obs["hydro_mw"], 1700.0)
        self.assertEqual(obs["load_mw"], 56000.0)
        self.assertEqual(obs["residual_load_mw"], 36100.0)
        self.assertAlmostEqual(obs["exchange_ct_kwh"], 9.25, places=6)
        self.assertIsNotNone(obs["co2_proxy_g_kwh"])
        self.assertGreater(obs["co2_proxy_g_kwh"], 0.0)
        self.assertIn("proxy", final_sidecar["co2_proxy_note"].lower())
        self.assertTrue(any(u.startswith("https://api.energy-charts.info/price?bzn=DE-LU") for u in router.calls))
        self.assertTrue(len(sleep_calls) >= 1)

    def test_last_estimated_prices_capture_freeze_and_finalization(self):
        t0 = datetime(2026, 11, 16, 10, 0, tzinfo=UTC)
        t1 = datetime(2026, 11, 16, 10, 15, tzinfo=UTC)
        t2 = datetime(2026, 11, 17, 11, 0, tzinfo=UTC)

        def _make_price_forecast(issue_time: datetime, points_spec: list[tuple[datetime, float, str]]):
            payload = _make_forecast_payload(issue_time, value_mw=1100.0)
            payload["exchange_ct_kwh"] = [
                {"ts": ts.isoformat(), "value": val, "origin": origin}
                for ts, val, origin in points_spec
            ]
            return payload

        # Run 1: t0 and t1 are estimated; t2 is on next day and also estimated
        issue1 = datetime(2026, 11, 16, 8, 0, tzinfo=UTC)
        delivery1 = issue1 + timedelta(hours=1)
        router1 = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_price_forecast(issue1, [
                (t0, 7.25, "estimated"),
                (t1, 7.50, "estimated"),
                (t2, 9.00, "estimated"),
            ]),
            delivery_solar_by_ts={delivery1: 1200.0},
        )
        res1 = runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router1,
            now_fn=lambda: delivery1 + timedelta(minutes=20),
            sleep_fn=lambda _s: None,
            max_revisions=0,
        )
        self.assertEqual(res1["pending_capture"]["status"], "CREATED")
        manifest1_sha = res1["pending_capture"]["manifest_sha256"]

        last_est_path = self.archive_root / "v1" / "last_estimated_prices.json"
        self.assertTrue(last_est_path.exists())
        data1 = json.loads(last_est_path.read_text(encoding="utf-8"))
        self.assertEqual(data1["schema_version"], "prospective-last-estimated-prices-v1")
        self.assertEqual(data1["entries"][t0.isoformat()]["predicted_ct_kwh"], 7.25)
        self.assertEqual(data1["entries"][t0.isoformat()]["origin"], "estimated")
        self.assertEqual(data1["entries"][t0.isoformat()]["finality_status"], "PENDING")
        self.assertIsNone(data1["entries"][t0.isoformat()]["observed_ct_kwh"])

        # Run 2: t0 is now source_copy (must FREEZE at 7.25!), t1 is still estimated with newer value 8.10
        issue2 = datetime(2026, 11, 16, 9, 0, tzinfo=UTC)
        delivery2 = issue2 + timedelta(hours=1)
        router2 = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_price_forecast(issue2, [
                (t0, 99.99, "source_copy"),
                (t1, 8.10, "estimated"),
            ]),
            delivery_solar_by_ts={delivery2: 1250.0},
        )
        runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router2,
            now_fn=lambda: delivery2 + timedelta(minutes=20),
            sleep_fn=lambda _s: None,
            max_revisions=0,
        )
        data2 = json.loads(last_est_path.read_text(encoding="utf-8"))
        self.assertEqual(data2["entries"][t0.isoformat()]["predicted_ct_kwh"], 7.25)
        self.assertEqual(data2["entries"][t0.isoformat()]["issue_time"], issue1.isoformat())
        self.assertEqual(data2["entries"][t1.isoformat()]["predicted_ct_kwh"], 8.10)
        self.assertEqual(data2["entries"][t1.isoformat()]["issue_time"], issue2.isoformat())

        # Verify v1/v2 manifest hash of capture 1 was NOT altered
        cap1_path = self.archive_root / "v1" / "captures" / f"{res1['pending_capture']['capture_id']}.json"
        cap1_env = json.loads(cap1_path.read_text(encoding="utf-8"))
        self.assertEqual(cap1_env["manifest"]["manifest_sha256"], manifest1_sha)

        # Run 3: >= 24h past t0/t1 (+15m), but < 24h past t2 (+15m); max_revisions=1 finalizes day 2026-11-16
        issue3 = datetime(2026, 11, 17, 10, 0, tzinfo=UTC)
        delivery3 = issue3 + timedelta(hours=1)
        final_now = t1 + timedelta(minutes=15, hours=24)
        sleep_calls = []
        router3 = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_price_forecast(issue3, [(t2, 9.25, "estimated")]),
            delivery_solar_by_ts={delivery1: 1200.0, delivery2: 1250.0, delivery3: 1300.0},
            delivery_price_eur_mwh_by_ts={t0: 80.0, t1: 95.0, t2: 110.0},
        )
        runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router3,
            now_fn=lambda: final_now,
            sleep_fn=lambda s: sleep_calls.append(s),
            max_revisions=1,
            rate_limit_delay=1.25,
        )
        data3 = json.loads(last_est_path.read_text(encoding="utf-8"))
        self.assertEqual(data3["entries"][t0.isoformat()]["finality_status"], "FINAL")
        self.assertAlmostEqual(data3["entries"][t0.isoformat()]["observed_ct_kwh"], 8.0, places=6)
        self.assertEqual(data3["entries"][t0.isoformat()]["predicted_ct_kwh"], 7.25)
        self.assertEqual(data3["entries"][t1.isoformat()]["finality_status"], "FINAL")
        self.assertAlmostEqual(data3["entries"][t1.isoformat()]["observed_ct_kwh"], 9.5, places=6)
        self.assertEqual(data3["entries"][t2.isoformat()]["finality_status"], "PENDING")
        self.assertEqual(data3["entries"][t2.isoformat()]["predicted_ct_kwh"], 9.25)
        self.assertIsNone(data3["entries"][t2.isoformat()]["observed_ct_kwh"])
        self.assertTrue(len(sleep_calls) >= 1)

        # Run 4: finalized t0 must never be overwritten even if a later forecast has estimated t0
        issue4 = datetime(2026, 11, 17, 11, 0, tzinfo=UTC)
        delivery4 = issue4 + timedelta(hours=1)
        router4 = FakeHttpRouter(
            _make_health_payload(request_recalibration_enabled=False, scheduler_enabled=False),
            _make_price_forecast(issue4, [(t0, 88.88, "estimated")]),
            delivery_solar_by_ts={delivery4: 1350.0},
        )
        runner.run_once(
            archive_root=self.archive_root,
            ledger_path=self.ledger_path,
            health_url="http://127.0.0.1:8000/health",
            forecast_url="http://127.0.0.1:8000/api/v1/forecast",
            http_get=router4,
            now_fn=lambda: final_now + timedelta(hours=1),
            sleep_fn=lambda _s: None,
            max_revisions=0,
        )
        data4 = json.loads(last_est_path.read_text(encoding="utf-8"))
        self.assertEqual(data4["entries"][t0.isoformat()]["finality_status"], "FINAL")
        self.assertEqual(data4["entries"][t0.isoformat()]["predicted_ct_kwh"], 7.25)

    def test_final_revisions_skips_cross_arch_manifest_mismatch_before_http_and_continues(self):
        t1_issue = datetime(2026, 11, 13, 10, 0, tzinfo=UTC)  # >24h old, will fail pre-verify
        t2_issue = datetime(2026, 11, 13, 11, 0, tzinfo=UTC)  # >24h old, valid
        t3_issue = datetime(2026, 11, 15, 0, 0, tzinfo=UTC)   # 12h old -> NOT due
        now = datetime(2026, 11, 15, 12, 20, tzinfo=UTC)

        seeded_ids = []
        for issue_t, solar_val in [(t1_issue, 1000.0), (t2_issue, 2000.0), (t3_issue, 500.0)]:
            delivery_t = issue_t + timedelta(hours=1)
            seed_router = FakeHttpRouter(
                _make_health_payload(),
                _make_forecast_payload(issue_t),
                delivery_solar_by_ts={delivery_t: solar_val},
            )
            seeded = runner.run_once(
                archive_root=self.archive_root,
                ledger_path=self.ledger_path,
                health_url="http://127.0.0.1:8000/health",
                forecast_url="http://127.0.0.1:8000/api/v1/forecast",
                http_get=seed_router,
                now_fn=lambda t=delivery_t + timedelta(minutes=20): t,
                sleep_fn=lambda _s: None,
                max_revisions=0,
            )
            seeded_ids.append(seeded["pending_capture"]["capture_id"])

        cap1_id, cap2_id, _ = seeded_ids
        cap1_path = self.archive_root / "v1" / "captures" / f"{cap1_id}.json"
        mismatch_msg = "manifest_reconstruction_mismatch:manifest_sha256,weather"
        real_verify = archive.verify_capture

        def _fake_verify(path, *args, **kwargs):
            if path is not None and Path(path) == cap1_path:
                raise archive.ContractViolation(mismatch_msg)
            return real_verify(path, *args, **kwargs)

        followup_router = FakeHttpRouter(
            _make_health_payload(),
            _make_forecast_payload(t3_issue),
            delivery_solar_by_ts={
                t1_issue + timedelta(hours=1): 1000.0,
                t2_issue + timedelta(hours=1): 2050.0,
            },
        )
        with mock.patch.object(archive, "verify_capture", side_effect=_fake_verify):
            res = runner.run_once(
                archive_root=self.archive_root,
                ledger_path=self.ledger_path,
                health_url="http://127.0.0.1:8000/health",
                forecast_url="http://127.0.0.1:8000/api/v1/forecast",
                http_get=followup_router,
                now_fn=lambda: now,
                sleep_fn=lambda _s: None,
                max_revisions=1,
            )

        self.assertEqual(res["status"], "OK")
        self.assertEqual(len(res["revisions"]), 2)
        self.assertEqual(res["revisions"][0], {
            "status": "SKIPPED_VERIFY_ERROR",
            "previous_capture_id": cap1_id,
            "delivery_start": (t1_issue + timedelta(hours=1)).isoformat(),
            "error": mismatch_msg,
        })
        self.assertEqual(res["revisions"][1]["status"], "FINALIZED")
        self.assertEqual(res["revisions"][1]["previous_capture_id"], cap2_id)

        # No Energy-Charts HTTP request may be made for the skipped capture's window.
        ec_calls = [u for u in followup_router.calls if u.startswith("https://api.energy-charts.info/")]
        self.assertFalse(any("2026-11-13T09%3A00Z" in u for u in ec_calls), ec_calls)

        # The finalized capture for cap2 is anchored and verifies cleanly.
        anchors = runner.load_ledger(self.ledger_path)
        cap2_final_id = res["revisions"][1]["capture_id"]
        self.assertIn(cap2_final_id, anchors)
        cap2_final_path = self.archive_root / "v1" / "captures" / f"{cap2_final_id}.json"
        env = archive.verify_capture(
            cap2_final_path,
            archive_root=self.archive_root,
            expected_manifest_hash=anchors[cap2_final_id],
            predecessor_anchors=anchors,
        )
        self.assertEqual(env["manifest"]["label"]["finality_status"], "FINAL")

    def test_final_revisions_skips_create_capture_mismatch_without_anchoring(self):
        t1_issue = datetime(2026, 11, 13, 10, 0, tzinfo=UTC)  # >24h old
        t2_issue = datetime(2026, 11, 13, 11, 0, tzinfo=UTC)  # >24h old
        t3_issue = datetime(2026, 11, 15, 0, 0, tzinfo=UTC)   # 12h old -> NOT due
        now = datetime(2026, 11, 15, 12, 20, tzinfo=UTC)

        seeded_ids = []
        for issue_t, solar_val in [(t1_issue, 1000.0), (t2_issue, 2000.0), (t3_issue, 500.0)]:
            delivery_t = issue_t + timedelta(hours=1)
            seed_router = FakeHttpRouter(
                _make_health_payload(),
                _make_forecast_payload(issue_t),
                delivery_solar_by_ts={delivery_t: solar_val},
            )
            seeded = runner.run_once(
                archive_root=self.archive_root,
                ledger_path=self.ledger_path,
                health_url="http://127.0.0.1:8000/health",
                forecast_url="http://127.0.0.1:8000/api/v1/forecast",
                http_get=seed_router,
                now_fn=lambda t=delivery_t + timedelta(minutes=20): t,
                sleep_fn=lambda _s: None,
                max_revisions=0,
            )
            seeded_ids.append(seeded["pending_capture"]["capture_id"])

        cap1_id, cap2_id, _ = seeded_ids
        anchors_before = runner.load_ledger(self.ledger_path)
        mismatch_msg = "manifest_reconstruction_mismatch:manifest_sha256,weather"
        real_create = archive._create_capture

        def _fake_create(root, metadata, payloads, anchors):
            if metadata.get("label", {}).get("previous_capture_id") == cap1_id:
                raise archive.ContractViolation(mismatch_msg)
            return real_create(root, metadata, payloads, anchors)

        followup_router = FakeHttpRouter(
            _make_health_payload(),
            _make_forecast_payload(t3_issue),
            delivery_solar_by_ts={
                t1_issue + timedelta(hours=1): 1000.0,
                t2_issue + timedelta(hours=1): 2050.0,
            },
        )
        with mock.patch.object(archive, "_create_capture", side_effect=_fake_create):
            res = runner.run_once(
                archive_root=self.archive_root,
                ledger_path=self.ledger_path,
                health_url="http://127.0.0.1:8000/health",
                forecast_url="http://127.0.0.1:8000/api/v1/forecast",
                http_get=followup_router,
                now_fn=lambda: now,
                sleep_fn=lambda _s: None,
                max_revisions=2,
            )

        self.assertEqual(res["status"], "OK")
        self.assertEqual(len(res["revisions"]), 2)
        self.assertEqual(res["revisions"][0]["status"], "SKIPPED_VERIFY_ERROR")
        self.assertEqual(res["revisions"][0]["previous_capture_id"], cap1_id)
        self.assertEqual(res["revisions"][1]["status"], "FINALIZED")
        self.assertEqual(res["revisions"][1]["previous_capture_id"], cap2_id)

        anchors_after = runner.load_ledger(self.ledger_path)
        # Exactly one new anchor added (for cap2's finalization); none for failed cap1.
        self.assertEqual(set(anchors_after) - set(anchors_before), {res["revisions"][1]["capture_id"]})


if __name__ == "__main__":
    unittest.main()
