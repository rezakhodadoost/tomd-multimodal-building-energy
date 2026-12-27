import unittest
from pathlib import Path

import pandas as pd

from scripts.plot_ll84_metric_ranks import GROUPS, METRICS, rank_validation

SOURCE = Path(__file__).resolve().parents[1] / "reports/ll84_pilot/v1/validation_metrics.csv"


class ValidationRankTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.read_csv(SOURCE)

    def test_archived_winners(self):
        ranked = rank_validation(self.data)
        self.assertEqual(len(ranked), 28)
        expected = [
            ("Random forest", "Random forest", "Random forest", "Random forest", "Linear regression"),
            ("XGBoost", "XGBoost", "Seasonal intensity", "Seasonal intensity", "Linear regression"),
            ("LightGBM", "LightGBM", "XGBoost", "XGBoost", "XGBoost"),
            ("LightGBM", "LightGBM", "Linear regression", "Linear regression", "Linear regression"),
        ]
        for (target, scenario, _), names in zip(GROUPS, expected):
            group = ranked[(ranked.target == target) & (ranked.scenario == scenario)]
            for (field, _, _), name in zip(METRICS, names):
                self.assertEqual(group.loc[group[field + "_rank"] == 1, "model"].tolist(), [name])
                self.assertEqual(sorted(group[field + "_rank"]), list(range(1, 8)))

    def test_exact_ties_share_rank(self):
        self.data.loc[:1, "mae_mwh"] = 0
        ranked = rank_validation(self.data)
        group = ranked[(ranked.target == "gas") & (ranked.scenario == "property_holdout")]
        self.assertEqual(sorted(group.mae_mwh_rank), [1, 1, 3, 4, 5, 6, 7])

    def test_invalid_input_rejected(self):
        with self.assertRaises(ValueError):
            rank_validation(self.data.iloc[:-1])
        with self.assertRaises(ValueError):
            rank_validation(pd.concat([self.data, self.data.iloc[:1]]))
        bad = self.data.copy()
        bad.loc[0, "r2"] = float("nan")
        with self.assertRaises(ValueError):
            rank_validation(bad)


if __name__ == "__main__":
    unittest.main()
