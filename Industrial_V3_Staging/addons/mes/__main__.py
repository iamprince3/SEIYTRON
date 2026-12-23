"""Read-only MES report viewer (and a disposable synthetic fixture smoke test)."""
from __future__ import annotations
import argparse
import json
import sqlite3
import tempfile
import time
from pathlib import Path
from operations import Ledger, EvidenceError
from .mes import MES

def disposable_example():
    """Explicitly synthetic smoke dataset, temporary DB, no PLC I/O."""
    now=int(time.time()*1000)
    with tempfile.TemporaryDirectory(prefix="seiytron-mes-fixture-") as tmp:
        ledger=Ledger(Path(tmp)/"fixture.sqlite",mode="SYNTHETIC_FIXTURE")
        try:
            mes=MES(ledger)
            mes.create_worker("DEMO-OP","OPERATOR",at_ms=now)
            mes.create_worker("DEMO-SUP","SUPERVISOR",at_ms=now)
            mes.create_worker("DEMO-MAINT","MAINTENANCE",at_ms=now)
            mes.create_shift("DEMO-SHIFT",now+1000,now+10000,at_ms=now)
            for worker in ("DEMO-OP","DEMO-SUP","DEMO-MAINT"):
                mes.assign_shift("DEMO-SHIFT",worker,at_ms=now)
            mes.create_order("DEMO-WO",1,creator="DEMO-SUP",at_ms=now)
            mes.schedule_order("DEMO-WO",shift_id="DEMO-SHIFT",operator="DEMO-OP",
                               supervisor="DEMO-SUP",start_ms=now+1000,end_ms=now+9000,at_ms=now)
            return {"label":"SYNTHETIC_FIXTURE / NO PLC","roster":mes.roster("DEMO-SHIFT"),
                    "order":mes.order("DEMO-WO"),"note":"No production observations fabricated or required."}
        finally:ledger.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("fixture-demo",help="Temporary fixture planning demo; no observed production")
    view=sub.add_parser("view",help="Read a saved MES record in existing Ledger; may initialize add-on tables")
    view.add_argument("database");view.add_argument("--mode",required=True,choices=["SYNTHETIC_FIXTURE","PLC_BRIDGE"])
    view.add_argument("kind",choices=["order","roster","ticket"]);view.add_argument("identity")
    args=p.parse_args(argv)
    try:
        if args.command=="fixture-demo":
            result=disposable_example()
        else:
            path=Path(args.database)
            if not path.is_file():raise EvidenceError("Existing Ledger database required")
            # Prevent a mistaken mode or unrelated database from creating tables.
            read=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
            try:
                row=read.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
                if not row or row[0]!=args.mode:raise EvidenceError("Existing database mode mismatch")
            finally:read.close()
            ledger=Ledger(path,mode=args.mode)
            try:
                mes=MES(ledger)
                result={"order":mes.order,"roster":mes.roster,"ticket":mes.ticket}[args.kind](args.identity)
            finally:ledger.close()
        print(json.dumps(result,indent=2,sort_keys=True))
        return 0
    except (EvidenceError, OSError, sqlite3.Error) as ex:
        p.exit(2, f"ERROR: {ex}\n")

if __name__=="__main__":
    raise SystemExit(main())
