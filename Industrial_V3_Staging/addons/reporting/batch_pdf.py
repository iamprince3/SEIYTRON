"""Dependency-free PDF exporter for verified full Ledger.overview reports.

Uses built-in PDF Type 1 Helvetica fonts, ASCII training identifiers and a
bounded page layout. Full original JSON remains the canonical evidence.
"""
from __future__ import annotations
import argparse,json,math,re,textwrap,unicodedata
from pathlib import Path
from operations import digest, EvidenceError, utc
from cli import write_atomic

def text(s):
    raw=unicodedata.normalize('NFKD',str(s)).encode('ascii','replace').decode()
    return re.sub(r'[\x00-\x1f\x7f]',' ',raw)
def literal(s):
    return text(s).replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
def number(x):
    return 'unavailable' if x is None else f'{x:.8g}' if type(x) is float else str(x)
def checked(report):
    if not report.get('training_only'):raise EvidenceError("Not a training report")
    body=dict(report);actual=body.pop("report_sha256",None)
    if not actual or actual!=digest(body):raise EvidenceError("Full report integrity check failed")
    if report["source_mode"] not in ("PLC_BRIDGE","SYNTHETIC_FIXTURE"):raise EvidenceError("Unknown source mode")
    return report

class Writer:
    def __init__(self):
        self.pages=[];self.cmd=[];self.y=0
    def emit(self,s):self.cmd.append(s)
    def place(self,x,y,s,size=10,bold=False,color="0.12 0.22 0.23"):
        self.emit(f"BT /{'F2' if bold else 'F1'} {size} Tf {color} rg {x:.2f} {y:.2f} Td ({literal(s)}) Tj ET")
    def new(self,kind):
        if self.cmd:self.finish()
        self.cmd=[];self.y=745
        self.emit("0.00 0.43 0.38 rg 0 750 595 92 re f")
        self.place(34,805,"SEIYTRON | Electronic batch record",20,True,"1 1 1")
        self.place(34,780,kind,11,False,"1 1 1")
        self.place(34,760,"TRAINING ONLY / SOFTWARE SIMULATION",9,True,"1 1 1")
    def finish(self):
        self.emit("0.8 0.85 0.84 RG 34 47 m 561 47 l S")
        self.place(34,29,"No regulated release or real pharmaceutical production.",9)
        self.place(525,29,f"Page {len(self.pages)+1}",9)
        self.pages.append("\n".join(self.cmd).encode("ascii"));self.cmd=[]
    def ensure(self,h):
        if self.y-h<58:self.new("Batch evidence / continued")
    def heading(self,s):
        self.ensure(40);self.y-=14;self.place(34,self.y,s,13,True,"0 0.40 0.34");self.y-=17
    def line(self,s,*,size=10,bold=False):
        for l in textwrap.wrap(text(s),width=88 if size<=9 else 76,break_long_words=True,replace_whitespace=True) or [""]:
            self.ensure(size+6);self.y-=size+4;self.place(34,self.y,l,size,bold)
    def item(self,k,v):
        # one-column labels keep long runtime IDs and serials within page bounds.
        self.line(f"{k}: {number(v)}")
    def to_bytes(self):
        if self.cmd:self.finish()
        objects=[b"<< /Type /Catalog /Pages 2 0 R >>",b"PLACEHOLDER",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"]
        kids=[]
        for page in self.pages:
            pid=len(objects)+1;cid=pid+1;kids.append(f"{pid} 0 R")
            objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>".encode())
            objects.append(f"<< /Length {len(page)} >>\nstream\n".encode()+page+b"\nendstream")
        objects[1]=f"<< /Type /Pages /Count {len(kids)} /Kids [{' '.join(kids)}] >>".encode()
        out=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n");offs=[0]
        for i,obj in enumerate(objects,1):
            offs.append(len(out));out.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
        xref=len(out);out.extend(f"xref\n0 {len(offs)}\n0000000000 65535 f \n".encode())
        for x in offs[1:]:out.extend(f"{x:010d} 00000 n \n".encode())
        out.extend(f"trailer\n<< /Size {len(offs)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
        return bytes(out)
def generate(report):
    r=checked(report);b=r["batch"];w=Writer();w.new(r["source_mode"]+" / batch "+str(b["batch_id"]))
    w.heading("01  /  Identity and disposition")
    for k,v in [("Evidence source",r["source_mode"]),("Runtime identity",b["run_id"]),("Batch",b["batch_id"]),("Recipe",b["recipe"]),("First captured UTC",utc(b["first_ms"])),("Last captured UTC",utc(b["last_ms"])),("Observed terminal state",b["terminal_state"]),("Disposition (simulated)",b["disposition"]),("Hold/review reason",b["hold_reason"] or "(none)")]:w.item(k,v)
    w.heading("02  /  Terminal observed process data")
    t=b.get("terminal")
    if not t:w.line("No terminal observation. Record remains incomplete.")
    else:
        for k in ("heartbeat","input_L","filled_L","filled_units","reactor_L","holding_L","waste_L","mass_error_L","temp_C","energy_kWh","batch_sec","fault_active","fault_latched"):w.item(k,t.get(k))
    w.heading("03  /  Reconciled metrics")
    for k,v in sorted(r["metrics"].items()):w.item(k,v)
    w.heading("04  /  Traceability and events")
    for ev in r["events"]:
        w.line(f'{ev["id"]} | {utc(ev["at_ms"])} | {ev["kind"]}',size=9,bold=True)
        w.line(json.dumps(ev["detail"],sort_keys=True,separators=(",",":")),size=9)
    w.heading("05  /  Fictional shipments")
    if not r["shipments"]:w.line("No demonstration shipment recorded.")
    for item in r["shipments"]:w.line(f'{item["shipment_id"]} | {item["dealer"]} | {item["qty"]} units')
    w.heading("06  /  Training labels")
    if not r["labels"]:w.line("No labels issued.")
    for lab in r["labels"]:w.line(lab["serial"]+" | "+(lab["shipment_id"] or "Available (demo)"),size=9)
    w.heading("07  /  Evidence integrity")
    w.line("SHA-256 of canonical full report JSON (excluding report_sha256):")
    w.line(r["report_sha256"],size=9)
    w.line("Hash is not a digital signature or proof against deliberate tampering. Source origin requires live bridge verification.")
    return w.to_bytes()
def export(report,output):
    out=Path(output);data=generate(report);tmp=out.with_name(out.name+".tmp")
    with tmp.open("wb") as f:f.write(data);f.flush()
    tmp.replace(out)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("json");p.add_argument("output")
    a=p.parse_args();export(json.loads(Path(a.json).read_text(encoding="utf-8")),a.output)
