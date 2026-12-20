import copy
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import realized_feed_in_regime_experiment as experiment


def iso(value):
    return value.isoformat()


def valid_case():
    rows = []
    starts = {
        "training": datetime(2026, 1, 1, tzinfo=UTC),
        "validation": datetime(2026, 1, 2, tzinfo=UTC),
        "holdout": datetime(2026, 1, 3, tzinfo=UTC),
    }
    for partition, start in starts.items():
        for index in range(12):
            delivery_start = start + timedelta(hours=index)
            delivery_end = delivery_start + timedelta(hours=1)
            issue_time = delivery_start - timedelta(hours=1)
            baseline = 10.0 + (index % 6) * 2.0
            rows.append({
                "target": "wind_onshore",
                "family": "synthetic-utc-hourly-fixed-1h",
                "issue_time": iso(issue_time),
                "delivery_start": iso(delivery_start),
                "delivery_end": iso(delivery_end),
                "horizon_hours": 1,
                "partition": partition,
                "predictor_run_id": f"synthetic-weather-run-{iso(issue_time)}",
                "baseline_run_id": "synthetic-baseline-run-v1",
                "predictor_available_times": {
                    "baseline": iso(issue_time),
                    "weather": iso(issue_time),
                },
                "published_at": iso(delivery_end),
                "final_at": iso(delivery_end + timedelta(hours=1)),
                "revision_id": "synthetic-r1",
                "realized_mw": baseline * 1.1 + (index % 3 - 1),
                "baseline_mw": baseline,
                "negative_price": index % 4 == 0,
            })
    config = {
        "contract_version": "BKL-040-v1",
        "input_kind": "synthetic",
        "target": "wind_onshore",
        "family": "synthetic-utc-hourly-fixed-1h",
        "origin_timezone": "UTC",
        "origin_cadence_hours": 1,
        "delivery_seconds": 3600,
        "horizons_hours": [1],
        "train_delivery_end": "2026-01-01T12:00:00+00:00",
        "validation_delivery_start": "2026-01-02T00:00:00+00:00",
        "validation_delivery_end": "2026-01-02T12:00:00+00:00",
        "holdout_delivery_start": "2026-01-03T00:00:00+00:00",
        "train_fit_origin": "2026-01-01T14:00:00+00:00",
        "validation_selection_origin": "2026-01-02T14:00:00+00:00",
        "holdout_evaluation_origin": "2026-01-03T14:00:00+00:00",
        "capacity_mw": 100.0,
        "high_renewable_quantile": 0.75,
        "minimum_regime_rows": 1,
        "required_predictors": ["baseline", "weather"],
        "baseline_version": "synthetic-unchanged-baseline-v1",
        "baseline_input_sha256": "0" * 64,
        "as_issued_archive": "synthetic-fixture",
        "reuse_rights": "synthetic-no-external-data",
    }
    refresh_hashes(config, rows)
    manifest = experiment.key_manifest(rows)
    return config, rows, manifest, copy.deepcopy(manifest)


def refresh_hashes(config, rows):
    config["rows_sha256"] = experiment.rows_sha256(rows)
    config["keys_sha256"] = experiment.keys_sha256(experiment.key_manifest(rows))


class TemporalContractTests(unittest.TestCase):
    def assert_aborts_before_fit(self, config, rows, baseline, candidate, code):
        with mock.patch.object(experiment, "fit_affine") as affine, mock.patch.object(experiment, "fit_error_mean") as error_mean:
            with self.assertRaises(experiment.ContractViolation) as caught:
                experiment.run_experiment(config, rows, baseline, candidate)
            self.assertIn(code, str(caught.exception))
            affine.assert_not_called()
            error_mean.assert_not_called()

    def test_late_labels_abort_before_fit(self):
        config, rows, baseline, candidate = valid_case()
        rows[0]["final_at"] = "2026-01-02T00:00:00+00:00"
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "label_finality")

    def test_unavailable_predictor_aborts_before_fit(self):
        config, rows, baseline, candidate = valid_case()
        issue = datetime.fromisoformat(rows[0]["issue_time"])
        rows[0]["predictor_available_times"]["weather"] = iso(issue + timedelta(seconds=1))
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "predictor_availability")

    def test_cross_partition_delivery_overlap_aborts_before_fit(self):
        config, rows, baseline, candidate = valid_case()
        duplicate = copy.deepcopy(rows[0])
        duplicate["partition"] = "validation"
        rows.append(duplicate)
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "delivery_overlap")

    def test_multi_horizon_duplicate_target_aborts_before_fit(self):
        config, rows, baseline, candidate = valid_case()
        config["horizons_hours"] = [1, 2]
        duplicate = copy.deepcopy(rows[0])
        duplicate["horizon_hours"] = 2
        duplicate["issue_time"] = iso(datetime.fromisoformat(duplicate["delivery_start"]) - timedelta(hours=2))
        duplicate["predictor_available_times"] = {
            "baseline": duplicate["issue_time"],
            "weather": duplicate["issue_time"],
        }
        duplicate["partition"] = "validation"
        rows.append(duplicate)
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "multi_horizon_duplicate")

    def test_manifest_mismatch_aborts_before_fit(self):
        config, rows, baseline, candidate = valid_case()
        candidate.pop()
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "manifest_mismatch")

    def test_missing_baseline_availability_aborts_before_both_fits(self):
        config, rows, baseline, candidate = valid_case()
        for row in rows:
            del row["predictor_available_times"]["baseline"]
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "predictor_schema")

    def test_additional_predictor_metadata_aborts_before_both_fits(self):
        config, rows, baseline, candidate = valid_case()
        for row in rows:
            row["predictor_available_times"]["ambiguous"] = row["issue_time"]
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "predictor_schema")

    def test_sparse_high_regime_aborts_before_both_fits(self):
        config, rows, baseline, candidate = valid_case()
        for row in rows:
            if row["partition"] == "holdout":
                row["baseline_mw"] = 10.0
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "sparse_regime:high_predicted_renewable")

    def test_sparse_not_high_regime_aborts_before_both_fits(self):
        config, rows, baseline, candidate = valid_case()
        for row in rows:
            if row["partition"] == "holdout":
                row["baseline_mw"] = 100.0
        refresh_hashes(config, rows)
        self.assert_aborts_before_fit(config, rows, baseline, candidate, "sparse_regime:not_high_predicted_renewable")

    def test_valid_minimal_fixture_is_contract_evidence_only(self):
        config, rows, baseline, candidate = valid_case()
        result = experiment.run_experiment(config, rows, baseline, candidate)
        self.assertEqual(result["status"], "SYNTHETIC_PASS")
        self.assertEqual(result["evidence_scope"], "temporal_contract_only_not_forecast_evidence")
        self.assertEqual(result["partitions"], {"training": 12, "validation": 12, "holdout": 12})
        self.assertEqual(result["rows_sha256"], config["rows_sha256"])
        self.assertEqual(result["keys_sha256"], config["keys_sha256"])
        self.assertIn(result["selected_candidate"], {"baseline", "training_error_mean", "affine_residual"})
        for model in ("baseline", "training_error_mean", "affine_residual"):
            self.assertEqual(result["holdout"]["models"][model]["overall"]["count"], 12)
            self.assertEqual(result["holdout"]["models"][model]["negative_price"]["count"], 3)


if __name__ == "__main__":
    unittest.main()
