"""SEIYTRON local supervisor adapter; native access only via injected protected mailbox."""
import json
import math
import sqlite3
from contextlib import closing
import threading
import time

from production_planning import PlanningError, _snapshot, _idle, catalog, TOL

class ProductionService:
    def __init__(self, planner, state_getter, queue_native, ledger_db):
        self.planner = planner
        self.state_getter = state_getter
        self.queue_native = queue_native
        self.ledger_db = str(ledger_db)
        self._mutex = threading.RLock()
        self.timeout = 10.0
        self.poll_interval = .08

    def catalog(self):
        return catalog()

    @staticmethod
    def _native(state):
        c,v,s = _snapshot(state)
        fields = {}
        for key in ("plan_locked","plan_hold"):
            if type(v.get(key)) is not bool:
                raise PlanningError(f"Missing native {key}")
            fields[key] = v[key]
        for key in ("plan_target_units","plan_completed_units","plan_remaining_units",
                    "plan_next_recipe","plan_reason","stock_result"):
            if type(v.get(key)) is not int or v[key] < 0:
                raise PlanningError(f"Missing native {key}")
            fields[key] = v[key]
        if fields["plan_next_recipe"] not in (0,1,2,3):
            raise PlanningError("Invalid native next recipe")
        if fields["plan_locked"] and fields["plan_completed_units"]+fields["plan_remaining_units"]!=fields["plan_target_units"]:
            raise PlanningError("Native plan count mismatch")
        return c,v,s,fields

    def _status(self,state):
        result=self.planner.status(state)
        try:
            _,_,_,n=self._native(state)
            result["native"]=n
            sync=result["locked"]==n["plan_locked"]
            if result["locked"] and n["plan_locked"]:
                sync=(result["plan"]["target_units"]==n["plan_target_units"] and
                      result["completed_units"]==n["plan_completed_units"] and
                      result["remaining_units"]==n["plan_remaining_units"] and
                      (result["next_recipe"] or 0)==n["plan_next_recipe"])
            result["synchronized"]=sync
            if not sync:
                result["can_unlock"]=False
                result["hold_reason"]=result["hold_reason"] or "Native/supervisor plan disagreement; reconciliation required"
            if n["plan_hold"]:
                result["hold_reason"]=result["hold_reason"] or f"Native plan hold; reason {n['plan_reason']}"
        except PlanningError as exc:
            result.update(native=None,synchronized=False,can_unlock=False)
            result["hold_reason"]=result["hold_reason"] or str(exc)
        return result

    def status(self):
        with self._mutex:
            return self._status(self.state_getter())

    def preview(self,sku,target_units):
        with self._mutex:
            state=self.state_getter()
            result=self.planner.preview(sku,target_units,state)
            try:
                _,_,_,n=self._native(state)
                if n["plan_locked"] or n["plan_hold"]:
                    raise PlanningError("Native plan locked or held")
            except PlanningError as exc:
                result.update(can_lock=False,reason=str(exc))
            return result

    def _wait_ack(self,action,value,predicate):
        cid=self.queue_native(action,value)
        if not isinstance(cid,str) or not cid:
            raise PlanningError("Protected mailbox returned no command id")
        end=time.monotonic()+min(max(self.timeout,0),10.0)
        seen_ack=False
        while True:
            state=self.state_getter()
            try:
                c,v,s,n=self._native(state)
            except PlanningError:
                pass
            else:
                ack=state.get("ack")
                if isinstance(ack,dict) and ack.get("id")==cid:
                    if ack.get("action")!=action:
                        raise PlanningError("Native acknowledgement action mismatch")
                    if ack.get("ok") is not True:
                        raise PlanningError("Native command rejected")
                    seen_ack=True
                if seen_ack and predicate(c,v,s,n):
                    return state
            if time.monotonic()>=end:
                raise PlanningError("Native acknowledgement/readback not verified; inspect actual PLC status before retry")
            time.sleep(min(self.poll_interval,max(0,end-time.monotonic())))

    def lock(self,sku,target_units):
        with self._mutex:
            before=self.state_getter()
            c,v,s,n=self._native(before)
            _idle(c,v)
            p=self.planner.preview(sku,target_units,before)
            if not p["can_lock"] or n["plan_locked"] or n["plan_hold"]:
                raise PlanningError(p["reason"] or "Native plan already locked/held")
            expected=p["batches"][0]["recipe"]
            state=self._wait_ack("plan_lock",target_units,
                lambda c,v,r,n: r==s and c["state"]==0 and c["batch_id"]==before["coherent"]["batch_id"] and
                    n["plan_locked"] and not n["plan_hold"] and n["plan_reason"]==0 and
                    n["plan_target_units"]==target_units and n["plan_completed_units"]==0 and
                    n["plan_remaining_units"]==target_units and n["plan_next_recipe"]==expected)
            self.planner.lock(sku,target_units,state)
            return self._status(state)

    def unlock(self):
        with self._mutex:
            before=self.state_getter()
            c,v,s,n=self._native(before)
            result=self._status(before)
            _idle(c,v)
            if not result["locked"] or not result["can_unlock"] or not result["synchronized"] or result["hold_reason"] or n["plan_hold"]:
                raise PlanningError("Supervisor/native plan cannot safely unlock")
            bid=c["batch_id"]
            state=self._wait_ack("plan_unlock",None,
                lambda c,v,r,n: r==s and c["state"]==0 and c["batch_id"]==bid and
                    not n["plan_locked"] and n["plan_reason"]==0)
            self.planner.unlock(state)
            return self._status(state)

    def history(self):
        return self.planner.archive_history()

    def abandon(self,reason):
        with self._mutex:
            before=self.state_getter()
            c,v,s,n=self._native(before)
            _idle(c,v)
            result=self._status(before)
            if not result["locked"] or not (result["hold_reason"] or not result["synchronized"] or n["plan_hold"]):
                raise PlanningError("Only a held/disagreed plan may be archived. Use normal Unlock otherwise.")
            plan_id=self.planner.prepare_abandon(reason,before)
            if n["plan_locked"]:
                bid=c["batch_id"]
                after=self._wait_ack("plan_unlock",None,
                    lambda c,v,r,n: r==s and c["state"]==0 and c["batch_id"]==bid and not n["plan_locked"] and n["plan_reason"]==0)
            else:
                after=before
            self.planner.finish_abandon(plan_id,after)
            result=self._status(after)
            result["archived_uncertified_plan_id"]=plan_id
            return result

    def restock(self,raw_a_L,raw_b_L):
        for value in (raw_a_L,raw_b_L):
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=2000:
                raise PlanningError("Restock quantities must be finite numbers from 0 to 2000 L")
        with self._mutex:
            state=self.state_getter()
            c,v,s,n=self._native(state)
            _idle(c,v)
            if n["plan_locked"] or n["plan_hold"] or self.planner.status(state)["locked"]:
                raise PlanningError("Restocking requires no locked/held plan")
            bid=c["batch_id"]
            state=self._wait_ack("restock",{"raw_a_L":raw_a_L,"raw_b_L":raw_b_L},
                lambda c,v,r,n: r==s and c["state"]==0 and c["batch_id"]==bid and not n["plan_locked"]
                    and n["stock_result"]==0 and abs(v["raw_a"]-raw_a_L)<=TOL and abs(v["raw_b"]-raw_b_L)<=TOL)
            _,v,_,n=self._native(state)
            return {"ok":True,"raw_a_L":v["raw_a"],"raw_b_L":v["raw_b"],"stock_result":n["stock_result"]}

    def _terminal_evidence(self,c):
        # mode=ro prevents accidental creation if ledger is missing.
        from pathlib import Path
        try:
            with closing(sqlite3.connect(Path(self.ledger_db).resolve().as_uri()+"?mode=ro",uri=True,timeout=.5)) as db:
                db.row_factory=sqlite3.Row
                row=db.execute("SELECT * FROM batches WHERE run_id=? AND batch_id=?",(c["run_id"],c["batch_id"])).fetchone()
        except sqlite3.Error:
            return None,"Core batch ledger unavailable"
        if row is None or row["terminal_state"] in (None,0):
            return None,"Awaiting core terminal evidence"
        try:
            if row["started"]!=1 or row["gap"]!=0 or row["fault_seen"]!=0 or row["eligible"]!=1 or row["terminal_state"]!=110 or row["recipe"]!=c["recipe"]:
                return False,"Core batch ledger rejected terminal eligibility"
            p=json.loads(row["terminal_payload"])
            if not isinstance(p,dict) or p.get("run_id")!=c["run_id"] or p.get("batch_id")!=c["batch_id"]:
                return False,"Core terminal runtime/batch identity mismatch"
            if type(p.get("heartbeat")) is not int or p["heartbeat"]<0 or p["heartbeat"]>c["heartbeat"]:
                return False,"Core terminal heartbeat mismatch"
            if p.get("filled_units")!=c["filled_units"]:
                return False,"Core terminal unit count mismatch"
            for key in ("input_L","filled_L","waste_L","mass_error_L"):
                a,b=p.get(key),c.get(key)
                if isinstance(a,bool) or not isinstance(a,(int,float)) or not math.isfinite(a) or abs(a-b)>TOL:
                    return False,f"Core terminal {key} mismatch"
        except (KeyError,IndexError,ValueError,TypeError):
            return False,"Malformed core terminal evidence"
        return True,None

    def observe(self):
        # The collector must not block while a command waits for its acknowledgement.
        if not self._mutex.acquire(blocking=False):
            return self._status(self.state_getter())
        try:
            state=self.state_getter()
            try:
                c,v,s,n=self._native(state)
            except PlanningError:
                return self._status(state)
            p=self.planner.status(state)["plan"]
            if p and c["state"]==110 and c["batch_id"]==p["last_batch_id"]+1 and s==p["runtime"]:
                verdict,reason=self._terminal_evidence(c)
                if verdict is None:
                    result=self._status(state)
                    result["hold_reason"]=reason
                    return result
                if verdict is False:
                    self.planner.mark_hold(reason)
            self.planner.observe(state)
            return self._status(state)
        finally:
            self._mutex.release()

    def guard_command(self,action,value,state):
        with self._mutex:
            if action in {"plan_lock","plan_unlock","restock"}:
                raise PlanningError("Use dedicated production service endpoint")
            if action not in {"start","recipe","select_recipe","set_recipe"}:
                return True
            c,v,s,n=self._native(state)
            result=self._status(state)
            if not result["synchronized"] or n["plan_hold"]:
                raise PlanningError("Native and supervisor plan not synchronized")
            if action=="start":
                return self.planner.guard_start(state)
            if n["plan_locked"] and (type(value) is not int or value!=n["plan_next_recipe"] or n["plan_next_recipe"]==0):
                raise PlanningError("Recipe incompatible with locked production plan")
            return True

