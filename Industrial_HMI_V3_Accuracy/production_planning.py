"""SEIYTRON inert-liquid planning; simulation only, no PLC writes."""
from contextlib import contextmanager
import json
import math
import sqlite3
import time
import uuid

RECIPES = {1: (40, 20), 2: (80, 40), 3: (120, 60)}
MAX_UNITS = 12000
MAX_AGE_MS = 3000
TOL = .002

class PlanningError(ValueError):
    pass

def catalog():
    return {"products": [
        {"sku": f"SIM-{i:03d}", "name": f"Inert Training Product {i:02d}",
         "default_recipe": (i-1)%3+1, "recipe_units": RECIPES[(i-1)%3+1][0],
         "model": "inert A/B 60:40; 0.5 L/unit"}
        for i in range(1,51)]}

def _number(value, key):
    if isinstance(value, bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise PlanningError(f"Invalid native {key}")
    return value

def _snapshot(data, now_ms=None):
    if not isinstance(data,dict) or data.get("connected") is not True or data.get("running")!="run" or data.get("source")!="CODESYS IDE built-in simulator":
        raise PlanningError("PLC not connected")
    c, v = data.get("coherent"), data.get("values")
    if not isinstance(c,dict) or not isinstance(v,dict):
        raise PlanningError("Missing coherent native state")
    if c.get("quality") != "GOOD" or c.get("source") != "PLC_BRIDGE":
        raise PlanningError("Native quality not GOOD")
    session = data.get("session")
    if not isinstance(session,str) or not session or c.get("run_id") != session:
        raise PlanningError("Runtime identity mismatch")
    now = time.time()*1000 if now_ms is None else now_ms
    capture = _number(c.get("captured_ms"),"capture time")
    if abs(_number(data.get("ts"),"outer timestamp")*1000-capture)>1 or not 0 <= now-capture <= MAX_AGE_MS:
        raise PlanningError("Native data stale")
    sequence = data.get("native_latch_sequence")
    if type(sequence) is not int or sequence <= 0 or sequence % 2:
        raise PlanningError("Invalid native latch sequence")
    if not 0 <= _number(data.get("native_read_ms"),"read duration") <= 800:
        raise PlanningError("Native read too slow")
    for key in ("heartbeat","state","batch_id"):
        if type(c.get(key)) is not int or c[key] < 0 or v.get(key) != c[key]:
            raise PlanningError(f"Native {key} mismatch")
    for key in ("raw_a","raw_b"):
        if _number(v.get(key),key)<0:
            raise PlanningError("Invalid raw material stock")
    return c,v,session

def _idle(c,v):
    if c["state"] != 0 or c.get("recipe_locked") is not False or v.get("recipe_locked") is not False:
        raise PlanningError("PLC must be idle and recipe unlocked")
    if c.get("fault_active") != 0 or c.get("fault_latched") != 0:
        raise PlanningError("PLC fault present")

def _spec(sku,target):
    product = next((p for p in catalog()["products"] if p["sku"] == sku),None)
    if product is None:
        raise PlanningError("Unknown fictional SKU")
    if type(target) is not int or not 40<=target<=MAX_UNITS or target%40:
        raise PlanningError(f"Target must be an integer multiple of 40, between 40 and {MAX_UNITS}")
    n=target
    batches=[]
    for recipe,(units,litres) in sorted(RECIPES.items(),reverse=True):
        while n>=units:
            batches.append({"recipe":recipe,"units":units,"litres":litres})
            n-=units
    return {"sku":sku,"name":product["name"],"target_units":target,
            "required_a_L":target*3/10,"required_b_L":target*2/10,"batches":batches}

class ProductionPlanner:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        with self._transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS production_plan (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS production_plan_archive (plan_id TEXT PRIMARY KEY, archived_ms INTEGER NOT NULL, reason TEXT NOT NULL, payload TEXT NOT NULL, native_evidence TEXT NOT NULL, status TEXT NOT NULL)")

    @contextmanager
    def _transaction(self):
        db=sqlite3.connect(self.db_path,timeout=4)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _read(db):
        row=db.execute("SELECT payload FROM production_plan WHERE id=1").fetchone()
        return json.loads(row[0]) if row else None

    @staticmethod
    def _write(db,plan):
        db.execute("INSERT OR REPLACE INTO production_plan VALUES (1,?)",(json.dumps(plan,allow_nan=False),))

    def preview(self,sku,target_units,state,*,now_ms=None):
        spec=_spec(sku,target_units)
        result={**spec,"available_a_L":None,"available_b_L":None,"can_lock":False,"reason":None}
        try:
            c,v,_=_snapshot(state,now_ms)
            result.update(available_a_L=v["raw_a"],available_b_L=v["raw_b"])
            _idle(c,v)
            if v["raw_a"]<spec["required_a_L"] or v["raw_b"]<spec["required_b_L"]:
                raise PlanningError("Insufficient actual inert material inventory")
            with self._transaction() as db:
                if self._read(db):
                    raise PlanningError("A plan is already locked")
            result["can_lock"]=True
        except PlanningError as exc:
            result["reason"]=str(exc)
        return result

    def lock(self,sku,target_units,state,*,now_ms=None):
        spec=_spec(sku,target_units)
        c,v,session=_snapshot(state,now_ms)
        _idle(c,v)
        if v["raw_a"]<spec["required_a_L"] or v["raw_b"]<spec["required_b_L"]:
            raise PlanningError("Insufficient actual inert material inventory")
        with self._transaction() as db:
            if self._read(db):
                raise PlanningError("A plan is already locked")
            plan={**spec,"id":uuid.uuid4().hex,"runtime":session,
                  "last_batch_id":c["batch_id"],"active_batch_id":None,
                  "completed_batches":[],"hold_reason":None}
            self._write(db,plan)
        return self._status(plan,state,now_ms)

    def unlock(self,state,*,now_ms=None):
        c,v,session=_snapshot(state,now_ms)
        _idle(c,v)
        with self._transaction() as db:
            plan=self._read(db)
            if plan and plan["active_batch_id"] is not None:
                raise PlanningError("Active batch not reconciled")
            if plan and plan["runtime"]!=session:
                raise PlanningError("Runtime changed; plan requires reconciliation")
            if plan and c["batch_id"]!=plan["last_batch_id"]:
                raise PlanningError("Unobserved batch activity")
            if plan:
                done=sum(b["units"] for b in plan["completed_batches"])
                final_status="COMPLETED" if done==plan["target_units"] else "UNLOCKED_INCOMPLETE"
                evidence={"run_id":session,"batch_id":c["batch_id"],"heartbeat":c["heartbeat"],"native_locked":v.get("plan_locked"),
                          "credited_units":done,"actual_state":c["state"]}
                db.execute("INSERT INTO production_plan_archive VALUES (?,?,?,?,?,?)",
                    (plan["id"],int(time.time()*1000),"Normal operator unlock",json.dumps(plan,allow_nan=False),json.dumps(evidence,allow_nan=False),final_status))
            db.execute("DELETE FROM production_plan WHERE id=1")
        return self._status(None,state,now_ms)

    def _status(self,p,state=None,now_ms=None):
        done=sum(b["units"] for b in p["completed_batches"]) if p else 0
        remaining=p["target_units"]-done if p else 0
        nxt=p["batches"][len(p["completed_batches"])]["recipe"] if p and remaining else None
        can_unlock=False
        if p and p["active_batch_id"] is None:
            try:
                c,v,s=_snapshot(state,now_ms)
                _idle(c,v)
                can_unlock=(s==p["runtime"] and c["batch_id"]==p["last_batch_id"])
            except PlanningError:
                pass
        return {"locked":bool(p),"plan":p,"completed_units":done,"remaining_units":remaining,
                "next_recipe":nxt,"hold_reason":p["hold_reason"] if p else None,"can_unlock":can_unlock}

    def status(self,state=None,*,now_ms=None):
        with self._transaction() as db:
            p=self._read(db)
        return self._status(p,state,now_ms)

    def mark_hold(self,reason):
        if not isinstance(reason,str) or not reason:
            raise PlanningError("Hold reason required")
        with self._transaction() as db:
            p=self._read(db)
            if p:
                p["hold_reason"]=reason
                self._write(db,p)

    def archive_history(self):
        with self._transaction() as db:
            rows=db.execute("SELECT plan_id,archived_ms,reason,payload,status FROM production_plan_archive ORDER BY archived_ms DESC, plan_id LIMIT 20").fetchall()
        entries=[]
        for plan_id,ts,reason,raw,status in rows:
            p=json.loads(raw);entries.append({"id":plan_id,"archived_ms":ts,"reason":reason,"status":status,"sku":p["sku"],"run_id":p["runtime"],
               "target_units":p["target_units"],"credited_units":sum(b["units"] for b in p["completed_batches"])})
        return {"entries":entries,"limit":20,"qualification":"Simulation plan history; no physical manufacturing or QA release claim"}
    def prepare_abandon(self,reason,state):
        """Preserve a held plan before asking the PLC to unlock; never credit unverified units."""
        c,v,runtime=_snapshot(state)
        _idle(c,v)
        if not isinstance(reason,str) or not 5<=len(reason.strip())<=180:
            raise PlanningError("Provide an explicit 5–180 character reason")
        with self._transaction() as db:
            p=self._read(db)
            if not p:raise PlanningError("No plan to archive")
            evidence={"run_id":runtime,"batch_id":c["batch_id"],"heartbeat":c["heartbeat"],
                      "native_locked":v.get("plan_locked"),"native_completed":v.get("plan_completed_units"),
                      "native_remaining":v.get("plan_remaining_units"),"actual_state":c["state"]}
            db.execute("INSERT OR IGNORE INTO production_plan_archive VALUES (?,?,?,?,?,?)",
                (p["id"],int(time.time()*1000),reason.strip(),json.dumps(p,allow_nan=False),json.dumps(evidence,allow_nan=False),"PENDING_NATIVE_UNLOCK"))
            return p["id"]

    def finish_abandon(self,plan_id,state):
        c,v,_=_snapshot(state)
        _idle(c,v)
        if v.get("plan_locked") is not False:raise PlanningError("Native unlock not confirmed")
        with self._transaction() as db:
            p=self._read(db)
            if not p or p["id"]!=plan_id:raise PlanningError("Plan identity changed")
            row=db.execute("SELECT status FROM production_plan_archive WHERE plan_id=?",(plan_id,)).fetchone()
            if not row or row[0]!="PENDING_NATIVE_UNLOCK":raise PlanningError("Archived plan evidence missing")
            db.execute("UPDATE production_plan_archive SET status='ABANDONED_UNCREDITED' WHERE plan_id=?",(plan_id,))
            db.execute("DELETE FROM production_plan WHERE id=1")
        return self._status(None,state)

    def guard_start(self,state,*,now_ms=None):
        """Read-only validation before an explicit operator START; no command emitted."""
        with self._transaction() as db:
            p=self._read(db)
        if not p:
            return True
        c,v,s=_snapshot(state,now_ms)
        _idle(c,v)
        if p["runtime"]!=s or p["hold_reason"] or p["active_batch_id"] is not None or c["batch_id"]!=p["last_batch_id"]:
            raise PlanningError("Plan requires reconciliation before START")
        index=len(p["completed_batches"])
        if index>=len(p["batches"]):
            raise PlanningError("Production target reached")
        next_batch=p["batches"][index]
        if v.get("selected_recipe")!=next_batch["recipe"]:
            raise PlanningError(f"Select native recipe {next_batch['recipe']} before START")
        if v["raw_a"]<next_batch["units"]*3/10 or v["raw_b"]<next_batch["units"]*2/10:
            raise PlanningError("Insufficient actual inert material inventory for next batch")
        return True

    def observe(self,state,*,now_ms=None):
        """Reconcile fresh native evidence; never generate or infer new production."""
        with self._transaction() as db:
            p=self._read(db)
            if not p:
                return self._status(None,state,now_ms)
            try:
                c,v,s=_snapshot(state,now_ms)
            except PlanningError:
                return self._status(p,state,now_ms)
            if s!=p["runtime"]:
                p["hold_reason"]="Runtime changed; manual reconciliation required"
            elif c["batch_id"]<p["last_batch_id"] or c["batch_id"]>p["last_batch_id"]+1:
                p["hold_reason"]="Unexpected native batch identity"
            elif c["batch_id"]==p["last_batch_id"]+1:
                i=len(p["completed_batches"])
                if i>=len(p["batches"]):
                    p["hold_reason"]="Unexpected batch beyond production target"
                else:
                    expected=p["batches"][i]
                    if c.get("recipe")!=expected["recipe"]:
                        p["hold_reason"]="Unexpected native recipe"
                    elif c["state"] in (900,990):
                        p["hold_reason"]="Native abort or fault; no units credited"
                        p["last_batch_id"]=c["batch_id"]
                        p["active_batch_id"]=None
                    elif (10<=c["state"]<=100 or c["state"]==120) and c.get("recipe_locked") is True:
                        p["active_batch_id"]=c["batch_id"]
                        if c.get("fault_active")!=0 or c.get("fault_latched")!=0:
                            p["hold_reason"]="Native fault during batch"
                    elif c["state"]==110:
                        try:
                            self._verify_terminal(c,v,p,expected)
                        except PlanningError as exc:
                            p["hold_reason"]=p["hold_reason"] or str(exc)
                        else:
                            p["completed_batches"].append({**expected,"batch_id":c["batch_id"],"runtime":s,
                                "heartbeat":c["heartbeat"],"captured_ms":c["captured_ms"]})
                        p["last_batch_id"]=c["batch_id"]
                        p["active_batch_id"]=None
                    elif c["state"]==0:
                        p["hold_reason"]="Batch aborted or unobserved terminal; no units credited"
                        p["last_batch_id"]=c["batch_id"]
                        p["active_batch_id"]=None
            self._write(db,p)
        return self._status(p,state,now_ms)

    @staticmethod
    def _verify_terminal(c,v,p,expected):
        if p["hold_reason"] or p["active_batch_id"]!=c["batch_id"]:
            raise PlanningError("No uninterrupted observed active batch for completion")
        if c.get("batch_complete") is not True or c.get("fault_active")!=0 or c.get("fault_latched")!=0:
            raise PlanningError("Native terminal completion/fault evidence invalid")
        if type(c.get("filled_units")) is not int or c.get("filled_units")!=expected["units"] or v.get("bottles") != c["filled_units"] or v.get("active_recipe") != c["recipe"]:
            raise PlanningError("Native filled unit count mismatch")
        for k,want in (("input_L",expected["litres"]),("filled_L",expected["litres"]),
                       ("reactor_L",0),("holding_L",0),("waste_L",0),("mass_error_L",0)):
            if abs(_number(c.get(k),k)-want)>TOL:
                raise PlanningError(f"Native terminal {k} mismatch")

