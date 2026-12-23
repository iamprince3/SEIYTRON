from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import time,json,os,secrets,threading,uuid,sys,sqlite3
STAGING=Path(r"D:\Project\Seiytron\Industrial_V3_Staging")
sys.path.insert(0,str(STAGING))
from operations import validate, EvidenceError, valid_id
from runtime_health import classify, historian_ready
from historian_analysis import analyze, render
from native_snapshot_reader import read_snapshot_bytes
from addons.io_gateway.read_api import read_overview
from production_planning import ProductionPlanner, PlanningError
from production_service import ProductionService
ROOT=Path(__file__).resolve().parent
IPC=ROOT/"ipc"; WEB=ROOT/"web_hardened"; HOST="127.0.0.1"; PORT=8771
KEY=secrets.token_urlsafe(32); LOCK=threading.Lock()
FILES={"/":"index.html","/index.html":"index.html","/style.css":"style.css","/app.js":"app.js","/vendor/three.module.js":"vendor/three.module.js","/vendor/three.core.js":"vendor/three.core.js","/vendor/OrbitControls.js":"vendor/OrbitControls.js"}
FILES.update({"/operator-ui.js":"operator-ui.js","/operator-ui.css":"operator-ui.css","/source":"source-explorer.html","/source-explorer.css":"source-explorer.css"})
FILES.update({"/addons/twin3d/factory-layer.mjs":"addons/twin3d/factory-layer.mjs","/addons/twin3d/telemetry.mjs":"addons/twin3d/telemetry.mjs"})
PULSE={"start","stop","reset","pause","resume","ack"}
FAULT={"valve_a","valve_b","motor","sensor","pump"}
def test_lock():
    try:
        o=json.loads((IPC/"test_lock.json").read_text())
        if isinstance(o.get("token"),str) and 0<float(o["expires"])-time.time()<=600:
            return o
    except (OSError,ValueError,TypeError,KeyError):pass
    return None
LAST=None
STATE_LOCK=threading.Lock()
def state():
    global LAST
    with STATE_LOCK:
        read_ok=False
        for attempt in range(3):
            try:
                candidate=json.loads(read_snapshot_bytes(IPC/"snapshot.json").decode("utf-8-sig"))
                if not isinstance(candidate.get("values"),dict): raise ValueError("invalid state")
                LAST=candidate
                read_ok=True
                break
            except (OSError,ValueError,KeyError,TypeError):
                time.sleep(.02)
        s=dict(LAST) if LAST is not None else {"source":"CODESYS IDE built-in simulator","values":{}}
        try:session=(IPC/"session.txt").read_text().strip()
        except OSError:session=None
        try:marker=json.loads((IPC/"bridge-exit.json").read_text())
        except (OSError,ValueError):marker=None
        cs=s.pop("coherent",None)
        if cs is None:
            try:cs=json.loads(read_snapshot_bytes(IPC/"operations_snapshot.json").decode("utf-8-sig"))
            except (OSError,ValueError):cs=None
        health=classify(s if LAST is not None else None,cs,session,time.time(),marker)
        if not read_ok and LAST is not None:
            health.update(connected=False,code="SNAPSHOT_UNREADABLE",detail="Native snapshot temporarily unreadable. Last values are historical.")
        s.update(connected=health["connected"],age_sec=health["age_sec"],runtime_health={"code":health["code"],"detail":health["detail"]})
        if health["connected"]:s["coherent"]=cs
        return s

def queue_native(action,value):
    with LOCK:
        s=state()
        if not s["connected"]: raise PlanningError("CODESYS disconnected or stale")
        if action=="start" and not historian_ready(ROOT/"operations-live.sqlite",s["session"],s["values"]["heartbeat"],int(time.time()*1000)):
            raise PlanningError("Native historian has not observed fresh IDLE for this run. Wait for evidence readiness; START inhibited.")
        if (IPC/"command.json").exists() or (IPC/"processing.json").exists(): raise PlanningError("Previous command pending")
        cmd={"id":uuid.uuid4().hex,"action":action,"value":value,"session":s["session"],"ts":time.time()}
        tmp=IPC/"server-command.tmp"
        tmp.write_text(json.dumps(cmd,allow_nan=False)); os.replace(tmp,IPC/"command.json")
        return cmd["id"]
SERVICE=ProductionService(ProductionPlanner(ROOT/"production-plan.sqlite"),state,queue_native,ROOT/"operations-live.sqlite")
def monitor_plan():
    while True:
        try: SERVICE.observe()
        except (PlanningError,OSError,ValueError,sqlite3.Error): pass
        time.sleep(.5)
def valid(action,value):
    return (isinstance(action,str) and ((action in PULSE and value is None) or (action=="recipe" and type(value) is int and value in (1,2,3)) or (action=="speed" and type(value) is int and value in (1,10)) or (action=="fault" and isinstance(value,dict) and set(value)=={"equipment","enabled"} and value["equipment"] in FAULT and type(value["enabled"]) is bool)))
