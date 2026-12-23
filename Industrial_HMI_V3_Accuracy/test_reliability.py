import copy, json, sqlite3, tempfile, unittest, hashlib
from pathlib import Path
from contextlib import closing
from operations import Ledger, digest
from runtime_health import classify, historian_ready
from historian_analysis import analyze,render
T=1_800_000_000_000
def frame(h=1,state=0,bid=0,recipe=0,**kw):
 f=dict(run_id="test-runtime",source="PLC_BRIDGE",quality="GOOD",captured_ms=T+h*600,
          state=state,batch_id=bid,recipe=recipe,heartbeat=h,sim_sec=h*.6,batch_sec=0.,
          filled_units=0,input_L=0.,filled_L=0.,reactor_L=0.,holding_L=0.,waste_L=0.,
          mass_error_L=0.,energy_kWh=0.,temp_C=22.,rpm=0.,fault_active=0,fault_latched=0,
          recipe_locked=bool(state),batch_complete=state==110,permit=state in range(10,101,10),ack=False)
 f.update(kw);return f
def state():
 c=frame();s=dict(session=c["run_id"],source="CODESYS IDE built-in simulator",running="run",ts=c["captured_ms"]/1000,values={web:c[core] for web,core in {"heartbeat":"heartbeat","state":"state","batch_id":"batch_id","active_recipe":"recipe","bottles":"filled_units","temperature":"temp_C","reactor":"reactor_L","holding":"holding_L","input":"input_L","product":"filled_L","mass_error":"mass_error_L","recipe_locked":"recipe_locked","fault_active":"fault_active","fault_latched":"fault_latched"}.items()},native_read_ms=100,native_latch_sequence=2)
 return s,c
class RuntimeTests(unittest.TestCase):
 def setUp(self):self.s,self.c=state();self.now=self.s["ts"]+.1
 def get(self,session="test-runtime",marker=None):return classify(self.s,self.c,session,self.now,marker)
 def test_fresh(self):self.assertTrue(self.get()["connected"])
 def test_no_snapshot(self):self.assertEqual(classify(None,None,"test-runtime",self.now)["code"],"NO_SNAPSHOT")
 def test_expired(self):self.now+=3;self.assertEqual(self.get()["code"],"STALE")
 def test_future(self):self.now=self.s["ts"]-.01;self.assertEqual(self.get()["code"],"CLOCK_MISMATCH")
 def test_wrong_session(self):self.assertEqual(self.get("wrong")["code"],"SESSION_CHANGED")
 def test_missing_session(self):self.assertFalse(self.get(None)["connected"])
 def test_exit_current_session(self):self.assertEqual(self.get(marker={"session":"test-runtime","reason":"NORMAL_END"})["code"],"BRIDGE_ENDED")
 def test_other_exit_marker(self):self.assertTrue(self.get(marker={"session":"old"})["connected"])
 def test_bad_source(self):self.s["source"]="SYNTHETIC";self.assertEqual(self.get()["code"],"NOT_RUNNING")
 def test_not_run(self):self.s["running"]="stop";self.assertFalse(self.get()["connected"])
 def test_no_coherent(self):self.c=None;self.assertEqual(self.get()["code"],"INCOHERENT")
 def test_wrong_heartbeat(self):self.s["values"]["heartbeat"]=2;self.assertFalse(self.get()["connected"])
 def test_wrong_timestamp(self):self.c["captured_ms"]+=10;self.assertFalse(self.get()["connected"])
 def test_inconsistent_native_process_value(self):self.s["values"]["reactor"]=500.;self.assertFalse(self.get()["connected"])
 def test_missing_shared_value(self):del self.s["values"]["temperature"];self.assertFalse(self.get()["connected"])
 def test_quality(self):self.c["quality"]="STALE";self.assertFalse(self.get()["connected"])
 def test_bad_read_time(self):self.s["native_read_ms"]=801;self.assertFalse(self.get()["connected"])
 def test_odd_packet(self):self.s["native_latch_sequence"]=3;self.assertFalse(self.get()["connected"])
 def test_nan_clock(self):self.s["ts"]=float("nan");self.assertEqual(self.get()["code"],"INVALID_TIMESTAMP")
 def test_boolean_heartbeat(self):self.s["values"]["heartbeat"]=True;self.assertFalse(self.get()["connected"])
class HistorianTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/"mock.sqlite"
  l=Ledger(self.p,mode="PLC_BRIDGE")
  for f in (frame(),frame(2,10,1,1),frame(3,90,1,1,input_L=20,holding_L=20),frame(10,110,1,1,input_L=20,filled_L=20,filled_units=40)):
   l.ingest(f,now_ms=f["captured_ms"])
  l.close()
 def tearDown(self):self.tmp.cleanup()
 def test_real_gap_in_mock_evidence(self):
  a=analyze(self.p);self.assertEqual(a["samples"],4);self.assertEqual(a["gap_count"],1);self.assertEqual(a["max_observed_gap_ms"],4200);self.assertEqual(a["status"],"HASH_MATCH_WITH_GAPS")
 def test_no_credit_for_gap(self):self.assertFalse(analyze(self.p)["batches"][0]["eligible"])
 def test_all_fingerprints(self):self.assertEqual(analyze(self.p)["fingerprints_verified"],4)
 def test_integrity_mismatch(self):
  with closing(sqlite3.connect(self.p)) as db, db:db.execute("UPDATE samples SET payload='{}' WHERE heartbeat=2")
  self.assertEqual(analyze(self.p)["status"],"INTEGRITY_FAILURE")
 def test_readonly(self):
  before=hashlib.sha256(self.p.read_bytes()).hexdigest();analyze(self.p);self.assertEqual(before,hashlib.sha256(self.p.read_bytes()).hexdigest())
 def test_limit(self):self.assertEqual(analyze(self.p,limit=2)["status"],"PARTIAL_WINDOW")
 def test_wrong_run(self):self.assertEqual(analyze(self.p,run_id="absent")["status"],"NO_EVIDENCE")
 def test_no_fake_source(self):
  with closing(sqlite3.connect(self.p)) as db, db:db.execute("UPDATE metadata SET value='SYNTHETIC_FIXTURE' WHERE key='mode'")
  with self.assertRaises(ValueError):analyze(self.p)
 def test_safe_html(self):
  a=analyze(self.p);a["batches"][0]["reason"]="<script>alert(1)</script>";h=render(a);self.assertNotIn("<script>",h);self.assertIn("&lt;script&gt;",h)
 def test_chart_actual_points_and_terminal(self):
  a=analyze(self.p);self.assertEqual(a["chart_batch"],1);self.assertEqual(a["chart_data"][-1]["filled_units"],40);self.assertEqual(render(a).count('role="img"'),4)
 def test_run_id_query_is_bounded(self):
  with self.assertRaises(ValueError):analyze(self.p,run_id="../bad")
 def test_interactive_links(self):
  a=analyze(self.p);self.assertIn('/evidence?run=test-runtime',render(a,interactive=True));self.assertNotIn('/evidence?run=',render(a))
 def test_held_batch_not_in_benchmark(self):
  self.assertEqual(analyze(self.p)["benchmarks"],[])
 def test_hash_verified_eligible_benchmark(self):
  l=Ledger(self.p,mode="PLC_BRIDGE")
  for q in (frame(11,0,1,1),frame(12,10,2,1),frame(13,90,2,1,input_L=20,holding_L=20),frame(14,110,2,1,input_L=20,filled_L=20,filled_units=40,energy_kWh=.4,batch_sec=150)):
   l.ingest(q,now_ms=q["captured_ms"])
  l.close()
  a=analyze(self.p);self.assertEqual(a["benchmarks"][0]["eligible_cases"],1);self.assertEqual(a["benchmarks"][0]["median_model_energy_Wh_per_unit"],10.0)
 def test_corrupt_terminal_not_in_benchmark(self):
  l=Ledger(self.p,mode="PLC_BRIDGE")
  for q in (frame(11,0,1,1),frame(12,10,2,1),frame(13,90,2,1,input_L=20,holding_L=20),frame(14,110,2,1,input_L=20,filled_L=20,filled_units=40,energy_kWh=.4,batch_sec=150)):
   l.ingest(q,now_ms=q["captured_ms"])
  l.close()
  with closing(sqlite3.connect(self.p)) as db,db:db.execute("UPDATE batches SET terminal_payload='{}' WHERE batch_id=2")
  a=analyze(self.p);self.assertEqual(a["benchmarks"],[]);self.assertEqual(a["benchmark_excluded"],1)
 def test_invalid_limit(self):
  with self.assertRaises(ValueError):analyze(self.p,limit=0)

class HistorianStartGateTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/"mock.sqlite"
  l=Ledger(self.p,mode="PLC_BRIDGE");self.s=frame();l.ingest(self.s,now_ms=self.s["captured_ms"]);l.close()
 def tearDown(self):self.tmp.cleanup()
 def ready(self,run="test-runtime",hb=1,ms=None):return historian_ready(self.p,run,hb,self.s["captured_ms"]+100 if ms is None else ms)
 def test_idle_current_run(self):self.assertTrue(self.ready())
 def test_wrong_run(self):self.assertFalse(self.ready(run="wrong"))
 def test_stale(self):self.assertFalse(self.ready(ms=self.s["captured_ms"]+3001))
 def test_future_heartbeat(self):self.assertFalse(self.ready(hb=0))
 def test_non_idle(self):
  l=Ledger(self.p,mode="PLC_BRIDGE");q=frame(2,10,1,1);l.ingest(q,now_ms=q["captured_ms"]);l.close();self.assertFalse(self.ready(hb=2,ms=q["captured_ms"]+100))
 def test_missing_db(self):self.assertFalse(historian_ready(self.p.parent/"missing.sqlite","test-runtime",1,self.s["captured_ms"]))
if __name__=="__main__":unittest.main(verbosity=2)



