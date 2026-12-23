from pathlib import Path
import struct,unittest
p=Path(__file__).resolve().parent
def f32(x):return struct.unpack("f",struct.pack("f",x))[0]
def model(recipe,speed):
 dt=f32(.1*speed);a=b=r=h=filled=0.0;count=0
 for target,phase in ((12*recipe,0),(8*recipe,1)):
  for _ in range(1000):
   dose=a if phase==0 else b
   if dose>=f32(target-.00001):break
   q=f32(min(f32(4*dt),f32(target-dose)))
   r=f32(r+q)
   if phase==0:a=f32(a+q)
   else:b=f32(b+q)
  else:raise AssertionError("Dosing failed to finish")
 for _ in range(1000):
  if r<=0:break
  q=f32(min(f32(5*dt),r));r=f32(r-q);h=f32(h+q)
 else:raise AssertionError("Transfer failed to finish")
 for _ in range(1000):
  if h<f32(.4999):break
  q=f32(min(.5,h));h=f32(h-q);filled=f32(filled+q);count+=1
 else:raise AssertionError("Filling failed to finish")
 return count,f32(f32(a+b)-f32(filled+h)),r,h
class PrecisionRegression(unittest.TestCase):
 def test_shared_native_guard(self):
  s=p/"Source_Code_Production_Final"
  pump=(s/"FB_Pump.implementation.st").read_text()
  seq=(s/"FB_BatchSequencer.implementation.st").read_text()
  constants=(s/"GVL_FillNumerics.declaration.st").read_text()
  self.assertIn("rSource_L > GVL_FillNumerics.rTransferEmpty_L",pump)
  self.assertIn("rReactor<=GVL_FillNumerics.rTransferEmpty_L",seq)
  self.assertIn("rTransferEmpty_L : REAL := 0.0",constants)
 def test_actual_FLOAT32_residual_case(self):
  r=f32(2.288818359375e-5);self.assertFalse(r>0.001);self.assertTrue(r>0.0)
  q=f32(min(.5,r));self.assertEqual(f32(r-q),0);self.assertEqual(q,r)
 def test_six_numerical_references(self):
  for recipe in (1,2,3):
   for speed in (1,10):
    with self.subTest(recipe=recipe,speed=speed):
     count,err,r,h=model(recipe,speed)
     self.assertEqual(count,recipe*40);self.assertLess(abs(err),.001);self.assertEqual(r,0);self.assertLess(h,.001)
if __name__=="__main__":unittest.main(verbosity=2)

