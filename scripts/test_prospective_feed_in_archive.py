import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import prospective_feed_in_archive as archive
import realized_feed_in_regime_experiment as bkl040
import test_realized_feed_in_regime_experiment as bkl040_fixture

FIXTURES = (
    Path(__file__).resolve().parents[1]
    / "research/data/prospective-feed-in-archive/fixtures/valid-minimal-v1"
)


def fixture_metadata():
    return json.loads((FIXTURES / "capture.json").read_text(encoding="utf-8"))


def fixture_raw(name):
    return (FIXTURES / f"{name}.json").read_bytes()


def create(root, metadata=None, weather=None, baseline=None, label=None, anchors=None):
    path = archive.create_capture(
        Path(root),
        copy.deepcopy(metadata if metadata is not None else fixture_metadata()),
        fixture_raw("weather") if weather is None else weather,
        fixture_raw("baseline") if baseline is None else baseline,
        fixture_raw("label") if label is None else label,
        predecessor_anchors=anchors,
    )
    if anchors is not None:
        manifest = json.loads(path.read_text(encoding="utf-8"))["manifest"]
        anchors[manifest["capture_id"]] = manifest["manifest_sha256"]
    return path


def rehash_envelope(envelope):
    manifest = envelope["manifest"]
    manifest["experiment"] = archive.readiness(manifest)
    manifest["capture_id"] = archive.capture_id(manifest)
    manifest["manifest_sha256"] = archive.manifest_hash(manifest)


