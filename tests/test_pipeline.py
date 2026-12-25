import json,sqlite3,sys,unittest
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from analysis import load_sessions,metrics,priority
from build_database import clean,scenario_seconds,DB
class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=load_sessions()
    def test_database_integrity(self):
        with sqlite3.connect(DB) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            results=conn.execute((ROOT/"sql/06_data_checks.sql").read_text()).fetchone()
            self.assertTrue(all(x==0 for x in results))
    def test_scope_reconciliation(self):
        q=json.loads((ROOT/"reports/data_quality.json").read_text())
        self.assertEqual(q["source_records"],q["included_records"]+q["exact_attribute_repeat"]+q["invalid_core_field"]+q["over_48h_operational_scope"])
        self.assertEqual(q["included_records"],len(self.d))
        self.assertTrue(self.d.session_id.is_unique)
    def test_metric_reconciliation(self):
        m=metrics(self.d);self.assertAlmostEqual(m["connected_hours"],m["charging_hours"]+m["noncharging_hours"],places=8)
        self.assertAlmostEqual(m["scenario_hours"],priority(self.d).scenario_hours.sum(),places=8)
        q=pd.read_csv(ROOT/"reports/01_network_kpis.csv").iloc[0]
        self.assertAlmostEqual(m["noncharging_hours"],q.noncharging_hours,places=2)
    def test_scenario_boundaries(self):
        x=pd.DataFrame({"noncharging_seconds":[0,1800,3600,20000,10000],"positive_charge":[1,1,1,1,0]})
        np.testing.assert_allclose(scenario_seconds(x,30,.5),[0,0,900,7200,0])
        self.assertEqual(scenario_seconds(self.d,30,0).sum(),0)
        self.assertLessEqual(scenario_seconds(self.d,60,.5).sum(),scenario_seconds(self.d,30,.5).sum())
        with self.assertRaises(ValueError):scenario_seconds(x,30,1.1)
    def test_filtered_scope(self):
        d=self.d[self.d.arrival_year==2023]
        self.assertEqual(len(d),34492)
        self.assertEqual(metrics(d)["sessions"],len(d))
        self.assertEqual(metrics(d.iloc[0:0])["scenario_hours"],0)
    def test_duplicate_policy(self):
        columns=["Station_Name","Address","City","Port_Type","Start_Date___Time","End_Date___Time","Total_Duration__hh_mm_ss_","Charging_Time__hh_mm_ss_","Energy__kWh_","ObjectID","ObjectId2"]
        values=["ST1","Street","City","L2","1/1/2023 10:00","1/1/2023 12:00","2:00:00","1:00:00","5","0","1"]
        rows=[values,values[:-2]+["1","2"],values[:6]+["0:00:00","0:00:00","0","2","3"],values[:6]+["49:00:00","1:00:00","5","3","4"]]
        r=clean(pd.DataFrame(rows,columns=columns))
        self.assertEqual(r.reason.tolist(),["included","exact_attribute_repeat","invalid_core_field","over_48h_operational_scope"])
if __name__=="__main__":unittest.main()
