"""Bounded read-only forensic report for SEIYTRON historian. No QA override."""
from __future__ import annotations
import hashlib,json,sqlite3,statistics,html,datetime,math,argparse,time
from pathlib import Path
from contextlib import closing
from operations import STATES, MAX_GAP_MS, digest, valid_id
from urllib.parse import quote

def ro(path):
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True,timeout=2)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    return db

def time_label(ms):
    return datetime.datetime.fromtimestamp(ms/1000,datetime.timezone.utc).isoformat(timespec="seconds") if ms is not None else "—"

def analyze(db_path,plan_path=None,run_id=None,limit=20000):
    if type(limit) is not int or not 1<=limit<=20000:raise ValueError("Invalid evidence limit")
    with closing(ro(db_path)) as db:
        db.execute("BEGIN")
        mode=db.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
        if mode is None or mode[0]!="PLC_BRIDGE":raise ValueError("Only actual PLC_BRIDGE evidence accepted")
        total=db.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
        runs=[{"run_id":row[0],"samples":row[1],"last_utc":time_label(row[2])} for row in db.execute("SELECT run_id,COUNT(*),MAX(captured_ms) AS last FROM samples GROUP BY run_id ORDER BY last DESC LIMIT 20") if valid_id(row[0])]
        if run_id is not None and not valid_id(run_id):raise ValueError("Invalid historical runtime ID")
        if run_id is None:
            recent=db.execute("SELECT run_id FROM samples ORDER BY captured_ms DESC LIMIT 1").fetchone()
            run_id=recent[0] if recent else None
        if run_id is None:return {"mode":"PLC_BRIDGE","status":"NO_EVIDENCE","total_samples":total,"runs":runs,"run_id":None,"samples":0,"batches":[],"gaps":[]}
        count=db.execute("SELECT COUNT(*) FROM samples WHERE run_id=?",(run_id,)).fetchone()[0]
        if not count:return {"mode":"PLC_BRIDGE","status":"NO_EVIDENCE","total_samples":total,"runs":runs,"run_id":run_id,"samples":0,"batches":[],"gaps":[]}
        rows=db.execute("SELECT * FROM samples WHERE run_id=? ORDER BY heartbeat DESC LIMIT ?",(run_id,limit)).fetchall()[::-1]
        bad=0; previous=None; intervals=[]; gaps=[]; phases={}; verified=0; chart=[]; chart_batch=None; chart_ended=False
        h=hashlib.sha256()
        for row in rows:
            try:
                obj=json.loads(row["payload"])
                actual=digest(obj)
                if actual!=row["fingerprint"]:raise ValueError("fingerprint mismatch")
                for key in ("run_id","heartbeat","captured_ms","batch_id","state","quality"):
                    if obj[key]!=row[key]:raise ValueError("row mismatch")
                h.update(actual.encode("ascii"))
                verified+=1
                # Each plotted value is an actual validated payload. Stop at first terminal sample.
                if row["batch_id"] and row["state"]!=0:
                    if row["batch_id"]!=chart_batch:
                        chart_batch=row["batch_id"];chart=[];chart_ended=False
                    if not chart_ended:
                        vals={key:obj.get(key) for key in ("temp_C","reactor_L","holding_L","energy_kWh","filled_units")}
                        if all(type(v) in (int,float) and math.isfinite(v) for v in vals.values()):
                            chart.append(dict(vals,ms=row["captured_ms"],heartbeat=row["heartbeat"],quality=row["quality"]))
                    if row["state"] in (110,900,990):chart_ended=True
            except (AssertionError,KeyError,ValueError,TypeError):bad+=1
            if previous:
                delta=row["captured_ms"]-previous["captured_ms"]
                if delta<=0 or row["heartbeat"]<=previous["heartbeat"]:
                    bad+=1
                elif delta>MAX_GAP_MS or previous["quality"]!="GOOD" or row["quality"]!="GOOD":
                    gaps.append({"ms":delta,"from_heartbeat":previous["heartbeat"],"to_heartbeat":row["heartbeat"],"batch_id":row["batch_id"],"state":STATES.get(row["state"],"UNKNOWN"),"at_utc":time_label(row["captured_ms"])})
                else:
                    intervals.append(delta)
                    if row["batch_id"]==previous["batch_id"] and row["state"]==previous["state"] and row["state"] not in (0,110,900,990):
                        k=(row["batch_id"],STATES.get(row["state"],"UNKNOWN"))
                        phases[k]=phases.get(k,0)+delta
            previous=row
        all_batches=db.execute("SELECT run_id,batch_id,terminal_state,eligible,gap,fault_seen,started,disposition,hold_reason,terminal_payload FROM batches WHERE run_id=? ORDER BY batch_id DESC LIMIT 100",(run_id,)).fetchall()
        batches=[]
        for b in all_batches:
            try:terminal=json.loads(b["terminal_payload"]) if b["terminal_payload"] else {}
            except (ValueError,TypeError):terminal={}
            if not isinstance(terminal,dict):terminal={}
            batches.append({"batch_id":b["batch_id"],"state":STATES.get(b["terminal_state"],"IN_PROGRESS"),"native_units":terminal.get("filled_units"),"eligible":bool(b["eligible"]),"gap":bool(b["gap"]),"fault_seen":bool(b["fault_seen"]),"start_observed":bool(b["started"]),"disposition":b["disposition"],"reason":b["hold_reason"],"product_L":terminal.get("filled_L"),"mass_error_L":terminal.get("mass_error_L"),"energy_kWh":terminal.get("energy_kWh"),"observed_phase_seconds":{s:round(ms/1000,2) for (bid,s),ms in phases.items() if bid==b["batch_id"]}})
        # Deterministic engineering benchmark over eligible historical simulation batches.
        # Terminal payload must be the exact hash-matching stored sample before inclusion.
        benchmarks={};benchmark_excluded=0
        for row in db.execute("SELECT run_id,batch_id,recipe,terminal_payload FROM batches WHERE terminal_state=110 AND eligible=1 AND gap=0 AND fault_seen=0 ORDER BY last_ms DESC LIMIT 100"):
            try:
                a=json.loads(row["terminal_payload"]);expected={1:40,2:80,3:120}[row["recipe"]]
                if a["run_id"]!=row["run_id"] or a["batch_id"]!=row["batch_id"] or a["filled_units"]!=expected:raise ValueError("Identity or count")
                sample=db.execute("SELECT fingerprint FROM samples WHERE run_id=? AND heartbeat=?",(row["run_id"],a["heartbeat"])).fetchone()
                if not sample or sample[0]!=digest(a):raise ValueError("Terminal fingerprint mismatch")
                energy=a["energy_kWh"];cycle=a["batch_sec"];mass=abs(a["mass_error_L"])
                if not all(type(x) in (int,float) and math.isfinite(x) for x in (energy,cycle,mass)) or energy<0 or cycle<=0:raise ValueError("Invalid metric")
                benchmarks.setdefault(row["recipe"],[]).append((cycle,energy/expected,mass))
            except (ValueError,KeyError,TypeError,AttributeError):benchmark_excluded+=1
        benchmark_rows=[]
        for recipe,rvals in sorted(benchmarks.items()):
            benchmark_rows.append({"recipe":recipe,"eligible_cases":len(rvals),
                "median_simulated_cycle_s":round(statistics.median(x[0] for x in rvals),3),
                "median_model_energy_Wh_per_unit":round(statistics.median(x[1]*1000 for x in rvals),4),
                "max_abs_mass_residual_L":round(max(x[2] for x in rvals),8),
                "interpretation":"Descriptive median only; not a predictive model" if len(rvals)>=3 else "Small sample; descriptive only"})
        events=[dict(row) for row in db.execute("SELECT batch_id,at_ms,kind,detail FROM events WHERE run_id=? AND kind IN ('INPUT_GAP','EVIDENCE_GAP','TERMINAL','TERMINAL_CONTRADICTION') ORDER BY at_ms DESC LIMIT 50",(run_id,))]
        last=rows[-1]
        report={"mode":"PLC_BRIDGE","status":"INTEGRITY_FAILURE" if bad else "PARTIAL_WINDOW" if len(rows)<count else "HASH_MATCH_WITH_GAPS" if gaps else "HISTORICAL_HASH_MATCH","run_id":run_id,"total_samples":total,"runs":runs,"samples":len(rows),"available_in_run":count,"fingerprints_verified":verified,"integrity_errors":bad,"aggregate_sha256":h.hexdigest(),"first_utc":time_label(rows[0]["captured_ms"]),"last_utc":time_label(last["captured_ms"]),"latest_state":STATES.get(last["state"],"UNKNOWN"),"latest_heartbeat":last["heartbeat"],"threshold_ms":MAX_GAP_MS,"valid_interval_median_ms":round(statistics.median(intervals),2) if intervals else None,"max_observed_gap_ms":max((g["ms"] for g in gaps),default=0),"gap_count":len(gaps),"gaps":gaps[-100:],"batches":batches,"events":events,"chart_batch":chart_batch,"chart_total":len(chart),"chart_data":chart[-800:],"benchmarks":benchmark_rows,"benchmark_excluded":benchmark_excluded}
    if plan_path is not None:
        try:
            with closing(ro(plan_path)) as db:
                row=db.execute("SELECT payload FROM production_plan WHERE id=1").fetchone()
                active=json.loads(row[0]) if row else None
                if active:
                    credit=sum(x["units"] for x in active.get("completed_batches",[]) if type(x.get("units")) is int)
                    report["plan"]={"target":active.get("target_units"),"credited":credit,"hold_reason":active.get("hold_reason"),"runtime":active.get("runtime"),"sku":active.get("sku")}
        except (sqlite3.Error,ValueError,KeyError,TypeError,AttributeError):report["plan_status"]="Unavailable; no modification performed"
    return report

