"""Transport-neutral read-only adapter for a verified native CODESYS session.

Tag reader functions must be connected to the already verified existing
bridge/runtime. No network, login, PLC output writes or simulated tag values.
"""
from __future__ import annotations
import json, math, os, re, time, uuid
from pathlib import Path
from operations import TAG_MAP, INTS, BOOLS, EvidenceError, validate, normalize

def parse_value(k, val):
    if hasattr(val,"value"): val=val.value
    if k in BOOLS:
        if type(val) is bool:return val
        if isinstance(val,str) and val.strip().upper() in {"TRUE","FALSE"}:return val.strip().upper()=="TRUE"
        raise EvidenceError("Invalid native BOOL: "+k)
    if k in INTS:
        if type(val) is int:return val
        if isinstance(val,str):
            v=val.strip()
            if re.fullmatch(r"[0-9]+",v):return int(v)
            if re.fullmatch(r"(?:DWORD#|UDINT#)?16#[0-9a-fA-F]+",v,re.I):return int(v.split("#")[-1],16)
            if re.fullmatch(r"(?:INT|UDINT|DWORD)#[0-9]+",v,re.I):return int(v.split("#")[-1])
        raise EvidenceError("Invalid native integer: "+k)
    if type(val) not in (int,float,str):raise EvidenceError("Invalid native REAL: "+k)
    try:v=float(val)
    except (TypeError,ValueError):raise EvidenceError("Invalid native REAL: "+k) from None
    if not math.isfinite(v):raise EvidenceError("Invalid native REAL: "+k)
    return v

def new_verified_runtime_id():
    """Invoke only when a new native runtime execution has been observed.
    Persist with bridge lifecycle; do not regenerate on collector restart."""
    return "plc-"+uuid.uuid4().hex

def read_coherent(read_one,read_many,*,run_id,clock_ms=None,max_attempts=3):
    """Read bracketed heartbeat + tag set on the exact same connection.
    Callback read_one(qualified_name), read_many(tuple(names)) -> mapping.
    If scan changes during the read, reject; no invented GOOD observations."""
    if not 1<=max_attempts<=3:raise ValueError("max_attempts must be 1..3")
    clock_ms=clock_ms or (lambda:int(time.time()*1000))
    hbtag=TAG_MAP["heartbeat"];tags=tuple(TAG_MAP.values())
    for _ in range(max_attempts):
        try:
            t0=clock_ms();before=parse_value("heartbeat",read_one(hbtag))
            raw=read_many(tags)
            actual={tag:parse_value(k,raw[tag]) for k,tag in TAG_MAP.items()}
            after=parse_value("heartbeat",read_one(hbtag));t1=clock_ms()
            if before!=after or actual[hbtag]!=before or not 0<=t1-t0<=100:
                continue
            s=normalize(actual,run_id=run_id,captured_ms=t1,quality="GOOD",source="PLC_BRIDGE")
            validate(s,"PLC_BRIDGE",t1)
            return s
        except (TypeError,ValueError,KeyError,AttributeError,OSError):
            continue
    raise EvidenceError("Could not prove same-scan typed native observation")

def atomic_publish(snapshot,out):
    """Publish complete valid observations only. No partial JSON file."""
    now=int(time.time()*1000)
    validate(snapshot,"PLC_BRIDGE",now)
    p=Path(out);tmp=p.with_name(p.name+"."+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(snapshot,f,allow_nan=False,separators=(",",":"));f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if tmp.exists():tmp.unlink()

def io_envelope(snapshot,*,now_ms=None):
    """Optional local telemetry envelope; no MQTT broker, connection or credentials.
    Purely descriptive data; never use it as an actuator topic."""
    now_ms=int(time.time()*1000) if now_ms is None else now_ms
    age=max(0,now_ms-snapshot["captured_ms"])
    quality="INVALID" if snapshot["captured_ms"]>now_ms+500 else snapshot["quality"]
    if quality=="GOOD" and age>3000:quality="STALE"
    return {"schema":"seiytron.telemetry.v1","training_only":True,"source":snapshot["source"],
            "runtime_id":snapshot["run_id"],"heartbeat":snapshot["heartbeat"],
            "captured_ms":snapshot["captured_ms"],"age_ms":age,"quality":quality,
            "tags":{TAG_MAP[k]:snapshot[k] for k in TAG_MAP}}

LATCH_MAP=dict(zip(TAG_MAP,("GVL_OperationsSnapshot."+f for f in (
    "iState","udiBatchID","iRecipeID","udiSourceHeartbeat","rSimClockSec","rBatchSec",
    "udiFilledUnits","rInput_L","rFilled_L","rReactor_L","rHolding_L","rWaste_L","rMassError_L",
    "rEnergy_kWh","rTemperature_C","rAgitatorRPM","dwActive","dwLatched","xRecipeLocked",
    "xBatchComplete","xPermit","xAck"))))

def read_latched(read_one,read_many,*,run_id,clock_ms=None,max_attempts=3):
    """Optional V3 read-only latched snapshot POU. Require same completed
    sequence and xValid, no PLC output write. Windows compile/test pending."""
    if not 1<=max_attempts<=3:raise ValueError("max_attempts must be 1..3")
    clock_ms=clock_ms or (lambda:int(time.time()*1000));seq="GVL_OperationsSnapshot.udiSeq";valid="GVL_OperationsSnapshot.xValid"
    for _ in range(max_attempts):
        try:
            t0=clock_ms()
            before=parse_value("heartbeat",read_one(seq))
            if before%2 or not parse_value("ack",read_one(valid)):continue
            raw=read_many(tuple(LATCH_MAP.values()))
            actual={TAG_MAP[k]:parse_value(k,raw[tag]) for k,tag in LATCH_MAP.items()}
            after=parse_value("heartbeat",read_one(seq));ok=parse_value("ack",read_one(valid));t1=clock_ms()
            if before!=after or not ok or not 0<=t1-t0<=500:continue
            s=normalize(actual,run_id=run_id,captured_ms=t1,quality="GOOD",source="PLC_BRIDGE")
            validate(s,"PLC_BRIDGE",t1);return s
        except (TypeError,ValueError,KeyError,AttributeError,OSError):continue
    raise EvidenceError("Could not prove coherent native latched snapshot")

class SnapshotPublisher:
    """Suppress unchanged PLC heartbeat instead of refreshing its timestamp.
    The on-disk input file survives collector restarts. No new runtime identity
    is generated by this class and no stale fallback is published."""
    def __init__(self,path):
        self.path=Path(path)
        self.previous=json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else None
    def publish(self,s):
        if self.previous and self.previous["run_id"]==s["run_id"]:
            if s["heartbeat"]<self.previous["heartbeat"]:raise EvidenceError("Native heartbeat regressed")
            if s["heartbeat"]==self.previous["heartbeat"]:
                if {k:v for k,v in s.items() if k!="captured_ms"}!={k:v for k,v in self.previous.items() if k!="captured_ms"}:
                    raise EvidenceError("Same heartbeat changed tag value")
                return "UNCHANGED"
        atomic_publish(s,self.path);self.previous=dict(s);return "PUBLISHED"
