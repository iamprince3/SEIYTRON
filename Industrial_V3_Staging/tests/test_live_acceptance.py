import copy,unittest
from live_acceptance import check
from operations import EvidenceError
T=[{"batch_id":1,"state":110,"terminal_heartbeat":3,"terminal_fingerprint":"fixture","terminal_events":1,"issued_units":40,"disposition":"RELEASED"}]
def record(phase,hb,stamp,now,quality="GOOD",terminals=None,run_id="fixture-A"):
    return {"phase":phase,"api_status":200,"captured_check_ms":now,"source_mode":"SYNTHETIC_FIXTURE","run_id":run_id,
            "heartbeat":hb,"sample_capture_ms":stamp,"state":0,"quality":quality,"age_ms":now-stamp,"terminals":copy.deepcopy(terminals or [])}
def frames():
    x=[record("idle_before",1,1000,1100),record("idle_after",2,1500,1600),record("paused_last",3,2000,2100),
            record("stale",3,2000,5500,"STALE"),record("recovered",4,5600,5700),
            record("replay_before",8,6000,6100,terminals=T),record("replay_after",9,6500,6600,terminals=T)]
    a=record("native_start_before",10,7000,7100);b=record("native_start_after",11,7500,7600);b["state"]=20
    c=record("browser_stop_before",12,8000,8100);c["state"]=20
    d=record("browser_stop_after",13,8500,8600);d["state"]=900
    return x+[a,b,c,d]
class AcceptanceTests(unittest.TestCase):
    def run_check(self,rows):return check(rows,source_mode="SYNTHETIC_FIXTURE")
    def test_valid_fixture_contract(self):self.assertEqual(self.run_check(frames())["status"],"CONTRACT_GATES_PASS")
    def test_missing_phases(self):
        r=self.run_check(frames()[:2]);self.assertEqual(r["status"],"NOT_ALL_PASSED");self.assertEqual(r["gates"][1]["status"],"NOT_RUN")
    def test_cache_timestamp_refreshed(self):
        x=frames();x[3]["sample_capture_ms"]=5500;x[3]["age_ms"]=0;x[3]["quality"]="GOOD"
        self.assertEqual(self.run_check(x)["gates"][1]["status"],"FAIL")
    def test_no_idle_advance(self):
        x=frames();x[1]["heartbeat"]=1;x[1]["sample_capture_ms"]=1000
        self.assertEqual(self.run_check(x)["gates"][0]["status"],"FAIL")
    def test_no_recovery(self):
        x=frames();x[4]["heartbeat"]=3;x[4]["sample_capture_ms"]=2000
        self.assertEqual(self.run_check(x)["gates"][2]["status"],"FAIL")
    def test_spurious_terminal_during_stale(self):
        x=frames();x[3]["terminals"]=copy.deepcopy(T)
        self.assertEqual(self.run_check(x)["gates"][1]["status"],"FAIL")
    def test_duplicate_terminal(self):
        x=frames();x[6]["terminals"][0]["terminal_events"]=2
        self.assertEqual(self.run_check(x)["gates"][3]["status"],"FAIL")
    def test_runtime_switch(self):
        x=frames();x[4]["run_id"]="another"
        self.assertEqual(self.run_check(x)["gates"][2]["status"],"FAIL")
    def test_native_start_and_browser_stop_are_required(self):
        x=frames();x[8]["state"]=0
        r=self.run_check(x)
        self.assertEqual(r["gates"][4]["status"],"FAIL")
        x=frames();x[10]["state"]=20
        self.assertEqual(self.run_check(x)["gates"][5]["status"],"FAIL")
    def test_different_run_across_phase_pairs_fails(self):
        x=frames()
        for i in (7,8,9,10):x[i]["run_id"]="different"
        self.assertEqual(self.run_check(x)["gates"][-1]["status"],"FAIL")
    def test_unlabelled_fixture_rejected_by_live_check(self):
        with self.assertRaises(EvidenceError):check(frames())
if __name__=="__main__":unittest.main()
