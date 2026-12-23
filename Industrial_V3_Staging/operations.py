"""SEIYTRON offline operations layer. Does not run or write a PLC.

Input contract uses tags from the verified native ST export; only a verified
bridge adapter can establish the origin of real observations. Synthetic test
fixtures live in an entirely separate database mode.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import html
import json
import math
import re
import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager

DEMO_RECIPES = {1: 20, 2: 40, 3: 60}  # litres, each unit 0.5 L
STATES = {0:"IDLE",10:"PRECHECK",20:"CHARGE_A",30:"CHARGE_B",40:"HEATING",
          50:"MIXING",60:"HOLDING",70:"COOLING",80:"TRANSFER",90:"FILLING",
          100:"CLEANING",110:"COMPLETE",120:"PAUSED",900:"ABORTED",990:"FAULT"}
TERMINAL = {110,900,990}
FAULT_BITS = {1:"Simulated valve A fault",2:"Simulated valve B fault",
              4:"Simulated agitator fault",8:"Simulated sensor fault",
              16:"Simulated transfer pump fault",32:"Invalid recipe at start",
              64:"Temperature beyond model fault threshold",
              128:"Model mass deviation beyond 0.05 L",
              256:"Insufficient simulated raw inventory"}
TAG_MAP = {
 "state":"GVL_Visualization.iState", "batch_id":"GVL_Seiytron.udiBatchID",
 "recipe":"GVL_Recipes.iActiveID", "heartbeat":"GVL_Seiytron.udiHeartbeat",
 "sim_sec":"GVL_Visualization.rSimClockSec", "batch_sec":"GVL_Visualization.rBatchSec",
 "filled_units":"GVL_Seiytron.udiFilledUnits", "input_L":"GVL_Seiytron.rTotalInput_L",
 "filled_L":"GVL_Seiytron.rTotalFilled_L", "reactor_L":"GVL_Seiytron.rReactorVolume_L",
 "holding_L":"GVL_Seiytron.rHoldingVolume_L", "waste_L":"GVL_Visualization.rWaste_L",
 "mass_error_L":"GVL_Seiytron.rMassError_L", "energy_kWh":"GVL_Seiytron.rEnergy_kWh",
 "temp_C":"GVL_Seiytron.rTemperature_C", "rpm":"GVL_Seiytron.rAgitatorRPM",
 "fault_active":"GVL_Diagnostics.dwActive", "fault_latched":"GVL_Diagnostics.dwLatched",
 "recipe_locked":"GVL_Recipes.xLocked", "batch_complete":"GVL_Seiytron.xBatchComplete",
 "permit":"GVL_Seiytron.xPermit", "ack":"GVL_Diagnostics.xAcknowledged"}
INTS={"state","batch_id","recipe","heartbeat","filled_units","fault_active","fault_latched"}
BOOLS={"recipe_locked","batch_complete","permit","ack"}
META={"run_id","captured_ms","quality","source"}
MAX_GAP_MS=3000
class EvidenceError(ValueError): pass

def canonical(o):
    return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(o): return hashlib.sha256(canonical(o).encode()).hexdigest()
def utc(ms): return dt.datetime.fromtimestamp(ms/1000,dt.timezone.utc).isoformat()
def valid_id(value):
    return isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",value) is not None
def normalize(raw, *, run_id, captured_ms, quality, source):
    """Convert exact qualified PLC tag dictionary; missing is not a zero."""
    missing=[tag for tag in TAG_MAP.values() if tag not in raw]
    if missing: raise EvidenceError("Missing required tags: "+", ".join(missing))
    return dict({key:raw[tag] for key,tag in TAG_MAP.items()},run_id=run_id,
                captured_ms=captured_ms,quality=quality,source=source)
def validate(s,mode,now_ms):
    if set(s) != set(TAG_MAP)|META: raise EvidenceError("Invalid snapshot keys")
    if not valid_id(s["run_id"]): raise EvidenceError("Invalid runtime identity")
    if s["source"]!=mode: raise EvidenceError("Source/database mode mismatch")
    if s["quality"] not in {"GOOD","STALE","INVALID"}: raise EvidenceError("Invalid quality")
    for k in INTS|{"captured_ms"}:
        if type(s[k]) is not int or not 0<=s[k]<=2**63-1: raise EvidenceError("Invalid integer: "+k)
    for k in BOOLS:
        if type(s[k]) is not bool: raise EvidenceError("Invalid boolean: "+k)
    for k in TAG_MAP.keys()-INTS-BOOLS:
        if type(s[k]) not in (int,float) or not math.isfinite(s[k]): raise EvidenceError("Invalid numeric: "+k)
    if s["state"] not in STATES or s["recipe"] not in (0,1,2,3):
        raise EvidenceError("Unknown state/recipe")
    if any(s[k]<0 for k in ["sim_sec","batch_sec","filled_L","reactor_L","holding_L","waste_L","energy_kWh","rpm","input_L"]):
        raise EvidenceError("Negative process value")
    if s["filled_units"]>120: raise EvidenceError("Outside approved demonstration recipe range")
    if s["heartbeat"]>2**32-1 or max(s["fault_active"],s["fault_latched"])>2**32-1:
        raise EvidenceError("PLC unsigned value out of range")
    if s["captured_ms"]>now_ms+500: raise EvidenceError("Future-dated evidence")
    if s["quality"]=="GOOD" and now_ms-s["captured_ms"]>MAX_GAP_MS:
        raise EvidenceError("Expired observation cannot be considered GOOD")

SCHEMA="""
CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS samples(
 run_id TEXT NOT NULL, heartbeat INTEGER NOT NULL, captured_ms INTEGER NOT NULL,
 batch_id INTEGER NOT NULL, state INTEGER NOT NULL, quality TEXT NOT NULL,
 payload TEXT NOT NULL, fingerprint TEXT NOT NULL,
 PRIMARY KEY(run_id,heartbeat));
