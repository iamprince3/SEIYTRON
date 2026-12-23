import unittest,ast,json,tempfile,time,os
from pathlib import Path
p=Path(__file__).resolve().parent;s=(p/"PLC_Bridge_Visible_V3.py").read_text()
tree=ast.parse(s);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="atomic")
compiled=compile(ast.Module(body=[fn],type_ignores=[]),"actual_native_atomic","exec")
class FileMock:
 def __init__(self,failures):self.failures=failures;self.attempts=0
 def Exists(self,p):return Path(p).exists()
 def _do(self,a,b):
  self.attempts+=1
  if self.attempts<=self.failures:raise IOError("Windows sharing violation")
  os.replace(a,b)
 def Replace(self,a,b,backup):self._do(a,b)
 def Move(self,a,b):self._do(a,b)
def function(f):
 e={"File":f,"json":json,"time":type("T",(),{"sleep":lambda self,x:None})()}
 exec(compiled,e);return e["atomic"]
class AtomicTests(unittest.TestCase):
 def test_retry_stale_reader(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"snapshot.json";p.write_text('{"old":true}')
   f=FileMock(3);function(f)(str(p),{"new":True})
   self.assertEqual(f.attempts,4);self.assertEqual(json.loads(p.read_text()),{"new":True})
 def test_bounded_persistent_failure_keeps_old_snapshot(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"snapshot.json";p.write_text('{"old":true}')
   f=FileMock(20)
   with self.assertRaises(IOError):function(f)(str(p),{"new":True})
   self.assertEqual(f.attempts,12);self.assertEqual(json.loads(p.read_text()),{"old":True})
 def test_retry_initial_move(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"snapshot.json"
   f=FileMock(2);function(f)(str(p),{"new":True})
   self.assertEqual(f.attempts,3);self.assertEqual(json.loads(p.read_text()),{"new":True})
if __name__=="__main__":unittest.main(verbosity=2)

