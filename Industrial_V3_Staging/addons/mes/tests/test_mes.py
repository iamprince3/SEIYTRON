import tempfile, unittest
from pathlib import Path
from operations import Ledger, EvidenceError, digest
from addons.mes import MES

BASE=1_800_000_000_000
RUN="fixture-demo"
def frame(hb=1,state=0,batch_id=0,recipe=0,**kw):
    v=dict(run_id=RUN,source="SYNTHETIC_FIXTURE",quality="GOOD",captured_ms=BASE+hb*500,
           state=state,batch_id=batch_id,recipe=recipe,heartbeat=hb,sim_sec=hb*5.,
           batch_sec=0.,filled_units=0,input_L=0.,filled_L=0.,reactor_L=0.,holding_L=0.,
           waste_L=0.,mass_error_L=0.,energy_kWh=0.,temp_C=22.,rpm=0.,
           fault_active=0,fault_latched=0,recipe_locked=bool(state),batch_complete=state==110,
           permit=state in range(10,101,10),ack=False)
    v.update(kw)
    return v

class TestMES(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.path=Path(self.t.name)/"fixture.sqlite"
        self.l=Ledger(self.path,mode="SYNTHETIC_FIXTURE");self.m=MES(self.l)
        for id,role in [("DEMO-OP","OPERATOR"),("DEMO-SUP","SUPERVISOR"),
                        ("DEMO-QA","QA_REVIEWER"),("DEMO-MECH","MAINTENANCE")]:
            self.m.create_worker(id,role,at_ms=BASE-1000)
        self.m.create_shift("DEMO-S1",BASE,BASE+10000,at_ms=BASE-1000)
        for id in ("DEMO-OP","DEMO-SUP","DEMO-QA","DEMO-MECH"):
            self.m.assign_shift("DEMO-S1",id,at_ms=BASE-1000)
    def tearDown(self):
        self.l.close();self.t.cleanup()
    def add(self,s):return self.l.ingest(s,now_ms=s["captured_ms"])
    def plan(self,order_id="DEMO-WO1",recipe=1,start=BASE,end=BASE+5000):
        self.m.create_order(order_id,recipe,creator="DEMO-SUP",at_ms=BASE-2000)
        self.m.schedule_order(order_id,shift_id="DEMO-S1",operator="DEMO-OP",supervisor="DEMO-SUP",
                              start_ms=start,end_ms=end,at_ms=BASE-1000)
    def link(self,order_id="DEMO-WO1",ms=BASE+1100):
        return self.m.link_order(order_id,RUN,1,supervisor="DEMO-SUP",at_ms=ms)
    def start(self,recipe=1):
        self.add(frame());self.add(frame(2,10,1,recipe))
    def normal(self,recipe=1):
        self.start(recipe);v=recipe*20
        self.add(frame(3,90,1,recipe,input_L=v,holding_L=v,batch_sec=5))
        self.add(frame(4,110,1,recipe,input_L=v,filled_units=v*2,filled_L=v,energy_kWh=.3,batch_sec=10))
    def fault(self):
        self.start()
        self.add(frame(3,990,1,1,fault_active=4,fault_latched=4))
    def open(self):
        self.fault()
        return self.m.open_ticket("DEMO-T1",RUN,3,opened_by="DEMO-OP",at_ms=BASE+1600)
    def action(self):
        self.open();self.m.assign_ticket("DEMO-T1",technician="DEMO-MECH",at_ms=BASE+1700)
        self.m.log_action("DEMO-T1","DEMO-A1",technician="DEMO-MECH",kind="INSPECTION_LOGGED",at_ms=BASE+1800)
    def clear(self):
        self.add(frame(4,0,1,0));return self.m.complete_review("DEMO-T1",technician="DEMO-MECH",clear_heartbeat=4,at_ms=BASE+2100)
    def test_workers_synthetic(self):
        with self.assertRaises(EvidenceError):self.m.create_worker("Human Name","OPERATOR")
        with self.assertRaises(EvidenceError):self.m.create_worker("DEMO-A","UNKNOWN")
        self.assertEqual(self.m.create_worker("DEMO-OP","OPERATOR"),"DUPLICATE")
        with self.assertRaises(EvidenceError):self.m.create_worker("DEMO-OP","SUPERVISOR")
    def test_roster_counts_plan_not_attendance(self):
        r=self.m.roster("DEMO-S1")
        self.assertEqual(r["planned_headcount"],4)
        self.assertIsNone(r["actual_attendance"])
        self.assertEqual(r["source_mode"],"SYNTHETIC_FIXTURE")
    def test_shift_overlap(self):
        self.m.create_shift("DEMO-S2",BASE+9999,BASE+20000)
        with self.assertRaises(EvidenceError):self.m.assign_shift("DEMO-S2","DEMO-OP")
        self.m.create_shift("DEMO-S3",BASE+10000,BASE+20000)
        self.assertEqual(self.m.assign_shift("DEMO-S3","DEMO-OP"),"ASSIGNED")
    def test_invalid_shift_interval(self):
        with self.assertRaises(EvidenceError):self.m.create_shift("DEMO-X",BASE,BASE)
        with self.assertRaises(EvidenceError):self.m.create_shift("DEMO-X",None,BASE)
    def test_shift_duplicates(self):
        self.assertEqual(self.m.create_shift("DEMO-S1",BASE,BASE+10000),"DUPLICATE")
        self.assertEqual(self.m.assign_shift("DEMO-S1","DEMO-OP"),"DUPLICATE")
        with self.assertRaises(EvidenceError):self.m.create_shift("DEMO-S1",BASE+1,BASE+10000)
    def test_order_not_production(self):
        self.plan()
        r=self.m.order("DEMO-WO1")
        self.assertEqual(r["status"],"SCHEDULED")
        self.assertEqual(r["order"]["expected_units"],40)
        self.assertIsNone(r["observed_final_units"])
        self.assertIsNone(r["released_units"])
    def test_role_gate_and_recipe_validation(self):
        with self.assertRaises(EvidenceError):self.m.create_order("DEMO-O",1,creator="DEMO-OP")
        with self.assertRaises(EvidenceError):self.m.create_order("DEMO-O",True,creator="DEMO-SUP")
        with self.assertRaises(EvidenceError):self.m.create_order("DEMO-O",200,creator="DEMO-SUP")
    def test_schedule_overlap_single_line(self):
        self.plan()
        with self.assertRaises(EvidenceError):self.plan("DEMO-WO2",2,BASE+4999,BASE+9000)
        self.assertEqual(self.m.schedule_order("DEMO-WO2",shift_id="DEMO-S1",operator="DEMO-OP",supervisor="DEMO-SUP",
                                               start_ms=BASE+5000,end_ms=BASE+9000,at_ms=BASE-1000),"SCHEDULED")
    def test_schedule_rejects_roster_violation(self):
        self.m.create_worker("DEMO-OP2","OPERATOR")
        self.m.create_order("DEMO-O",1,creator="DEMO-SUP",at_ms=BASE-100)
        with self.assertRaises(EvidenceError):self.m.schedule_order("DEMO-O",shift_id="DEMO-S1",operator="DEMO-OP2",supervisor="DEMO-SUP",
                                                                  start_ms=BASE,end_ms=BASE+9000,at_ms=BASE-100)
    def test_schedule_interval_and_role(self):
        self.m.create_order("DEMO-O",1,creator="DEMO-SUP",at_ms=BASE-100)
        for op,start,end in [("DEMO-SUP",BASE,BASE+1000),("DEMO-OP",BASE-1,BASE+1000),("DEMO-OP",BASE,BASE+11000)]:
            with self.assertRaises(EvidenceError):self.m.schedule_order("DEMO-O",shift_id="DEMO-S1",operator=op,supervisor="DEMO-SUP",
                                                                        start_ms=start,end_ms=end,at_ms=BASE-100)
    def test_schedule_idempotence_late_retry(self):
        self.plan()
        self.assertEqual(self.m.schedule_order("DEMO-WO1",shift_id="DEMO-S1",operator="DEMO-OP",supervisor="DEMO-SUP",
                                                start_ms=BASE,end_ms=BASE+5000,at_ms=BASE+7000),"DUPLICATE")
    def test_link_unknown_or_unseen_start(self):
        self.plan()
        with self.assertRaises(EvidenceError):self.link()
        self.add(frame(2,90,1,1))
        with self.assertRaises(EvidenceError):self.link()
    def test_link_recipe_mismatch(self):
        self.plan(recipe=2);self.start(1)
        with self.assertRaises(EvidenceError):self.link()
    def test_link_outside_schedule(self):
        self.plan(start=BASE+2000)
        self.start()
        with self.assertRaises(EvidenceError):self.link()
    def test_link_real_ledger_start_and_duplicate(self):
        self.plan();self.start()
        self.assertEqual(self.link(),"LINKED")
        self.assertEqual(self.link(),"DUPLICATE")
        r=self.m.order("DEMO-WO1")
        self.assertEqual(r["status"],"OBSERVED_NONTERMINAL")
        self.assertIsNone(r["observed_final_units"])
        self.assertEqual(r["observed_batch"]["run_id"],RUN)
        self.assertIn("fingerprint",r["events"][-1]["details"])
    def test_no_second_order_same_batch(self):
        self.plan();self.start();self.link()
        self.plan("DEMO-WO2",1,BASE+5000,BASE+9000)
        with self.assertRaises(EvidenceError):self.link("DEMO-WO2")
    def test_normal_qa_and_dispatch_observed(self):
        self.plan();self.normal();self.link(ms=BASE+2200)
        r=self.m.order("DEMO-WO1")
        self.assertEqual(r["status"],"QA_PENDING")
        self.assertEqual(r["observed_final_units"],40);self.assertEqual(r["released_units"],0)
        self.l.release(RUN,1,reviewer="DEMO-QA",now_ms=BASE+3000)
        r=self.m.order("DEMO-WO1")
        self.assertEqual(r["status"],"QA_RELEASED");self.assertEqual(r["released_units"],40)
        self.l.dispatch(RUN,1,shipment_id="DEMO-SHIP",dealer="DEMO-DEALER",qty=8,now_ms=BASE+3500)
        r=self.m.order("DEMO-WO1");self.assertEqual(r["dispatched_units"],8)
        d=r.pop("record_sha256");self.assertEqual(d,digest(r))
    def test_fault_and_abort_not_released(self):
        self.plan();self.fault();self.link(ms=BASE+1600)
        r=self.m.order("DEMO-WO1")
        self.assertEqual(r["status"],"OBSERVED_FAULT")
        self.assertEqual(r["released_units"],0)
        with self.assertRaises(EvidenceError):self.l.release(RUN,1,reviewer="DEMO-QA")
    def test_later_terminal_contradiction_status(self):
        self.plan();self.normal();self.link(ms=BASE+2200)
        self.l.release(RUN,1,reviewer="DEMO-QA",now_ms=BASE+3000)
        self.add(frame(5,110,1,1,input_L=19,filled_L=19,filled_units=38))
        self.assertEqual(self.m.order("DEMO-WO1")["status"],"REVIEW_REQUIRED")
    def test_missing_observed_ticket_fault(self):
        self.start()
        with self.assertRaises(EvidenceError):self.m.open_ticket("DEMO-T",RUN,2,opened_by="DEMO-OP",at_ms=BASE+1100)
        with self.assertRaises(EvidenceError):self.m.open_ticket("DEMO-T",RUN,3,opened_by="DEMO-OP",at_ms=BASE+1100)
    def test_ticket_observed_fault_and_duplicate(self):
        self.assertEqual(self.open(),"OPENED")
        self.assertEqual(self.m.open_ticket("DEMO-T1",RUN,3,opened_by="DEMO-OP",at_ms=BASE+1700),"DUPLICATE")
        with self.assertRaises(EvidenceError):self.m.open_ticket("DEMO-T2",RUN,3,opened_by="DEMO-OP",at_ms=BASE+1700)
        r=self.m.ticket("DEMO-T1")
        self.assertEqual(r["status"],"OPEN")
        self.assertIn("agitator",r["observed_faults"][0])
        self.assertEqual(r["ticket"]["mask"],4)
    def test_ticket_rejects_unrostered_or_wrong_role(self):
        self.open()
        with self.assertRaises(EvidenceError):self.m.assign_ticket("DEMO-T1",technician="DEMO-OP",at_ms=BASE+1700)
        with self.assertRaises(EvidenceError):self.m.assign_ticket("DEMO-T1",technician="DEMO-MECH",at_ms=BASE+11000)
    def test_fictional_action_no_controls(self):
        self.action()
        with self.assertRaises(EvidenceError):self.m.log_action("DEMO-T1","DEMO-A2",technician="DEMO-MECH",kind="PLC_RESET",at_ms=BASE+1900)
        self.assertEqual(self.m.log_action("DEMO-T1","DEMO-A1",technician="DEMO-MECH",kind="INSPECTION_LOGGED",at_ms=BASE+1900),"DUPLICATE")
    def test_review_requires_later_observed_clear(self):
        self.action()
        self.add(frame(4,990,1,1,fault_active=0,fault_latched=4))
        with self.assertRaises(EvidenceError):self.m.complete_review("DEMO-T1",technician="DEMO-MECH",clear_heartbeat=4,at_ms=BASE+2100)
        self.add(frame(5,0,1,0))
        self.assertEqual(self.m.complete_review("DEMO-T1",technician="DEMO-MECH",clear_heartbeat=5,at_ms=BASE+2600),"REVIEW_COMPLETE")
    def test_clear_review_and_idempotence(self):
        self.action();self.assertEqual(self.clear(),"REVIEW_COMPLETE")
        self.assertEqual(self.m.complete_review("DEMO-T1",technician="DEMO-MECH",clear_heartbeat=4,at_ms=BASE+2200),"DUPLICATE")
        self.assertEqual(self.m.ticket("DEMO-T1")["status"],"REVIEW_COMPLETE")
        self.assertEqual(self.m.ticket("DEMO-T1")["ticket"]["review_heartbeat"],4)
        self.assertEqual(self.l.overview(RUN,1)["batch"]["disposition"],"HOLD")
    def test_review_rejects_reasserted_fault(self):
        self.action();self.add(frame(4,0,1,0))
        self.add(frame(5,990,1,1,fault_active=4,fault_latched=4))
        with self.assertRaises(EvidenceError):self.m.complete_review("DEMO-T1",technician="DEMO-MECH",clear_heartbeat=4,at_ms=BASE+2600)
    def test_review_no_action(self):
        self.open();self.m.assign_ticket("DEMO-T1",technician="DEMO-MECH",at_ms=BASE+1700)
        self.add(frame(4,0,1,0))
        with self.assertRaises(EvidenceError):self.m.complete_review("DEMO-T1",technician="DEMO-MECH",clear_heartbeat=4,at_ms=BASE+2100)
    def test_persistence(self):
        self.plan();self.normal();self.link(ms=BASE+2200);self.l.close()
        self.l=Ledger(self.path,mode="SYNTHETIC_FIXTURE");self.m=MES(self.l)
        self.assertEqual(self.m.order("DEMO-WO1")["observed_final_units"],40)
        self.assertEqual(self.m.roster("DEMO-S1")["planned_headcount"],4)
    def test_observed_tamper_detection(self):
        self.plan();self.start()
        self.l.db.execute("UPDATE samples SET fingerprint='bad' WHERE run_id=? AND heartbeat=2",(RUN,))
        with self.assertRaises(EvidenceError):self.link()
        self.assertIsNone(self.m.order("DEMO-WO1")["order"]["run_id"])
if __name__=="__main__": unittest.main()
