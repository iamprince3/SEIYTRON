"""Local-only operations tools. No network access or PLC writes."""
from __future__ import annotations
import argparse, json, sys, time, os
from pathlib import Path
from operations import Ledger, normalize, EvidenceError, report_html
from baseline import analyze

def write_atomic(path,data):
    p=Path(path)
    tmp=p.with_name(p.name+".tmp")
    with tmp.open("w",encoding="utf-8",newline="\n") as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    tmp.replace(p)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db");p.add_argument("--mode",choices=["PLC_BRIDGE","SYNTHETIC_FIXTURE"])
    sub=p.add_subparsers(dest="op",required=True)
    a=sub.add_parser("historical-reference");a.add_argument("csv");a.add_argument("--output")
    a=sub.add_parser("ingest");a.add_argument("snapshot",help="Canonical normalized JSON or qualified-tag envelope")
    a=sub.add_parser("watch");a.add_argument("snapshot");a.add_argument("--seconds",type=int,default=120);a.add_argument("--interval",type=float,default=.25)
    for name in ("show","diagnose","report","release","dispatch"):
        a=sub.add_parser(name);a.add_argument("run_id");a.add_argument("batch_id",type=int)
        if name=="report":a.add_argument("--output",required=True,help="Output basename (JSON and HTML)")
        if name=="release":a.add_argument("--reviewer",required=True)
        if name=="dispatch":
            a.add_argument("--shipment",required=True);a.add_argument("--dealer",required=True,type=str);a.add_argument("--qty",required=True,type=int)
    a=sub.add_parser("trace");a.add_argument("serial")
    args=p.parse_args()
    if args.op=="historical-reference":
        value=analyze(args.csv)
        if args.output:write_atomic(args.output,json.dumps(value,indent=2))
        print(json.dumps(value,indent=2));return
    if not args.db or not args.mode:p.error("--db and --mode are required")
    l=Ledger(args.db,mode=args.mode)
    def read_one(path):
        s=json.loads(Path(path).read_text(encoding="utf-8-sig"))
        if "tags" in s:
            s=normalize(s["tags"],run_id=s["run_id"],captured_ms=s["captured_ms"],quality=s["quality"],source=s["source"])
        return l.ingest(s,now_ms=s["captured_ms"] if args.mode=="SYNTHETIC_FIXTURE" else None)
    try:
        if args.op=="ingest":value=read_one(args.snapshot)
        elif args.op=="watch":
            if not 1<=args.seconds<=7200 or not .1<=args.interval<=2:raise EvidenceError("Watch bounds invalid")
            end=time.monotonic()+args.seconds; totals={"RECORDED":0,"DUPLICATE":0,"REJECTED":0}
            while time.monotonic()<end:
                try: totals[read_one(args.snapshot)]+=1
                except (OSError,ValueError,KeyError) as ex:
                    totals["REJECTED"]+=1
                    l.note_input_gap()
                    print(json.dumps({"event":"INPUT_UNAVAILABLE_OR_REJECTED","detail":str(ex)[:250]}),file=sys.stderr)
                time.sleep(args.interval)
            value=totals
        elif args.op=="trace":value=l.trace_serial(args.serial)
        elif args.op=="show":value=l.overview(args.run_id,args.batch_id)
        elif args.op=="diagnose":value=l.diagnose(args.run_id,args.batch_id)
        elif args.op=="release":value=l.release(args.run_id,args.batch_id,reviewer=args.reviewer)
        elif args.op=="dispatch":value=l.dispatch(args.run_id,args.batch_id,shipment_id=args.shipment,dealer=args.dealer,qty=args.qty)
        elif args.op=="report":
            value=l.overview(args.run_id,args.batch_id)
            write_atomic(args.output+".json",json.dumps(value,indent=2));write_atomic(args.output+".html",report_html(value))
        print(json.dumps(value,indent=2))
    finally:l.close()
if __name__=="__main__":
    try:main()
    except (EvidenceError,OSError,ValueError,KeyError) as ex:
        print("REJECTED: "+str(ex),file=sys.stderr);sys.exit(2)
