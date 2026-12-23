import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from operations import Ledger
from addons.mes import MES

class TestEntryPoint(unittest.TestCase):
    def run_cli(self,*args):
        return subprocess.run([sys.executable,"-m","addons.mes",*args],capture_output=True,text=True)
    def test_disposable_fixture_demo(self):
        r=self.run_cli("fixture-demo"); self.assertEqual(r.returncode,0,r.stderr)
        d=json.loads(r.stdout)
        self.assertEqual(d["label"],"SYNTHETIC_FIXTURE / NO PLC")
        self.assertEqual(d["roster"]["planned_headcount"],3)
        self.assertIsNone(d["order"]["observed_final_units"])
    def test_nonexistent_db_rejects_without_creating(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"not-there.sqlite"
            r=self.run_cli("view",str(p),"--mode","PLC_BRIDGE","order","DEMO-X")
            self.assertNotEqual(r.returncode,0);self.assertFalse(p.exists())
    def test_view_existing_ledger_and_wrong_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fixture.sqlite"; l=Ledger(p,mode="SYNTHETIC_FIXTURE")
            m=MES(l);m.create_worker("DEMO-S","SUPERVISOR");m.create_order("DEMO-X",1,creator="DEMO-S");l.close()
            r=self.run_cli("view",str(p),"--mode","SYNTHETIC_FIXTURE","order","DEMO-X")
            self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)["status"],"PLANNED")
            bad=self.run_cli("view",str(p),"--mode","PLC_BRIDGE","order","DEMO-X")
            self.assertNotEqual(bad.returncode,0)
