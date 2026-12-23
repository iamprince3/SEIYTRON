import tempfile,time,json,os,unittest,threading
from pathlib import Path
from unittest.mock import patch
from operations import EvidenceError,Ledger
from native_snapshot_reader import read_snapshot_bytes
from observer_runner_reliability import Collector
from test_reliability import frame,T
class ReaderTests(unittest.TestCase):
 def test_actual_file_read_and_size(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"snapshot";p.write_bytes(b"abc");self.assertEqual(read_snapshot_bytes(p),b"abc")
   with self.assertRaises(EvidenceError):read_snapshot_bytes(p,2)
 def test_actual_windows_atomic_replacement(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"snapshot";tmp=Path(d)/"next";p.write_text('{"index":0}')
   errors=[]
   def write():
    try:
     for n in range(1,51):
      tmp.write_text(json.dumps({"index":n}))
      for attempt in range(12):
       try:os.replace(tmp,p);break
       except PermissionError:
        if attempt==11:raise
        time.sleep(.025)
    except Exception as exc:errors.append(repr(exc))
   t=threading.Thread(target=write);t.start();observed=[]
   while t.is_alive():
    try:observed.append(json.loads(read_snapshot_bytes(p))["index"])
    except OSError:pass
    time.sleep(.001)
   t.join();observed.append(json.loads(read_snapshot_bytes(p))["index"])
   self.assertFalse(errors,errors);self.assertEqual(observed[-1],50);self.assertEqual(observed,sorted(observed))
class CollectorTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.l=Ledger(self.root/"db",mode="PLC_BRIDGE");self.c=Collector(self.l,self.root/"snap","test-runtime")
  self.f0=frame();self.f1=frame(2,10,1,1)
  for s in (self.f0,self.f1):
   with patch("observer_runner_reliability.parse_file",return_value=s):self.assertEqual(self.c.step(now_ms=s["captured_ms"]),"RECORDED")
 def tearDown(self):self.l.close();self.tmp.cleanup()
 def gap(self):return self.l.db.execute("SELECT gap FROM batches WHERE batch_id=1").fetchone()[0]
 def test_transient_contention_does_not_fabricate_gap(self):
  with patch("observer_runner_reliability.parse_file",side_effect=PermissionError("temporary sharing")):
   self.assertEqual(self.c.step(now_ms=self.f1["captured_ms"]+300),"TRANSIENT_IO")
  self.assertEqual(self.gap(),0)
  nxt=frame(3,90,1,1,input_L=20,holding_L=20)
  with patch("observer_runner_reliability.parse_file",return_value=nxt):self.assertEqual(self.c.step(now_ms=nxt["captured_ms"]),"RECORDED")
  self.assertEqual(self.gap(),0)
 def test_persistent_contention_marks_gap(self):
  with patch("observer_runner_reliability.parse_file",side_effect=PermissionError("unavailable")):self.assertEqual(self.c.step(now_ms=self.f1["captured_ms"]+3000),"REJECTED")
  self.assertEqual(self.gap(),1)
 def test_actual_late_next_sample_marks_gap(self):
  with patch("observer_runner_reliability.parse_file",side_effect=PermissionError("temporary")):self.c.step(now_ms=self.f1["captured_ms"]+1000)
  nxt=frame(8,90,1,1,input_L=20,holding_L=20)
  with patch("observer_runner_reliability.parse_file",return_value=nxt):self.c.step(now_ms=nxt["captured_ms"])
  self.assertEqual(self.gap(),1)
 def test_malformed_marks_gap_immediately(self):
  with patch("observer_runner_reliability.parse_file",side_effect=ValueError("invalid")):self.assertEqual(self.c.step(now_ms=self.f1["captured_ms"]+100),"REJECTED")
  self.assertEqual(self.gap(),1)
 def test_expired_observation_not_refreshed(self):
  with patch("observer_runner_reliability.parse_file",return_value=self.f1):self.assertEqual(self.c.step(now_ms=self.f1["captured_ms"]+3001),"REJECTED")
  self.assertEqual(self.gap(),1)
if __name__=="__main__":unittest.main(verbosity=2)

