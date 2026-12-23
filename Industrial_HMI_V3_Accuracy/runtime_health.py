"""Fail-closed native PLC telemetry classification. No PLC or database writes."""
import math
from operations import validate, EvidenceError

STALE_SECONDS=3.0
def classify(snapshot, coherent, session, now, exit_marker=None):
    base={"connected":False,"age_sec":None,"code":"NO_SNAPSHOT","detail":"No native observation available."}
    if not isinstance(snapshot,dict):return base
    def fail(code, detail):
        return dict(base,code=code,detail=detail)
    ts=snapshot.get("ts")
    if type(ts) not in (int,float) or not math.isfinite(ts):
        return fail("INVALID_TIMESTAMP","Native observation timestamp is invalid.")
    age=now-ts
    base["age_sec"]=round(max(0,age),3)
    if age<0:return fail("CLOCK_MISMATCH","Native observation is future-dated.")
    if not session or snapshot.get("session")!=session:
        return fail("SESSION_CHANGED","Observation does not belong to the current native run.")
    if isinstance(exit_marker,dict) and exit_marker.get("session")==session:
        return fail("BRIDGE_ENDED","Native bridge ended. Restart explicitly; previous data is historical.")
    if age>=STALE_SECONDS:return fail("STALE","Native heartbeat expired. Controls are inhibited.")
    if snapshot.get("source")!="CODESYS IDE built-in simulator" or snapshot.get("running","")!="run":
        return fail("NOT_RUNNING","Native simulator not verified RUN.")
    try:
        validate(coherent,"PLC_BRIDGE",int(now*1000))
        if coherent["quality"]!="GOOD" or coherent["run_id"]!=session:
            raise EvidenceError("quality or identity")
        if type(snapshot["values"]["heartbeat"]) is not int or coherent["heartbeat"]!=snapshot["values"]["heartbeat"]:
            raise EvidenceError("heartbeat mismatch")
        if abs(coherent["captured_ms"]-ts*1000)>1:
            raise EvidenceError("timestamp mismatch")
        shared={"state":"state","batch_id":"batch_id","active_recipe":"recipe",
                "bottles":"filled_units","temperature":"temp_C","reactor":"reactor_L",
                "holding":"holding_L","input":"input_L","product":"filled_L",
                "mass_error":"mass_error_L","recipe_locked":"recipe_locked",
                "fault_active":"fault_active","fault_latched":"fault_latched"}
        for web_key,core_key in shared.items():
            a,b=snapshot["values"][web_key],coherent[core_key]
            if type(a) is not type(b) and not (type(a) in (int,float) and type(b) in (int,float)):
                raise EvidenceError("shared tag type mismatch")
            if a!=b:raise EvidenceError("shared tag mismatch")
        read=snapshot.get("native_read_ms")
        latch=snapshot.get("native_latch_sequence")
        if type(read) is not int or not 0<=read<=800 or type(latch) is not int or latch<0 or latch%2:
            raise EvidenceError("unverified latch")
    except (KeyError,TypeError,ValueError,AttributeError):
        return fail("INCOHERENT","Native latch is incomplete or inconsistent. Controls are inhibited.")
    return dict(base,connected=True,code="GOOD",detail="Coherent native latch verified.")


def historian_ready(path,session,current_heartbeat,now_ms):
    """Pre-start evidence readiness. Read-only, matching current native run and idle."""
    import sqlite3
    from pathlib import Path
    from contextlib import closing
    try:
        if not session or type(current_heartbeat) is not int:return False
        with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True,timeout=.3)) as db:
            mode=db.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
            if not mode or mode[0]!="PLC_BRIDGE":return False
            row=db.execute("SELECT heartbeat,captured_ms,state,quality FROM samples WHERE run_id=? ORDER BY heartbeat DESC LIMIT 1",(session,)).fetchone()
            if not row:return False
            hb,ms,state,quality=row
            return type(hb) is int and hb<=current_heartbeat and 0<=now_ms-ms<3000 and state==0 and quality=="GOOD"
    except (OSError,sqlite3.Error,ValueError,TypeError):return False
