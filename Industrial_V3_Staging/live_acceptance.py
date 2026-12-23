"""Capture real local read-only evidence, then check live provenance gates.

User/engineer performs START/STOP and source pause using existing verified demo
controls only. This script never writes PLC, republishes a cached sample, or
claims native origin based on a source label. Synthetic unit tests use fixtures.
"""
from __future__ import annotations
import argparse,json,time,sqlite3,sys,http.client
from pathlib import Path
from operations import EvidenceError,digest,valid_id
from cli import write_atomic

PHASES=("native_start_before","native_start_after","browser_stop_before","browser_stop_after","idle_before","idle_after","paused_last","stale","recovered","replay_before","replay_after")
def capture(db_path,port,run_id,phase):
    if phase not in PHASES or not valid_id(run_id) or not 1024<=port<=65535:raise EvidenceError("Invalid capture parameters")
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
    try:
        c.request("GET","/api/overview")
        r=c.getresponse()
        if r.status!=200:raise EvidenceError(f"Local API returned {r.status}")
        raw=r.read(3_000_001)
        if len(raw)>3_000_000:raise EvidenceError("API response too large")
        a=json.loads(raw)
    finally:c.close()
    if a.get("mode")!="PLC_BRIDGE":raise EvidenceError("Capture requires explicit PLC_BRIDGE ledger, not fixture")
    s=a.get("latest");conn=a.get("connection")
    if not s or not conn or s.get("run_id")!=run_id or conn.get("run_id")!=run_id:
        raise EvidenceError("Latest sample not from specified runtime")
    if s.get("heartbeat")!=conn.get("heartbeat"):raise EvidenceError("API source/connection mismatch")
    db=sqlite3.connect(Path(db_path).resolve().as_uri()+"?mode=ro",uri=True,timeout=2)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        meta=db.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
        if not meta or meta[0]!="PLC_BRIDGE":raise EvidenceError("Database source mismatch")
        row=db.execute("SELECT fingerprint FROM samples WHERE run_id=? AND heartbeat=?",(run_id,s["heartbeat"])).fetchone()
        if not row or row[0]!=digest(s):raise EvidenceError("API sample does not match stored native observation")
        # Unique terminal IDs and exact counts are taken from SQLite, not UI window.
        terminals=[]
        for b in db.execute("""SELECT batch_id,terminal_state,terminal_payload,disposition FROM batches
                              WHERE run_id=? AND terminal_state IS NOT NULL ORDER BY batch_id LIMIT 501""",(run_id,)):
            if len(terminals)>=500:raise EvidenceError("Too many terminal records for bounded acceptance capture")
            batch=b["batch_id"];t=json.loads(b["terminal_payload"])
            tc=db.execute("SELECT COUNT(*) FROM events WHERE run_id=? AND batch_id=? AND kind='TERMINAL'",(run_id,batch)).fetchone()[0]
            units=db.execute("SELECT COUNT(*) FROM units WHERE run_id=? AND batch_id=?",(run_id,batch)).fetchone()[0]
            terminals.append({"batch_id":batch,"state":b["terminal_state"],"terminal_heartbeat":t["heartbeat"],
                              "terminal_fingerprint":digest(t),"terminal_events":tc,"issued_units":units,"disposition":b["disposition"]})
    finally:db.close()
    return {"phase":phase,"api_status":200,"captured_check_ms":int(time.time()*1000),"source_mode":"PLC_BRIDGE",
            "run_id":run_id,"heartbeat":s["heartbeat"],"sample_capture_ms":s["captured_ms"],"state":s["state"],
            "quality":conn["quality"],"age_ms":conn["age_ms"],"terminals":terminals}

