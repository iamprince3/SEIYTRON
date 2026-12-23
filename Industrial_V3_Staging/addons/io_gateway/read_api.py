"""Bounded, loopback-only, read-only dashboard API for existing operations ledger."""
from __future__ import annotations
import argparse, json, sqlite3, time, mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs,unquote
from operations import Ledger, EvidenceError, valid_id, digest
from .telemetry import io_envelope

def read_overview(db_path,*,run_id=None,batch_id=None,now_ms=None):
    now_ms=int(time.time()*1000) if now_ms is None else now_ms
    if (run_id is None)!=(batch_id is None):raise EvidenceError("Specify both runtime and batch or neither")
    if run_id is not None and (not valid_id(run_id) or type(batch_id) is not int or not 0<=batch_id<=2**32-1):
        raise EvidenceError("Invalid requested batch")
    db=sqlite3.connect(Path(db_path).resolve().as_uri()+"?mode=ro",uri=True,timeout=2,isolation_level=None)
    db.row_factory=sqlite3.Row;db.execute("PRAGMA query_only=ON")
    try:
        db.execute("BEGIN")
        mode=db.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
        if not mode or mode[0] not in {"PLC_BRIDGE","SYNTHETIC_FIXTURE"}:raise EvidenceError("Unrecognized ledger")
        mode=mode[0]
        def decode(row):
            snap=json.loads(row["payload"])
            if digest(snap)!=row["fingerprint"] or any(snap[k]!=row[k] for k in ("run_id","heartbeat","captured_ms","batch_id","state","quality")):
                raise EvidenceError("Stored sample fingerprint or identity mismatch")
            return snap
        latest=db.execute("SELECT * FROM samples ORDER BY captured_ms DESC,rowid DESC LIMIT 1").fetchone()
        s=decode(latest) if latest else None
        if s:
            env=io_envelope(s,now_ms=now_ms)
            c={"quality":env["quality"],"age_ms":env["age_ms"],"run_id":s["run_id"],"heartbeat":s["heartbeat"],
               "reason":"Fixture, not live PLC" if mode=="SYNTHETIC_FIXTURE" else "Last captured bridge observation; origin verification separate"}
        else:c={"quality":"INVALID","age_ms":None,"run_id":None,"heartbeat":None,"reason":"No observed sample"}
        rows=[dict(r) for r in db.execute("""SELECT run_id,batch_id,recipe,first_ms,last_ms,terminal_state,eligible,hold_reason,gap,fault_seen,started,disposition
                                             FROM batches ORDER BY last_ms DESC LIMIT 50""")]
        if run_id is None and rows:run_id,batch_id=rows[0]["run_id"],rows[0]["batch_id"]
        selected=diagnostic=context=event_window=None;history=[]
        analytics=None
        if s:
            from addons.analytics.analytics import load_reference,compare_snapshot
            analytics=compare_snapshot(load_reference(),s,now_ms=now_ms,expected_mode=mode)
        if run_id is not None:
            # Reuse only the read methods; never invoke Ledger.__init__ which creates schema.
            ledger=Ledger.__new__(Ledger);ledger.db=db;ledger.mode=mode
            selected=ledger.overview(run_id,batch_id)
            diagnostic=ledger.diagnose(run_id,batch_id,now_ms=now_ms)
            history=[decode(r) for r in db.execute(
                "SELECT * FROM samples WHERE run_id=? AND batch_id=? ORDER BY heartbeat DESC LIMIT 180",(run_id,batch_id))][::-1]
            # Bound API response; full record/trace remains in local CLI.
            total=len(selected["events"])
            if total>250:
                selected=dict(selected);selected["events"]=selected["events"][-250:]
                event_window={"returned":250,"total":total,"truncated":True,"full_report_digest":selected["report_sha256"]}
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='mes_orders'").fetchone():
                o=db.execute("SELECT order_id,shift_id FROM mes_orders WHERE run_id=? AND batch_id=?",(run_id,batch_id)).fetchone()
                if o:
                    roster=db.execute("SELECT w.role,w.worker FROM mes_roster r JOIN mes_workers w ON r.worker=w.worker WHERE r.shift_id=? ORDER BY w.role,w.worker LIMIT 30",(o["shift_id"],)).fetchall()
                    context={"run_id":run_id,"batch_id":batch_id,"training_only":True,"source":mode,
                             "work_order_id":o["order_id"],"shift_id":o["shift_id"],"roles":[r["role"]+": "+r["worker"] for r in roster]}
        return {"connection":c,"latest":s,"batches":rows,"selected":selected,"diagnostic":diagnostic,"history":history,"context":context,"analytics":analytics,"event_window":event_window,"mode":mode}
    finally: db.close()

def handler_class(db_path,ui_dir):
    ui_dir=Path(ui_dir).resolve()
    class Handler(BaseHTTPRequestHandler):
        def response(self,status,data,content_type="application/json; charset=utf-8"):
            if isinstance(data,dict):data=json.dumps(data,allow_nan=False,separators=(",",":")).encode()
            self.send_response(status);self.send_header("Content-Type",content_type);self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer");self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
                return self.response(403,{"error":"Loopback host required"})
            if len(self.path)>1500:return self.response(414,{"error":"Request too long"})
            try:
                u=urlsplit(self.path)
                if u.path=="/api/overview":
                    q=parse_qs(u.query,strict_parsing=True) if u.query else {}
                    if any(k not in {"run_id","batch_id"} or len(v)!=1 for k,v in q.items()):
                        return self.response(400,{"error":"Invalid query"})
                    run=q.get("run_id",[None])[0];batch=q.get("batch_id",[None])[0]
                    return self.response(200,read_overview(db_path,run_id=run,batch_id=int(batch) if batch is not None else None))
                rel=unquote(u.path).lstrip("/") or "index.html"
                dest=(ui_dir/rel).resolve()
                if not dest.is_relative_to(ui_dir) or dest.suffix.lower() not in (".html",".js",".mjs",".css",".svg",".png",".json") or not dest.is_file():
                    return self.response(404,{"error":"Not found"})
                if dest.stat().st_size>2_000_000:return self.response(413,{"error":"Asset exceeds bound"})
                return self.response(200,dest.read_bytes(),mimetypes.guess_type(dest.name)[0] or "application/octet-stream")
            except (ValueError,EvidenceError):return self.response(400,{"error":"Malformed request or unavailable batch"})
            except (sqlite3.Error,OSError):return self.response(503,{"error":"Local ledger unavailable"})
        def do_POST(self):return self.response(405,{"error":"Read-only; no commands permitted"})
        do_PUT=do_DELETE=do_PATCH=do_POST
        def log_message(self,*args):pass
    return Handler

def serve(db_path,ui_dir,port=8770):
    if not 1024<=port<=65535:raise ValueError("Port outside allowed range")
    with ThreadingHTTPServer(("127.0.0.1",port),handler_class(db_path,ui_dir)) as server:
        print(f"Read-only training dashboard: http://127.0.0.1:{port}/",flush=True)
        server.serve_forever()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True);p.add_argument("--port",type=int,default=8770)
    p.add_argument("--ui-dir",default=str(Path(__file__).resolve().parents[1]/"ui"))
    a=p.parse_args();serve(a.db,a.ui_dir,a.port)
