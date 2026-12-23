import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from operations import Ledger,digest,EvidenceError
from addons.mes import MES
from addons.io_gateway.read_api import read_overview
from addons.reporting.batch_pdf import generate
from addons.analytics.analytics import load_reference,compare_snapshot
from test_operations import frame,BASE
ROOT=Path(__file__).resolve().parents[1]
class TestCrossModules(unittest.TestCase):
    def test_complete_operational_fixture_cross_modules(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'fixture.sqlite';l=Ledger(db,mode='SYNTHETIC_FIXTURE');m=MES(l)
            for worker,role in [('DEMO-OP','OPERATOR'),('DEMO-SUP','SUPERVISOR'),('DEMO-QA','QA_REVIEWER')]:m.create_worker(worker,role,at_ms=BASE-1000)
            m.create_shift('DEMO-SHIFT',BASE,BASE+10000,at_ms=BASE-1000)
            for worker in ['DEMO-OP','DEMO-SUP','DEMO-QA']:m.assign_shift('DEMO-SHIFT',worker,at_ms=BASE-1000)
            m.create_order('DEMO-ORDER',1,creator='DEMO-SUP',at_ms=BASE-1000)
            m.schedule_order('DEMO-ORDER',shift_id='DEMO-SHIFT',operator='DEMO-OP',supervisor='DEMO-SUP',start_ms=BASE,end_ms=BASE+5000,at_ms=BASE-1000)
            for s in [frame(),frame(2,10,1,1)]:l.ingest(s,now_ms=s["captured_ms"])
            m.link_order('DEMO-ORDER','fixture-A',1,supervisor='DEMO-SUP',at_ms=BASE+1100)
            s=frame(3,110,1,1,input_L=20,filled_L=20,filled_units=40,energy_kWh=.3,batch_sec=10)
            l.ingest(s,now_ms=s["captured_ms"])
            l.release('fixture-A',1,reviewer='DEMO-QA',now_ms=BASE+1600)
            l.dispatch('fixture-A',1,shipment_id='DEMO-SHIP',dealer='DEMO-DEPOT',qty=10,now_ms=BASE+1700)
            report=l.overview('fixture-A',1);order=m.order('DEMO-ORDER')
            self.assertEqual(order['status'],'QA_RELEASED');self.assertEqual(order['observed_final_units'],40)
            self.assertEqual(order['dispatched_units'],10);self.assertIn(b'TRAINING ONLY',generate(report))
            l.close()
            api=read_overview(db,now_ms=s['captured_ms']+250)
            self.assertEqual(api['selected'],report)
            self.assertEqual(api['context']['work_order_id'],'DEMO-ORDER')
            self.assertEqual(len(api['context']['roles']),3)
            self.assertEqual(api['analytics']['status'],'DESCRIPTIVE_COMPARISON')
            self.assertEqual(api['selected']['metrics']['available'],30)
            if shutil.which('node'):
                code="""const x=JSON.parse(require('fs').readFileSync(0,'utf8'));const u=require('./addons/ui/dashboard.js');
const m=u.buildView(u.fromOverview(x),x.latest.captured_ms+250);
if(m.status!=='SYNTHETIC FIXTURE'||!m.report.stockConserved||m.context.work_order_id!=='DEMO-ORDER'||!m.reference?.length)process.exit(1);"""
                subprocess.run(['node','-e',code],input=json.dumps(api),text=True,cwd=ROOT,check=True)
            else: self.skipTest("Node not present; Python path already verified")
    def test_fingerprint_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'fixture.sqlite';l=Ledger(db,mode='SYNTHETIC_FIXTURE')
            s=frame();l.ingest(s,now_ms=s['captured_ms'])
            l.db.execute("UPDATE samples SET fingerprint='broken'");l.close()
            with self.assertRaises(EvidenceError):read_overview(db)
if __name__=='__main__':unittest.main()