def check(captures,*,source_mode="PLC_BRIDGE"):
    """Test measured contracts; origin/GUI actions require separate evidence."""
    if source_mode not in {"PLC_BRIDGE","SYNTHETIC_FIXTURE"}:raise EvidenceError("Unknown source")
    mapping={}
    for v in captures:
        if not isinstance(v,dict) or v.get("phase") not in PHASES or v["phase"] in mapping:raise EvidenceError("Duplicate or invalid phase")
        if v.get("source_mode")!=source_mode:raise EvidenceError("Capture mode mismatch")
        if not valid_id(v.get("run_id")) or type(v.get("heartbeat")) is not int or type(v.get("sample_capture_ms")) is not int or type(v.get("captured_check_ms")) is not int or type(v.get("age_ms")) is not int or v.get("age_ms")<0 or not isinstance(v.get("terminals"),list):
            raise EvidenceError("Malformed capture")
        mapping[v["phase"]]=v
    if len({v["run_id"] for v in mapping.values()})>1:global_identity=False
    else:global_identity=True
    results=[]
    def gate(name,phases,predicate):
        if any(p not in mapping for p in phases):status="NOT_RUN"
        else:
            vals=[mapping[p] for p in phases]
            same=len({x["run_id"] for x in vals})==1
            chrono=all(b["captured_check_ms"]>=a["captured_check_ms"] for a,b in zip(vals,vals[1:]))
            try:ok=same and chrono and all(x["api_status"]==200 for x in vals) and predicate(*vals)
            except (TypeError,KeyError,ValueError):ok=False
            status="PASS" if ok else "FAIL"
        results.append({"gate":name,"status":status})
    def fresh(v):return v["quality"]=="GOOD" and 0<=v["age_ms"]<=3000
    def identical(a,b):return a["heartbeat"]==b["heartbeat"] and a["sample_capture_ms"]==b["sample_capture_ms"]
    gate("IDLE_NATIVE_SAMPLE_ADVANCES",("idle_before","idle_after"),lambda a,b:fresh(a) and fresh(b) and a["state"]==b["state"]==0 and b["heartbeat"]>a["heartbeat"] and b["sample_capture_ms"]>a["sample_capture_ms"])
    gate("RESPONSIVE_HTTP_NOT_FRESH_SOURCE",("paused_last","stale"),lambda a,b:fresh(a) and b["quality"]=="STALE" and b["age_ms"]>3000 and identical(a,b) and b["captured_check_ms"]-a["captured_check_ms"]>=3000 and a["terminals"]==b["terminals"])
    gate("FRESH_NATIVE_RECOVERY",("stale","recovered"),lambda a,b:a["quality"]=="STALE" and fresh(b) and b["heartbeat"]>a["heartbeat"] and b["sample_capture_ms"]>a["sample_capture_ms"])
    gate("TERMINAL_REPLAY_NO_DUPLICATE",("replay_before","replay_after"),lambda a,b:bool(a["terminals"]) and a["terminals"]==b["terminals"] and all(t["terminal_events"]==1 for t in b["terminals"]))
    gate("NATIVE_START_OBSERVED_TRANSITION",("native_start_before","native_start_after"),lambda a,b:fresh(a) and fresh(b) and a["state"]==0 and b["state"] in range(10,101,10) and b["heartbeat"]>a["heartbeat"])
    gate("SUPPORTED_BROWSER_STOP_OBSERVED_TRANSITION",("browser_stop_before","browser_stop_after"),lambda a,b:fresh(a) and fresh(b) and a["state"] in range(10,101,10) and b["state"]==900 and b["heartbeat"]>a["heartbeat"])
    results.append({"gate":"SINGLE_RUNTIME_ALL_CAPTURED_PHASES","status":"PASS" if mapping and global_identity else "FAIL" if mapping else "NOT_RUN"})
    return {"source_mode":source_mode,"status":"CONTRACT_GATES_PASS" if all(r["status"]=="PASS" for r in results) else "NOT_ALL_PASSED",
            "gates":results,"qualification":"Local read-only contract checks, not independent native-origin proof. Native HMI/browser command actions and actual restoration require separate recorded evidence."}
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="op",required=True)
    a=sub.add_parser("capture");a.add_argument("--db",required=True);a.add_argument("--port",type=int,default=8770);a.add_argument("--run-id",required=True);a.add_argument("--phase",choices=PHASES,required=True);a.add_argument("--output",required=True)
    a=sub.add_parser("check");a.add_argument("capture_files",nargs="+");a.add_argument("--output",required=True)
    a=p.parse_args()
    if a.op=="capture":result=capture(a.db,a.port,a.run_id,a.phase)
    else:result=check([json.loads(Path(f).read_text(encoding="utf-8")) for f in a.capture_files])
    write_atomic(a.output,json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    if a.op=="check" and result["status"]!="CONTRACT_GATES_PASS":return 2
    return 0
if __name__=="__main__":
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,sqlite3.Error) as exc:print("Acceptance blocked:",str(exc),file=sys.stderr);sys.exit(2)