class ArchiveTestCase(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.anchors = {}

    def tearDown(self):
        self.tempdir.cleanup()

    def create(self, root, **kwargs):
        return create(root, anchors=self.anchors, **kwargs)

    def verify(self, path, expected_hash=None, anchors=None):
        expected = self.anchors.get(path.stem) if expected_hash is None else expected_hash
        return archive.verify_capture(
            path,
            archive_root=path.parents[2],
            expected_manifest_hash=expected,
            predecessor_anchors=self.anchors if anchors is None else anchors,
        )

    def export(self, path, **kwargs):
        return archive.export_bkl040_row(
            path,
            archive_root=path.parents[2],
            expected_manifest_hash=self.anchors[path.stem],
            predecessor_anchors=self.anchors,
            **kwargs,
        )

    def atomic_patch(self, side_effect):
        if os.name == "nt":
            return mock.patch.object(archive.SecureArchive, "_win_link", side_effect=side_effect)
        return mock.patch.object(archive.os, "link", side_effect=side_effect)


class ProspectiveArchiveTests(ArchiveTestCase):
    def capture_files(self):
        return list(self.root.rglob("*.json"))

    def test_duplicate_overwrite_is_refused(self):
        path = self.create(self.root)
        original = path.read_bytes()
        with self.assertRaises(FileExistsError):
            self.create(self.root)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.capture_files(), [path])

    def test_atomic_failure_leaves_no_capture_or_staging_file(self):
        with self.atomic_patch(OSError("injected")), self.assertRaises(OSError):
            self.create(self.root)
        self.assertEqual(self.capture_files(), [])
        self.assertEqual(list(self.root.rglob(".tmp-*")), [])

    def test_missing_original_run_or_availability_is_rejected(self):
        cases = {}
        missing_run = fixture_metadata()
        del missing_run["weather"]["run"]
        cases["original_run"] = (missing_run, None)
        missing_weather_availability = fixture_metadata()
        del missing_weather_availability["weather"]["available_time"]
        cases["weather_availability"] = (missing_weather_availability, None)
        missing_baseline_availability = fixture_metadata()
        del missing_baseline_availability["baseline"]["available_time"]
        cases["baseline_availability"] = (missing_baseline_availability, None)
        baseline = json.loads(fixture_raw("baseline"))
        del baseline["baseline_run_id"]
        cases["baseline_run"] = (None, json.dumps(baseline).encode("utf-8"))
        for name, (metadata, baseline_raw) in cases.items():
            with self.subTest(name=name):
                root = self.root / name
                with self.assertRaises(archive.ContractViolation):
                    self.create(root, metadata=metadata, baseline=baseline_raw)
                self.assertEqual(list(root.rglob("*.json")), [])

    def test_pending_is_archived_but_never_exported_and_final_is_valid(self):
        final_path = self.create(self.root / "final")
        row = self.export(final_path)
        self.assertEqual(row["final_at"], "2026-01-01T03:00:00+00:00")

        metadata = fixture_metadata()
        metadata["label"]["finality_status"] = "PENDING"
        metadata["label"]["final_at"] = None
        metadata["label"]["published_at"] = None
        pending_path = self.create(self.root / "pending", metadata=metadata)
        pending = self.verify(pending_path)
        self.assertEqual(pending["manifest"]["experiment"]["status"], "NOT_READY")
        self.assertIsNone(pending["manifest"]["label"]["final_at"])
        with self.assertRaisesRegex(archive.ContractViolation, "label_not_final"):
            self.export(pending_path)

        finalized = copy.deepcopy(metadata)
        finalized["label"].update({
            "published_at": "2026-01-01T02:30:00Z",
            "finality_status": "FINAL",
            "final_at": "2026-01-01T03:00:00Z",
            "previous_capture_id": pending["manifest"]["capture_id"],
        })
        finalized_path = self.create(self.root / "pending", metadata=finalized)
        finalized_row = self.export(finalized_path)
        self.assertNotEqual(finalized_path, pending_path)
        self.assertEqual(finalized_row["revision_id"], row["revision_id"])
        self.assertEqual(finalized_row["final_at"], row["final_at"])

    def test_revision_chain_is_append_only_and_immutable(self):
        first_path = self.create(self.root)
        first_bytes = first_path.read_bytes()
        first = self.verify(first_path)["manifest"]

        regression = fixture_metadata()
        regression["label"].update({
            "finality_status": "PENDING",
            "final_at": None,
            "published_at": "2026-01-01T02:30:00Z",
            "first_seen_at": "2026-01-01T02:35:00Z",
            "last_seen_at": "2026-01-01T03:10:00Z",
            "previous_capture_id": first["capture_id"],
        })
        regression["collected_at"] = "2026-01-01T03:10:00Z"
        with self.assertRaisesRegex(archive.ContractViolation, "finality_regression"):
            self.create(self.root, metadata=regression)
        self.assertEqual(first_path.read_bytes(), first_bytes)

        changed_label = json.loads(fixture_raw("label"))
        changed_label["data"][0]["values"]["solar"] = 111.0
        new_revision = copy.deepcopy(regression)
        new_revision["label"]["first_seen_at"] = "2026-01-01T03:10:00Z"
        second_path = self.create(
            self.root,
            metadata=new_revision,
            label=json.dumps(changed_label).encode("utf-8"),
        )
        second = self.verify(second_path)["manifest"]
        self.assertNotEqual(second["revision_id"], first["revision_id"])
        self.assertEqual(second["label"]["previous_capture_id"], first["capture_id"])
        self.assertEqual(second["experiment"]["status"], "NOT_READY")

        observation = copy.deepcopy(new_revision)
        observation["label"]["last_seen_at"] = "2026-01-01T03:15:00Z"
        observation["label"]["previous_capture_id"] = second["capture_id"]
        observation["collected_at"] = "2026-01-01T03:15:00Z"
        third_path = self.create(
            self.root,
            metadata=observation,
            label=json.dumps(changed_label).encode("utf-8"),
        )
        third = self.verify(third_path)["manifest"]
        self.assertEqual(third["label"]["first_seen_at"], second["label"]["first_seen_at"])

        observation["label"]["first_seen_at"] = "2026-01-01T03:14:00Z"
        observation["label"]["last_seen_at"] = "2026-01-01T03:20:00Z"
        observation["collected_at"] = "2026-01-01T03:20:00Z"
        observation["label"]["previous_capture_id"] = third["capture_id"]
        with self.assertRaisesRegex(archive.ContractViolation, "first_seen_mismatch"):
            self.create(
                self.root,
                metadata=observation,
                label=json.dumps(changed_label).encode("utf-8"),
            )
        self.assertEqual(first_path.read_bytes(), first_bytes)
        self.assertEqual(len(self.capture_files()), 3)

    def test_manifest_and_raw_hash_mismatch_are_rejected(self):
        for kind in ("raw", "manifest"):
            with self.subTest(kind=kind):
                path = self.create(self.root / kind)
                envelope = json.loads(path.read_text(encoding="utf-8"))
                if kind == "raw":
                    envelope["raw_payloads"]["weather"] = envelope["raw_payloads"]["weather"].replace(
                        "123.4", "999.9"
                    )
                    expected = "raw_hash_mismatch:weather"
                else:
                    envelope["manifest"]["target"] = "wind_onshore"
                    expected = "manifest_hash_mismatch"
                path.write_text(json.dumps(envelope), encoding="utf-8")
                with self.assertRaisesRegex(archive.ContractViolation, expected):
                    self.verify(path)

    def test_valid_minimal_fixture(self):
        path = self.create(self.root)
        envelope = self.verify(path)
        manifest = envelope["manifest"]
        self.assertEqual(manifest["schema_version"], "prospective-feed-in-archive-v1")
        self.assertEqual(manifest["target"], "solar")
        self.assertEqual(manifest["family"]["id"], "de-solar-utc-15m-fixed-1h-v1")
        self.assertEqual(manifest["experiment"], {"status": "ELIGIBLE", "reasons": []})
        self.assertEqual(manifest["label"]["value_mw"], 110.0)
        self.assertEqual(manifest["baseline"]["value_mw"], 100.0)
        self.assertEqual(len(manifest["manifest_sha256"]), 64)
        row = self.export(path, partition="training", negative_price=False)
        self.assertEqual(row["predictor_run_id"], manifest["weather"]["run_id"])
        self.assertEqual(row["baseline_run_id"], "synthetic-baseline-run-20260101T010000Z")
        self.assertEqual(row["predictor_available_times"], {
            "baseline": "2026-01-01T01:00:00+00:00",
            "weather": "2026-01-01T00:50:00+00:00",
        })
        self.assertEqual(row["realized_mw"], 110.0)
        self.assertEqual(row["baseline_mw"], 100.0)

    def test_pending_or_finality_less_labels_fail_existing_bkl040_boundary(self):
        for kind in ("null", "missing"):
            with self.subTest(kind=kind):
                config, rows, baseline, candidate = bkl040_fixture.valid_case()
                if kind == "null":
                    rows[0]["final_at"] = None
                else:
                    del rows[0]["final_at"]
                bkl040_fixture.refresh_hashes(config, rows)
                with mock.patch.object(bkl040, "fit_affine") as affine, mock.patch.object(
                    bkl040, "fit_error_mean"
                ) as error_mean:
                    with self.assertRaises(bkl040.ContractViolation):
                        bkl040.run_experiment(config, rows, baseline, candidate)
                    affine.assert_not_called()
                    error_mean.assert_not_called()


