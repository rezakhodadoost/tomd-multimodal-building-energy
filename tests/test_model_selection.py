"""Synthetic software fixtures only, never scientific evidence."""
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression

from scripts.select_models import evaluate
from src.data.pilot_input import ID, DATE, BASE_FEATURES, member_name, read_pilot_tables
from src.data.pilot_quality import prepare_splits
from src.evaluation.pilot_metrics import score
from src.evaluation.pilot_reporting import write_report
from src.features.pilot_features import FEATURES, features
from src.models.pilot_candidates import model_registry

TARGET = "naturalgas_mwh"


def synthetic(first_id, n=8):
    rows = []
    for i in range(first_id, first_id + n):
        for month in range(1, 7):
            rows.append({ID: str(i), DATE: f"2019-{month:02d}-01", TARGET: 2 * i + month,
                         "heightroof": 10 + i, "cnstrct_yr": 1960 + i % 30,
                         "groundelev": 2 + i % 5, "area": 100 + 11 * i,
                         "weather_station_distance": 300 + 50 * i})
    return pd.DataFrame(rows)


class PilotTests(unittest.TestCase):
    def test_reads_author_splits_only(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "fixture.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("source/p1_o/train.csv", synthetic(0).to_csv(index=False))
                archive.writestr("source/p1_o/validate.csv", synthetic(20).to_csv(index=False))
                archive.writestr("source/p1_o/test.csv", "THIS MUST NOT BE READ")
            train, valid = read_pilot_tables(path, TARGET)
            self.assertEqual(len(train), 48)
            self.assertEqual(len(valid), 48)
            self.assertEqual(train[ID].iloc[0], "0")

    def test_missing_tables_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with ZipFile(Path(td) / "f.zip", "w") as archive:
                with self.assertRaises(ValueError):
                    member_name(archive, "train.csv")

    def test_duplicate_and_overlap_rejected(self):
        train, valid = synthetic(0), synthetic(20)
        with self.assertRaisesRegex(ValueError, "overlap"):
            prepare_splits(train, synthetic(4), TARGET)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            prepare_splits(pd.concat([train, train.iloc[:1]]), valid, TARGET)

    def test_future_rows_rejected(self):
        train, valid = synthetic(0), synthetic(20)
        valid.loc[0, DATE] = "2020-01-01"
        with self.assertRaisesRegex(ValueError, "pre-2020"):
            prepare_splits(train, valid, TARGET)

    def test_feature_whitelist_and_missing_target(self):
        train, valid = synthetic(0), synthetic(20)
        train.loc[0, TARGET] = -1
        train["electricity_mwh"] = train[TARGET]
        train, _, audit = prepare_splits(train, valid, TARGET)
        self.assertEqual(audit["train"]["invalid_targets_removed"], 1)
        self.assertEqual(list(features(train)), FEATURES)
        self.assertNotIn(TARGET, features(train))

    def test_macro_mae_equal_property_weight(self):
        result = score([10, 10, 20], [8, 8, 10], ["A", "A", "B"])
        self.assertAlmostEqual(result["macro_mae_mwh"], 6)
        self.assertAlmostEqual(result["mae_mwh"], 14 / 3)

    def test_full_registry_and_report(self):
        # Runs all six methods on small artificial data. Reports remain temporary.
        try:
            models = model_registry(jobs=1)
        except ImportError as exc:
            self.skipTest(f"Optional full model dependency missing: {exc}")
        scores, audit = evaluate(synthetic(0), synthetic(20), TARGET, models)
        self.assertEqual(set(scores.model), set(models))
        self.assertEqual(len(scores), 6)
        self.assertTrue(np.isfinite(scores.r2).all())
        with tempfile.TemporaryDirectory() as td:
            directory = Path(td) / "out"
            write_report(scores, {"target": TARGET, "best_validation_model": scores.iloc[0]["model"],
                                  "synthetic": True, "marker": float("nan")}, directory)
            self.assertTrue((directory / "model_comparison.png").is_file())
            self.assertEqual(json.loads((directory / "run_metadata.json").read_text())["marker"], "nan")
            self.assertEqual(len(pd.read_csv(directory / "validation_metrics.csv")), 6)

    def test_minimal_pipeline(self):
        results, audit = evaluate(synthetic(0), synthetic(20), TARGET,
                                  {"MedianBaseline": DummyRegressor(strategy="median"),
                                   "LinearRegression": LinearRegression()})
        self.assertEqual(len(results), 2)
        self.assertEqual(audit["validation"]["properties"], 8)


if __name__ == "__main__":
    unittest.main()
