"""Training-only work order / role / maintenance ledger.

Uses the already-open Operations Ledger connection and its transaction lock.
No PLC writes, direct plant access, network, real manufacturing or workforce
data. Every assignment is a planned fiction; every batch link requires a
previously observed continuous start from the Operations Ledger.
"""
from __future__ import annotations
import json
import time
from operations import DEMO_RECIPES, FAULT_BITS, STATES, EvidenceError, canonical, digest, valid_id

ROLES = ("OPERATOR", "SUPERVISOR", "QA_REVIEWER", "MAINTENANCE", "STORES")
SCHEMA = """
CREATE TABLE IF NOT EXISTS mes_workers(
    worker TEXT PRIMARY KEY,
    role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mes_shifts(
    shift_id TEXT PRIMARY KEY,
    start_ms INTEGER NOT NULL,
    end_ms INTEGER NOT NULL,
    CHECK(end_ms>start_ms)
);
CREATE TABLE IF NOT EXISTS mes_roster(
    shift_id TEXT NOT NULL REFERENCES mes_shifts(shift_id),
    worker TEXT NOT NULL REFERENCES mes_workers(worker),
    PRIMARY KEY(shift_id,worker)
);
CREATE TABLE IF NOT EXISTS mes_orders(
    order_id TEXT PRIMARY KEY,
    recipe INTEGER NOT NULL,
    expected_units INTEGER NOT NULL CHECK(expected_units>0),
    created_ms INTEGER NOT NULL,
    creator TEXT NOT NULL REFERENCES mes_workers(worker),
    shift_id TEXT REFERENCES mes_shifts(shift_id),
    operator TEXT REFERENCES mes_workers(worker),
    supervisor TEXT REFERENCES mes_workers(worker),
    plan_start_ms INTEGER,
    plan_end_ms INTEGER,
    run_id TEXT,
    batch_id INTEGER,
    linked_ms INTEGER,
    UNIQUE(run_id,batch_id),
    FOREIGN KEY(run_id,batch_id) REFERENCES batches(run_id,batch_id),
    CHECK((run_id IS NULL)=(batch_id IS NULL))
);
CREATE TABLE IF NOT EXISTS mes_maintenance(
    ticket TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    heartbeat INTEGER NOT NULL,
    batch_id INTEGER NOT NULL,
    mask INTEGER NOT NULL CHECK(mask>0),
    fingerprint TEXT NOT NULL,
    created_ms INTEGER NOT NULL,
    opened_by TEXT NOT NULL REFERENCES mes_workers(worker),
    assigned_to TEXT REFERENCES mes_workers(worker),
    assigned_ms INTEGER,
    review_heartbeat INTEGER,
    review_ms INTEGER,
    FOREIGN KEY(run_id,heartbeat) REFERENCES samples(run_id,heartbeat),
    FOREIGN KEY(run_id,review_heartbeat) REFERENCES samples(run_id,heartbeat)
);
CREATE TABLE IF NOT EXISTS mes_actions(
    action_id TEXT PRIMARY KEY,
    ticket TEXT NOT NULL REFERENCES mes_maintenance(ticket),
    worker TEXT NOT NULL REFERENCES mes_workers(worker),
    at_ms INTEGER NOT NULL,
    kind TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mes_events(
    id INTEGER PRIMARY KEY,
    entity TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    at_ms INTEGER NOT NULL,
    kind TEXT NOT NULL,
    details TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS mes_roster_worker ON mes_roster(worker);
CREATE INDEX IF NOT EXISTS mes_orders_time ON mes_orders(plan_start_ms,plan_end_ms);
CREATE INDEX IF NOT EXISTS mes_action_ticket ON mes_actions(ticket);
"""
def _demo_id(value, what="identifier"):
    if not valid_id(value) or not value.startswith("DEMO-") or len(value)<=5:
        raise EvidenceError(f"Use a synthetic DEMO- {what}")
    return value

def _time(value=None):
    v=int(time.time()*1000) if value is None else value
    if type(v) is not int or not 0<=v<=2**63-1:
        raise EvidenceError("Invalid epoch-millisecond timestamp")
    return v

def _interval(start,end):
    if start is None or end is None: raise EvidenceError("Explicit planned interval required")
    start,end=_time(start),_time(end)
    if end<=start: raise EvidenceError("Planned interval must have positive duration")
    if end-start>24*3600*1000: raise EvidenceError("Demo shift/order intervals limited to 24 hours")
    return start,end

