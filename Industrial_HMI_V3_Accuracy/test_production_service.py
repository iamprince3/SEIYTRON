import copy
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
import time
import unittest

from production_planning import ProductionPlanner, PlanningError
from production_service import ProductionService
from test_production_planning import snapshot, active, terminal

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        d=Path(self.temp.name)
        self.planner=ProductionPlanner(d/"plan.db")
        self.ledger=d/"core.db"
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute("CREATE TABLE batches(run_id TEXT,batch_id INTEGER,recipe INTEGER,first_ms INTEGER,last_ms INTEGER,terminal_state INTEGER,eligible INTEGER,hold_reason TEXT,gap INTEGER,fault_seen INTEGER,started INTEGER,disposition TEXT,terminal_payload TEXT)")
        self.state=snapshot()
        self.state["values"].update(plan_locked=False,plan_hold=False,plan_target_units=0,plan_completed_units=0,
                                    plan_remaining_units=0,plan_next_recipe=0,plan_reason=0,stock_result=0)
        self.requests=[]
        self.service=ProductionService(self.planner,self.get,self.queue,self.ledger)
        self.service.timeout=.015
        self.service.poll_interval=.001
    def tearDown(self): self.temp.cleanup()
    def get(self):
        s=copy.deepcopy(self.state)
        s["coherent"]["captured_ms"]=int(time.time()*1000)
        s["ts"]=s["coherent"]["captured_ms"]/1000
        return s
    def queue(self,action,value):
        self.requests.append((action,value))
        cid="cmd-"+str(len(self.requests))
        v=self.state["values"]
        self.state["ack"]={"id":cid,"action":action,"ok":True}
        if action=="plan_lock":
            v.update(plan_locked=True,plan_target_units=value,plan_completed_units=0,plan_remaining_units=value,
                     plan_next_recipe=3 if value>=120 else 2 if value>=80 else 1)
            v["selected_recipe"]=v["plan_next_recipe"]
        elif action=="plan_unlock":
            v.update(plan_locked=False,plan_target_units=0,plan_completed_units=0,plan_remaining_units=0,plan_next_recipe=0)
        elif action=="restock":
            v.update(raw_a=value["raw_a_L"],raw_b=value["raw_b_L"])
        return cid
    def set_sample(self,s):
        v=self.state["values"]
        s["values"].update({k:x for k,x in v.items() if k.startswith("plan_") or k=="stock_result"})
        self.state=s
    def lock(self,n=120):
        return self.service.lock("SIM-001",n)
    def insert_terminal(self,**overrides):
        state=self.get()["coherent"]
        payload={k:state[k] for k in ("run_id","batch_id","heartbeat","filled_units","input_L","filled_L","waste_L","mass_error_L")}
        fields=dict(run_id=state["run_id"],batch_id=state["batch_id"],recipe=state["recipe"],first_ms=1,last_ms=2,terminal_state=110,eligible=1,hold_reason="",gap=0,fault_seen=0,started=1,disposition="complete",terminal_payload=json.dumps(payload))
        fields.update(overrides)
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute("INSERT INTO batches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",tuple(fields.values()))
    def test_archived_hold_no_false_credit(self):
        self.lock(40)
        self.planner.mark_hold("Transport evidence gap")
        self.state["values"]["plan_completed_units"]=40
        self.state["values"]["plan_remaining_units"]=0
        self.state["values"]["plan_next_recipe"]=0
        result=self.service.abandon("Reject unobserved batch; keep evidence")
        self.assertFalse(result["locked"])
        archive_id=result["archived_uncertified_plan_id"]
        with closing(sqlite3.connect(self.planner.db_path)) as db:
            row=db.execute("SELECT status,payload,native_evidence FROM production_plan_archive WHERE plan_id=?",(archive_id,)).fetchone()
        self.assertEqual(row[0],"ABANDONED_UNCREDITED")
        self.assertEqual(json.loads(row[1])["completed_batches"],[])
        self.assertEqual(json.loads(row[2])["native_completed"],40)
    def test_abandon_rejects_normal_plan(self):
        self.lock(40)
        with self.assertRaises(PlanningError):self.service.abandon("Not held")
        self.assertTrue(self.service.status()["locked"])
    def test_abandon_archives_pending_on_failed_native_readback(self):
        self.lock(40);self.planner.mark_hold("Transport evidence gap")
        original=self.service.queue_native
        def no_ack(action,v):return "no-ack"
        self.service.queue_native=no_ack
        with self.assertRaises(PlanningError):self.service.abandon("No additional credit")
        self.assertTrue(self.service.status()["locked"])
        with closing(sqlite3.connect(self.planner.db_path)) as db:
            self.assertEqual(db.execute("SELECT status FROM production_plan_archive").fetchone()[0],"PENDING_NATIVE_UNLOCK")
        self.service.queue_native=original
        self.assertFalse(self.service.abandon("No additional credit")["locked"])
    def test_normal_unlock_archive(self):
        self.lock(40);self.assertFalse(self.service.unlock()["locked"])
        entries=self.service.history()["entries"]
        self.assertEqual(len(entries),1);self.assertEqual(entries[0]["status"],"UNLOCKED_INCOMPLETE")
        self.assertEqual(entries[0]["credited_units"],0);self.assertEqual(entries[0]["target_units"],40)
    def test_catalog(self):
        self.assertEqual(len(self.service.catalog()["products"]),50)
    def test_preview_no_mailbox_writes(self):
        self.assertTrue(self.service.preview("SIM-001",280)["can_lock"])
        self.assertEqual(self.requests,[])
    def test_lock_then_unlock(self):
        result=self.lock()
        self.assertTrue(result["locked"]);self.assertTrue(result["synchronized"])
        self.assertEqual(self.requests,[("plan_lock",120)])
        self.assertFalse(self.service.unlock()["locked"])
        self.assertEqual(self.requests[-1],("plan_unlock",None))
    def test_native_mismatch_timeout(self):
        def bad(a,v):
            cid=self.queue(a,v);self.state["values"]["plan_target_units"]=80
            return cid
        self.service.queue_native=bad
        with self.assertRaises(PlanningError): self.lock()
        self.assertFalse(self.planner.status()["locked"])
    def test_wrong_ack(self):
        def bad(a,v):
            cid=self.queue(a,v);self.state["ack"]["id"]="different"
            return cid
        self.service.queue_native=bad
        with self.assertRaises(PlanningError): self.lock()
        self.assertFalse(self.planner.status()["locked"])
    def test_rejected_ack(self):
        def bad(a,v):
            cid=self.queue(a,v);self.state["ack"]["ok"]=False
            return cid
        self.service.queue_native=bad
        with self.assertRaises(PlanningError): self.lock()
        self.assertFalse(self.planner.status()["locked"])
    def test_unsafe_unlock_no_write(self):
        self.lock();self.set_sample(active());self.service.observe()
        with self.assertRaises(PlanningError): self.service.unlock()
        self.assertEqual(len(self.requests),1)
    def test_restock(self):
        result=self.service.restock(123.25,55)
        self.assertEqual(result["raw_a_L"],123.25)
        self.assertEqual(result["raw_b_L"],55)
    def test_invalid_restock(self):
        for a in [-1,2001,True,float("inf"),"10"]:
            with self.subTest(a=a),self.assertRaises(PlanningError):
                self.service.restock(a,5)
        self.assertEqual(self.requests,[])
    def test_restock_locked(self):
        self.lock()
        with self.assertRaises(PlanningError): self.service.restock(100,100)
        self.assertEqual(len(self.requests),1)
    def test_stock_mismatch_timeout(self):
        def bad(a,v):
            cid=self.queue(a,v);self.state["values"]["raw_a"]=1
            return cid
        self.service.queue_native=bad
        with self.assertRaises(PlanningError): self.service.restock(20,30)
    def test_terminal_defer_then_credit(self):
        self.lock()
        self.set_sample(active());self.service.observe()
        self.set_sample(terminal());self.state["values"].update(plan_completed_units=120,plan_remaining_units=0,plan_next_recipe=0)
        p=self.service.observe()
        self.assertIn("Awaiting",p["hold_reason"])
        self.assertEqual(p["completed_units"],0)
        self.insert_terminal()
        p=self.service.observe()
        self.assertEqual(p["completed_units"],120)
        self.assertTrue(p["synchronized"])
        self.assertEqual(self.service.observe()["completed_units"],120)
    def test_ineligible_terminal(self):
        self.lock();self.set_sample(active());self.service.observe()
        self.set_sample(terminal());self.insert_terminal(eligible=0)
        p=self.service.observe()
        self.assertEqual(p["completed_units"],0);self.assertIn("rejected",p["hold_reason"])
    def test_gap_terminal(self):
        self.lock();self.set_sample(active());self.service.observe()
        self.set_sample(terminal());self.insert_terminal(gap=1)
        self.assertEqual(self.service.observe()["completed_units"],0)
    def test_wrong_core_heartbeat(self):
        self.lock();self.set_sample(active());self.service.observe()
        self.set_sample(terminal());p=self.get()["coherent"];p["heartbeat"]=99999
        self.insert_terminal(terminal_payload=json.dumps(p))
        self.assertIn("heartbeat",self.service.observe()["hold_reason"])
    def test_active_ledger_row_defers(self):
        self.lock();self.set_sample(active());self.service.observe()
        self.set_sample(terminal());self.insert_terminal(terminal_state=0,terminal_payload=None)
        self.assertIn("Awaiting",self.service.observe()["hold_reason"])
    def test_missing_ledger_defers(self):
        self.lock();self.set_sample(active());self.service.observe()
        self.set_sample(terminal());self.service.ledger_db=str(self.ledger)+"-missing"
        self.assertIn("unavailable",self.service.observe()["hold_reason"])
    def test_wrong_core_action(self):
        def bad(a,v):
            cid=self.queue(a,v);self.state["ack"]["action"]="other"
            return cid
        self.service.queue_native=bad
        with self.assertRaises(PlanningError): self.lock()
    def test_collector_nonblocking_while_mailbox_pending(self):
        import threading
        output=[]
        with self.service._mutex:
            t=threading.Thread(target=lambda:output.append(self.service.observe()))
            t.start();t.join(.5)
            self.assertFalse(t.is_alive())
        self.assertEqual(len(output),1)
    def test_guard(self):
        self.lock()
        self.assertTrue(self.service.guard_command("start",None,self.get()))
        self.assertTrue(self.service.guard_command("stop",None,{}))
        with self.assertRaises(PlanningError):self.service.guard_command("select_recipe",1,self.get())
        with self.assertRaises(PlanningError):self.service.guard_command("restock",{},self.get())
    def test_native_disagreement(self):
        self.lock()
        self.state["values"]["plan_locked"]=False
        with self.assertRaises(PlanningError): self.service.guard_command("start",None,self.get())

if __name__=="__main__": unittest.main()

