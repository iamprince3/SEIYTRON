import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from operations import Ledger, EvidenceError
from addons.analytics.analytics import (REFERENCE_FILE, load_reference, compare_snapshot,
                                        explain_fault, analyze_batch, read_ledger)

BASE=1_800_000_000_000
MODE="SYNTHETIC_FIXTURE"

def frame(hb=1,state=0,batch_id=0,recipe=0,run_id="fixture-A",**kw):
    s=dict(run_id=run_id,source=MODE,quality="GOOD",captured_ms=BASE+hb*500,
          state=state,batch_id=batch_id,recipe=recipe,heartbeat=hb,sim_sec=hb*5.,batch_sec=0.,
          filled_units=0,input_L=0.,filled_L=0.,reactor_L=0.,holding_L=0.,waste_L=0.,
          mass_error_L=0.,energy_kWh=0.,temp_C=22.,rpm=0.,fault_active=0,fault_latched=0,
          recipe_locked=bool(state),batch_complete=state==110,permit=state in range(10,101,10),ack=False)
    s.update(kw)
    return s

def sample(hb,state,**kw):
    return frame(hb,state,1,1,**kw)

def events():
    return [{"id":1,"run_id":"fixture-A","batch_id":1,"at_ms":BASE+1000,
             "kind":"BATCH_OBSERVED","detail":{"start_verified":True,"heartbeat":2}}]

class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=load_reference()
    def test_trace_actual_counts(self):
        self.assertEqual(self.ref["total_samples"],209)
        self.assertEqual({x:r["samples"] for x,r in self.ref["recipes"].items()},{1:37,2:69,3:103})
        self.assertEqual([self.ref["recipes"][i]["terminal"]["filled_units"] for i in (1,2,3)],[40,80,120])
        self.assertEqual(self.ref["source_sha256"],hashlib.sha256(REFERENCE_FILE.read_bytes()).hexdigest())
    def test_missing_historical_phases_not_imputed(self):
        self.assertEqual(self.ref["recipes"][1]["phase_missing"],["CHARGE_A"])
        self.assertEqual(self.ref["recipes"][2]["phase_missing"],[])
        self.assertEqual(self.ref["recipes"][3]["phase_missing"],["PRECHECK"])
    def test_singleton_has_no_trajectory(self):
        p=self.ref["recipes"][1]["phases"][10]
        self.assertIsNone(p["progress"])
        self.assertEqual(p["sample_count"],1)
    def _bad(self,transform):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv"; data=REFERENCE_FILE.read_text()
            p.write_text(transform(data),encoding="utf-8")
            with self.assertRaises(EvidenceError): load_reference(p)
    def test_bad_schema(self): self._bad(lambda x:x.replace("temp_C","temperature"))
    def test_bad_numeric(self): self._bad(lambda x:x.replace("42.048","NaN"))
    def test_missing_terminal(self): self._bad(lambda x:"\n".join(x.splitlines()[:-1]))
    def test_repeated_recipe(self):
        self._bad(lambda x:x+"\n200,1,110,0,0,22,40,20,0,0.3\n")

class CurrentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=load_reference()
    def compare(self,s,now=None):
        return compare_snapshot(self.ref,s,now_ms=s["captured_ms"] if now is None else now,expected_mode=MODE)
    def test_within_range(self):
        s=sample(2,40,temp_C=25.)
        r=self.compare(s)
        self.assertEqual(r["status"],"DESCRIPTIVE_COMPARISON")
        self.assertEqual(r["comparison"]["temp_C"]["descriptive_relation"],"WITHIN_OBSERVED_RANGE")
        self.assertEqual(r["reference_samples_in_phase"],6)
    def test_above_range_not_fault(self):
        r=self.compare(sample(2,40,temp_C=90.))
        self.assertEqual(r["comparison"]["temp_C"]["descriptive_relation"],"ABOVE_OBSERVED_RANGE")
        self.assertGreater(r["comparison"]["temp_C"]["outside_distance"],0)
        self.assertNotIn("alarm",r)
    def test_below_range(self):
        r=self.compare(sample(2,40,temp_C=0.))
        self.assertEqual(r["comparison"]["temp_C"]["descriptive_relation"],"BELOW_OBSERVED_RANGE")
        self.assertLess(r["comparison"]["temp_C"]["outside_distance"],0)
    def test_stale_age(self):
        s=sample(2,40)
        r=self.compare(s,s["captured_ms"]+3001)
        self.assertEqual(r["status"],"STALE_OR_INVALID");self.assertIsNone(r["comparison"])
    def test_stale_flag(self):
        r=self.compare(sample(2,40,quality="STALE"))
        self.assertEqual(r["status"],"STALE_OR_INVALID");self.assertIsNone(r["comparison"])
    def test_future_dated(self):
        s=sample(2,40);r=self.compare(s,s["captured_ms"]-1)
        self.assertEqual(r["status"],"FUTURE_DATED")
    def test_no_recipe(self):
        r=self.compare(frame())
        self.assertEqual(r["status"],"NO_RECIPE_REFERENCE")
    def test_missing_phase(self):
        r=self.compare(sample(2,20))
        self.assertEqual(r["status"],"NO_PHASE_REFERENCE")
    def test_bad_boolean(self):
        s=sample(2,40,filled_units=True)
        self.assertEqual(self.compare(s)["status"],"MALFORMED")
    def test_bad_missing_key(self):
        s=sample(2,40);s.pop("energy_kWh")
        self.assertEqual(self.compare(s)["status"],"MALFORMED")
    def test_bad_nan(self):
        s=sample(2,40,temp_C=float("nan"))
        self.assertEqual(self.compare(s)["status"],"MALFORMED")
    def test_wrong_source(self):
        s=sample(2,40,source="PLC_BRIDGE")
        self.assertEqual(self.compare(s)["status"],"MALFORMED")
    def test_observed_masks(self):
        s=sample(2,990,fault_active=4|1024,fault_latched=4|8,ack=True)
        r=explain_fault(s,now_ms=s["captured_ms"],expected_mode=MODE)
        self.assertEqual(r["status"],"OBSERVED_MASKS")
        self.assertEqual(r["unknown_active_mask"],1024)
        self.assertEqual(r["unknown_latched_mask"],0)
        self.assertTrue(r["acknowledged"])
        self.assertEqual([x["bit"] for x in r["active"]],[4])
        self.assertEqual([x["bit"] for x in r["latched"]],[4,8])
    def test_stale_fault_no_current_cause(self):
        s=sample(2,990,fault_active=4,fault_latched=4,quality="STALE")
        r=explain_fault(s,now_ms=s["captured_ms"],expected_mode=MODE)
        self.assertEqual(r["status"],"STALE_OR_INVALID")
        self.assertEqual(r["active"],[]);self.assertIsNone(r["permit"])
    def test_no_fault_bits_not_safety_claim(self):
        s=sample(2,40)
        r=explain_fault(s,now_ms=s["captured_ms"],expected_mode=MODE)
        self.assertEqual(r["status"],"NO_FAULT_BITS_OBSERVED")
        self.assertNotIn("safe",r)

class RecordedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=load_reference()
    def analyze(self,rows,ev=None):
        return analyze_batch(self.ref,rows,expected_mode=MODE,events=events() if ev is None else ev)
    def normal(self):
        return [sample(2,10),sample(3,30,input_L=20.,reactor_L=20.),
                sample(4,40,input_L=20.,reactor_L=20.,temp_C=24.),
                sample(5,40,input_L=20.,reactor_L=20.,temp_C=28.),
                sample(6,50,input_L=20.,reactor_L=20.,temp_C=30.),
                sample(7,90,input_L=20.,holding_L=20.),
                sample(8,110,input_L=20.,filled_units=40,filled_L=20.,energy_kWh=.4,batch_sec=100.)]
    def test_empty(self):
        self.assertEqual(self.analyze([])["status"],"NO_EVIDENCE")
    def test_complete_computations(self):
        r=self.analyze(self.normal())
        self.assertEqual(r["model_metrics"]["status"],"OBSERVED_COMPLETE_WITH_CONTIGUOUS_LEDGER_EVIDENCE")
        self.assertEqual(r["model_metrics"]["units_per_sim_hour"],1440.)
        self.assertEqual(r["model_metrics"]["model_kWh_per_unit"],.01)
        self.assertIsNone(r["model_metrics"]["oee"])
        self.assertEqual(r["coverage"]["largest_observed_same_phase_sim_sec"],5.)
        self.assertEqual(r["coverage"]["largest_observed_dwell_candidates"],["HEATING"])
        self.assertEqual(r["coverage"]["sample_intervals_at_most_3s_good_wall_fraction"],1.)
    def test_missing_phase_coverage(self):
        r=self.analyze(self.normal())
        self.assertIn("CHARGE_A",r["coverage"]["missing_active_phases"])
        self.assertEqual(r["phase_alignment"]["CHARGE_A"]["status"],"NO_OBSERVED_PHASE")
    def test_phase_alignment_descriptive(self):
        r=self.analyze(self.normal())["phase_alignment"]["HEATING"]
        self.assertEqual(r["status"],"DESCRIPTIVE_ALIGNED_SHAPE")
        self.assertEqual(r["relative_progress"],[0.,.25,.5,.75,1.])
        self.assertAlmostEqual(r["fields"]["temp_C"]["observed_interpolated"][2],26.)
        self.assertEqual(r["live_sample_count"],2)
        self.assertEqual(r["reference_sample_count"],6)
    def test_skipped_boundary_unknown(self):
        r=self.analyze([sample(2,20),sample(3,40),sample(4,40),sample(5,60)])
        self.assertEqual(r["phase_alignment"]["HEATING"]["status"],"PHASE_BOUNDARY_OR_EVIDENCE_UNKNOWN")
    def test_gap_no_metrics(self):
        rows=self.normal();rows[-1]["captured_ms"]+=4000
        r=self.analyze(rows)
        self.assertEqual(r["coverage"]["gapped_or_bad_intervals"],1)
        self.assertIsNone(r["model_metrics"]["units_per_sim_hour"])
        self.assertEqual(r["model_metrics"]["reported_filled_units"],40)
    def test_stale_no_metrics(self):
        rows=self.normal();rows[2]["quality"]="STALE"
        r=self.analyze(rows)
        self.assertEqual(r["coverage"]["bad_sample_count"],1)
        self.assertIsNone(r["model_metrics"]["model_kWh_per_unit"])
        self.assertNotEqual(r["phase_alignment"]["HEATING"]["status"],"DESCRIPTIVE_ALIGNED_SHAPE")
    def test_missing_verified_start(self):
        r=self.analyze(self.normal(),ev=[])
        self.assertFalse(r["model_metrics"]["start_verified_in_ledger"])
        self.assertIsNone(r["model_metrics"]["units_per_sim_hour"])
    def test_abort_no_metrics(self):
        rows=self.normal();rows[-1].update(state=900,batch_complete=False)
        r=self.analyze(rows)
        self.assertIsNone(r["model_metrics"]["units_per_sim_hour"])
    def test_zero_denominator(self):
        rows=self.normal();rows[-1].update(batch_sec=0.,filled_units=0)
        r=self.analyze(rows)
        self.assertIsNone(r["model_metrics"]["units_per_sim_hour"]);self.assertIsNone(r["model_metrics"]["model_kWh_per_unit"])
    def test_bad_quantities_no_derived_metrics(self):
        rows=self.normal();rows[-1].update(filled_units=39,filled_L=19.5)
        r=self.analyze(rows)
        self.assertFalse(r["model_metrics"]["terminal_demo_quantities_reconciled"])
        self.assertIsNone(r["model_metrics"]["model_kWh_per_unit"])
    def test_conflicting_terminal(self):
        rows=self.normal()+[sample(9,110,filled_units=39,input_L=20.,filled_L=19.5)]
        r=self.analyze(rows)
        self.assertTrue(r["model_metrics"]["terminal_conflict"])
        self.assertIsNone(r["model_metrics"]["reported_filled_units"])
    def test_mixed_identity(self):
        rows=self.normal();rows[-1]["run_id"]="fixture-B"
        with self.assertRaises(EvidenceError):self.analyze(rows)
    def test_out_of_order(self):
        rows=self.normal();rows[2],rows[3]=rows[3],rows[2]
        with self.assertRaises(EvidenceError):self.analyze(rows)
    def test_event_gap_blocks_metrics(self):
        ev=events()+[{"id":2,"run_id":"fixture-A","batch_id":1,"at_ms":BASE+2000,
                      "kind":"EVIDENCE_GAP","detail":{"heartbeat":4}}]
        r=self.analyze(self.normal(),ev=ev)
        self.assertIsNone(r["model_metrics"]["model_kWh_per_unit"])
        self.assertIn("flagged",r["events"][1]["description"])
    def test_event_mask_unknown(self):
        ev=events()+[{"id":2,"run_id":"fixture-A","batch_id":1,"at_ms":BASE+2000,
                      "kind":"ALARM_OBSERVATION","detail":{"active":4|1024,"latched":4,"ack":False}}]
        r=self.analyze(self.normal(),ev=ev)
        self.assertEqual(r["events"][1]["active_unknown_bits"],1024)
    def test_mixed_event_identity(self):
        ev=events();ev[0]["run_id"]="different"
        with self.assertRaises(EvidenceError):self.analyze(self.normal(),ev=ev)
    def test_sample_rejected_unknown_state(self):
        rows=self.normal();rows[2]["state"]=555
        with self.assertRaises(EvidenceError):self.analyze(rows)