class MES:
    """Add-on to the core Ledger. Instantiate outside an active transaction."""
    def __init__(self, ledger):
        if ledger.mode not in ("SYNTHETIC_FIXTURE","PLC_BRIDGE") or not hasattr(ledger,"tx"):
            raise EvidenceError("Use a valid Operations Ledger with explicit mode")
        if ledger.db.in_transaction: raise EvidenceError("Initialize MES outside transactions")
        self.ledger=ledger
        self.db=ledger.db
        self.db.executescript(SCHEMA)

    def _event(self,entity,key,ms,kind,details):
        self.db.execute("INSERT INTO mes_events(entity,entity_id,at_ms,kind,details) VALUES(?,?,?,?,?)",
                        (entity,key,ms,kind,canonical(details)))

    def _worker(self,worker,role=None):
        w=self.db.execute("SELECT * FROM mes_workers WHERE worker=?",(_demo_id(worker,"worker"),)).fetchone()
        if not w: raise EvidenceError("Unknown fictional worker")
        if role is not None and w["role"]!=role: raise EvidenceError("Fictional worker role mismatch")
        return w

    def create_worker(self,worker,role,*,at_ms=None):
        _demo_id(worker,"worker");ms=_time(at_ms)
        if role not in ROLES: raise EvidenceError("Unknown demo role")
        with self.ledger.tx():
            old=self.db.execute("SELECT role FROM mes_workers WHERE worker=?",(worker,)).fetchone()
            if old:
                if old[0]!=role: raise EvidenceError("Worker role conflict")
                return "DUPLICATE"
            self.db.execute("INSERT INTO mes_workers VALUES(?,?)",(worker,role))
            self._event("WORKER",worker,ms,"REGISTERED",{"role":role,"fictional":True})
            return "REGISTERED"

    def create_shift(self,shift_id,start_ms,end_ms,*,at_ms=None):
        _demo_id(shift_id,"shift");start,end=_interval(start_ms,end_ms);ms=_time(at_ms)
        with self.ledger.tx():
            old=self.db.execute("SELECT * FROM mes_shifts WHERE shift_id=?",(shift_id,)).fetchone()
            if old:
                if (old["start_ms"],old["end_ms"])!=(start,end): raise EvidenceError("Shift conflict")
                return "DUPLICATE"
            self.db.execute("INSERT INTO mes_shifts VALUES(?,?,?)",(shift_id,start,end))
            self._event("SHIFT",shift_id,ms,"PLANNED",{"start_ms":start,"end_ms":end})
            return "PLANNED"

    def _shift(self,shift_id):
        sh=self.db.execute("SELECT * FROM mes_shifts WHERE shift_id=?",(_demo_id(shift_id,"shift"),)).fetchone()
        if not sh: raise EvidenceError("Unknown planned shift")
        return sh

    def assign_shift(self,shift_id,worker,*,at_ms=None):
        ms=_time(at_ms)
        with self.ledger.tx():
            self._worker(worker)
            sh=self._shift(shift_id)
            old=self.db.execute("SELECT 1 FROM mes_roster WHERE shift_id=? AND worker=?",(shift_id,worker)).fetchone()
            if old:return "DUPLICATE"
            conflict=self.db.execute("""SELECT 1 FROM mes_roster r JOIN mes_shifts s ON s.shift_id=r.shift_id
                                       WHERE r.worker=? AND s.start_ms<? AND s.end_ms>? LIMIT 1""",
                                     (worker,sh["end_ms"],sh["start_ms"])).fetchone()
            if conflict: raise EvidenceError("Worker planned shifts overlap")
            self.db.execute("INSERT INTO mes_roster VALUES(?,?)",(shift_id,worker))
            self._event("SHIFT",shift_id,ms,"WORKER_PLANNED",{"worker":worker})
            return "ASSIGNED"

    def _rostered(self,shift,worker,role):
        self._worker(worker,role)
        if not self.db.execute("SELECT 1 FROM mes_roster WHERE shift_id=? AND worker=?",(shift,worker)).fetchone():
            raise EvidenceError("Worker not planned on that shift")

    def _on_duty(self,worker,role,ms):
        self._worker(worker,role)
        if not self.db.execute("""SELECT 1 FROM mes_roster r JOIN mes_shifts s ON s.shift_id=r.shift_id
                               WHERE worker=? AND start_ms<=? AND end_ms>? LIMIT 1""",(worker,ms,ms)).fetchone():
            raise EvidenceError("No matching fictional shift for action time")

    def roster(self,shift_id):
        sh=dict(self._shift(shift_id))
        roster=[dict(x) for x in self.db.execute("""SELECT w.* FROM mes_roster r JOIN mes_workers w ON w.worker=r.worker
                                                WHERE shift_id=? ORDER BY role,worker""",(shift_id,))]
        return {"source_mode":self.ledger.mode,"training_only":True,"planned_shift":sh,
                "planned_workers":roster,"planned_headcount":len(roster),"actual_attendance":None,
                "note":"Fictional staffing plan, not observed attendance or real HR data."}

    def create_order(self,order_id,recipe,*,creator,at_ms=None):
        _demo_id(order_id,"work order");ms=_time(at_ms)
        if type(recipe) is not int or recipe not in DEMO_RECIPES:
            raise EvidenceError("Use one existing inert-liquid demo recipe")
        with self.ledger.tx():
            self._worker(creator,"SUPERVISOR")
            old=self.db.execute("SELECT * FROM mes_orders WHERE order_id=?",(order_id,)).fetchone()
            if old:
                if (old["recipe"],old["creator"])!=(recipe,creator): raise EvidenceError("Work order conflict")
                return "DUPLICATE"
            self.db.execute("INSERT INTO mes_orders(order_id,recipe,expected_units,created_ms,creator) VALUES(?,?,?,?,?)",
                            (order_id,recipe,DEMO_RECIPES[recipe]*2,ms,creator))
            self._event("ORDER",order_id,ms,"PLANNED",{"recipe":recipe,"expected_units":DEMO_RECIPES[recipe]*2})
            return "PLANNED"

    def _order(self,order_id):
        o=self.db.execute("SELECT * FROM mes_orders WHERE order_id=?",(_demo_id(order_id,"work order"),)).fetchone()
        if not o: raise EvidenceError("Unknown work order")
        return o

    def schedule_order(self,order_id,*,shift_id,operator,supervisor,start_ms,end_ms,at_ms=None):
        start,end=_interval(start_ms,end_ms);ms=_time(at_ms)
        with self.ledger.tx():
            o=self._order(order_id);sh=self._shift(shift_id)
            self._rostered(shift_id,operator,"OPERATOR")
            self._rostered(shift_id,supervisor,"SUPERVISOR")
            if start < sh["start_ms"] or end > sh["end_ms"]:
                raise EvidenceError("Order window exceeds planned shift")
            if o["shift_id"] is not None:
                if (o["shift_id"],o["operator"],o["supervisor"],o["plan_start_ms"],o["plan_end_ms"])==(shift_id,operator,supervisor,start,end):
                    return "DUPLICATE"
                raise EvidenceError("Order already scheduled; no silent reassignment")
            if start < o["created_ms"] or start < ms: raise EvidenceError("Order must be scheduled before its planned start")
            # This demo has ONE native process line, not parallel fictional capacity.
            if self.db.execute("""SELECT 1 FROM mes_orders WHERE order_id<>? AND plan_start_ms<? AND plan_end_ms>? LIMIT 1""",
                               (order_id,end,start)).fetchone():
                raise EvidenceError("Single demo line already planned in overlapping interval")
            self.db.execute("""UPDATE mes_orders SET shift_id=?,operator=?,supervisor=?,plan_start_ms=?,plan_end_ms=? WHERE order_id=?""",
                            (shift_id,operator,supervisor,start,end,order_id))
            self._event("ORDER",order_id,ms,"SCHEDULED",{"shift":shift_id,"operator":operator,"supervisor":supervisor,"window":[start,end]})
            return "SCHEDULED"

    def _observed_sample(self,run,heartbeat):
        if not valid_id(run) or type(heartbeat) is not int or heartbeat<0:
            raise EvidenceError("Invalid observed runtime or heartbeat")
        row=self.db.execute("SELECT * FROM samples WHERE run_id=? AND heartbeat=?",(run,heartbeat)).fetchone()
        if not row or row["quality"]!="GOOD": raise EvidenceError("No GOOD Ledger observation for that heartbeat")
        try: payload=json.loads(row["payload"])
        except (ValueError,TypeError) as ex: raise EvidenceError("Invalid observed sample") from ex
        if digest(payload)!=row["fingerprint"] or payload.get("source")!=self.ledger.mode:
            raise EvidenceError("Observed sample digest or source mismatch")
        if any(payload.get(k)!=row[k] for k in ("run_id","heartbeat","captured_ms","batch_id","state","quality")):
            raise EvidenceError("Observed sample index mismatch")
        return row,payload

    def link_order(self,order_id,run,batch_id,*,supervisor,at_ms=None):
        """Associate a planned order only with a Ledger-observed, matching batch start.

        This method is not a command or assertion of real-world production.
        Even successful links are not QA release.
        """
        ms=_time(at_ms)
        if not valid_id(run) or type(batch_id) is not int or batch_id<1:
            raise EvidenceError("Invalid observed batch identity")
        with self.ledger.tx():
            o=self._order(order_id)
            self._worker(supervisor,"SUPERVISOR")
            if o["supervisor"]!=supervisor or o["shift_id"] is None:
                raise EvidenceError("Order not scheduled for that fictional supervisor")
            if o["run_id"] is not None:
                if (o["run_id"],o["batch_id"])==(run,batch_id):return "DUPLICATE"
                raise EvidenceError("Order already linked to another observed batch")
            if self.db.execute("SELECT 1 FROM mes_orders WHERE run_id=? AND batch_id=?",(run,batch_id)).fetchone():
                raise EvidenceError("Observed batch already linked to another order")
            b=self.db.execute("SELECT * FROM batches WHERE run_id=? AND batch_id=?",(run,batch_id)).fetchone()
            if not b or not b["started"]:raise EvidenceError("No verified Ledger-observed batch start")
            if b["recipe"]!=o["recipe"]:raise EvidenceError("Observed recipe differs from work-order recipe")
            if not o["plan_start_ms"]<=b["first_ms"]<o["plan_end_ms"]:
                raise EvidenceError("Observed batch start outside the planned order window")
            if b["first_ms"]<o["created_ms"] or ms<b["first_ms"]:
                raise EvidenceError("Order or link chronology inconsistent with observed evidence")
            first=self.db.execute("SELECT heartbeat FROM samples WHERE run_id=? AND batch_id=? AND captured_ms=? ORDER BY heartbeat LIMIT 1",
                                  (run,batch_id,b["first_ms"])).fetchone()
            if not first: raise EvidenceError("Batch start sample unavailable")
            s,p=self._observed_sample(run,first["heartbeat"])
            if not 10<=p["state"]<=100 or not p["recipe_locked"] or p["recipe"]!=o["recipe"]:
                raise EvidenceError("First sample does not support matching locked recipe")
            ev=self.db.execute("SELECT detail FROM events WHERE run_id=? AND batch_id=? AND kind='BATCH_OBSERVED' ORDER BY id LIMIT 1",(run,batch_id)).fetchone()
            detail=json.loads(ev[0]) if ev else {}
            if detail.get("start_verified") is not True or detail.get("heartbeat")!=first["heartbeat"]:
                raise EvidenceError("Ledger start evidence unavailable or inconsistent")
            self.db.execute("UPDATE mes_orders SET run_id=?,batch_id=?,linked_ms=? WHERE order_id=?",
                            (run,batch_id,ms,order_id))
            self._event("ORDER",order_id,ms,"OBSERVED_BATCH_LINKED",
                        {"run_id":run,"batch_id":batch_id,"heartbeat":first["heartbeat"],"fingerprint":s["fingerprint"],"source_mode":self.ledger.mode})
            return "LINKED"

    def order(self,order_id):
        # One consistent read transaction, avoiding metadata drift during collector updates.
        with self.ledger.tx():
            o=dict(self._order(order_id))
            result={"source_mode":self.ledger.mode,"training_only":True,"order":o,
                    "status":"SCHEDULED" if o["shift_id"] else "PLANNED",
                    "observed_final_units":None,"released_units":None,"dispatched_units":None,
                    "observed_batch":None}
            if o["run_id"] is not None:
                report=self.ledger.overview(o["run_id"],o["batch_id"])
                b=report["batch"]; t=b["terminal"]
                status="OBSERVED_NONTERMINAL"
                if b["terminal_state"] in (900,990):status="OBSERVED_"+STATES[b["terminal_state"]]
                elif b["disposition"]=="REVIEW_REQUIRED":status="REVIEW_REQUIRED"
                elif b["terminal_state"]==110:
                    status="QA_RELEASED" if b["disposition"]=="RELEASED" else ("QA_PENDING" if b["eligible"] else "QA_HOLD")
                elif b["gap"]:status="EVIDENCE_GAP"
                result.update(status=status,observed_final_units=t["filled_units"] if t else None,
                              released_units=report["metrics"]["released_units"],
                              dispatched_units=report["metrics"]["dispatched"],
                              observed_batch={"run_id":b["run_id"],"batch_id":b["batch_id"],"start_ms":b["first_ms"],
                                              "terminal_state":b["terminal_state"],"terminal_payload":t,
                                              "disposition":b["disposition"],"hold_reason":b["hold_reason"],
                                              "gap":bool(b["gap"]),"report_sha256":report["report_sha256"],
                                              "overran_plan":b["last_ms"]>o["plan_end_ms"]})
            result["events"]=[dict(x,details=json.loads(x["details"])) for x in self.db.execute(
                "SELECT * FROM mes_events WHERE entity='ORDER' AND entity_id=? ORDER BY id",(order_id,))]
            result["record_sha256"]=digest(result)
            return result

    def open_ticket(self,ticket,run,heartbeat,*,opened_by,at_ms=None):
        _demo_id(ticket,"maintenance ticket");ms=_time(at_ms)
        with self.ledger.tx():
            self._worker(opened_by)
            if self._worker(opened_by)["role"] not in ("OPERATOR","SUPERVISOR","MAINTENANCE"):
                raise EvidenceError("Only fictional plant/maintenance roles may open a ticket")
            s,p=self._observed_sample(run,heartbeat)
            mask=p["fault_active"] | p["fault_latched"]
            if not mask:raise EvidenceError("No fault bits observed at that heartbeat")
            if ms<s["captured_ms"]:raise EvidenceError("Maintenance record predates observed fault")
            old=self.db.execute("SELECT * FROM mes_maintenance WHERE ticket=?",(ticket,)).fetchone()
            if old:
                if (old["run_id"],old["heartbeat"],old["opened_by"])!=(run,heartbeat,opened_by):
                    raise EvidenceError("Conflicting maintenance ticket")
                return "DUPLICATE"
            # Avoid a second ticket for the exact evidence point.
            if self.db.execute("SELECT 1 FROM mes_maintenance WHERE run_id=? AND heartbeat=?",(run,heartbeat)).fetchone():
                raise EvidenceError("Observed fault already has a ticket")
            self.db.execute("""INSERT INTO mes_maintenance(ticket,run_id,heartbeat,batch_id,mask,fingerprint,created_ms,opened_by)
                               VALUES(?,?,?,?,?,?,?,?)""",(ticket,run,heartbeat,p["batch_id"],mask,s["fingerprint"],ms,opened_by))
            self._event("MAINTENANCE",ticket,ms,"OPENED_FROM_OBSERVED_FAULT",{"runtime":run,"heartbeat":heartbeat,"mask":mask,"source_mode":self.ledger.mode})
            return "OPENED"

    def _ticket(self,ticket):
        m=self.db.execute("SELECT * FROM mes_maintenance WHERE ticket=?",(_demo_id(ticket,"maintenance ticket"),)).fetchone()
        if not m:raise EvidenceError("Unknown maintenance ticket")
        return m

    def assign_ticket(self,ticket,*,technician,at_ms=None):
        ms=_time(at_ms)
        with self.ledger.tx():
            m=self._ticket(ticket)
            self._on_duty(technician,"MAINTENANCE",ms)
            if ms<m["created_ms"]:raise EvidenceError("Assignment predates ticket")
            if m["assigned_to"]:
                if m["assigned_to"]==technician:return "DUPLICATE"
                raise EvidenceError("Ticket already assigned")
            self.db.execute("UPDATE mes_maintenance SET assigned_to=?,assigned_ms=? WHERE ticket=?",(technician,ms,ticket))
            self._event("MAINTENANCE",ticket,ms,"ASSIGNED",{"technician":technician})
            return "ASSIGNED"

    def log_action(self,ticket,action_id,*,technician,kind,at_ms=None):
        _demo_id(action_id,"action");ms=_time(at_ms)
        # No instruction to repair, reset or operate equipment. These are
        # fictional review workflow labels, not physical work claims.
        if kind not in ("INSPECTION_LOGGED","ESCALATED","SIMULATED_ACTION_RECORDED"):
            raise EvidenceError("Unsupported fictional maintenance action")
        with self.ledger.tx():
            m=self._ticket(ticket)
            self._on_duty(technician,"MAINTENANCE",ms)
            if m["assigned_to"]!=technician:raise EvidenceError("Ticket not assigned to technician")
            if ms<m["assigned_ms"]:raise EvidenceError("Action predates assignment")
            old=self.db.execute("SELECT * FROM mes_actions WHERE action_id=?",(action_id,)).fetchone()
            if old:
                if (old["ticket"],old["worker"],old["kind"])!=(ticket,technician,kind):
                    raise EvidenceError("Maintenance action conflict")
                return "DUPLICATE"
            if m["review_heartbeat"] is not None:raise EvidenceError("Review already complete")
            self.db.execute("INSERT INTO mes_actions VALUES(?,?,?,?,?)",(action_id,ticket,technician,ms,kind))
            self._event("MAINTENANCE",ticket,ms,"FICTIONAL_ACTION",{"action_id":action_id,"worker":technician,"kind":kind})
            return "LOGGED"

    def complete_review(self,ticket,*,technician,clear_heartbeat,at_ms=None):
        """Require a later GOOD observed clear of *all* bits from the ticket.
        Review does not prove cause, physical repair, safety or restart permission.
        """
        ms=_time(at_ms)
        with self.ledger.tx():
            m=self._ticket(ticket)
            self._on_duty(technician,"MAINTENANCE",ms)
            if m["assigned_to"]!=technician:raise EvidenceError("Ticket not assigned to technician")
            if m["review_heartbeat"] is not None:
                if m["review_heartbeat"]==clear_heartbeat:return "DUPLICATE"
                raise EvidenceError("Review already complete")
            action=self.db.execute("SELECT MAX(at_ms) FROM mes_actions WHERE ticket=?",(ticket,)).fetchone()[0]
            if action is None:raise EvidenceError("No fictional action logged before review")
            if type(clear_heartbeat) is not int or clear_heartbeat<=m["heartbeat"]:
                raise EvidenceError("Review needs a later observed heartbeat in the same runtime")
            s,p=self._observed_sample(m["run_id"],clear_heartbeat)
            if s["captured_ms"]<action or ms<s["captured_ms"]:raise EvidenceError("Review requires a later observation after fictional action")
            if (p["fault_active"]|p["fault_latched"])&m["mask"]:
                raise EvidenceError("Recorded fault remains present or latched")
            # Do not close against an earlier cleared sample if later observed
            # fresh evidence has reasserted one of the same fault bits.
            later=self.db.execute("SELECT heartbeat FROM samples WHERE run_id=? AND heartbeat>? ORDER BY heartbeat DESC LIMIT 1",(m["run_id"],clear_heartbeat)).fetchone()
            if later:
                _,latest=self._observed_sample(m["run_id"],later["heartbeat"])
                if (latest["fault_active"]|latest["fault_latched"])&m["mask"]:
                    raise EvidenceError("Later observed evidence reasserted fault")
            self.db.execute("UPDATE mes_maintenance SET review_heartbeat=?,review_ms=? WHERE ticket=?",(clear_heartbeat,ms,ticket))
            self._event("MAINTENANCE",ticket,ms,"REVIEW_COMPLETE_WITH_OBSERVED_CLEAR",
                        {"heartbeat":clear_heartbeat,"fingerprint":s["fingerprint"],"not_repair_proof":True})
            return "REVIEW_COMPLETE"

    def ticket(self,ticket):
        m=dict(self._ticket(ticket));mask=m["mask"]
        actions=[dict(x) for x in self.db.execute("SELECT * FROM mes_actions WHERE ticket=? ORDER BY at_ms,action_id",(ticket,))]
        reasons=[v for k,v in FAULT_BITS.items() if mask&k]
        status="REVIEW_COMPLETE" if m["review_heartbeat"] is not None else ("ASSIGNED" if m["assigned_to"] else "OPEN")
        result={"source_mode":self.ledger.mode,"training_only":True,"status":status,
                "ticket":m,"observed_faults":reasons,"unknown_mask":mask&~sum(FAULT_BITS),"fictional_actions":actions,
                "note":"Evidence-linked fictional workflow; not proof of repair, actual labor, physical maintenance, safety or authorization."}
        result["record_sha256"]=digest(result)
        return result
