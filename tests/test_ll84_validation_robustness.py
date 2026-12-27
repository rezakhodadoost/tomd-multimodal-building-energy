import unittest
import numpy as np
import pandas as pd
from scripts.ll84_validation_robustness import property_losses, paired_interval


class RobustnessTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(dict(property_id=["a","a","b","c"],
                                      block=["x","x","x","y"],
                                      area_m2=[100,100,200,50],
                                      target_mwh=[2,2,2,2]))

    def test_equal_property_intensity(self):
        loss = property_losses(self.frame, [1,1,1,1], "block")
        self.assertAlmostEqual(loss.error_mwh.mean(), 1)
        self.assertAlmostEqual(loss.error_kwh_m2.mean(), (10+5+20)/3)

    def test_paired_constant_difference(self):
        a = property_losses(self.frame, [0,0,0,0], "block")
        b = property_losses(self.frame, [1,1,1,1], "block")
        np.testing.assert_allclose(paired_interval(a,b,"block",draws=100), [1,1,1,2])
        np.testing.assert_allclose(paired_interval(b,a,"block",draws=100), [-1,-1,-1,2])
        with self.assertRaises(ValueError):
            paired_interval(a.iloc[:-1],b,"block")

    def test_reject_invalid_geometry_or_area(self):
        bad = self.frame.copy()
        bad.loc[0,"block"] = "z"
        with self.assertRaises(ValueError):
            property_losses(bad, [1,1,1,1], "block")
        bad = self.frame.copy()
        bad.loc[0,"area_m2"] = 0
        with self.assertRaises(ValueError):
            property_losses(bad, [1,1,1,1], "block")


if __name__ == "__main__":
    unittest.main()
