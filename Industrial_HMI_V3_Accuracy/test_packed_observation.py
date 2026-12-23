import ast,textwrap,unittest
from pathlib import Path
R=Path(__file__).resolve().parent
S=(R/"PLC_Bridge_Visible_V3.py").read_text(encoding="utf-8-sig")
TREE=ast.parse(S)
VALUE=next(n for n in TREE.body if isinstance(n,ast.FunctionDef) and n.name=="value")
MOD=ast.Module(body=[VALUE],type_ignores=[])
ENV={'math':__import__('math')};exec(compile(MOD,"actual_bridge_value","exec"),ENV)
TAGS=[]
for line in S.splitlines():
 if line.startswith("tags"):
  TAGS.extend(ast.literal_eval(line.split("=",1)[1].strip()))
assert len(TAGS)==52
start=S.index("            coherent=False;before=-1;after=-1;data={}")
end=S.index("            if coherent and best_hb",start)
PARSER=compile(textwrap.dedent(S[start:end]),"actual_packed_bridge_parser","exec")
def good(seq=8):
 out=[]
 for i in range(0,len(TAGS),7):
  fields=[str(seq)]
  for name,tag,kind in TAGS[i:i+7]:
   if name=="op_seq":val=str(seq)
   elif name=="op_valid":val="TRUE"
   elif kind=="b":val="FALSE"
   elif kind=="i":val="5"
   else:val="1.25"
   fields.append(val)
  out.append("'"+ "|".join(fields)+"'")
 return out
def parse(vals,ms=100):
 e={"vals":vals,"tags":TAGS,"read_ms":ms,"value":ENV["value"]}
 exec(PARSER,e)
 return e["coherent"],e["data"]
class PackedActualParser(unittest.TestCase):
 def test_current_actual_parser(self):
  valid,data=parse(good());self.assertTrue(valid);self.assertEqual(len(data),52);self.assertEqual(data["op_seq"],8)
 def test_odd_sequence(self):self.assertFalse(parse(good(9))[0])
 def test_missing_group(self):self.assertFalse(parse(good()[:-1])[0])
 def test_truncated_group(self):
  x=good();x[3]=x[3].rsplit("|",1)[0]+"'";self.assertFalse(parse(x)[0])
 def test_mixed_sequence(self):
  x=good();x[-1]=good(10)[-1];self.assertFalse(parse(x)[0])
 def test_invalid_bool(self):
  x=good();x[3]=x[3].replace("TRUE","BROKEN").replace("FALSE","BROKEN");self.assertFalse(parse(x)[0])
 def test_nonfinite_real_rejected(self):
  x=good();x[0]=x[0].replace("1.25","nan",1);self.assertFalse(parse(x)[0])
 def test_fractional_integer_rejected(self):
  x=good();x[0]=x[0].replace("|5|","|5.5|",1);self.assertFalse(parse(x)[0])
 def test_double_quoted_packets(self):
  x=['"'+q[1:-1]+'"' for q in good()];self.assertTrue(parse(x)[0])
 def test_invalid_quality(self):
  x=good();x[3]=x[3].replace("TRUE","FALSE");self.assertFalse(parse(x)[0])
 def test_slow_read(self):self.assertFalse(parse(good(),801)[0])
 def test_negative_read_duration(self):self.assertFalse(parse(good(),-1)[0])
if __name__=="__main__":unittest.main(verbosity=2)

