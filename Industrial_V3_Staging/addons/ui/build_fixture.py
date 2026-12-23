"""Generate an explicitly synthetic browser fixture from the actual ledger implementation."""
from pathlib import Path
import json, sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from operations import Ledger
BASE=1_700_000_000_000
def frame(hb,state,batch,recipe,**changes):
    s=dict(run_id="fixture-ui-v3",source="SYNTHETIC_FIXTURE",quality="GOOD",
      captured_ms=BASE+hb*500,state=state,batch_id=batch,recipe=recipe,heartbeat=hb,
      sim_sec=hb*5.,batch_sec=hb*5. if batch else 0.,filled_units=0,input_L=0.,filled_L=0.,
      reactor_L=0.,holding_L=0.,waste_L=0.,mass_error_L=0.,energy_kWh=0.,
      temp_C=22.,rpm=0.,fault_active=0,fault_latched=0,recipe_locked=bool(state),
      batch_complete=state==110,permit=10<=state<=100,ack=False)
    s.update(changes);return s
def build():
    samples=[
      frame(1,0,0,0),
      frame(2,10,1,1),
      frame(3,20,1,1,input_L=8,reactor_L=8),
      frame(4,30,1,1,input_L=20,reactor_L=20),
      frame(5,40,1,1,input_L=20,reactor_L=20,temp_C=28.5,rpm=100,energy_kWh=.04),
      frame(6,50,1,1,input_L=20,reactor_L=20,temp_C=30,rpm=200,energy_kWh=.12),
      frame(7,60,1,1,input_L=20,reactor_L=20,temp_C=30,rpm=200,energy_kWh=.17),
      frame(8,70,1,1,input_L=20,reactor_L=20,temp_C=27,rpm=150,energy_kWh=.22),
      frame(9,80,1,1,input_L=20,reactor_L=6,holding_L=14,temp_C=25,energy_kWh=.23),
      frame(10,90,1,1,input_L=20,holding_L=10,filled_L=10,filled_units=20,energy_kWh=.25),
      frame(11,90,1,1,input_L=20,filled_L=20,filled_units=40,energy_kWh=.27),
      frame(12,100,1,1,input_L=20,filled_L=20,filled_units=40,energy_kWh=.29),
      frame(13,110,1,1,input_L=20,filled_L=20,filled_units=40,energy_kWh=.30)]
    ledger=Ledger(":memory:",mode="SYNTHETIC_FIXTURE")
    try:
        for s in samples: ledger.ingest(s,now_ms=s["captured_ms"])
        ledger.release("fixture-ui-v3",1,reviewer="DEMO-QA",now_ms=BASE+8000)
        ledger.dispatch("fixture-ui-v3",1,shipment_id="DEMO-SHIP-UI",dealer="DEMO-DEALER-A",qty=10,now_ms=BASE+9000)
        return dict(schema_version=1,mode="SYNTHETIC_FIXTURE",report=ledger.overview("fixture-ui-v3",1),current=samples[-1],diagnosis=ledger.diagnose("fixture-ui-v3",1,now_ms=samples[-1]["captured_ms"]),samples=samples[1:],context=None)
    finally:ledger.close()
if __name__=="__main__":
    path=Path(__file__).resolve().parent/"fixture.js"
    path.write_text("/* Generated from explicitly synthetic ledger fixtures, not measured PLC data. */\nconst SEIYTRON_SYNTHETIC_FIXTURE = "+json.dumps(build(),indent=2,ensure_ascii=True)+";\n",encoding="utf-8")
