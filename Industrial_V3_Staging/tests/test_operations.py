import json, tempfile, unittest
from pathlib import Path
from operations import Ledger, EvidenceError, digest, normalize, TAG_MAP, report_html

BASE=1_800_000_000_000
def frame(hb=1,state=0,batch_id=0,recipe=0,run_id="fixture-A",**kw):
    s=dict(run_id=run_id,source="SYNTHETIC_FIXTURE",quality="GOOD",captured_ms=BASE+hb*500,
      state=state,batch_id=batch_id,recipe=recipe,heartbeat=hb,sim_sec=hb*5.,batch_sec=0.,
      filled_units=0,input_L=0.,filled_L=0.,reactor_L=0.,holding_L=0.,waste_L=0.,
      mass_error_L=0.,energy_kWh=0.,temp_C=22.,rpm=0.,fault_active=0,fault_latched=0,
      recipe_locked=bool(state),batch_complete=state==110,permit=state in range(10,101,10),ack=False)
    s.update(kw);return s
class TestLedger(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"fixture.sqlite"
        self.l=Ledger(self.path,mode="SYNTHETIC_FIXTURE")
    def tearDown(self): self.l.close(); self.temp.cleanup()
    def add(self,s): return self.l.ingest(s,now_ms=s["captured_ms"])
    def complete(self,recipe=1,**kw):
        v={1:20,2:40,3:60}[recipe]
        for s in [frame(),frame(2,10,1,recipe),frame(3,90,1,recipe,input_L=v,holding_L=v,batch_sec=5),
                  frame(4,110,1,recipe,input_L=v,filled_units=v*2,filled_L=v,energy_kWh=.3,batch_sec=10,**kw)]:self.add(s)
        return self.l.overview("fixture-A",1)
    def release(self): return self.l.release("fixture-A",1,reviewer="DEMO-QA",now_ms=BASE+3000)
    def ship(self,qty=10,shipment_id="order-1",dealer="DEMO-DEALER"):
        return self.l.dispatch("fixture-A",1,shipment_id=shipment_id,dealer=dealer,qty=qty,now_ms=BASE+3500)
    def test_normal_20(self):
        self.assertTrue(self.complete()["batch"]["eligible"])
        self.assertEqual(self.release(),"RELEASED")
        self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["available"],40)
    def test_normal_40(self):
        self.complete(2);self.release();self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["available"],80)
    def test_normal_60(self):
        self.complete(3);self.release();self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["available"],120)
    def test_no_automatic_release(self):
        r=self.complete();self.assertEqual(r["batch"]["disposition"],"HOLD")
        with self.assertRaises(EvidenceError): self.ship()
    def test_fault(self):
        for s in [frame(),frame(2,10,1,1),frame(3,990,1,1,fault_active=4,fault_latched=4)]:self.add(s)
        self.assertIn("agitator",self.l.diagnose("fixture-A",1)["reasons"][0])
        with self.assertRaises(EvidenceError): self.release()
    def test_abort(self):
        for s in [frame(),frame(2,20,1,1),frame(3,900,1,1)]:self.add(s)
        with self.assertRaises(EvidenceError): self.release()
    def test_missing_start(self):
        self.add(frame(2,90,1,1,input_L=20,holding_L=20))
        self.add(frame(3,110,1,1,input_L=20,filled_L=20,filled_units=40))
        with self.assertRaises(EvidenceError): self.release()
    def test_gapped_source(self):
        self.add(frame()); self.add(frame(2,10,1,1))
        self.add(frame(14,110,1,1,input_L=20,filled_L=20,filled_units=40))
        with self.assertRaises(EvidenceError): self.release()
    def test_stale_flag(self):
        self.add(frame());self.add(frame(2,10,1,1,quality="STALE"))
        self.add(frame(3,110,1,1,input_L=20,filled_L=20,filled_units=40))
        with self.assertRaises(EvidenceError): self.release()
    def test_explicit_transport_gap(self):
        self.add(frame()); self.add(frame(2,10,1,1))
        self.assertTrue(self.l.note_input_gap(now_ms=BASE+1200))
        self.assertFalse(self.l.note_input_gap(now_ms=BASE+1300))
        self.add(frame(3,110,1,1,input_L=20,filled_L=20,filled_units=40))
        with self.assertRaises(EvidenceError):self.release()
        events=self.l.overview("fixture-A",1)["events"]
        self.assertEqual(sum(x["kind"]=="INPUT_GAP" for x in events),1)
    def test_expired_good(self):
        s=frame()
        with self.assertRaises(EvidenceError): self.l.ingest(s,now_ms=s["captured_ms"]+3001)
    def test_future(self):
        s=frame()
        with self.assertRaises(EvidenceError): self.l.ingest(s,now_ms=s["captured_ms"]-501)
    def test_count_mismatch(self):
        self.add(frame());self.add(frame(2,10,1,1));self.add(frame(3,110,1,1,input_L=20,filled_L=20,filled_units=39))
        with self.assertRaises(EvidenceError):self.release()
    def test_mass_error(self):
        self.complete(mass_error_L=.06)
        with self.assertRaises(EvidenceError):self.release()
    def test_terminal_unlocked(self):
        self.complete(recipe_locked=False)
        with self.assertRaises(EvidenceError):self.release()
    def test_unobserved_terminal_reset(self):
        self.add(frame());self.add(frame(2,10,1,1));self.add(frame(3,0,1,0))
        r=self.l.overview("fixture-A",1)
        self.assertIn("Missing terminal",r["batch"]["hold_reason"])
        with self.assertRaises(EvidenceError):self.release()
    def test_duplicate_snapshot(self):
        s=frame();self.assertEqual(self.add(s),"RECORDED");self.assertEqual(self.add(s),"DUPLICATE")
        self.assertEqual(self.l.db.execute("SELECT COUNT(*) FROM samples").fetchone()[0],1)
    def test_conflicting_duplicate(self):
        self.add(frame())
        with self.assertRaises(EvidenceError): self.add(frame(temp_C=25.))
    def test_out_of_order(self):
        self.add(frame(2))
        with self.assertRaises(EvidenceError):self.add(frame(1))
    def test_runtime_counter_reset(self):
        self.add(frame(2,10,1,1))
        with self.assertRaises(EvidenceError):self.add(frame(3,0,0,0))
    def test_new_runtime_identity(self):
        self.complete();self.release()
        self.add(frame(run_id="fixture-B"))
        self.add(frame(2,10,1,1,run_id="fixture-B"))
        self.add(frame(3,110,1,1,run_id="fixture-B",input_L=20,filled_L=20,filled_units=40))
        self.l.release("fixture-B",1,reviewer="DEMO-QA",now_ms=BASE+3000)
        self.assertEqual(self.l.db.execute("SELECT COUNT(*) FROM units").fetchone()[0],80)
    def test_duplicate_release(self):
        self.complete();self.release();self.assertEqual(self.release(),"DUPLICATE")
        self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["available"],40)
    def test_split_dispatch_and_trace(self):
        self.complete();self.release();self.ship();self.ship(30,"order-2","DEMO-OTHER")
        r=self.l.overview("fixture-A",1);self.assertEqual(r["metrics"]["available"],0)
        self.assertEqual(r["metrics"]["dispatched"],40)
        a=self.l.trace_serial(r["labels"][0]["serial"]);self.assertEqual(a["dealer"],"DEMO-DEALER")
    def test_overship_atomicity(self):
        self.complete();self.release();self.ship()
        with self.assertRaises(EvidenceError):self.ship(31,"order-2")
        self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["available"],30)
    def test_duplicate_shipment(self):
        self.complete();self.release();self.ship();self.assertEqual(self.ship(),"DUPLICATE")
        with self.assertRaises(EvidenceError):self.ship(11)
        self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["dispatched"],10)
    def test_no_real_dealer(self):
        self.complete();self.release()
        with self.assertRaises(EvidenceError):self.ship(dealer="Actual-company")
    def test_persistence(self):
        self.complete();self.release();self.ship();self.l.close()
        self.l=Ledger(self.path,mode="SYNTHETIC_FIXTURE")
        self.assertEqual(self.l.overview("fixture-A",1)["metrics"]["available"],30)
    def test_mode_separation(self):
        with self.assertRaises(EvidenceError): Ledger(self.path,mode="PLC_BRIDGE")
        s=frame(source="PLC_BRIDGE")
        with self.assertRaises(EvidenceError): self.add(s)
    def test_malformed_value(self):
        with self.assertRaises(EvidenceError):self.add(frame(temp_C=float("nan")))
        with self.assertRaises(EvidenceError):self.add(frame(filled_units=True))
    def test_tag_mapping(self):
        s=frame();raw={v:s[k] for k,v in TAG_MAP.items()}
        self.assertEqual(normalize(raw,run_id=s["run_id"],captured_ms=s["captured_ms"],source=s["source"],quality=s["quality"]),s)
        raw.pop(TAG_MAP["recipe"])
        with self.assertRaises(EvidenceError):normalize(raw,run_id="fixture-A",captured_ms=BASE,source="SYNTHETIC_FIXTURE",quality="GOOD")
    def test_report_integrity(self):
        self.complete();r=self.l.overview("fixture-A",1);d=r.pop("report_sha256")
        self.assertEqual(d,digest(r));r["report_sha256"]=d
        self.assertIn("SYNTHETIC_FIXTURE",report_html(r))
        self.assertIn(d,report_html(r))
    def test_terminal_immutable(self):
        self.complete();self.add(frame(5,110,1,1,input_L=19,filled_L=19,filled_units=38))
        self.assertEqual(self.l.overview("fixture-A",1)["batch"]["terminal"]["filled_units"],40)
        with self.assertRaises(EvidenceError):self.release()
    def test_contradiction_after_release(self):
        self.complete();self.release()
        self.add(frame(5,110,1,1,input_L=19,filled_L=19,filled_units=38))
        self.assertEqual(self.l.overview("fixture-A",1)["batch"]["disposition"],"REVIEW_REQUIRED")
        with self.assertRaises(EvidenceError):self.ship()
    def test_diagnostic_freshness(self):
        s=frame(2,990,1,1,fault_active=4,fault_latched=4)
        self.add(frame());self.add(s)
        self.assertEqual(self.l.diagnose("fixture-A",1,now_ms=s["captured_ms"]+3001)["status"],"STALE_OR_INVALID")
        self.assertEqual(self.l.diagnose("fixture-A",1,now_ms=s["captured_ms"])["status"],"OBSERVED_RULE")
    def test_no_real_reviewer(self):
        self.complete()
        with self.assertRaises(EvidenceError):self.l.release("fixture-A",1,reviewer="Real-QA")

class TestHistorical(unittest.TestCase):
    def test_real_reference(self):
        from baseline import analyze
        r=analyze(Path(__file__).resolve().parents[1]/"reference"/"Native_Operational_Trace.csv")
        self.assertEqual(r["rows"],209)
        self.assertEqual([x["last_observed_total_units"] for x in r["runs"]],[40,80,120])
        self.assertEqual([x["last_model_mass_error_L"] for x in r["runs"]],[0.,0.,0.])
        self.assertEqual(r["source"],"HISTORICAL_NATIVE_IDE_TRACE")
    def test_bad_schema(self):
        from baseline import analyze
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv";p.write_text("bad,header\n1,2\n")
            with self.assertRaises(EvidenceError):analyze(p)

if __name__=="__main__":unittest.main()