CREATE TABLE IF NOT EXISTS batches(
 run_id TEXT NOT NULL, batch_id INTEGER NOT NULL, recipe INTEGER NOT NULL,
 first_ms INTEGER NOT NULL, last_ms INTEGER NOT NULL, terminal_state INTEGER,
 eligible INTEGER NOT NULL DEFAULT 0, hold_reason TEXT NOT NULL DEFAULT 'In progress',
 gap INTEGER NOT NULL DEFAULT 0, fault_seen INTEGER NOT NULL DEFAULT 0,
 started INTEGER NOT NULL, disposition TEXT NOT NULL DEFAULT 'HOLD', terminal_payload TEXT,
 PRIMARY KEY(run_id,batch_id));
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, batch_id INTEGER NOT NULL,
 at_ms INTEGER NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS units(
 serial TEXT PRIMARY KEY, run_id TEXT NOT NULL, batch_id INTEGER NOT NULL,
 shipment_id TEXT, FOREIGN KEY(run_id,batch_id) REFERENCES batches(run_id,batch_id));
CREATE TABLE IF NOT EXISTS shipments(
 shipment_id TEXT PRIMARY KEY, run_id TEXT NOT NULL,batch_id INTEGER NOT NULL,
 dealer TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>0), at_ms INTEGER NOT NULL,
 FOREIGN KEY(run_id,batch_id) REFERENCES batches(run_id,batch_id));