def render_charts(r):
    """Separate SVG historical charts. Invalid or >3 s intervals are deliberately broken."""
    points=r.get("chart_data",[])
    if not points:return '<p>No verified batch samples available for charting.</p>'
    start=points[0]["ms"];end=max(start+1,points[-1]["ms"])
    spec=[("Temperature / °C",("temp_C",),("#da7b38",)),
          ("Vessel inventory / L",("reactor_L","holding_L"),("#127d83","#5379ce")),
          ("Modeled energy / kWh",("energy_kWh",),("#698946",)),
          ("Filled units",("filled_units",),("#8961b5",))]
    out=[]
    for title,keys,colors in spec:
        ytop=max([p[k] for p in points for k in keys]+[1])
        w,h=420,150;left,top,right,bottom=43,12,408,120
        x=lambda p:left+(right-left)*(p["ms"]-start)/(end-start)
        y=lambda v:bottom-(bottom-top)*v/ytop
        elements=[]
        for f in (0,.25,.5,.75,1):
            yy=bottom-(bottom-top)*f
            elements.append(f'<line x1="{left}" x2="{right}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#dce8e8"/><text x="4" y="{yy+3:.1f}" font-size="10" fill="#526c73">{ytop*f:.3g}</text>')
        for k,color in zip(keys,colors):
            seg=[];prev=None
            for p in points:
                if prev is not None and (p["ms"]-prev["ms"]>MAX_GAP_MS or p["ms"]<=prev["ms"] or p["quality"]!="GOOD" or prev["quality"]!="GOOD"):
                    if seg:elements.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{color}" stroke-width="2"/>')
                    seg=[]
                if p["quality"]=="GOOD":seg.append(f'{x(p):.2f},{y(p[k]):.2f}')
                prev=p
            if seg:elements.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{color}" stroke-width="2"/>')
        for prev,cur in zip(points,points[1:]):
            if cur["ms"]-prev["ms"]>MAX_GAP_MS:
                x1,x2=x(prev),x(cur)
                elements.append(f'<rect x="{x1:.2f}" y="{top}" width="{max(2,x2-x1):.2f}" height="{bottom-top}" fill="#e5a246" opacity=".35"/>')
        elapsed=(end-start)/1000
        legend=" · ".join(html.escape(k) for k in keys)
        out.append('<article class="chart"><h3>'+html.escape(title)+'</h3><svg role="img" aria-label="'+html.escape(title)+' historical observed values" viewBox="0 0 420 150">'+''.join(elements)+f'<text x="{left}" y="141" font-size="10" fill="#526c73">0 s</text><text x="{right}" y="141" text-anchor="end" font-size="10" fill="#526c73">{elapsed:.1f} s</text></svg><small>{legend} · amber = missing interval</small></article>')
    return '<p>Latest batch '+html.escape(str(r.get("chart_batch")))+' · '+str(len(points))+' of '+str(r.get("chart_total"))+' observed points shown · wall-clock observation interval</p><div class="chart-grid">'+''.join(out)+'</div>'