class ReviewRegressionTests(ArchiveTestCase):
    def test_rehashed_pending_final_and_forged_run_are_rejected(self):
        metadata = fixture_metadata()
        metadata["label"].update({
            "published_at": None,
            "finality_status": "PENDING",
            "final_at": None,
        })
        path = self.create(self.root, metadata=metadata)
        original_anchor = self.anchors[path.stem]
        envelope = json.loads(path.read_text(encoding="utf-8"))
        envelope["manifest"]["label"].update({
            "published_at": "2026-01-01T02:30:00+00:00",
            "finality_status": "FINAL",
            "final_at": "2026-01-01T03:00:00+00:00",
        })
        rehash_envelope(envelope)
        path.write_text(json.dumps(envelope), encoding="utf-8")
        finalized_path = path.with_name(f"{envelope['manifest']['capture_id']}.json")
        path.rename(finalized_path)
        with self.assertRaisesRegex(archive.ContractViolation, "external_anchor_mismatch"):
            archive.verify_capture(
                finalized_path,
                archive_root=self.root,
                expected_manifest_hash=original_anchor,
                predecessor_anchors=self.anchors,
            )

        envelope["manifest"]["weather"]["run_id"] = "forged-run"
        rehash_envelope(envelope)
        finalized_path.write_text(json.dumps(envelope), encoding="utf-8")
        forged_path = finalized_path.with_name(f"{envelope['manifest']['capture_id']}.json")
        finalized_path.rename(forged_path)
        with self.assertRaisesRegex(archive.ContractViolation, "manifest_reconstruction_mismatch"):
            archive.verify_capture(
                forged_path,
                archive_root=self.root,
                expected_manifest_hash=envelope["manifest"]["manifest_sha256"],
                predecessor_anchors=self.anchors,
            )
        with self.assertRaises(archive.ContractViolation):
            archive.export_bkl040_row(
                forged_path,
                archive_root=self.root,
                expected_manifest_hash=envelope["manifest"]["manifest_sha256"],
                predecessor_anchors=self.anchors,
            )

    def test_rehashed_missing_parent_and_raw_derived_hash_are_rejected(self):
        for kind in ("missing_parent", "prediction_hash"):
            with self.subTest(kind=kind):
                root = self.root / kind
                path = self.create(root)
                envelope = json.loads(path.read_text(encoding="utf-8"))
                if kind == "missing_parent":
                    missing = "cap-000000000000000000000000"
                    envelope["manifest"]["label"]["previous_capture_id"] = missing
                    self.anchors[missing] = "0" * 64
                else:
                    envelope["manifest"]["baseline"]["prediction_sha256"] = "0" * 64
                rehash_envelope(envelope)
                path.write_text(json.dumps(envelope), encoding="utf-8")
                forged_path = path.with_name(f"{envelope['manifest']['capture_id']}.json")
                path.rename(forged_path)
                expected = "capture_missing" if kind == "missing_parent" else "manifest_reconstruction_mismatch"
                with self.assertRaisesRegex(archive.ContractViolation, expected):
                    archive.verify_capture(
                        forged_path,
                        archive_root=root,
                        expected_manifest_hash=envelope["manifest"]["manifest_sha256"],
                        predecessor_anchors=self.anchors,
                    )

    def test_ready_requires_external_anchor_and_filename_binding(self):
        path = self.create(self.root)
        original_anchor = self.anchors[path.stem]
        with self.assertRaisesRegex(archive.ContractViolation, "external_anchor_required"):
            archive.verify_capture(path, archive_root=self.root)
        with self.assertRaisesRegex(archive.ContractViolation, "external_anchor_required"):
            archive.export_bkl040_row(path, archive_root=self.root)
        with self.assertRaisesRegex(archive.ContractViolation, "external_anchor_mismatch"):
            archive.verify_capture(
                path,
                archive_root=self.root,
                expected_manifest_hash="0" * 64,
                predecessor_anchors=self.anchors,
            )
        wrong_name = path.with_name("cap-000000000000000000000000.json")
        path.rename(wrong_name)
        with self.assertRaisesRegex(archive.ContractViolation, "capture_filename_mismatch"):
            archive.verify_capture(
                wrong_name,
                archive_root=self.root,
                expected_manifest_hash=original_anchor,
                predecessor_anchors=self.anchors,
            )

    def test_rehashed_schema_and_creation_invariants_are_rejected(self):
        for kind in ("schema", "finality_order"):
            with self.subTest(kind=kind):
                root = self.root / kind
                path = self.create(root)
                envelope = json.loads(path.read_text(encoding="utf-8"))
                if kind == "schema":
                    envelope["manifest"]["unexpected"] = True
                    expected = "manifest_schema"
                else:
                    envelope["manifest"]["label"]["final_at"] = "2026-01-01T04:00:00+00:00"
                    expected = "finality_observation_order"
                rehash_envelope(envelope)
                path.write_text(json.dumps(envelope), encoding="utf-8")
                forged_path = path.with_name(f"{envelope['manifest']['capture_id']}.json")
                path.rename(forged_path)
                with self.assertRaisesRegex(archive.ContractViolation, expected):
                    archive.verify_capture(
                        forged_path,
                        archive_root=root,
                        expected_manifest_hash=envelope["manifest"]["manifest_sha256"],
                        predecessor_anchors=self.anchors,
                    )

    def test_symlink_or_junction_archive_component_is_rejected(self):
        def make_link(link, target):
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                        check=True,
                        capture_output=True,
                    )
                else:
                    os.symlink(target, link, target_is_directory=True)
            except (OSError, subprocess.CalledProcessError) as error:
                self.skipTest(f"symlink/junction not supported: {error}")

        write_root = self.root / "write-archive"
        outside = self.root / "outside"
        (write_root / "v1").mkdir(parents=True)
        outside.mkdir()
        make_link(write_root / "v1/captures", outside)
        with self.assertRaisesRegex(archive.ContractViolation, "unsafe_archive_path"):
            self.create(write_root)
        self.assertEqual(list(outside.iterdir()), [])

        read_root = self.root / "read-archive"
        path = self.create(read_root)
        (read_root / "v1/captures").rename(read_root / "v1/captures-real")
        make_link(read_root / "v1/captures", read_root / "v1/captures-real")
        with self.assertRaisesRegex(archive.ContractViolation, "unsafe_archive_path"):
            self.verify(path)

    def test_destination_race_preserves_competitor(self):
        reference = self.create(self.root / "reference")
        destination_name = reference.name
        root = self.root / "race"

        def compete(*args, **kwargs):
            destination = args[-1] if os.name == "nt" else args[1]
            destination = Path(destination)
            if not destination.is_absolute():
                destination = root / "v1/captures" / destination
            destination.write_bytes(b"competitor")
            raise FileExistsError("competitor won")

        with self.atomic_patch(compete), self.assertRaises(FileExistsError):
            self.create(root)
        destination = root / "v1/captures" / destination_name
        self.assertEqual(destination.read_bytes(), b"competitor")
        self.assertEqual(list((root / "v1/captures").glob(".tmp-*")), [])

    def test_verify_rechecks_predecessor_existence(self):
        first = self.create(self.root)
        first_manifest = self.verify(first)["manifest"]
        metadata = fixture_metadata()
        metadata["label"]["previous_capture_id"] = first_manifest["capture_id"]
        metadata["label"]["last_seen_at"] = "2026-01-01T03:10:00Z"
        metadata["collected_at"] = "2026-01-01T03:10:00Z"
        second = self.create(self.root, metadata=metadata)
        first.unlink()
        with self.assertRaisesRegex(archive.ContractViolation, "capture_missing"):
            self.verify(second)


