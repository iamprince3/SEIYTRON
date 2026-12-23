import tempfile,unittest
from pathlib import Path
from test_operations import frame
from operations import Ledger,EvidenceError
from addons.reporting.batch_pdf import export,generate
class PDFTest(unittest.TestCase):
    def test_pdf_and_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);l=Ledger(p/'f.sqlite',mode='SYNTHETIC_FIXTURE')
            for s in [frame(),frame(2,10,1,1),frame(3,110,1,1,input_L=20,filled_L=20,filled_units=40)]:
                l.ingest(s,now_ms=s['captured_ms'])
            l.release('fixture-A',1,reviewer='DEMO-QA')
            r=l.overview('fixture-A',1);l.close()
            export(r,p/'batch.pdf');data=(p/'batch.pdf').read_bytes()
            self.assertTrue(data.startswith(b'%PDF-1.4'));self.assertTrue(data.endswith(b'%%EOF\n'))
            self.assertIn(r['report_sha256'].encode(),data)
            self.assertIn(b'TRAINING ONLY',data);self.assertIn(b'SYNTHETIC_FIXTURE',data)
            r['metrics']['released_units']=99
            with self.assertRaises(EvidenceError):generate(r)
    def test_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            l=Ledger(Path(d)/'f.sqlite',mode='SYNTHETIC_FIXTURE')
            for s in [frame(),frame(2,10,1,1)]:l.ingest(s,now_ms=s['captured_ms'])
            data=generate(l.overview('fixture-A',1));l.close()
            self.assertIn(b'No terminal observation.',data)
if __name__=='__main__':unittest.main()