CREATE INDEX IF NOT EXISTS sample_batch ON samples(run_id,batch_id,captured_ms);
CREATE INDEX IF NOT EXISTS event_batch ON events(run_id,batch_id,id);
"""
class Ledger:
    def __init__(self,path,*,mode):
        if mode not in ("PLC_BRIDGE","SYNTHETIC_FIXTURE"): raise EvidenceError("Explicit source mode required")
        self.mode=mode
        self.db=sqlite3.connect(str(path),timeout=5,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        try:
            with self.tx():
                row=self.db.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
                if row and row[0]!=mode: raise EvidenceError("Database mode mismatch")
                self.db.execute("INSERT OR IGNORE INTO metadata VALUES('mode',?)",(mode,))
        except BaseException:
            self.db.close()
            raise
    def close(self): self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try: yield
        except BaseException: self.db.rollback(); raise
        else: self.db.commit()
    def _event(self,run,batch,ms,kind,detail):
        self.db.execute("INSERT INTO events(run_id,batch_id,at_ms,kind,detail) VALUES(?,?,?,?,?)",
                        (run,batch,ms,kind,canonical(detail)))
    def _batch(self,run,batch):
        b=self.db.execute("SELECT * FROM batches WHERE run_id=? AND batch_id=?",(run,batch)).fetchone()
        if not b: raise EvidenceError("Unknown batch")
        return b
    def ingest(self,s,*,now_ms=None):
        now_ms=int(time.time()*1000) if now_ms is None else now_ms
        validate(s,self.mode,now_ms)
        run,batch,hb,ms,st=(s[k] for k in ("run_id","batch_id","heartbeat","captured_ms","state"))
        d=digest(s)
        with self.tx():
            duplicate=self.db.execute("SELECT fingerprint FROM samples WHERE run_id=? AND heartbeat=?",(run,hb)).fetchone()
            if duplicate:
                if duplicate[0]!=d: raise EvidenceError("Conflicting duplicate heartbeat")
                return "DUPLICATE"
            prev=self.db.execute("SELECT * FROM samples WHERE run_id=? ORDER BY heartbeat DESC LIMIT 1",(run,)).fetchone()
            if prev and (hb<=prev["heartbeat"] or ms<=prev["captured_ms"]):
                raise EvidenceError("Out-of-order sample or restarted PLC: assign new observed runtime ID")
            old=json.loads(prev["payload"]) if prev else None
            if old and (s["sim_sec"]<old["sim_sec"] or batch<old["batch_id"]):
                raise EvidenceError("PLC counter reset: assign new observed runtime ID")
            gap=bool(prev and (ms-prev["captured_ms"]>MAX_GAP_MS or prev["quality"]!="GOOD")) or s["quality"]!="GOOD"
            self.db.execute("INSERT INTO samples VALUES(?,?,?,?,?,?,?,?)",(run,hb,ms,batch,st,s["quality"],canonical(s),d))
            if old and (batch!=old["batch_id"] or st==0):
                # If previous batch vanished before terminal evidence, never release it.
                self.db.execute("UPDATE batches SET gap=1,hold_reason='Missing terminal observation' WHERE run_id=? AND batch_id=? AND terminal_state IS NULL",(run,old["batch_id"]))
            if batch==0 or st==0:
                if old is None or st!=old["state"]: self._event(run,batch,ms,"STATE",{"to":STATES[st],"heartbeat":hb})
                return "RECORDED"
            row=self.db.execute("SELECT * FROM batches WHERE run_id=? AND batch_id=?",(run,batch)).fetchone()
            if row is None:
                started=bool(old and old["state"]==0 and batch==old["batch_id"]+1
                             and 10<=st<=100 and s["recipe_locked"] and not gap)
                self.db.execute("""INSERT INTO batches(run_id,batch_id,recipe,first_ms,last_ms,started,gap,fault_seen)
                                VALUES(?,?,?,?,?,?,?,?)""",(run,batch,s["recipe"],ms,ms,int(started),int(gap),int(bool(s["fault_latched"] or s["fault_active"]))))
                self._event(run,batch,ms,"BATCH_OBSERVED",{"start_verified":started,"heartbeat":hb})
                row=self._batch(run,batch)
            if row["terminal_state"] is not None:
                # Retain every sample; terminal record stays immutable. Contradictory
                # terminal quantities block release/continued shipment, not rewrite evidence.
                t=json.loads(row["terminal_payload"])
                if st==row["terminal_state"] and any(s[k]!=t[k] for k in ("recipe","filled_units","input_L","filled_L","mass_error_L")):
                    self.db.execute("UPDATE batches SET eligible=0,hold_reason='Conflicting terminal evidence',disposition=CASE WHEN disposition='RELEASED' THEN 'REVIEW_REQUIRED' ELSE disposition END WHERE run_id=? AND batch_id=?",(run,batch))
                    self._event(run,batch,ms,"TERMINAL_CONTRADICTION",{"heartbeat":hb,"first_heartbeat":t["heartbeat"]})
                return "RECORDED"
            gap=gap or s["recipe"]!=row["recipe"] or not s["recipe_locked"]
            if old and batch==old["batch_id"] and (s["filled_units"]<old["filled_units"] or s["input_L"]+0.001<old["input_L"]):
                gap=True
            fault=bool(s["fault_active"] or s["fault_latched"] or st in (900,990))
            self.db.execute("UPDATE batches SET last_ms=?,gap=MAX(gap,?),fault_seen=MAX(fault_seen,?) WHERE run_id=? AND batch_id=?",
                            (ms,int(gap),int(fault),run,batch))
            if gap: self._event(run,batch,ms,"EVIDENCE_GAP",{"heartbeat":hb})
            if old is None or old["state"]!=st or old["batch_id"]!=batch:
                self._event(run,batch,ms,"STATE",{"to":STATES[st],"heartbeat":hb})
            if old is None or any(s[k]!=old[k] for k in ("fault_active","fault_latched","ack")):
                self._event(run,batch,ms,"ALARM_OBSERVATION",{"active":s["fault_active"],"latched":s["fault_latched"],"ack":s["ack"],"heartbeat":hb})
            if st in TERMINAL:
                row=self._batch(run,batch)
                issues=[]
                if st!=110 or not s["batch_complete"]: issues.append("PLC did not report completed batch")
                if not row["started"]: issues.append("Start not continuously observed")
                if row["gap"]: issues.append("Missing, stale, inconsistent or unlocked observations")
                if row["fault_seen"]: issues.append("Fault or abort observed")
                expected=DEMO_RECIPES.get(row["recipe"])
                if not expected or s["filled_units"]!=expected*2 or abs(s["input_L"]-expected)>0.05 or abs(s["filled_L"]-expected)>0.05:
                    issues.append("Recipe/count/volume mismatch")
                measured=s["input_L"]-sum(s[k] for k in ("filled_L","reactor_L","holding_L","waste_L"))
                if abs(s["mass_error_L"])>0.05 or abs(measured)>0.05 or abs(measured-s["mass_error_L"])>0.05:
                    issues.append("Model mass balance mismatch")
                if max(s["reactor_L"],s["holding_L"],s["waste_L"])>0.05:
                    issues.append("Remaining material or waste")
                self.db.execute("""UPDATE batches SET terminal_state=?,eligible=?,hold_reason=?,terminal_payload=?
                                WHERE run_id=? AND batch_id=?""",(st,int(not issues),"; ".join(issues) if issues else "Awaiting simulated QA review",canonical(s),run,batch))
                self._event(run,batch,ms,"TERMINAL",{"state":STATES[st],"eligible":not issues,"issues":issues,"heartbeat":hb})
            return "RECORDED"
    def note_input_gap(self,*,reason="Collector rejected or could not read input",now_ms=None):
        """Record a transport failure against the latest known in-progress batch.
        No fabricated sample or stale PLC tag is inserted. One event per active
        batch's first observed transport gap prevents log flooding.
        """
        now_ms=int(time.time()*1000) if now_ms is None else now_ms
        with self.tx():
            row=self.db.execute("SELECT run_id,batch_id,state FROM samples ORDER BY captured_ms DESC,rowid DESC LIMIT 1").fetchone()
            if not row or row["state"]==0:return False
            b=self.db.execute("SELECT gap,terminal_state FROM batches WHERE run_id=? AND batch_id=?",(row["run_id"],row["batch_id"])).fetchone()
            if not b or b["terminal_state"] is not None or b["gap"]:return False
            self.db.execute("UPDATE batches SET gap=1,hold_reason='Transport evidence gap' WHERE run_id=? AND batch_id=?",(row["run_id"],row["batch_id"]))
            self._event(row["run_id"],row["batch_id"],now_ms,"INPUT_GAP",{"reason":str(reason)[:180]})
            return True
    def release(self,run,batch,*,reviewer,now_ms=None):
        if not valid_id(reviewer) or not reviewer.startswith("DEMO-"): raise EvidenceError("Use fictional reviewer identifier")
        ms=int(time.time()*1000) if now_ms is None else now_ms
        with self.tx():
            b=self._batch(run,batch)
            if b["disposition"]=="RELEASED": return "DUPLICATE"
            if not b["eligible"] or b["terminal_state"]!=110: raise EvidenceError("Batch held: "+b["hold_reason"])
            t=json.loads(b["terminal_payload"])
            # Full runtime identity encoded deterministically; no real GTIN/serial scheme.
            for i in range(1,t["filled_units"]+1):
                serial=f"DEMO-{hashlib.sha256(run.encode()).hexdigest()[:24]}-{batch}-{i:03d}"
                self.db.execute("INSERT INTO units(serial,run_id,batch_id) VALUES(?,?,?)",(serial,run,batch))
            self.db.execute("UPDATE batches SET disposition='RELEASED',hold_reason='' WHERE run_id=? AND batch_id=?",(run,batch))
            self._event(run,batch,ms,"SIMULATED_QA_RELEASE",{"reviewer":reviewer,"units":t["filled_units"]})
            return "RELEASED"
    def dispatch(self,run,batch,*,shipment_id,dealer,qty,now_ms=None):
        if not valid_id(shipment_id) or not valid_id(dealer) or not dealer.startswith("DEMO-") or type(qty) is not int or not 1<=qty<=120:
            raise EvidenceError("Use fictional dealer and valid positive quantity")
        ms=int(time.time()*1000) if now_ms is None else now_ms
        with self.tx():
            old=self.db.execute("SELECT * FROM shipments WHERE shipment_id=?",(shipment_id,)).fetchone()
            if old:
                if (old["run_id"],old["batch_id"],old["dealer"],old["qty"])!=(run,batch,dealer,qty):
                    raise EvidenceError("Conflicting duplicate shipment")
                return "DUPLICATE"
            if self._batch(run,batch)["disposition"]!="RELEASED": raise EvidenceError("QA hold prevents dispatch")
            units=self.db.execute("SELECT serial FROM units WHERE run_id=? AND batch_id=? AND shipment_id IS NULL ORDER BY serial LIMIT ?",(run,batch,qty)).fetchall()
            if len(units)!=qty: raise EvidenceError("Insufficient released units")
            self.db.execute("INSERT INTO shipments VALUES(?,?,?,?,?,?)",(shipment_id,run,batch,dealer,qty,ms))
            self.db.executemany("UPDATE units SET shipment_id=? WHERE serial=?",[(shipment_id,r["serial"]) for r in units])
            self._event(run,batch,ms,"SIMULATED_DISPATCH",{"shipment":shipment_id,"dealer":dealer,"qty":qty})
            return "DISPATCHED"
    def trace_serial(self,serial):
        row=self.db.execute("""SELECT u.*,s.dealer,s.qty AS shipment_qty FROM units u LEFT JOIN shipments s
                            ON u.shipment_id=s.shipment_id WHERE serial=?""",(serial,)).fetchone()
        if not row: raise EvidenceError("Unknown training serial")
        return dict(row)
    def overview(self,run,batch):
        b=dict(self._batch(run,batch))
        b["terminal"]=json.loads(b.pop("terminal_payload") or "null")
        event=[]
        for r in self.db.execute("SELECT * FROM events WHERE run_id=? AND batch_id=? ORDER BY id",(run,batch)):
            e=dict(r);e["detail"]=json.loads(e["detail"]);event.append(e)
        labels=[dict(r) for r in self.db.execute("SELECT serial,shipment_id FROM units WHERE run_id=? AND batch_id=? ORDER BY serial",(run,batch))]
        shipments=[dict(r) for r in self.db.execute("SELECT * FROM shipments WHERE run_id=? AND batch_id=? ORDER BY shipment_id",(run,batch))]
        terminal=b["terminal"]
        m={"observed_samples":self.db.execute("SELECT COUNT(*) FROM samples WHERE run_id=? AND batch_id=?",(run,batch)).fetchone()[0],
           "released_units":len(labels),"dispatched":sum(s["qty"] for s in shipments),
           "available":sum(x["shipment_id"] is None for x in labels)}
        if terminal:
            m["units_per_sim_hour"]=terminal["filled_units"]*3600/terminal["batch_sec"] if terminal["batch_sec"]>0 else None
            m["model_kWh_per_unit"]=terminal["energy_kWh"]/terminal["filled_units"] if terminal["filled_units"] else None
        body={"source_mode":self.mode,"training_only":True,"batch":b,"metrics":m,"events":event,"labels":labels,"shipments":shipments}
        return {**body,"report_sha256":digest(body)}
    def diagnose(self,run,batch,*,now_ms=None):
        now_ms=int(time.time()*1000) if now_ms is None else now_ms
        row=self.db.execute("SELECT payload FROM samples WHERE run_id=? AND batch_id=? ORDER BY heartbeat DESC LIMIT 1",(run,batch)).fetchone()
        if not row: return {"status":"NO_EVIDENCE","reasons":[]}
        s=json.loads(row[0]); mask=s["fault_active"]|s["fault_latched"]
        reasons=[v for k,v in FAULT_BITS.items() if mask&k]
        unknown=mask&~sum(FAULT_BITS)
        return {"status":"STALE_OR_INVALID" if s["quality"]!="GOOD" or now_ms-s["captured_ms"]>MAX_GAP_MS else "OBSERVED_RULE",
                "heartbeat":s["heartbeat"],"state":STATES[s["state"]],"captured_ms":s["captured_ms"],
                "reasons":reasons,"unknown_bits":unknown,"permit":s["permit"],
                "note":"Rule interpretation of captured tags; not a predictive diagnosis or an authorization to operate."}

def report_html(r):
    """Self-contained printable EBR. Deliberately no externally hosted assets."""
    e=lambda x:html.escape(str(x))
    b=r["batch"];m=r["metrics"];t=b["terminal"] or {}
    pairs=lambda d:"".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k,v in d.items())
    return "<!doctype html><html lang='en'><meta charset='utf-8'><title>SEIYTRON batch record</title><style>body{font:14px system-ui;max-width:900px;margin:2rem auto;color:#183b38}h1{color:#00796b}table{border-collapse:collapse;width:100%;margin-bottom:1.5rem}th,td{border:1px solid #cadbd5;padding:7px;text-align:left;overflow-wrap:anywhere}th{background:#eff7f2}small{overflow-wrap:anywhere}@media print{body{margin:0}tr{break-inside:avoid}}</style><h1>SEIYTRON | Electronic batch record (demo)</h1><p>Academic inert-liquid simulation. Training only; no real drug, GTIN, regulated release or shipment.</p><h2>Record identity</h2><table>"+pairs({"Source":r["source_mode"],"Runtime":b["run_id"],"Batch":b["batch_id"],"Recipe":b["recipe"],"UTC first":utc(b["first_ms"]),"UTC last":utc(b["last_ms"]),"Disposition":b["disposition"],"Hold reason":b["hold_reason"]})+"</table><h2>Observed terminal process data</h2><table>"+pairs(t or {"Status":"No terminal sample recorded"})+"</table><h2>Reconciled metrics</h2><table>"+pairs(m)+"</table><h2>Event evidence</h2><table>"+pairs({str(x["id"])+" "+x["kind"]:canonical(x["detail"]) for x in r["events"]})+"</table><h2>Fictional shipments</h2><table>"+pairs({x["shipment_id"]:f"{x['dealer']} | {x['qty']} units" for x in r["shipments"]})+"</table><h2>Training labels</h2><table>"+pairs({x["serial"]:x["shipment_id"] or "Available (demo)" for x in r["labels"]})+"</table><small>Report SHA-256: "+e(r["report_sha256"])+"</small></html>"