REGION_COORDS_6 = {
    "de_coast": (54.0, 9.0, 0.20),
    "de_inland_north": (52.5, 10.0, 0.15),
    "de_east": (51.5, 12.5, 0.15),
    "de_west": (51.5, 7.0, 0.20),
    "de_south": (48.1, 11.6, 0.30),
    "offshore": (54.5, 6.5, 1.0),
}


def v2_region_endpoint(lat, lon):
    return (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,cloud_cover,shortwave_radiation,wind_speed_100m"
        "&daily=sunrise,sunset&forecast_days=8&forecast_hours=168&timezone=UTC&wind_speed_unit=ms"
    )


def v2_fixture_metadata():
    base = fixture_metadata()
    base["schema_version"] = "prospective-feed-in-archive-v2"
    base["weather"] = {
        "issued_at": "2026-01-01T01:00:00Z",
        "available_time": "2026-01-01T00:50:00Z",
        "licence": "CC BY 4.0 (open-meteo.com synthetic contract fixture)",
        "attribution": "Open-Meteo.com",
        "regions": {
            region: {"endpoint": v2_region_endpoint(lat, lon)}
            for region, (lat, lon, _) in REGION_COORDS_6.items()
        },
    }
    return base


def v2_fixture_weather_raw():
    values_by_region = {
        "de_coast": (100.0, 20.0),
        "de_inland_north": (120.0, 30.0),
        "de_east": (140.0, 40.0),
        "de_west": (160.0, 10.0),
        "de_south": (200.0, 5.0),
        "offshore": (90.0, 50.0),
    }
    bundle = {}
    for region, (lat, lon, _) in REGION_COORDS_6.items():
        rad, cloud = values_by_region[region]
        payload = {
            "latitude": lat,
            "longitude": lon,
            "generationtime_ms": 1.1,
            "utc_offset_seconds": 0,
            "timezone": "GMT",
            "hourly": {
                "time": ["2026-01-01T02:00"],
                "temperature_2m": [2.5],
                "cloud_cover": [cloud],
                "shortwave_radiation": [rad],
                "wind_speed_100m": [8.0],
            },
            "hourly_units": {
                "time": "iso8601",
                "temperature_2m": "°C",
                "cloud_cover": "%",
                "shortwave_radiation": "W/m²",
                "wind_speed_100m": "m/s",
            },
        }
        bundle[region] = json.dumps(payload, sort_keys=True).encode("utf-8")
    return bundle


