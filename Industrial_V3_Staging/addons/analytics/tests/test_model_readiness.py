import unittest
from addons.analytics.model_readiness import prepare_split
from operations import EvidenceError
def r(run,recipe,label,batch=1,**kw):
    x=dict(run_id=run,batch_id=batch,recipe=recipe,label=label,source_mode="SYNTHETIC_FIXTURE",verified_scenario_label=True,complete_observation=True)
    x.update(kw);return x
class ReadinessTest(unittest.TestCase):
    def test_empty_and_three_reference_batches_abstain(self):
        self.assertEqual(prepare_split([],expected_mode="PLC_BRIDGE")["status"],"INSUFFICIENT_DATA")
        tiny=[r(f"run-{i}",i,"NORMAL") for i in (1,2,3)]
        a=prepare_split(tiny,expected_mode="SYNTHETIC_FIXTURE")
        self.assertEqual(a["status"],"INSUFFICIENT_DATA");self.assertFalse(a["model_fitted"])
    def test_duplicate_and_unverified_label(self):
        t=r("r1",1,"NORMAL")
        with self.assertRaises(EvidenceError):prepare_split([t,t],expected_mode="SYNTHETIC_FIXTURE")
        with self.assertRaises(EvidenceError):prepare_split([r("r1",1,"NORMAL",verified_scenario_label=False)],expected_mode="SYNTHETIC_FIXTURE")
    def test_no_cross_source(self):
        with self.assertRaises(EvidenceError):prepare_split([r("r1",1,"NORMAL")],expected_mode="PLC_BRIDGE")
    def test_one_runtime_abstain(self):
        rows=[];i=0
        for recipe in (1,2,3):
            for label,n in [("NORMAL",20),("FAULT",5)]:
                for _ in range(n):i+=1;rows.append(r("one-runtime",recipe,label,batch=i))
        self.assertEqual(prepare_split(rows,expected_mode="SYNTHETIC_FIXTURE")["status"],"INSUFFICIENT_GROUP_DIVERSITY")
    def test_whole_runtime_disjoint(self):
        rows=[]
        for i in range(30):
            for recipe in (1,2,3):
                rows.append(r(f"group-{i}",recipe,"NORMAL",batch=recipe))
                if i<20:rows.append(r(f"group-{i}",recipe,"FAULT",batch=recipe+3))
        a=prepare_split(rows,expected_mode="SYNTHETIC_FIXTURE")
        self.assertEqual(a["status"],"SPLIT_READY_NOT_TRAINED")
        self.assertFalse(set(x["run_id"] for x in a["train"])&set(x["run_id"] for x in a["holdout"]))
        self.assertFalse(a["model_fitted"])
if __name__=='__main__':unittest.main()