def render(r,interactive=False):
    e=lambda x: html.escape(str(x if x is not None else "—"))
    def badge(s):return '<span class="badge">'+e(s)+'</span>'
    def card(label,value):return '<div class="card"><small>'+e(label)+'</small><strong>'+e(value)+'</strong></div>'
    cards="".join([card("Observed samples",r.get("samples",0)),card("Fingerprints matched",r.get("fingerprints_verified",0)),card("Evidence gaps",r.get("gap_count",0)),card("Maximum gap (ms)",r.get("max_observed_gap_ms",0)),card("Median healthy interval (ms)",r.get("valid_interval_median_ms")),card("Latest state",r.get("latest_state"))])
    trs=[]
    for b in r.get("batches",[]):
        state="EVIDENCE ELIGIBLE" if b["eligible"] else "HOLD / NOT CREDITED"
        detail="; ".join(f"{k} {v:g}s" for k,v in b["observed_phase_seconds"].items()) or "No contiguous same-state intervals"
        trs.append('<tr><td>'+e(b["batch_id"])+'</td><td>'+e(b["state"])+'</td><td>'+e(b["native_units"])+'</td><td>'+badge(state)+'</td><td>'+e(b["product_L"])+'</td><td>'+e(b["mass_error_L"])+'</td><td>'+e(b["energy_kWh"])+'</td><td>'+e(b["reason"])+'</td></tr><tr><td colspan="8" class="phase">'+e(detail)+'</td></tr>')
    gtrs="".join('<tr><td>'+e(g["at_utc"])+'</td><td>'+e(g["batch_id"])+'</td><td>'+e(g["state"])+'</td><td>'+e(g["from_heartbeat"])+' → '+e(g["to_heartbeat"])+'</td><td>'+e(g["ms"])+'</td></tr>' for g in r.get("gaps",[]))
    bench="".join('<tr><td>'+e(b["recipe"])+'</td><td>'+e(b["eligible_cases"])+'</td><td>'+e(b["median_simulated_cycle_s"])+'</td><td>'+e(b["median_model_energy_Wh_per_unit"])+'</td><td>'+e(b["max_abs_mass_residual_L"])+'</td><td>'+e(b["interpretation"])+'</td></tr>' for b in r.get("benchmarks",[]))
    p=r.get("plan") or {}
    selector=""
    if interactive:
        links="".join('<a class="run-link" href="/evidence?run='+quote(x["run_id"],safe="")+'">'+e(x["run_id"][:12])+' · '+e(x["samples"])+' samples</a>' for x in r.get("runs",[]) if valid_id(x["run_id"]))
        current=quote(r["run_id"],safe="") if valid_id(r.get("run_id")) else ""
        selector='<section><h2>Recorded native sessions</h2><div class="runs">'+links+'</div>'+('<p><a href="/api/evidence?run='+current+'">Open raw JSON report</a></p>' if current else "")+'</section>'
    pc=('<p class="notice">Supervisor plan (runtime '+e(p.get("runtime"))+'): '+e(p.get("sku"))+' · target '+e(p.get("target"))+' · credited '+e(p.get("credited"))+' · '+e(p.get("hold_reason") or "No hold recorded")+'</p>') if p else ""
    return ('''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SEIYTRON | Evidence Center</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f7;color:#172f35;font:15px system-ui,Segoe UI,sans-serif}header{background:#173d46;color:white;padding:28px clamp(16px,5vw,72px)}header h1{margin:6px 0;font-size:clamp(26px,4vw,44px);letter-spacing:-1px}header p{color:#cce1e5;margin:0}main{max-width:1250px;margin:auto;padding:24px}section{background:white;border:1px solid #dbe5e6;padding:18px;border-radius:14px;margin:16px 0;box-shadow:0 5px 16px #173d4609}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}.card{border:1px solid #dfebeb;border-radius:12px;padding:16px;background:#fff}.card small{display:block;color:#47626b}.card strong{display:block;font-size:23px;margin-top:6px;color:#156d72;overflow-wrap:anywhere}.runs{display:flex;flex-wrap:wrap;gap:8px}.run-link{padding:7px 10px;border:1px solid #a8c9cf;border-radius:8px;text-decoration:none;color:#185c64;font-size:12px}.badge{padding:4px 8px;background:#f4e5d4;color:#714518;border-radius:20px;font-size:11px;font-weight:700}.chart-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.chart{border:1px solid #e0e9e9;padding:12px;border-radius:10px}.chart h3{font-size:14px;margin:0 0 4px}.chart svg{width:100%;display:block}.chart small{font-size:11px;color:#5c767c}@media(max-width:720px){.chart-grid{grid-template-columns:1fr}}.table{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:12px;border-bottom:1px solid #e5eded;vertical-align:top}th{background:#f1f6f6;font-size:12px;white-space:nowrap}.phase{color:#5a7379;font-size:12px}.notice{background:#fff2d5;padding:13px;border-radius:10px;color:#654809}code{overflow-wrap:anywhere;font-size:12px}h2{font-size:18px;margin:0 0 12px}footer{color:#5e747a;padding:12px 0;font-size:12px}</style></head><body><header><p>ENGINEERING UNIVERSE / PROCESS AUTOMATION</p><h1>SEIYTRON · Evidence Center</h1><p>Historical native observations · read-only · not a live control panel</p></header><main>'''+
    '<p><b>Runtime:</b> <code>'+e(r.get("run_id"))+'</code> · '+badge(r.get("status"))+'</p><p>Window: '+e(r.get("first_utc"))+' — '+e(r.get("last_utc"))+'</p><div class="cards">'+cards+'</div>'+pc+selector+
    '<section><h2>Batch evidence and quality disposition</h2><div class="table"><table><thead><tr><th>Batch</th><th>Native state</th><th>Native units</th><th>Evidence status</th><th>Product L</th><th>Mass residual L</th><th>Model kWh</th><th>Reason</th></tr></thead><tbody>'+("".join(trs) or '<tr><td colspan="8">No batch evidence.</td></tr>')+'</tbody></table></div></section>'+
    '<section><h2>Historical process trends</h2>'+render_charts(r)+'</section>' +
    '<section><h2>Telemetry discontinuities</h2><p>Intervals above '+e(r.get("threshold_ms",3000))+' ms are flagged; no interpolation or QA override.</p><div class="table"><table><thead><tr><th>Observed UTC</th><th>Batch</th><th>State</th><th>Heartbeat transition</th><th>Gap ms</th></tr></thead><tbody>'+(gtrs or '<tr><td colspan="5">No gaps in the reported observation window.</td></tr>')+'</tbody></table></div></section>'+
     '<section><h2>Engineering benchmark · eligible simulation evidence</h2><p>Up to 100 historical gap-free, fault-free, hash-matched terminal cases across this ledger. Time is simulated process time, not wall-clock throughput. No AI forecasts or physical factory claims.</p><div class="table"><table><thead><tr><th>Recipe</th><th>Eligible cases</th><th>Median cycle (sim s)</th><th>Median model Wh/unit</th><th>Max |mass residual| L</th><th>Interpretation</th></tr></thead><tbody>'+(bench or '<tr><td colspan="6">No eligible benchmark evidence yet.</td></tr>')+'</tbody></table></div><p>Excluded terminal records: '+e(r.get("benchmark_excluded",0))+'</p></section>' +
    '<section><h2>Trace integrity</h2><p>Aggregate SHA-256: <code>'+e(r.get("aggregate_sha256"))+'</code></p><p>Fingerprint checks detect stored-payload corruption, not physical plant authenticity. Sample windows and phase durations are observational estimates; missing intervals are not counted.</p></section><footer>Prince Kumar · Academic inert-process simulation · No real product release or shipment.</footer></main></body></html>')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--ledger",type=Path,required=True);p.add_argument("--plan",type=Path);p.add_argument("--output",type=Path,required=True);p.add_argument("--run-id");a=p.parse_args()
    report=analyze(a.ledger,a.plan,a.run_id);a.output.mkdir(parents=True,exist_ok=True)
    for name,data in (("Evidence_Center.json",json.dumps(report,indent=2,allow_nan=False)),("Evidence_Center.html",render(report))):
        dest=a.output/name;tmp=dest.with_suffix(dest.suffix+".tmp");tmp.write_text(data,encoding="utf-8");tmp.replace(dest)
    print(json.dumps({k:report.get(k) for k in ("status","samples","fingerprints_verified","integrity_errors","gap_count","max_observed_gap_ms","run_id","plan")},indent=2))
if __name__=="__main__":main()