class ProspectiveArchiveV2Tests(ArchiveTestCase):
    def test_v2_valid_6_region_bundle_create_verify_and_export(self):
        self.assertEqual(archive.SCHEMA_VERSION_V2, "prospective-feed-in-archive-v2")
        path = self.create(
            self.root,
            metadata=v2_fixture_metadata(),
            weather=v2_fixture_weather_raw(),
        )
        envelope = self.verify(path)
        manifest = envelope["manifest"]
        self.assertEqual(manifest["schema_version"], "prospective-feed-in-archive-v2")
        self.assertEqual(manifest["experiment"], {"status": "ELIGIBLE", "reasons": []})
        self.assertEqual(set(manifest["weather"]["regions"]), set(REGION_COORDS_6))
        self.assertEqual(set(manifest["raw_payloads"]["weather"]), set(REGION_COORDS_6))
        self.assertAlmostEqual(
            manifest["weather"]["weighted_solar_inputs"]["shortwave_radiation_w_m2"],
            0.20 * 100.0 + 0.15 * 120.0 + 0.15 * 140.0 + 0.20 * 160.0 + 0.30 * 200.0,
            places=6,
        )
        self.assertAlmostEqual(
            manifest["weather"]["weighted_solar_inputs"]["cloud_cover_pct"],
            0.20 * 20.0 + 0.15 * 30.0 + 0.15 * 40.0 + 0.20 * 10.0 + 0.30 * 5.0,
            places=6,
        )
        row = self.export(path, partition="training", negative_price=False)
        self.assertEqual(row["predictor_run_id"], manifest["weather"]["run_id"])
        self.assertEqual(row["realized_mw"], 110.0)
        self.assertEqual(row["baseline_mw"], 100.0)

    def test_v2_rejects_incomplete_regions(self):
        meta = v2_fixture_metadata()
        raw = v2_fixture_weather_raw()
        del raw["offshore"]
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "missing_raw", metadata=meta, weather=raw)

        meta2 = v2_fixture_metadata()
        del meta2["weather"]["regions"]["de_south"]
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "missing_meta", metadata=meta2, weather=v2_fixture_weather_raw())

    def test_v2_rejects_mismatched_coordinates_or_single_runs_endpoint(self):
        meta = v2_fixture_metadata()
        meta["weather"]["regions"]["de_south"]["endpoint"] = v2_region_endpoint(54.0, 9.0)
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "bad_url_coords", metadata=meta, weather=v2_fixture_weather_raw())

        raw = v2_fixture_weather_raw()
        bad_payload = json.loads(raw["de_south"].decode("utf-8"))
        bad_payload["latitude"] = 54.0
        bad_payload["longitude"] = 9.0
        raw["de_south"] = json.dumps(bad_payload).encode("utf-8")
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "bad_payload_coords", metadata=v2_fixture_metadata(), weather=raw)

        meta_sr = v2_fixture_metadata()
        meta_sr["weather"]["regions"]["de_coast"]["endpoint"] = (
            "https://single-runs-api.open-meteo.com/v1/forecast?models=icon_d2&run=2026-01-01T00:00Z&hourly=shortwave_radiation"
        )
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "single_runs", metadata=meta_sr, weather=v2_fixture_weather_raw())

    def test_v2_rejects_missing_target_timestamp_or_cloud_cover(self):
        raw_ts = v2_fixture_weather_raw()
        payload = json.loads(raw_ts["de_east"].decode("utf-8"))
        payload["hourly"]["time"] = ["2026-01-01T03:00"]
        raw_ts["de_east"] = json.dumps(payload).encode("utf-8")
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "missing_ts", metadata=v2_fixture_metadata(), weather=raw_ts)

        raw_cc = v2_fixture_weather_raw()
        payload_cc = json.loads(raw_cc["de_west"].decode("utf-8"))
        del payload_cc["hourly"]["cloud_cover"]
        raw_cc["de_west"] = json.dumps(payload_cc).encode("utf-8")
        with self.assertRaises(archive.ContractViolation):
            self.create(self.root / "missing_cc", metadata=v2_fixture_metadata(), weather=raw_cc)

    def test_v2_rejects_tampered_region_raw_payload_and_missing_anchor(self):
        path = self.create(
            self.root,
            metadata=v2_fixture_metadata(),
            weather=v2_fixture_weather_raw(),
        )
        with self.assertRaisesRegex(archive.ContractViolation, "external_anchor_required"):
            archive.verify_capture(path, archive_root=self.root)

        envelope = json.loads(path.read_text(encoding="utf-8"))
        tampered = json.loads(envelope["raw_payloads"]["weather"]["de_coast"])
        tampered["hourly"]["shortwave_radiation"] = [999.0]
        envelope["raw_payloads"]["weather"]["de_coast"] = json.dumps(tampered)
        path.write_text(json.dumps(envelope), encoding="utf-8")
        with self.assertRaises(archive.ContractViolation):
            self.verify(path)

    def test_v2_pending_label_archived_not_exported_and_final_chain(self):
        pending_meta = v2_fixture_metadata()
        pending_meta["label"].update({
            "published_at": None,
            "finality_status": "PENDING",
            "final_at": None,
            "last_seen_at": "2026-01-01T02:40:00Z",
        })
        pending_meta["collected_at"] = "2026-01-01T02:40:00Z"
        pending_path = self.create(
            self.root,
            metadata=pending_meta,
            weather=v2_fixture_weather_raw(),
        )
        verified = archive.verify_capture(pending_path, archive_root=self.root)["manifest"]
        self.assertEqual(verified["experiment"]["status"], "NOT_READY")
        self.assertEqual(verified["experiment"]["reasons"], ["label_not_final"])
        with self.assertRaisesRegex(archive.ContractViolation, "label_not_final"):
            self.export(pending_path)

        final_meta = v2_fixture_metadata()
        final_meta["label"]["previous_capture_id"] = verified["capture_id"]
        final_path = self.create(
            self.root,
            metadata=final_meta,
            weather=v2_fixture_weather_raw(),
        )
        row = self.export(final_path, partition="validation", negative_price=True)
        self.assertEqual(row["partition"], "validation")
        self.assertTrue(row["negative_price"])


if __name__ == "__main__":
    unittest.main()
