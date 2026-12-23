import json,sqlite3,tempfile,time,unittest,threading,http.client
from http.server import ThreadingHTTPServer
from pathlib import Path
from test_operations import frame
from operations import Ledger,EvidenceError,TAG_MAP
from addons.io_gateway.telemetry import read_coherent,parse_value,atomic_publish,io_envelope,new_verified_runtime_id,read_latched,LATCH_MAP,SnapshotPublisher
from addons.io_gateway.read_api import read_overview,handler_class

class GatewayTest(unittest.TestCase):
    def raw(self,hb=5):
        s=frame(hb=hb)
        return {v:s[k] for k,v in TAG_MAP.items()}
    def test_typed_same_scan(self):
        raw=self.raw()
        s=read_coherent(lambda k:"5",lambda tags:{k:str(raw[k]) for k in tags},
                        run_id="runtime-a",clock_ms=lambda:1800000000000)
        self.assertEqual(s['heartbeat'],5);self.assertEqual(s['quality'],'GOOD');self.assertEqual(s['source'],'PLC_BRIDGE')
    def test_mixed_scan_fails(self):
        calls=iter([5,6]*3)
        with self.assertRaises(EvidenceError):
            read_coherent(lambda k:next(calls),lambda t:self.raw(),run_id="r",clock_ms=lambda:1800000000000)
    def test_missing_tag_fails(self):
        raw=self.raw();del raw[TAG_MAP['recipe']]
        with self.assertRaises(EvidenceError):read_coherent(lambda k:5,lambda t:raw,run_id="r")
    def test_read_span_bound(self):
        stamps=iter([0,101]*3)
        with self.assertRaises(EvidenceError):read_coherent(lambda k:5,lambda t:self.raw(),run_id="r",clock_ms=lambda:next(stamps))
    def test_parse_strict(self):
        self.assertEqual(parse_value('fault_active','DWORD#16#10'),16)
        self.assertIs(parse_value('ack','FALSE'),False)
        for k,v in [('ack','0'),('heartbeat',1.5),('temp_C','NaN')]:
            with self.assertRaises(EvidenceError):parse_value(k,v)
    def test_atomic_and_quality(self):
        s=read_coherent(lambda k:5,lambda t:self.raw(),run_id=new_verified_runtime_id())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'s.json';atomic_publish(s,p);self.assertEqual(json.loads(p.read_text()),s)
            self.assertEqual(io_envelope(s,now_ms=s['captured_ms']+3001)['quality'],'STALE')
    def test_readonly_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'d.sqlite';l=Ledger(p,mode='SYNTHETIC_FIXTURE')
            for s in [frame(),frame(2,10,1,1)]:l.ingest(s,now_ms=s['captured_ms'])
            l.close();before=p.read_bytes();r=read_overview(p,now_ms=frame(2)['captured_ms']+3001)
            self.assertEqual(r['connection']['quality'],'STALE');self.assertEqual(r['mode'],'SYNTHETIC_FIXTURE')
            self.assertEqual(r['selected']['batch']['disposition'],'HOLD');self.assertEqual(before,p.read_bytes())
    def test_empty_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'d.sqlite';l=Ledger(p,mode='PLC_BRIDGE');l.close()
            r=read_overview(p);self.assertEqual(r['connection']['quality'],'INVALID');self.assertIsNone(r['latest'])
            with self.assertRaises(sqlite3.Error):read_overview(Path(d)/'missing.sqlite')
            self.assertFalse((Path(d)/'missing.sqlite').exists())
    def test_invalid_batch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'d.sqlite';l=Ledger(p,mode='PLC_BRIDGE');l.close()
            with self.assertRaises(EvidenceError):read_overview(p,run_id='abc')
            with self.assertRaises(EvidenceError):read_overview(p,run_id='abc',batch_id=1)
    def test_latched_guard(self):
        raw=self.raw();latched={LATCH_MAP[k]:raw[orig] for k,orig in TAG_MAP.items()}
        def one(k):return True if k.endswith("xValid") else 2
        s=read_latched(one,lambda t:latched,run_id="r",clock_ms=lambda:1800000000000)
        self.assertEqual(s["heartbeat"],5)
        with self.assertRaises(EvidenceError):read_latched(lambda k:True if k.endswith("xValid") else 3,lambda t:latched,run_id="r")
    def test_latched_mixed_sequence(self):
        raw=self.raw();latched={LATCH_MAP[k]:raw[orig] for k,orig in TAG_MAP.items()}
        vals=iter([2,4]*3)
        with self.assertRaises(EvidenceError):
            read_latched(lambda k:True if k.endswith("xValid") else next(vals),lambda t:latched,run_id="r")
    def test_publisher_unchanged_does_not_refresh(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"snapshot.json";pub=SnapshotPublisher(p)
            s=read_coherent(lambda k:5,lambda t:self.raw(),run_id="r")
            self.assertEqual(pub.publish(s),"PUBLISHED");before=p.read_bytes()
            p2=SnapshotPublisher(p)
            self.assertEqual(p2.publish(dict(s,captured_ms=s["captured_ms"]+1)),"UNCHANGED")
            self.assertEqual(before,p.read_bytes())
            with self.assertRaises(EvidenceError):p2.publish(dict(s,temp_C=23.))
    def test_native_template_mapping_static(self):
        import re
        root=Path(__file__).resolve().parents[1]/"addons/native_hmi"
        m=json.loads((root/"snapshot_tag_map.json").read_text())
        self.assertEqual(m,LATCH_MAP)
        st=(root/"PRG_OperationsSnapshot.implementation.st").read_text()
        for k,v in m.items():self.assertIn(f"{v} := {TAG_MAP[k]};",st)
        writes=re.findall(r"(GVL_[A-Za-z0-9_.]+)\s*:=",st)
        self.assertTrue(writes)
        self.assertTrue(all(x.startswith("GVL_OperationsSnapshot.") for x in writes))
    def test_http_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);db=d/'d.sqlite';l=Ledger(db,mode='SYNTHETIC_FIXTURE');l.close()
            ui=d/'ui';ui.mkdir();(ui/'index.html').write_text("<html>training demo</html>")
            (d/'secret.json').write_text('secret')
            with ThreadingHTTPServer(('127.0.0.1',0),handler_class(db,ui)) as server:
                t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
                def req(method,path,host=None):
                    c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2)
                    c.request(method,path,headers={'Host':host} if host else {})
                    r=c.getresponse();result=(r.status,r.read());c.close();return result
                try:
                    status,raw=req('GET','/api/overview');self.assertEqual(status,200)
                    self.assertEqual(json.loads(raw)['mode'],'SYNTHETIC_FIXTURE')
                    self.assertEqual(req('POST','/api/overview')[0],405)
                    self.assertEqual(req('GET','/api/overview','attacker.invalid')[0],403)
                    self.assertEqual(req('GET','/../secret.json')[0],404)
                    self.assertEqual(req('GET','/api/overview?foo=1')[0],400)
                    self.assertEqual(req('GET','/')[0],200)
                finally:server.shutdown();t.join()
if __name__=='__main__':unittest.main()
