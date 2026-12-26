import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from src.data.ll84 import remove_conflicts,load_snapshot,target_frame,split_properties,KBTU_TO_MWH,FEATURES,TARGETS
from src.evaluation.ll84_metrics import metrics,bootstrap_macro,predict_nonnegative
from scripts.ll84_weather_context import aggregate_daily

ROOT=Path(__file__).resolve().parents[1]
class LL84PilotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.joined,cls.annual,cls.audit=load_snapshot(ROOT/"data/nyc_ll84_2023/NYC_LL84_2023_pilot.zip")
    def test_duplicates(self):
        f=pd.DataFrame({"id":["a","a","b","b","c"],"value":[1,1,2,3,4]})
        d,q=remove_conflicts(f,["id"])
        self.assertEqual(list(d.id),["a","c"]);self.assertEqual(q["exact_duplicate_rows_removed"],1);self.assertEqual(q["conflicting_keys_removed"],1)
    def test_real_population_audit(self):
        self.assertEqual(self.audit["monthly_input_rows"],404208)
        self.assertEqual(self.audit["eligible_properties"],14291)
        self.assertEqual(self.audit["joined_property_months"],170321)
        self.assertFalse(self.joined.duplicated(["property_id","month_number"]).any())
        self.assertFalse(self.annual.bin.duplicated().any());self.assertFalse(self.annual.bbl.duplicated().any())
    def test_eligible_measured_proxy_targets(self):
        for target,nrow,nprop in [("gas",84385,7045),("grid_electricity",99319,8283)]:
            f,a=target_frame(self.joined,target)
            self.assertEqual((len(f),f.property_id.nunique()),(nrow,nprop))
            self.assertTrue(f.target_mwh.ge(0).all());self.assertGreater(a["included_zero_rows"],0)
            col,flag=TARGETS[target]
            self.assertTrue(f[flag].eq("No").all())
            np.testing.assert_allclose(f.target_mwh,pd.to_numeric(f[col])*KBTU_TO_MWH)
            self.assertNotIn(col,FEATURES);self.assertNotIn("property_id",FEATURES)
    def test_split_is_deterministic_and_disjoint(self):
        for scenario in ("property_holdout","spatial_block_holdout"):
            m,g=split_properties(self.annual,scenario);self.assertEqual(m,split_properties(self.annual,scenario)[0])
            self.assertEqual(sum(map(len,m.values())),len(self.annual))
            for a,b in (("train","validation"),("train","test"),("validation","test")):
                self.assertFalse(m[a]&m[b])
                self.assertFalse(set(self.annual.loc[self.annual.property_id.isin(m[a]),g]) & set(self.annual.loc[self.annual.property_id.isin(m[b]),g]))
    def test_equal_property_metric_and_interval(self):
        f=pd.DataFrame({"property_id":["a","a","b"],"block":["1","1","2"],"target_mwh":[10,20,40]})
        p=np.array([9,18,30])
        self.assertAlmostEqual(metrics(f,p)["macro_mae_mwh"],5.75)
        lo,hi=bootstrap_macro(f,p,"block",n_boot=1000)
        self.assertLessEqual(lo,5.75);self.assertGreaterEqual(hi,5.75)
        self.assertEqual(predict_nonnegative([-1,1]).tolist(),[0,1])
        with self.assertRaises(ValueError):predict_nonnegative([np.inf])
    def test_weather_complete_and_valid(self):
        w=aggregate_daily(ROOT/"data/nyc_ll84_2023/weather/central_park_2023_daily.csv")
        self.assertEqual(len(w),12);self.assertEqual(w.days.sum(),365)
        self.assertTrue(w.hdd_c_days.ge(0).all());self.assertTrue(w.cdd_c_days.ge(0).all())
        self.assertGreater(w.loc[w.month==1,"hdd_c_days"].iloc[0],w.loc[w.month==7,"hdd_c_days"].iloc[0])