class LedgerTests(unittest.TestCase):
    def test_readonly_and_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"fixture.sqlite"
            l=Ledger(db,mode=MODE)
            for r in (frame(),sample(2,10),sample(3,110,input_L=20,filled_units=40,filled_L=20,energy_kWh=.4,batch_sec=100.)):
                l.ingest(r,now_ms=r["captured_ms"])
            l.close()
            before=hashlib.sha256(db.read_bytes()).hexdigest()
            rows,ev=read_ledger(db,run_id="fixture-A",batch_id=1,expected_mode=MODE)
            self.assertEqual(len(rows),2)
            out=analyze_batch(load_reference(),rows,events=ev,expected_mode=MODE)
            self.assertEqual(out["model_metrics"]["units_per_sim_hour"],1440.)
            self.assertEqual(before,hashlib.sha256(db.read_bytes()).hexdigest())
            with self.assertRaises(EvidenceError):read_ledger(db,run_id="fixture-A",batch_id=1,expected_mode="PLC_BRIDGE")
            import sqlite3
            con=sqlite3.connect(db)
            con.execute("UPDATE samples SET fingerprint='fake' WHERE heartbeat=2")
            con.commit();con.close()
            with self.assertRaises(EvidenceError):read_ledger(db,run_id="fixture-A",batch_id=1,expected_mode=MODE)
    def test_missing_db_no_creation(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"does-not-exist.sqlite"
            with self.assertRaises(EvidenceError):read_ledger(db,run_id="fixture-A",batch_id=1,expected_mode=MODE)
            self.assertFalse(db.exists())
    def test_cli(self):
        entry=ROOT/"addons"/"analytics"/"analytics.py"
        cp=subprocess.run([sys.executable,str(entry),"reference-summary"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(cp.stdout)["total_samples"],209)

if __name__=="__main__":
    unittest.main()
