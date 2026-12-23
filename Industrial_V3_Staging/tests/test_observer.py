import http.client,json,tempfile,time,threading,unittest
from pathlib import Path
from operations import Ledger,EvidenceError
from observer_runner import Collector,observe
from test_operations import frame
class ObserverTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.snapshot=self.root/"snapshot.json";self.db=self.root/"f.sqlite"
    def tearDown(self):self.tmp.cleanup()
    def write(self,s):self.snapshot.write_text(json.dumps(s));return s
    def test_ingest_and_duplicate(self):
        l=Ledger(self.db,mode="SYNTHETIC_FIXTURE");c=Collector(l,self.snapshot,"fixture-A")
        s=self.write(frame());ms=s["captured_ms"]
        self.assertEqual(c.step(now_ms=ms),"RECORDED")
        self.assertEqual(c.step(now_ms=ms),"DUPLICATE")
        self.assertEqual(c.counts["RECORDED"],1);l.close()
    def test_wrong_runtime_and_expiry(self):
        l=Ledger(self.db,mode="SYNTHETIC_FIXTURE");c=Collector(l,self.snapshot,"fixture-A")
        s=self.write(frame(run_id="other"));self.assertEqual(c.step(now_ms=s["captured_ms"]),"REJECTED")
        s=self.write(frame());self.assertEqual(c.step(now_ms=s["captured_ms"]+3001),"REJECTED")
        l.close()
    def test_malformed_and_active_gap(self):
        l=Ledger(self.db,mode="SYNTHETIC_FIXTURE");c=Collector(l,self.snapshot,"fixture-A")
        for s in [frame(),frame(2,10,1,1)]:self.write(s);self.assertEqual(c.step(now_ms=s["captured_ms"]),"RECORDED")
        self.snapshot.write_text("{broken");self.assertEqual(c.step(now_ms=s["captured_ms"]+500),"REJECTED")
        self.assertEqual(l.overview("fixture-A",1)["batch"]["gap"],1);l.close()
    def test_live_mode_requires_id(self):
        with self.assertRaises(EvidenceError):observe(db_path=self.db,snapshot_path=self.snapshot,mode="PLC_BRIDGE",run_id=None,seconds=1)
    def test_actual_loopback_fixture_service(self):
        s=self.write(frame(captured_ms=int(time.time()*1000)));ready=threading.Event();stop=threading.Event();output={}
        def notify(port):output["port"]=port;ready.set()
        def run():
            output["result"]=observe(db_path=self.db,snapshot_path=self.snapshot,mode="SYNTHETIC_FIXTURE",run_id="fixture-A",seconds=5,interval=.1,port=0,stop_event=stop,ready=notify)
        t=threading.Thread(target=run);t.start()
        try:
            self.assertTrue(ready.wait(3));found=None
            for _ in range(10):
                c=http.client.HTTPConnection("127.0.0.1",output["port"],timeout=2);c.request("GET","/api/overview");r=c.getresponse();raw=json.loads(r.read());c.close()
                self.assertEqual(r.status,200)
                if raw["latest"]:found=raw;break
                time.sleep(.1)
            self.assertIsNotNone(found);self.assertEqual(found["mode"],"SYNTHETIC_FIXTURE");self.assertEqual(found["latest"]["heartbeat"],1)
            from live_acceptance import capture
            with self.assertRaises(EvidenceError):capture(self.db,output["port"],"fixture-A","idle_before")
        finally:stop.set();t.join(6)
        self.assertFalse(t.is_alive());self.assertEqual(output["result"]["counts"]["RECORDED"],1)
if __name__=='__main__':unittest.main()
