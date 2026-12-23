"""Run the hardened V3 read-only collector with a cooperative local stop flag."""
from pathlib import Path
import time, threading, json, sys
from observer_runner_reliability import observe,write_atomic
root=Path(__file__).resolve().parent
ipc=root/"ipc"
run=(ipc/"session.txt").read_text().strip()
flag=ipc/"observer-stop.flag"
if flag.exists():raise SystemExit("Observer stop flag exists; use fresh launcher.")
stop=threading.Event()
def watch():
    while not stop.wait(.25):
        if flag.exists():
            stop.set();break
threading.Thread(target=watch,daemon=True).start()
result=observe(db_path=root/"operations-live.sqlite",snapshot_path=ipc/"operations_snapshot.json",mode="PLC_BRIDGE",run_id=run,seconds=7200,interval=.15,port=8770,stop_event=stop)
write_atomic(root/("observed-session-"+run+".json"),json.dumps(result,indent=2))
print(json.dumps(result,indent=2))