class Handler(BaseHTTPRequestHandler):
    server_version="SEIYTRON-local"
    timeout=12
    def log_message(self,fmt,*args): return
    def respond_headers(self,status,content_type):
        self.send_response(status); self.send_header("Content-Type",content_type)
        self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cross-Origin-Resource-Policy","same-origin"); self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.end_headers()
    def send_json(self,status,payload):
        data=json.dumps(payload,allow_nan=False).encode()
        self.respond_headers(status,"application/json; charset=utf-8"); self.wfile.write(data)
    def local(self):
        return self.client_address[0]=="127.0.0.1" and self.headers.get("Host") in (f"127.0.0.1:{PORT}",f"localhost:{PORT}")
    def do_GET(self):
        if not self.local(): return self.send_json(403,{"error":"Loopback only"})
        if self.path=="/api/state":
            s=state(); s["csrf"]=KEY; s["test_locked"]=bool(test_lock())
            s["historian_ready"]=bool(s["connected"] and s.get("values",{}).get("state")==0 and historian_ready(ROOT/"operations-live.sqlite",s.get("session"),s.get("values",{}).get("heartbeat"),int(time.time()*1000)))
            return self.send_json(200,s)
        parsed=urlsplit(self.path)
        if parsed.path in ("/evidence","/api/evidence"):
            try:
                args=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True)
                if set(args)-{"run"} or ("run" in args and (len(args["run"])!=1 or not valid_id(args["run"][0]))):
                    return self.send_json(400,{"error":"Invalid historical runtime selector"})
                report=analyze(ROOT/"operations-live.sqlite",ROOT/"production-plan.sqlite",run_id=args.get("run",[None])[0])
                if parsed.path=="/api/evidence":return self.send_json(200,report)
                # Static report has an inline stylesheet only; retain script restrictions.
                body=render(report,interactive=True).encode("utf-8")
                self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Cache-Control","no-store")
                self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
                self.end_headers();self.wfile.write(body);return
            except (OSError,ValueError,sqlite3.Error,TypeError,KeyError):
                return self.send_json(503,{"error":"Historical evidence unavailable; no data fabricated"})
        if self.path=="/api/production/history":
            try:return self.send_json(200,SERVICE.history())
            except (PlanningError,OSError,sqlite3.Error,ValueError):return self.send_json(503,{"error":"Plan archive unavailable"})
        if self.path in ("/api/production/catalog","/api/production/plan"):
            try:return self.send_json(200,SERVICE.catalog() if self.path.endswith("/catalog") else SERVICE.status())
            except (PlanningError,OSError,sqlite3.Error,ValueError):return self.send_json(503,{"error":"Production status unavailable"})
        if self.path=="/api/warehouse":
            try:
                current=state()
                snap=current.get("coherent")
                if not snap or not current["connected"] or not snap["batch_id"]:
                    return self.send_json(200,{"available":False,"reason":"No coherent observed current batch"})
                overview=read_overview(ROOT/"operations-live.sqlite",run_id=snap["run_id"],batch_id=snap["batch_id"])
                return self.send_json(200,overview["selected"])
            except (OSError,ValueError,KeyError,TypeError,sqlite3.Error) as ex:
                return self.send_json(200,{"available":False,"reason":"Observed ledger unavailable"})
        file=FILES.get(self.path)
        if not file: return self.send_json(404,{"error":"not found"})
        p=WEB/file
        try: data=p.read_bytes()
        except OSError: return self.send_json(404,{"error":"not found"})
        mime={"html":"text/html; charset=utf-8","css":"text/css; charset=utf-8","js":"text/javascript; charset=utf-8","mjs":"text/javascript; charset=utf-8"}[p.suffix[1:]]
        self.respond_headers(200,mime); self.wfile.write(data)
    def do_POST(self):
        if not self.local() or self.path not in ("/api/command","/api/production/preview","/api/production/lock","/api/production/unlock","/api/production/restock","/api/production/abandon"): return self.send_json(403,{"error":"Local command only"})
        if self.headers.get("Origin") not in (f"http://127.0.0.1:{PORT}",f"http://localhost:{PORT}") or not secrets.compare_digest(self.headers.get("X-SEIYTRON-Key",""),KEY):
            return self.send_json(403,{"error":"Same-origin token required"})
        lock=test_lock()
        if lock and not secrets.compare_digest(self.headers.get("X-SEIYTRON-Test-Key",""),lock["token"]):
            return self.send_json(423,{"error":"Bounded native acceptance test in progress; please wait."})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<2048: raise ValueError()
            req=json.loads(self.rfile.read(length))
            if not isinstance(req,dict):raise ValueError()
            if self.path=="/api/command":
                if set(req)!={"action","value"} or not valid(req["action"],req["value"]):raise ValueError()
            elif self.path.endswith(("/preview","/lock")) and set(req)!={"sku","target_units"}:raise ValueError()
            elif self.path.endswith("/unlock") and req:raise ValueError()
            elif self.path.endswith("/restock") and set(req)!={"raw_a_L","raw_b_L"}:raise ValueError()
            elif self.path.endswith("/abandon") and set(req)!={"reason"}:raise ValueError()
        except (ValueError,TypeError,AttributeError): return self.send_json(400,{"error":"Invalid command"})
        try:
            if self.path.endswith("/preview"):return self.send_json(200,SERVICE.preview(req["sku"],req["target_units"]))
            if self.path.endswith("/lock"):return self.send_json(200,SERVICE.lock(req["sku"],req["target_units"]))
            if self.path.endswith("/unlock"):return self.send_json(200,SERVICE.unlock())
            if self.path.endswith("/restock"):return self.send_json(200,SERVICE.restock(req["raw_a_L"],req["raw_b_L"]))
            if self.path.endswith("/abandon"):return self.send_json(200,SERVICE.abandon(req["reason"]))
            action,value=req["action"],req["value"]
            SERVICE.guard_command(action,value,state())
            cid=queue_native(action,value)
            return self.send_json(202,{"command_id":cid,"status":"queued to native PLC"})
        except PlanningError as exc:return self.send_json(409,{"error":str(exc)})
        except (OSError,ValueError,sqlite3.Error):return self.send_json(503,{"error":"Local state unavailable"})
if __name__=="__main__":
    threading.Thread(target=monitor_plan,daemon=True).start()
    print(f"SEIYTRON local http://{HOST}:{PORT}",flush=True)
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()




