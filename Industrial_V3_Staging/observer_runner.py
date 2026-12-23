"""Bounded local read-only observation service plus SQLite ingestion.

Run only after the native bridge/runtime is independently verified.
No PLC start/stop, credentials, external transport, or real transactions.
"""
from __future__ import annotations
import argparse,json,time,threading,sys
from pathlib import Path
from http.server import ThreadingHTTPServer
from operations import Ledger,EvidenceError,normalize
from addons.io_gateway.read_api import handler_class
from cli import write_atomic

def parse_file(path):
    p=Path(path)
    if p.stat().st_size>128_000:raise EvidenceError("Snapshot size limit")
    s=json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(s,dict):raise EvidenceError("Snapshot not an object")
    if "tags" in s:s=normalize(s["tags"],run_id=s["run_id"],captured_ms=s["captured_ms"],quality=s["quality"],source=s["source"])
    return s

class Collector:
    def __init__(self,ledger,snapshot,expected_run_id=None):
        self.ledger=ledger;self.snapshot=Path(snapshot);self.expected_run_id=expected_run_id
        self.counts={"RECORDED":0,"DUPLICATE":0,"REJECTED":0};self.last_error=None
    def step(self,*,now_ms=None):
        try:
            s=parse_file(self.snapshot)
            if self.expected_run_id and s["run_id"]!=self.expected_run_id:
                raise EvidenceError("Snapshot runtime differs from explicitly verified runtime")
            result=self.ledger.ingest(s,now_ms=now_ms)
            self.counts[result]+=1;self.last_error=None;return result
        except (OSError,ValueError,KeyError,TypeError) as exc:
            self.counts["REJECTED"]+=1;self.last_error=str(exc)[:180]
            self.ledger.note_input_gap(now_ms=now_ms)
            return "REJECTED"

def observe(*,db_path,snapshot_path,mode,run_id,seconds,interval=.25,port=8770,ui_dir=None,stop_event=None,ready=None):
    if not 1<=seconds<=7200 or not .1<=interval<=2 or not 0<=port<=65535:
        raise EvidenceError("Observer outside approved bounds")
    if mode=="PLC_BRIDGE" and not run_id:
        raise EvidenceError("Explicit independently verified runtime ID required")
    if mode not in {"PLC_BRIDGE","SYNTHETIC_FIXTURE"}:raise EvidenceError("Explicit source mode required")
    if mode=="SYNTHETIC_FIXTURE" and run_id is None:raise EvidenceError("Explicit fixture ID required")
    ui_dir=ui_dir or Path(__file__).resolve().parent/"addons/ui"
    if not Path(ui_dir,"index.html").is_file():raise EvidenceError("UI asset unavailable")
    stop_event=stop_event or threading.Event();t0=time.monotonic()
    ledger=Ledger(db_path,mode=mode)
    try:
        c=Collector(ledger,snapshot_path,run_id)
        with ThreadingHTTPServer(("127.0.0.1",port),handler_class(db_path,ui_dir)) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                if ready:ready(server.server_port)
                else:print(f"Read-only dashboard http://127.0.0.1:{server.server_port}/",flush=True)
                end=time.monotonic()+seconds
                while time.monotonic()<end and not stop_event.is_set():
                    c.step();stop_event.wait(interval)
            finally:server.shutdown();t.join(timeout=3)
            return {"observed_source_mode":mode,"expected_run_id":run_id,"counts":c.counts,
                    "last_error":c.last_error,"duration_s":round(time.monotonic()-t0,3),
                    "qualification":"Local collector/API results; native runtime provenance must be verified separately."}
    finally:ledger.close()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True);p.add_argument("--snapshot",required=True)
    p.add_argument("--mode",required=True,choices=["PLC_BRIDGE","SYNTHETIC_FIXTURE"])
    p.add_argument("--run-id",required=True);p.add_argument("--seconds",type=int,default=300)
    p.add_argument("--interval",type=float,default=.25);p.add_argument("--port",type=int,default=8770)
    p.add_argument("--summary",required=True)
    a=p.parse_args();r=observe(db_path=a.db,snapshot_path=a.snapshot,mode=a.mode,run_id=a.run_id,seconds=a.seconds,interval=a.interval,port=a.port)
    write_atomic(a.summary,json.dumps(r,indent=2));print(json.dumps(r,indent=2))
if __name__=="__main__":
    try:main()
    except (OSError,ValueError,KeyError) as exc:print("Observer blocked:",str(exc),file=sys.stderr);sys.exit(2)
