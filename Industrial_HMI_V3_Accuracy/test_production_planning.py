import copy
import tempfile
from pathlib import Path
import unittest
from production_planning import ProductionPlanner, PlanningError, catalog

NOW=10000
def snapshot(**changes):
    c={"run_id":"runtime-1","captured_ms":NOW,"quality":"GOOD","source":"PLC_BRIDGE",
       "heartbeat":20,"state":0,"batch_id":4,"recipe":3,"recipe_locked":False,
       "batch_complete":False,"fault_active":0,"fault_latched":0,"filled_units":0,
       "input_L":0,"filled_L":0,"reactor_L":0,"holding_L":0,"waste_L":0,"mass_error_L":0}
    c.update(changes)
    v={k:c[k] for k in ("heartbeat","state","batch_id","recipe_locked")}
    v.update(raw_a=500,raw_b=500,selected_recipe=3,bottles=c["filled_units"],active_recipe=c["recipe"])
    return {"connected":True,"coherent":c,"values":v,"session":"runtime-1",
            "native_latch_sequence":22,"native_read_ms":120,"source":"CODESYS IDE built-in simulator","running":"run","ts":c["captured_ms"]/1000}
def active(**kw):
    fields=dict(state=20,batch_id=5,recipe=3,recipe_locked=True)
    fields.update(kw)
    return snapshot(**fields)
def terminal(**kw):
    fields=dict(state=110,batch_id=5,recipe=3,batch_complete=True,
                filled_units=120,input_L=60,filled_L=60)
    fields.update(kw)
    return snapshot(**fields)

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"plan.sqlite"
        self.p=ProductionPlanner(self.path)
    def tearDown(self):
        self.tmp.cleanup()
    def lock(self, target=120, s=None):
        return self.p.lock("SIM-001",target,s or snapshot(),now_ms=NOW)
    def observe(self,s):
        return self.p.observe(s,now_ms=NOW)
    def test_catalog(self):
        ps=catalog()["products"];self.assertEqual(len(ps),50)
        self.assertEqual(len({p["sku"] for p in ps}),50)
        self.assertEqual({p["recipe_units"] for p in ps},{40,80,120})
    def test_recipe_decomposition(self):
        p=self.p.preview("SIM-001",280,snapshot(),now_ms=NOW)
        self.assertEqual([b["units"] for b in p["batches"]],[120,120,40])
        self.assertEqual((p["required_a_L"],p["required_b_L"]),(84,56))
        self.assertTrue(p["can_lock"])
    def test_invalid_counts(self):
        for n in [0,-40,1,39,41,40.0,True,12001,12040]:
            with self.subTest(n=n),self.assertRaises(PlanningError):
                self.lock(n)
    def test_bad_sku(self):
        with self.assertRaises(PlanningError):
            self.p.lock("unknown",40,snapshot(),now_ms=NOW)
    def test_inventory_shortage(self):
        s=snapshot();s["values"]["raw_b"]=1
        self.assertFalse(self.p.preview("SIM-001",40,s,now_ms=NOW)["can_lock"])
        with self.assertRaises(PlanningError): self.lock(40,s)
    def test_invalid_inventory(self):
        for n in [-1,float("nan"),float("inf"),True]:
            s=snapshot();s["values"]["raw_a"]=n
            with self.assertRaises(PlanningError): self.lock(40,s)
    def test_native_mismatch(self):
        s=snapshot();s["values"]["batch_id"]=77
        with self.assertRaises(PlanningError): self.lock(120,s)
    def test_stale(self):
        with self.assertRaises(PlanningError): self.lock(120,snapshot(captured_ms=NOW-3001))
    def test_quality(self):
        with self.assertRaises(PlanningError): self.lock(120,snapshot(quality="BAD"))
    def test_nonidle(self):
        with self.assertRaises(PlanningError): self.lock(120,active())
    def test_invalid_sequence(self):
        s=snapshot();s["native_latch_sequence"]=23
        with self.assertRaises(PlanningError): self.lock(120,s)
    def test_immutable(self):
        self.lock()
        with self.assertRaises(PlanningError): self.lock(240)
        self.assertEqual(self.p.status()["plan"]["target_units"],120)
    def test_unlock_idle(self):
        self.lock();self.assertFalse(self.p.unlock(snapshot(),now_ms=NOW)["locked"])
    def test_unlock_busy(self):
        self.lock();self.observe(active())
        with self.assertRaises(PlanningError): self.p.unlock(active(),now_ms=NOW)
    def test_persistence(self):
        self.lock(240)
        p2=ProductionPlanner(self.path)
        self.assertEqual(p2.status()["plan"]["target_units"],240)
    def test_guard_start(self):
        self.lock()
        self.assertTrue(self.p.guard_start(snapshot(),now_ms=NOW))
        s=snapshot();s["values"]["selected_recipe"]=1
        with self.assertRaises(PlanningError): self.p.guard_start(s,now_ms=NOW)
    def test_complete_and_duplicate(self):
        self.lock(240); self.observe(active())
        self.assertEqual(self.observe(terminal())["completed_units"],120)
        self.assertEqual(self.observe(terminal())["completed_units"],120)
        self.observe(active(batch_id=6))
        p=self.observe(terminal(batch_id=6))
        self.assertEqual(p["completed_units"],240)
        self.assertIsNone(p["next_recipe"])
        with self.assertRaises(PlanningError): self.p.guard_start(snapshot(batch_id=6),now_ms=NOW)
    def test_unobserved_terminal(self):
        self.lock()
        p=self.observe(terminal())
        self.assertEqual(p["completed_units"],0)
        self.assertTrue(p["hold_reason"])
    def test_invalid_terminal(self):
        for key, value in [("filled_units",119),("input_L",61),("filled_L",59),("mass_error_L",.1),
                            ("holding_L",2),("waste_L",1),("fault_active",1),("batch_complete",False)]:
            with self.subTest(key=key):
                # fresh unique database per case
                self.p=ProductionPlanner(Path(self.tmp.name)/f"{key}.sqlite")
                self.lock();self.observe(active())
                p=self.observe(terminal(**{key:value}))
                self.assertEqual(p["completed_units"],0)
                self.assertTrue(p["hold_reason"])
    def test_fault_then_terminal(self):
        self.lock();self.observe(active(fault_active=1))
        self.assertEqual(self.observe(terminal())["completed_units"],0)
    def test_abort(self):
        self.lock();self.observe(active())
        p=self.observe(snapshot(batch_id=5))
        self.assertEqual(p["completed_units"],0);self.assertTrue(p["hold_reason"])
        self.assertTrue(p["can_unlock"])
    def test_runtime_change(self):
        self.lock()
        s=snapshot(run_id="runtime-2");s["session"]="runtime-2"
        p=self.observe(s)
        self.assertIn("Runtime changed",p["hold_reason"])
    def test_unexpected_batch(self):
        self.lock()
        self.assertTrue(self.observe(active(batch_id=7))["hold_reason"])
    def test_unexpected_recipe(self):
        self.lock()
        self.assertTrue(self.observe(active(recipe=2))["hold_reason"])
    def test_untrusted_observe_no_progress(self):
        self.lock();self.observe(active())
        s=terminal();s["connected"]=False
        self.assertEqual(self.observe(s)["completed_units"],0)

if __name__=="__main__": unittest.main()

