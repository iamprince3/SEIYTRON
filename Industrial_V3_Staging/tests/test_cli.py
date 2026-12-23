import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_operations import frame
from operations import digest
ROOT=Path(__file__).resolve().parents[1]
class CLITest(unittest.TestCase):
    def test_end_to_end_fixture_cli(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            base=[sys.executable,str(ROOT/"cli.py"),"--db",str(d/"test.sqlite"),"--mode","SYNTHETIC_FIXTURE"]
            def run(*args):
                return subprocess.run(base+list(args),check=True,capture_output=True,text=True)
            for frame_ in [frame(),frame(2,10,1,1),frame(3,90,1,1,input_L=20,holding_L=20),
                           frame(4,110,1,1,input_L=20,filled_L=20,filled_units=40,batch_sec=10)]:
                src=d/"snapshot.json";src.write_text(json.dumps(frame_));run("ingest",str(src))
            run("release","fixture-A","1","--reviewer","DEMO-QA")
            run("dispatch","fixture-A","1","--shipment","order-1","--dealer","DEMO-A","--qty","10")
            run("report","fixture-A","1","--output",str(d/"batch"))
            r=json.loads((d/"batch.json").read_text());self.assertEqual(r["metrics"]["available"],30)
            value=r.pop("report_sha256");self.assertEqual(value,digest(r))
            self.assertIn("SYNTHETIC_FIXTURE",(d/"batch.html").read_text())
